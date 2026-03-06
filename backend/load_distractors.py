"""Load pre-generated distractors into the vocabulary database."""

import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "huginn.db"
DATA_DIR = Path(__file__).parent.parent / "data"


def load():
    conn = sqlite3.connect(str(DB_PATH))

    # Get valid words
    valid = {r[0] for r in conn.execute("SELECT word FROM vocabulary").fetchall()}
    print(f"Vocabulary has {len(valid)} words")

    # Read all distractor JSON files
    files = sorted(DATA_DIR.glob("distractors_*.json"))
    if not files:
        print("No distractor files found in data/")
        return

    total = 0
    skipped = 0
    for f in files:
        data = json.loads(f.read_text())
        for word, dists in data.items():
            if word not in valid:
                skipped += 1
                continue
            # Filter to only valid vocabulary words
            clean = [d for d in dists if d in valid and d != word]
            if clean:
                conn.execute(
                    "UPDATE vocabulary SET distractors = ? WHERE word = ?",
                    (json.dumps(clean), word),
                )
                total += 1
        print(f"  Loaded {f.name}")

    conn.commit()
    conn.close()
    print(f"Done! Updated {total} words, skipped {skipped} invalid.")


if __name__ == "__main__":
    load()
