"""
Content pipeline — the core loop.
Finds real-world content, scores it against the student's vocabulary,
rewrites it in hybrid format, and delivers it to the student.

Pipeline: conversation → topic → YouTube search → transcript → score → rewrite → deliver
"""

import re

import httpx

import llm
from vocabulary import get_known_words, get_target_words


def _tokenize(text: str) -> list[str]:
    """Extract English words from text."""
    return re.findall(r"[a-zA-Z']+", text)


# --- YouTube search ---

async def search_youtube(query: str, api_key: str, max_results: int = 5) -> list[dict]:
    """Search YouTube for videos with captions."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": max_results,
                "key": api_key,
                "videoCaption": "closedCaption",
                "relevanceLanguage": "en",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    return [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "thumbnail": item["snippet"]["thumbnails"].get("medium", {}).get("url", ""),
        }
        for item in data.get("items", [])
        if item.get("id", {}).get("videoId")
    ]


# --- Transcript ---

def get_transcript(video_id: str) -> list[dict]:
    """Fetch English transcript for a video. Returns [] if unavailable."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        ytt = YouTubeTranscriptApi()
        fetched = ytt.fetch(video_id, languages=["en", "en-US", "en-GB"])
        return [
            {"text": snippet.text, "start": snippet.start, "duration": snippet.duration}
            for snippet in fetched
        ]
    except Exception:
        try:
            from youtube_transcript_api import YouTubeTranscriptApi as YTT
            transcript = YTT.get_transcript(video_id, languages=["en"])
            return transcript
        except Exception:
            return []


# --- Segment scoring ---

def score_segments(
    transcript: list[dict],
    known_set: set[str] | None = None,
    target_set: set[str] | None = None,
    window_seconds: float = 45.0,
    min_words: int = 20,
) -> list[dict]:
    """
    Score transcript segments by comprehension level.
    Sweet spot: 70-85% of words are in the student's known vocabulary.
    """
    if not transcript:
        return []

    if known_set is None:
        known_set = {w.lower() for w in get_known_words()}
    if target_set is None:
        target_set = {w.lower() for w in get_target_words()}

    segments = []
    used_starts = set()

    for i, line in enumerate(transcript):
        window_start = line["start"]

        bucket = round(window_start / 10) * 10
        if bucket in used_starts:
            continue
        used_starts.add(bucket)

        window_lines = []
        for j in range(i, len(transcript)):
            if transcript[j]["start"] > window_start + window_seconds:
                break
            window_lines.append(transcript[j])

        if not window_lines:
            continue

        text = " ".join(l["text"] for l in window_lines)
        words = _tokenize(text)

        if len(words) < min_words:
            continue

        known_count = sum(1 for w in words if w.lower() in known_set)
        total = len(words)
        comprehension = known_count / total

        if comprehension < 0.50 or comprehension > 0.95:
            continue

        score = 1.0 - abs(comprehension - 0.775) * 2

        target_hits = sum(1 for w in words if w.lower() in target_set)
        score += target_hits * 0.1

        if 80 <= total <= 150:
            score += 0.05

        end_time = window_lines[-1]["start"] + window_lines[-1]["duration"]

        segments.append({
            "text": text,
            "start_time": round(window_start, 1),
            "end_time": round(end_time, 1),
            "comprehension": round(comprehension, 3),
            "score": round(score, 3),
            "word_count": total,
            "target_hits": target_hits,
        })

    segments.sort(key=lambda s: s["score"], reverse=True)
    return segments[:5]


# --- Topic extraction ---

TOPIC_PROMPT = """Read this conversation between a tutor and a student. What YouTube video should I search for that would interest the student?

Return ONLY a short YouTube search query (3-6 words, in English). No explanation.

Conversation:
{conversation}"""


async def extract_topic(
    history: list[dict[str, str]],
    api_key: str,
) -> str:
    """Extract a YouTube search query from conversation context."""
    recent = history[-10:]
    conversation = "\n".join(
        f"{'Tutor' if m['role'] == 'assistant' else 'Student'}: {m['content']}"
        for m in recent
    )

    messages = [
        {"role": "user", "content": TOPIC_PROMPT.format(conversation=conversation)},
    ]

    raw = await llm.call(messages, api_key, temperature=0.3, max_tokens=30)
    return raw.strip().strip('"')


# --- Hybrid rewrite ---

