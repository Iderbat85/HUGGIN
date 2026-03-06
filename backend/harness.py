"""
The Harness — HUGINN's brain.
Manages sessions, assembles prompts, enforces vocabulary boundaries,
calls the LLM, and orchestrates memory. The LLM is the mouth; the harness is the brain.
"""

import re
import uuid
from datetime import datetime

import llm
from prompt import build_system_prompt
from vocabulary import get_known_words, get_target_words, seed_vocabulary
from memory import Memory
from interview import InterviewHarness
from content_cache import load_content_cache, build_content_prompt_block
import database
import extraction

# Regex to detect game trigger signals in LLM responses
_GAME_SIGNAL_RE = re.compile(r'\[GAME:(\w+)\]')


class Session:
    """One conversation session between the character and a student."""

    def __init__(self, session_id: str, system_prompt: str):
        self.id = session_id
        self.started_at = datetime.now().isoformat()
        self.history: list[dict[str, str]] = []
        self.system_prompt = system_prompt

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})


class Harness:
    """
    The brain that controls what the LLM says.
    Assembles prompts, manages sessions, calls DeepSeek, orchestrates memory.
    """

    def __init__(self):
        self.sessions: dict[str, Session] = {}
        self.memory = Memory()

        # One-time seed: import from Odysseus + MIMIR into huginn.db
        seed_vocabulary()

        # Sync vocabulary_state from the vocabulary table
        known = get_known_words()
        database.init_vocabulary(known)

    async def _call_llm(self, session: Session, api_key: str) -> str:
        """Send conversation to DeepSeek and get the character's reply."""
        messages = [{"role": "system", "content": session.system_prompt}]
        messages.extend(session.history)
        return await llm.call(messages, api_key, temperature=0.85, max_tokens=300)

    async def start_session(self, api_key: str) -> tuple[str, str]:
        """Create a new session with memory loaded into the prompt."""
        sid = uuid.uuid4().hex[:12]

        # Load relational memory for prompt injection
        relational = self.memory.load_relational()

        # Load rich student profile from interview if available
        rich_profile = InterviewHarness.load_profile()

        # Load content cache for real video references
        content_cache = load_content_cache()
        content_block = build_content_prompt_block(content_cache) if content_cache else ""

        # Get vocabulary from curriculum
        known = get_known_words()

        # Get active words from DB to pick good target words
        vocab_stats = database.get_vocab_stats()
        active_words = set(vocab_stats.get("recent_active", []))
        target = get_target_words(active_words=active_words, count=5)

        # Count sessions for session_number
        session_count = database.get_session_count()

        # Build student profile dict from available data
        student_profile = {
            "session_number": session_count + 1,
            "ratio": "30/70",  # Heavy English usage
        }
        if rich_profile:
            if rich_profile.get("sex"):
                student_profile["sex"] = rich_profile["sex"]
            if rich_profile.get("age"):
                student_profile["age"] = rich_profile["age"]

        # Build system prompt with all context
        system_prompt = build_system_prompt(
            vocabulary=known,
            target_words=target,
            student_profile=student_profile,
            relational_memory=relational,
            rich_profile=rich_profile,
            content_references=content_block,
        )

        session = Session(sid, system_prompt)
        self.sessions[sid] = session

        reply = await self._call_llm(session, api_key)
        session.add_message("assistant", reply)
        return sid, reply

    async def chat(self, session_id: str, message: str, api_key: str) -> str | tuple[str, dict]:
        """Process a student message and return the character's reply.
        If the reply contains a game signal, returns (reply, game_signal) tuple."""
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Session '{session_id}' not found")

        session.add_message("user", message)
        reply = await self._call_llm(session, api_key)

        # Detect game signal
        game_signal = None
        match = _GAME_SIGNAL_RE.search(reply)
        if match:
            game_type = match.group(1)
            reply = _GAME_SIGNAL_RE.sub("", reply).strip()
            game_signal = {"game_type": game_type}

        session.add_message("assistant", reply)

        if game_signal:
            return reply, game_signal
        return reply

    async def inject_game_result(self, session_id: str, result: dict, api_key: str) -> str:
        """Inject game results into chat so the character can react."""
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Session '{session_id}' not found")

        score = result.get("score", 0)
        words = result.get("words_learned", 0)
        accuracy = result.get("accuracy", 0)
        game_type = result.get("game_type", "game")
        is_high = result.get("is_high_score", False)

        summary = f"[The student just played {game_type}. Score: {score}. Words correct: {words}. Accuracy: {accuracy:.0%}."
        if is_high:
            summary += " NEW HIGH SCORE!"
        summary += " React naturally — celebrate, tease, or challenge them to beat it. Stay in character.]"

        session.add_message("user", summary)
        reply = await self._call_llm(session, api_key)
        session.add_message("assistant", reply)
        return reply

    async def end_session(self, session_id: str, api_key: str) -> dict:
        """
        End a session: run extraction, save memory, log session.
        Returns the extraction result for frontend display.
        """
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Session '{session_id}' not found")

        # Run LLM extraction on full conversation
        existing_memory = self.memory.load_relational()
        extracted = await extraction.extract_session(
            history=session.history,
            existing_memory=existing_memory,
            api_key=api_key,
        )

        # Save relational memory (LLM decides what to keep/remove)
        if "error" not in extracted:
            self.memory.save_relational(extracted)

        # Update vocabulary: mark produced words as active
        words_produced = extracted.get("words_produced", [])
        if words_produced:
            database.record_words_produced(words_produced)

        # Save session log
        database.save_session(
            session_id=session_id,
            started_at=session.started_at,
            ended_at=datetime.now().isoformat(),
            target_words=extracted.get("topics", []),
            words_produced=words_produced,
            topics=extracted.get("topics", []),
            mood=extracted.get("mood", "neutral"),
            message_count=len(session.history),
        )

        # Clean up in-memory session
        del self.sessions[session_id]

        return extracted
