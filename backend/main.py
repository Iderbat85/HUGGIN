"""
HUGINN — FastAPI backend.
Single entry point. Thin routes that delegate to the Harness.
"""

import logging
import os
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("huginn")

load_dotenv()

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from harness import Harness
from interview import InterviewHarness
import database
import content
import content_cache
import llm
from games import engine as game_engine

app = FastAPI(title="HUGINN")


@app.on_event("shutdown")
async def shutdown_event():
    await llm.shutdown()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

harness = Harness()
interview_harness = InterviewHarness()


# --- Request / Response models ---

class ChatRequest(BaseModel):
    message: str
    session_id: str


class SessionResponse(BaseModel):
    session_id: str
    reply: str
    game_signal: dict | None = None


class ContentRequest(BaseModel):
    session_id: str


class InterviewChatRequest(BaseModel):
    message: str
    session_id: str


class InterviewEndRequest(BaseModel):
    session_id: str


class GameStartRequest(BaseModel):
    game_type: str
    config: dict | None = None


class GameResultRequest(BaseModel):
    game_id: str
    game_type: str
    score: int
    words_correct: list[str]
    words_wrong: list[str]
    rounds_total: int
    rounds_correct: int
    duration: float = 0
    chat_session_id: str | None = None


# --- Helpers ---

def _resolve_api_key(request: Request) -> str:
    """Get API key from header → DB → env var."""
    key = (
        request.headers.get("x-api-key")
        or database.get_setting("deepseek_api_key")
        or os.environ.get("DEEPSEEK_API_KEY", "")
    )
    if not key:
        raise HTTPException(
            status_code=400,
            detail="No API key. Set it in Settings.",
        )
    return key


def _resolve_youtube_key(request: Request) -> str:
    """Get YouTube key from header → DB → env var."""
    return (
        request.headers.get("x-youtube-key")
        or database.get_setting("youtube_api_key")
        or os.environ.get("YOUTUBE_API_KEY", "")
    )


# --- Routes ---

@app.post("/api/session/new", response_model=SessionResponse)
async def new_session(request: Request):
    """Start a new conversation. Returns the character's opening message."""
    api_key = _resolve_api_key(request)
    try:
        sid, reply = await harness.start_session(api_key)
    except Exception as e:
        logger.exception("Session start failed")
        raise HTTPException(status_code=502, detail="LLM error — check server logs.")
    return SessionResponse(session_id=sid, reply=reply)


@app.post("/api/chat", response_model=SessionResponse)
async def chat(request: Request, body: ChatRequest):
    """Send a student message, get the character's reply."""
    api_key = _resolve_api_key(request)
    try:
        result = await harness.chat(body.session_id, body.message, api_key)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Chat failed")
        raise HTTPException(status_code=502, detail="LLM error — check server logs.")
    if isinstance(result, tuple):
        reply, game_signal = result
        return SessionResponse(session_id=body.session_id, reply=reply, game_signal=game_signal)
    return SessionResponse(session_id=body.session_id, reply=result)


@app.post("/api/session/{session_id}/end")
async def end_session(session_id: str, request: Request):
    """End a session. Runs extraction, saves memory, returns summary."""
    api_key = _resolve_api_key(request)
    try:
        extracted = await harness.end_session(session_id, api_key)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Extraction failed")
        raise HTTPException(status_code=502, detail="Extraction error — check server logs.")
    return {
        "extraction": extracted,
        "vocab_stats": database.get_vocab_stats(),
    }


