"""
Relational memory — the human side.
LLM extracts after each session, curated one-line entries.
Anti-bloat: extraction returns COMPLETE updated state, replaces old files.
"""

from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
MEMORY_DIR = DATA_DIR / "memory"

MEMORY_FILES = {
    "people": MEMORY_DIR / "people.md",
    "moments": MEMORY_DIR / "moments.md",
    "schemes": MEMORY_DIR / "schemes.md",
    "feelings": MEMORY_DIR / "feelings.md",
}


class Memory:
    def __init__(self):
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        for path in MEMORY_FILES.values():
            if not path.exists():
                path.write_text("", encoding="utf-8")

    def load_relational(self) -> str:
        """Load all relational memory as formatted text for prompt injection."""
        sections = []
        for name, path in MEMORY_FILES.items():
            content = path.read_text(encoding="utf-8").strip()
            if content:
                sections.append(f"[{name.upper()}]\n{content}")
        return "\n\n".join(sections) if sections else ""

    def save_relational(self, extracted: dict):
        """
        Write extracted relational memory to markdown files.
        Each call REPLACES the file — the LLM decides what to keep/remove.
        Empty categories get cleared (the LLM decided to remove all entries).
        """
        for key, path in MEMORY_FILES.items():
            entries = extracted.get(key, [])
            if not entries:
                path.write_text("", encoding="utf-8")
                continue
            lines = []
            for entry in entries:
                if isinstance(entry, dict):
                    if key == "people":
                        name = entry.get("name", "?")
                        rel = entry.get("relationship", "")
                        detail = entry.get("details", "")
                        lines.append(f"- {name}: {rel} — {detail}")
                    else:
                        lines.append(f"- {entry.get('description', str(entry))}")
                else:
                    lines.append(f"- {entry}")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def get_all(self) -> dict[str, str]:
        """Return raw content of each memory file (for API/debug)."""
        return {
            name: path.read_text(encoding="utf-8").strip()
            for name, path in MEMORY_FILES.items()
        }
