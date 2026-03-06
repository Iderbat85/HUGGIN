"""
Post-session extraction — runs after every session.
Reads the conversation, extracts relational memory, vocabulary data, and session metadata.
The LLM is the curator: it decides what to keep, update, and remove.
"""

import llm


EXTRACTION_SYSTEM = (
    "You extract structured data from bilingual Mongolian-English conversations. "
    "Always return valid JSON. No markdown, no explanation, just the JSON object."
)

EXTRACTION_PROMPT = """You just finished a conversation session with a student.

Read the conversation below and extract/update the student's memory profile.

EXISTING MEMORY (update or remove entries as needed):
{existing_memory}

CONVERSATION:
{conversation}

Instructions:
- Extract ONLY what the student (role=user) revealed — not what the character (role=assistant) said
- Update existing entries if info changed
- Remove entries that are no longer relevant or were corrected
- Keep entries brief — one line each
- For words_produced: list ONLY English words the student used in THEIR messages (not yours)
- Be conservative — only extract what's clearly there

Return this exact JSON structure:
{{
  "people": [
    {{"name": "...", "relationship": "...", "details": "..."}}
  ],
  "moments": [
    {{"description": "..."}}
  ],
  "schemes": [
    {{"description": "..."}}
  ],
  "feelings": [
    {{"description": "..."}}
  ],
  "words_produced": ["word1", "word2"],
  "topics": ["topic1", "topic2"],
  "mood": "engaged"
}}

Mood options: engaged, excited, bored, struggling, neutral, shy"""


def format_conversation(history: list[dict[str, str]]) -> str:
    """Format conversation history for extraction prompt."""
    lines = []
    for msg in history:
        role = "Character" if msg["role"] == "assistant" else "Student"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)


async def extract_session(
    history: list[dict[str, str]],
    existing_memory: str,
    api_key: str,
) -> dict:
    """
    Run extraction prompt against the full conversation.
    Returns parsed dict with people, moments, schemes, feelings, words, topics, mood.
    """
    conversation = format_conversation(history)

    prompt = EXTRACTION_PROMPT.format(
        existing_memory=existing_memory or "(no previous memory — this is the first session)",
        conversation=conversation,
    )

    messages = [
        {"role": "system", "content": EXTRACTION_SYSTEM},
        {"role": "user", "content": prompt},
    ]

    raw = await llm.call(messages, api_key, temperature=0.2, max_tokens=1500)
    return llm.parse_json(raw)
