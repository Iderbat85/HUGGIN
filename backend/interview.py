"""
Interview Harness — manages the parent interview conversation.
Self-contained: own sessions, own LLM calls, own extraction.
Produces data/student_profile.json for HUGINN's warm start.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path

import llm
from interview_prompt import TEACHER_SYSTEM_PROMPT, EXTRACTION_PROMPT

PROFILE_PATH = Path(__file__).parent.parent / "data" / "student_profile.json"


class InterviewSession:
    """One interview conversation between teacher and parent."""

    def __init__(self, session_id: str):
        self.id = session_id
        self.started_at = datetime.now().isoformat()
        self.history: list[dict[str, str]] = []
        self.system_prompt = TEACHER_SYSTEM_PROMPT

    def add_message(self, role: str, content: str):
        self.history.append({"role": role, "content": content})


class InterviewHarness:
    """
    Manages the parent interview flow.
    Same _call_llm pattern as the main Harness, but fully independent.
    """

    def __init__(self):
        self.sessions: dict[str, InterviewSession] = {}

    async def start_interview(self, api_key: str) -> tuple[str, str]:
        """Create interview session, return (session_id, teacher_greeting)."""
        sid = "int_" + uuid.uuid4().hex[:10]
        session = InterviewSession(sid)
        self.sessions[sid] = session

        messages = [{"role": "system", "content": session.system_prompt}]
        reply = await llm.call(messages, api_key)
        session.add_message("assistant", reply)
        return sid, reply

    async def chat(self, session_id: str, message: str, api_key: str) -> str:
        """Process parent message, return teacher reply."""
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Interview session '{session_id}' not found")

        session.add_message("user", message)

        messages = [{"role": "system", "content": session.system_prompt}]
        messages.extend(session.history)

        reply = await llm.call(messages, api_key)
        session.add_message("assistant", reply)
        return reply

    async def end_interview(self, session_id: str, api_key: str) -> dict:
        """
        Run extraction on the conversation, save student_profile.json.
        Returns the extracted profile.
        """
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Interview session '{session_id}' not found")

        # Build conversation text for extraction
        conversation_text = ""
        for msg in session.history:
            role = "Багш" if msg["role"] == "assistant" else "Эцэг/эх"
            conversation_text += f"{role}: {msg['content']}\n\n"

        # Run extraction
        messages = [
            {"role": "system", "content": "You are a data extraction system. Return ONLY valid JSON."},
            {"role": "user", "content": EXTRACTION_PROMPT + conversation_text},
        ]
        raw = await llm.call(messages, api_key, temperature=0.1, max_tokens=2000)
        profile = llm.parse_json(raw)

        # Save to file
        PROFILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(PROFILE_PATH, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2)

        # Clean up session
        del self.sessions[session_id]

        return profile

    @staticmethod
    def load_profile() -> dict | None:
        """Load existing student profile if it exists."""
        if PROFILE_PATH.exists():
            with open(PROFILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    @staticmethod
    def delete_profile():
        """Delete the student profile to start fresh."""
        if PROFILE_PATH.exists():
            PROFILE_PATH.unlink()


