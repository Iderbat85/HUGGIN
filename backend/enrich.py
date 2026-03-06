"""
Batch enrichment script — adds semantic_group, real difficulty, example_sentence
for all vocabulary words, and translates any remaining untranslated words.

Usage:
    python enrich.py --api-key sk-ant-...

Resume-safe: skips words that already have semantic_group assigned.
Batches 50 words per API call (~72 calls for 3,593 words).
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

SEMANTIC_GROUPS = [
    "animal", "food", "body", "family", "emotion", "color", "number", "time",
    "weather", "nature", "home", "school", "work", "money", "clothing",
    "transport", "health", "technology", "social", "movement", "communication",
    "abstract", "quantity", "place", "appearance",
]

SEMANTIC_GROUPS_STR = ", ".join(SEMANTIC_GROUPS)


def get_words_to_enrich() -> list[dict]:
    """Get all words that need enrichment (missing semantic_group)."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """SELECT word, source, category, mongolian
           FROM vocabulary
           WHERE semantic_group IS NULL OR semantic_group = ''
           ORDER BY
               CASE source WHEN 'basics' THEN 0 WHEN 'esl' THEN 1 WHEN 'manga' THEN 2 END,
               word"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def enrich_batch(client: anthropic.Anthropic, words: list[dict]) -> list[dict]:
    """Call Claude API to enrich a batch of words."""
    word_list = []
    for w in words:
        entry = {"word": w["word"]}
        if w.get("mongolian"):
            entry["has_mongolian"] = True
        word_list.append(entry)

    needs_translation = [w for w in words if not w.get("mongolian")]
    translation_note = ""
    if needs_translation:
        translation_note = f"""
Some words do NOT have a Mongolian translation yet (has_mongolian is missing).
For those, also provide:
- mongolian: Mongolian translation in Cyrillic (natural translation a teen would use)
"""

    prompt = f"""You are enriching an English vocabulary database for a 13-year-old Mongolian student.

For each word, provide:
1. semantic_group: EXACTLY one of these 25 groups: {SEMANTIC_GROUPS_STR}
2. difficulty: 0=basic (common daily words a 10-year-old knows: dog, eat, happy, big), 1=intermediate (school/social: participate, confused, budget), 2=advanced/rare (academic: deteriorate, phenomenon, subsequent)
3. example_sentence: A short, simple English sentence using the word (8-15 words, relatable to a teenager)
{translation_note}
Grouping rules for verbs/adjectives:
- Verbs by domain: "eat"→food, "run"→movement, "cry"→emotion
- Adjectives by what they describe: "tall"→appearance, "cold"→weather
- Function words (prepositions, conjunctions, articles)→abstract

Words to enrich:
{json.dumps(word_list)}

Return ONLY a JSON array with objects containing: word, semantic_group, difficulty, example_sentence{', mongolian (only for words without has_mongolian)' if needs_translation else ''}
No markdown, no explanation — just the JSON array."""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )

    text = response.content[0].text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
        text = text.strip()

    results = json.loads(text)

    # Validate semantic_group values
    for r in results:
        sg = r.get("semantic_group", "")
        if sg not in SEMANTIC_GROUPS:
            r["semantic_group"] = "abstract"  # safe fallback

    return results


def update_db(results: list[dict]):
    """Update database with enrichment results."""
    conn = sqlite3.connect(str(DB_PATH))
    for r in results:
        word = r.get("word", "").lower()
        semantic_group = r.get("semantic_group", "")
        difficulty = r.get("difficulty", 0)
        example = r.get("example_sentence", "")
        mongolian = r.get("mongolian")

        if not word or not semantic_group:
            continue

        if mongolian:
            conn.execute(
                """UPDATE vocabulary
                   SET semantic_group = ?,
                       difficulty = ?,
                       example_sentence = COALESCE(NULLIF(?, ''), example_sentence),
                       mongolian = COALESCE(NULLIF(mongolian, ''), ?),
                       category = COALESCE(NULLIF(category, ''), ?)
                   WHERE word = ?""",
                (semantic_group, difficulty, example, mongolian,
                 r.get("category", ""), word),
            )
        else:
            conn.execute(
                """UPDATE vocabulary
                   SET semantic_group = ?,
                       difficulty = ?,
                       example_sentence = COALESCE(NULLIF(?, ''), example_sentence)
                   WHERE word = ?""",
                (semantic_group, difficulty, example, word),
            )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Enrich HUGINN vocabulary with semantic groups and difficulty")
    parser.add_argument("--api-key", required=True, help="Anthropic API key (sk-ant-...)")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="Words per API call")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be enriched")
    args = parser.parse_args()

    words = get_words_to_enrich()
    if not words:
        print("All words already enriched!")
        return

    needs_translation = sum(1 for w in words if not w.get("mongolian"))
    print(f"Found {len(words)} words needing enrichment ({needs_translation} also need translation)")
    batches = [words[i:i + args.batch_size] for i in range(0, len(words), args.batch_size)]
    print(f"Will make {len(batches)} API calls (batch size: {args.batch_size})")

    if args.dry_run:
        for i, batch in enumerate(batches):
            untranslated = sum(1 for w in batch if not w.get("mongolian"))
            print(f"  Batch {i+1}: {', '.join(w['word'] for w in batch[:5])}... "
                  f"({len(batch)} words, {untranslated} need translation)")
        return

    client = anthropic.Anthropic(api_key=args.api_key)
    total_enriched = 0

    for i, batch in enumerate(batches):
        print(f"Batch {i+1}/{len(batches)} ({len(batch)} words)...", end=" ", flush=True)
        try:
            results = enrich_batch(client, batch)
            update_db(results)
            total_enriched += len(results)
            print(f"done ({len(results)} enriched)")
        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
            print("  Skipping batch, will retry on next run")
        except Exception as e:
            print(f"error: {e}")
            print("  Skipping batch, will retry on next run")

        if i < len(batches) - 1:
            time.sleep(1)

    remaining = get_words_to_enrich()
    print(f"\nDone! Enriched {total_enriched} words. {len(remaining)} remaining.")


if __name__ == "__main__":
    main()
