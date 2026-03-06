"""
Batch translation script — populates mongolian, category, example_sentence, difficulty
for all vocabulary words in huginn.db using the Anthropic (Claude) API.

Usage:
    python translate.py --api-key sk-ant-...

Resume-safe: skips words that already have mongolian translations.
Batches 50 words per API call (~26 calls for 1,285 words).
"""

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

try:
    import anthropic
except ImportError:
    print("ERROR: anthropic package not installed. Run: pip install anthropic")
    sys.exit(1)

DB_PATH = Path(__file__).parent.parent / "data" / "huginn.db"
BATCH_SIZE = 50


def get_untranslated_words() -> list[dict]:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """SELECT word, source, category FROM vocabulary
           WHERE mongolian IS NULL OR mongolian = ''
           ORDER BY
               CASE source WHEN 'basics' THEN 0 WHEN 'esl' THEN 1 WHEN 'manga' THEN 2 END,
               word"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def translate_batch(client: anthropic.Anthropic, words: list[dict]) -> list[dict]:
    word_list = [w["word"] for w in words]
    prompt = f"""Translate these English words to Mongolian (Cyrillic script) for a 13-year-old Mongolian student learning English.

For each word, provide:
1. mongolian: Mongolian translation in Cyrillic (the most common/natural translation a teen would use)
2. category: word category (NOUN, VERB, ADJECTIVE, ADVERB, PREPOSITION, CONJUNCTION, PRONOUN, DETERMINER, INTERJECTION, NUMBER, or a compound like NOUN_ABSTRACT, VERB_ACTION, ADJECTIVE_EMOTION)
3. example_sentence: A short, simple English sentence using the word (8-15 words, relatable to a teenager)
4. difficulty: 0=easy (common daily words), 1=medium (school/social words), 2=hard (abstract/academic words)

Words to translate:
{json.dumps(word_list)}

Return ONLY a JSON array with objects containing: word, mongolian, category, example_sentence, difficulty
No markdown, no explanation — just the JSON array."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )

    text = response.content[0].text.strip()
    # Strip markdown code blocks if present
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
        text = text.strip()

    return json.loads(text)


def update_db(results: list[dict]):
    conn = sqlite3.connect(str(DB_PATH))
    for r in results:
        word = r.get("word", "").lower()
        mongolian = r.get("mongolian", "")
        category = r.get("category", "")
        example = r.get("example_sentence", "")
        difficulty = r.get("difficulty", 0)

        if not word or not mongolian:
            continue

        conn.execute(
            """UPDATE vocabulary
               SET mongolian = ?,
                   category = COALESCE(NULLIF(category, ''), ?),
                   example_sentence = ?,
                   difficulty = ?
               WHERE word = ?""",
            (mongolian, category, example, difficulty, word),
        )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Translate HUGINN vocabulary to Mongolian")
    parser.add_argument("--api-key", required=True, help="Anthropic API key (sk-ant-...)")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Words per API call")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be translated")
    args = parser.parse_args()

    words = get_untranslated_words()
    if not words:
        print("All words already have Mongolian translations!")
        return

    print(f"Found {len(words)} words needing translation")
    batches = [words[i:i + args.batch_size] for i in range(0, len(words), args.batch_size)]
    print(f"Will make {len(batches)} API calls (batch size: {args.batch_size})")

    if args.dry_run:
        for i, batch in enumerate(batches):
            print(f"  Batch {i+1}: {', '.join(w['word'] for w in batch[:5])}... ({len(batch)} words)")
        return

    client = anthropic.Anthropic(api_key=args.api_key)
    total_translated = 0

    for i, batch in enumerate(batches):
        print(f"Batch {i+1}/{len(batches)} ({len(batch)} words)...", end=" ", flush=True)
        try:
            results = translate_batch(client, batch)
            update_db(results)
            total_translated += len(results)
            print(f"done ({len(results)} translated)")
        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
            print("  Skipping batch, will retry on next run")
        except Exception as e:
            print(f"error: {e}")
            print("  Skipping batch, will retry on next run")

        if i < len(batches) - 1:
            time.sleep(1)

    remaining = get_untranslated_words()
    print(f"\nDone! Translated {total_translated} words. {len(remaining)} remaining.")


if __name__ == "__main__":
    main()