REWRITE_PROMPT = """You are rewriting a real English video clip for a young Mongolian person who's learning English.

THEY KNOW THESE ENGLISH WORDS (in this segment): {known_words}
THEY DON'T KNOW THESE WORDS: {unknown_words}
NEW WORDS TO INTRODUCE: {target_words}

ORIGINAL ENGLISH:
"{segment_text}"

RULES:
- Rewrite in hybrid Mongolian (Cyrillic) + English
- Words they know → English. Words they don't → Mongolian (Cyrillic).
- English verbs get Mongolian suffixes: explain-лж, talk-лж, make-лсан, use-лдаг
- Target words stay in English — surrounding Mongolian should make the meaning guessable
- 2-4 sentences. Conversational. Like you're telling them what the person said.
- Do NOT translate word-by-word. Rephrase naturally.

Return JSON:
{{
  "intro": "Your message introducing this video (1-2 sentences, excited/conspiratorial)",
  "rewrite": "The hybrid rewrite of the segment (2-4 sentences)"
}}"""


async def rewrite_segment(
    segment_text: str,
    api_key: str,
    known_set: set[str] | None = None,
    target_set: set[str] | None = None,
    target_words: list[str] | None = None,
) -> dict:
    """Rewrite an English segment in hybrid format + generate an intro."""
    if known_set is None:
        known_set = {w.lower() for w in get_known_words()}
    if target_set is None:
        target_list = target_words or get_target_words()
        target_set = {w.lower() for w in target_list}

    words = _tokenize(segment_text)
    known_in_seg = sorted(set(w for w in words if w.lower() in known_set))
    unknown_in_seg = sorted(set(
        w for w in words
        if w.lower() not in known_set and w.lower() not in target_set and len(w) > 2
    ))
    target_in_seg = sorted(set(w for w in words if w.lower() in target_set))

    prompt = REWRITE_PROMPT.format(
        known_words=", ".join(known_in_seg) or "(none)",
        unknown_words=", ".join(unknown_in_seg) or "(none)",
        target_words=", ".join(target_in_seg) if target_in_seg else ", ".join(target_set),
        segment_text=segment_text,
    )

    messages = [{"role": "user", "content": prompt}]

    raw = await llm.call(messages, api_key, temperature=0.7, max_tokens=500)
    parsed = llm.parse_json(raw)
    if "error" in parsed:
        return {"intro": "", "rewrite": raw}
    return parsed


# --- Full pipeline ---

async def suggest_content(
    history: list[dict[str, str]],
    deepseek_key: str,
    youtube_key: str,
) -> dict:
    """
    Full content pipeline:
    conversation → topic → YouTube → transcript → score → rewrite → deliver
    """
    # Pre-compute vocab sets once
    known_set = {w.lower() for w in get_known_words()}
    target_list = get_target_words()
    target_set = {w.lower() for w in target_list}

    # 1. Extract topic
    query = await extract_topic(history, deepseek_key)

    # 2. Search YouTube
    videos = await search_youtube(query, youtube_key)
    if not videos:
        return {"error": f"No YouTube results for '{query}'"}

    # 3. Find best segment across videos
    best_segment = None
    best_video = None

    for video in videos:
        transcript = get_transcript(video["video_id"])
        if not transcript:
            continue

        segments = score_segments(transcript, known_set=known_set, target_set=target_set)
        if segments:
            if best_segment is None or segments[0]["score"] > best_segment["score"]:
                best_segment = segments[0]
                best_video = video

    if not best_segment or not best_video:
        return {"error": f"No suitable segments found for '{query}'"}

    # 4. Rewrite
    rewrite = await rewrite_segment(
        best_segment["text"],
        deepseek_key,
        known_set=known_set,
        target_set=target_set,
        target_words=target_list,
    )

    # 5. Package result
    return {
        "query": query,
        "intro": rewrite.get("intro", ""),
        "rewrite": rewrite.get("rewrite", ""),
        "original_text": best_segment["text"],
        "video": {
            "video_id": best_video["video_id"],
            "title": best_video["title"],
            "channel": best_video["channel"],
            "thumbnail": best_video["thumbnail"],
            "start_time": best_segment["start_time"],
            "end_time": best_segment["end_time"],
        },
        "comprehension": best_segment["comprehension"],
        "word_count": best_segment["word_count"],
    }