@app.post("/api/content/suggest")
async def suggest_content(request: Request, body: ContentRequest):
    """Find real content matching the conversation topic, rewrite in hybrid format."""
    deepseek_key = _resolve_api_key(request)
    youtube_key = _resolve_youtube_key(request)
    if not youtube_key:
        raise HTTPException(
            status_code=400,
            detail="No YouTube API key. Set it in Settings or YOUTUBE_API_KEY env var.",
        )

    session = harness.sessions.get(body.session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{body.session_id}' not found")

    if len(session.history) < 2:
        raise HTTPException(status_code=400, detail="Need more conversation context first.")

    try:
        result = await content.suggest_content(
            history=session.history,
            deepseek_key=deepseek_key,
            youtube_key=youtube_key,
        )
    except Exception as e:
        logger.exception("Content pipeline failed")
        raise HTTPException(status_code=502, detail="Content pipeline error — check server logs.")

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


@app.get("/api/vocab/stats")
async def vocab_stats():
    return database.get_vocab_stats()


@app.get("/api/memory")
async def get_memory():
    return harness.memory.get_all()


@app.get("/api/health")
async def health():
    return {"status": "ok", "model": llm.MODEL, "base_url": llm.BASE_URL}


# --- Interview routes ---

@app.post("/api/interview/start", response_model=SessionResponse)
async def interview_start(request: Request):
    """Start parent interview. Returns teacher's greeting in Mongolian."""
    api_key = _resolve_api_key(request)
    try:
        sid, reply = await interview_harness.start_interview(api_key)
    except Exception as e:
        logger.exception("Interview start failed")
        raise HTTPException(status_code=502, detail="LLM error — check server logs.")
    return SessionResponse(session_id=sid, reply=reply)


@app.post("/api/interview/chat", response_model=SessionResponse)
async def interview_chat(request: Request, body: InterviewChatRequest):
    """Send parent message, get teacher reply."""
    api_key = _resolve_api_key(request)
    try:
        reply = await interview_harness.chat(body.session_id, body.message, api_key)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Interview chat failed")
        raise HTTPException(status_code=502, detail="LLM error — check server logs.")
    return SessionResponse(session_id=body.session_id, reply=reply)


@app.post("/api/interview/end")
async def interview_end(request: Request, body: InterviewEndRequest):
    """End interview, extract profile, save to data/student_profile.json, build content cache."""
    api_key = _resolve_api_key(request)
    try:
        profile = await interview_harness.end_interview(body.session_id, api_key)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Interview extraction failed")
        raise HTTPException(status_code=502, detail="Extraction error — check server logs.")

    # Build content cache from profile (non-blocking — don't fail the interview if YouTube is down)
    youtube_key = _resolve_youtube_key(request)
    cache = None
    if youtube_key and "error" not in profile:
        try:
            cache = await content_cache.build_content_cache(profile, youtube_key)
        except Exception:
            logger.exception("Content cache build failed (non-critical)")

    return {"profile": profile, "content_cached": cache is not None}


@app.get("/api/profile")
async def get_profile():
    """Return student profile if it exists, 404 if not."""
    profile = InterviewHarness.load_profile()
    if not profile:
        raise HTTPException(status_code=404, detail="No student profile found")
    return profile


@app.delete("/api/profile")
async def delete_profile():
    """Delete student profile to restart the interview."""
    InterviewHarness.delete_profile()
    return {"status": "deleted"}


@app.post("/api/content/refresh-cache")
async def refresh_content_cache(request: Request):
    """Rebuild content cache from current profile."""
    youtube_key = _resolve_youtube_key(request)
    if not youtube_key:
        raise HTTPException(status_code=400, detail="No YouTube API key. Set it in Settings.")
    profile = InterviewHarness.load_profile()
    if not profile:
        raise HTTPException(status_code=404, detail="No student profile found.")
    try:
        cache = await content_cache.build_content_cache(profile, youtube_key)
    except Exception as e:
        logger.exception("Cache refresh failed")
        raise HTTPException(status_code=502, detail="Cache build error — check server logs.")
    return cache


# --- Game routes ---

@app.post("/api/game/start")
async def game_start(body: GameStartRequest):
    """Start a new game session. Returns rounds and config for client-side play."""
    result = game_engine.start_game(body.game_type, body.config)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/api/game/result")
async def game_result(body: GameResultRequest):
    """Submit game results. Updates vocabulary state and game progress."""
    result = game_engine.submit_results(
        game_id=body.game_id,
        game_type=body.game_type,
        score=body.score,
        words_correct=body.words_correct,
        words_wrong=body.words_wrong,
        rounds_total=body.rounds_total,
        rounds_correct=body.rounds_correct,
        duration=body.duration,
        chat_session_id=body.chat_session_id,
    )
    return result


@app.get("/api/game/progress")
async def game_progress():
    """Get progress stats for all games."""
    return database.get_game_progress()


@app.get("/api/game/available")
async def game_available():
    """Get catalog of all games with availability and stats."""
    return game_engine.get_available_games()


class GameReactionRequest(BaseModel):
    session_id: str
    result: dict


@app.post("/api/game/reaction")
async def game_reaction(request: Request, body: GameReactionRequest):
    """Inject game result into chat so the character reacts."""
    api_key = _resolve_api_key(request)
    try:
        reply = await harness.inject_game_result(body.session_id, body.result, api_key)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Game reaction failed")
        raise HTTPException(status_code=502, detail="LLM error — check server logs.")
    return {"reply": reply}


# --- Settings routes ---

class SettingsUpdate(BaseModel):
    deepseek_api_key: str | None = None
    youtube_api_key: str | None = None


@app.get("/api/settings")
async def get_settings():
    """Return saved settings (keys are masked)."""
    settings = database.get_all_settings()
    return {
        "deepseek_api_key": _mask(settings.get("deepseek_api_key", "")),
        "youtube_api_key": _mask(settings.get("youtube_api_key", "")),
        "has_deepseek_key": bool(settings.get("deepseek_api_key")),
        "has_youtube_key": bool(settings.get("youtube_api_key")),
    }


@app.post("/api/settings")
async def update_settings(body: SettingsUpdate):
    """Save API keys to local database."""
    if body.deepseek_api_key is not None:
        if body.deepseek_api_key:
            database.set_setting("deepseek_api_key", body.deepseek_api_key)
        else:
            database.delete_setting("deepseek_api_key")
    if body.youtube_api_key is not None:
        if body.youtube_api_key:
            database.set_setting("youtube_api_key", body.youtube_api_key)
        else:
            database.delete_setting("youtube_api_key")
    return {"status": "saved"}


def _mask(key: str) -> str:
    if len(key) <= 8:
        return "****" if key else ""
    return key[:4] + "…" + key[-4:]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
