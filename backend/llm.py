"""
Shared LLM client — single place for all DeepSeek API calls.
Eliminates duplicated HTTP/JSON patterns across harness, interview, extraction, and content.
"""

import json
import os
import re

import httpx

BASE_URL = os.environ.get("HUGINN_API_BASE", "https://api.deepseek.com/v1")
MODEL = os.environ.get("HUGINN_MODEL", "deepseek-chat")

# Reusable client — created lazily, closed on app shutdown
_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=60.0)
    return _client


async def shutdown():
    """Close the shared HTTP client. Register as FastAPI shutdown hook."""
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


async def call(
    messages: list[dict[str, str]],
    api_key: str,
    temperature: float = 0.8,
    max_tokens: int = 400,
    top_p: float = 0.9,
    base_url: str = "",
    model: str = "",
) -> str:
    """Call the LLM and return the response text."""
    url = (base_url or BASE_URL) + "/chat/completions"
    client = _get_client()
    resp = await client.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model or MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
        },
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def parse_json(raw: str) -> dict:
    """Parse JSON from LLM response, handling markdown code blocks and preamble."""
    text = raw.strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strip markdown code block
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Find first JSON object
    start = text.find("{")
    end = text.rfind("}") + 1
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

    return {"error": "Failed to parse JSON", "raw": raw}
