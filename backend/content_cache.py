"""
Content cache — fetches real videos from the kid's favorite channels.
Runs after profile extraction. Stores results for HUGINN's prompt injection.

Pipeline: profile interests → channel search → recent/top videos → transcript snippets → cache file
"""

import asyncio
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from content import get_transcript

CACHE_PATH = Path(__file__).parent.parent / "data" / "content_cache.json"
YT_API = "https://www.googleapis.com/youtube/v3"


async def _yt_get(path: str, params: dict, api_key: str) -> dict:
    """Single helper for all YouTube API GET requests."""
    params["key"] = api_key
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{YT_API}/{path}", params=params)
        resp.raise_for_status()
        return resp.json()


async def find_channel_id(query: str, api_key: str) -> str | None:
    """Search for a YouTube channel by name. Returns channel ID or None."""
    data = await _yt_get("search", {
        "part": "snippet",
        "q": query,
        "type": "channel",
        "maxResults": 1,
    }, api_key)
    items = data.get("items", [])
    if items:
        return items[0]["snippet"]["channelId"]
    return None


async def get_channel_uploads_playlist(channel_id: str, api_key: str) -> str | None:
    """Get the uploads playlist ID for a channel."""
    data = await _yt_get("channels", {
        "part": "contentDetails",
        "id": channel_id,
    }, api_key)
    items = data.get("items", [])
    if items:
        return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    return None


async def get_recent_videos(playlist_id: str, api_key: str, max_results: int = 3) -> list[dict]:
    """Get the most recent videos from an uploads playlist."""
    data = await _yt_get("playlistItems", {
        "part": "snippet",
        "playlistId": playlist_id,
        "maxResults": max_results,
    }, api_key)
    return [
        {
            "video_id": item["snippet"]["resourceId"]["videoId"],
            "title": item["snippet"]["title"],
            "description": item["snippet"]["description"][:200],
            "published": item["snippet"]["publishedAt"],
        }
        for item in data.get("items", [])
        if item["snippet"]["resourceId"].get("videoId")
    ]


async def get_popular_videos(channel_id: str, api_key: str, max_results: int = 3) -> list[dict]:
    """Get top videos from a channel in the last 30 days by view count."""
    after = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT00:00:00Z")
    data = await _yt_get("search", {
        "part": "snippet",
        "channelId": channel_id,
        "type": "video",
        "order": "viewCount",
        "publishedAfter": after,
        "maxResults": max_results,
    }, api_key)
    return [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "description": item["snippet"]["description"][:200],
            "published": item["snippet"]["publishedAt"],
        }
        for item in data.get("items", [])
        if item.get("id", {}).get("videoId")
    ]


async def _get_transcript_snippet(video_id: str, max_chars: int = 300) -> str:
    """Get the first ~300 chars of a video's English transcript."""
    segments = await asyncio.to_thread(get_transcript, video_id)
    if not segments:
        return ""
    text = " ".join(s["text"] for s in segments[:20])
    return text[:max_chars]


async def fetch_channel_content(query: str, api_key: str) -> dict | None:
    """
    For a single channel/creator query:
    1. Find the channel
    2. Get 3 most recent + 3 most popular (last 30 days)
    3. Grab transcript snippets
    Returns channel data dict or None.
    """
    channel_id = await find_channel_id(query, api_key)
    if not channel_id:
        return None

    # Fetch recent and popular in sequence (playlist ID needed for recent)
    uploads_id = await get_channel_uploads_playlist(channel_id, api_key)

    recent = []
    if uploads_id:
        recent = await get_recent_videos(uploads_id, api_key)

    popular = await get_popular_videos(channel_id, api_key)

    # Deduplicate by video_id
    seen = set()
    all_videos = []
    for v in recent + popular:
        if v["video_id"] not in seen:
            seen.add(v["video_id"])
            v["transcript_snippet"] = await _get_transcript_snippet(v["video_id"])
            all_videos.append(v)

    if not all_videos:
        return None

    return {
        "query": query,
        "channel_id": channel_id,
        "videos": all_videos,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


async def build_content_cache(profile: dict, api_key: str) -> dict:
    """
    Build content cache from student profile.
    Uses content_preferences first, falls back to interests.
    Returns the cache dict and saves to file.
    """
    # Gather search queries from profile
    queries = []
    for pref in profile.get("content_preferences") or []:
        queries.append(pref)
    if not queries:
        for interest in profile.get("interests") or []:
            queries.append(interest)

    # Limit to 4 channels max (quota-friendly)
    queries = queries[:4]

    # Fetch channels in parallel
    async def _safe_fetch(q: str) -> dict | None:
        try:
            return await fetch_channel_content(q, api_key)
        except Exception:
            return None

    results = await asyncio.gather(*[_safe_fetch(q) for q in queries])
    channels = [r for r in results if r is not None]

    cache = {
        "channels": channels,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "queries_used": queries,
    }

    # Save
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

    return cache


def load_content_cache() -> dict | None:
    """Load cached content if it exists."""
    if CACHE_PATH.exists():
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def build_content_prompt_block(cache: dict) -> str:
    """Convert content cache into a prompt block for HUGINN."""
    if not cache or not cache.get("channels"):
        return ""

    lines = ["REAL CONTENT YOU'VE WATCHED RECENTLY:"]
    lines.append("(Reference these naturally — mention specific video titles, topics, reactions)")
    lines.append("")

    for ch in cache["channels"]:
        for v in ch["videos"]:
            title = v["title"]
            snippet = v.get("transcript_snippet", "")
            desc = v.get("description", "")
            context = snippet if snippet else desc
            if context:
                lines.append(f'- "{title}" — {context[:150]}')
            else:
                lines.append(f'- "{title}"')

    return "\n".join(lines)
