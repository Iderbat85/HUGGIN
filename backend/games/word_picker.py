"""Select words for games from the vocabulary database."""

import random
import sqlite3
from pathlib import Path

from .types import GameWord

DB_PATH = Path(__file__).parent.parent.parent / "data" / "huginn.db"


def _row_to_gameword(r: sqlite3.Row) -> GameWord:
    return GameWord(
        word=r["word"],
        mongolian=r["mongolian"],
        category=r["category"] or "",
        example_sentence=r["example_sentence"] or "",
        difficulty=r["difficulty"] or 0,
        semantic_group=r["semantic_group"] or "",
    )


def pick_words(count: int = 15, difficulty: int = -1, exclude: set[str] | None = None) -> list[GameWord]:
    """
    Pick words for a game session.
    Priority: basics > esl > manga (same as chat curriculum).
    Only words with Mongolian translations are eligible.
    Prefers least-practiced words (lowest times_produced).
    """
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    query = """
        SELECT v.word, v.mongolian, v.category, v.example_sentence, v.difficulty,
               v.semantic_group,
               COALESCE(vs.times_produced, 0) as times_produced
        FROM vocabulary v
        LEFT JOIN vocabulary_state vs ON v.word = vs.word
        WHERE v.mongolian IS NOT NULL AND v.mongolian != ''
    """
    params: list = []

    if difficulty >= 0:
        query += " AND (v.difficulty = ? OR v.difficulty IS NULL)"
        params.append(difficulty)

    query += """
        ORDER BY
            COALESCE(vs.times_produced, 0) ASC,
            CASE v.source WHEN 'basics' THEN 0 WHEN 'esl' THEN 1 WHEN 'manga' THEN 2 END,
            RANDOM()
    """

    rows = conn.execute(query, params).fetchall()
    conn.close()

    excluded = exclude or set()
    candidates = [_row_to_gameword(r) for r in rows if r["word"] not in excluded]

    # Take top candidates, then shuffle for variety
    selected = candidates[:count * 3]
    random.shuffle(selected)
    return selected[:count]


def pick_words_ramped(count: int = 15, exclude: set[str] | None = None) -> list[GameWord]:
    """
    Pick words with difficulty ramping: 50% easy, 30% medium, 20% hard.
    Returns words sorted by difficulty (easy first).
    """
    easy_count = max(1, round(count * 0.5))
    med_count = max(1, round(count * 0.3))
    hard_count = max(1, count - easy_count - med_count)

    excluded = exclude or set()
    result: list[GameWord] = []

    for diff, needed in [(0, easy_count), (1, med_count), (2, hard_count)]:
        words = pick_words(count=needed, difficulty=diff, exclude=excluded)
        result.extend(words)
        excluded = excluded | {w.word for w in result}

    # If we didn't get enough from specific difficulties, fill from any
    if len(result) < count:
        extra = pick_words(count=count - len(result), exclude=excluded)
        result.extend(extra)

    return result


def get_distractor_pool(exclude_words: set[str], count: int = 300) -> list[GameWord]:
    """Get a pool of words to use as wrong answers (distractors)."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        """SELECT word, mongolian, category, difficulty, semantic_group
           FROM vocabulary
           WHERE mongolian IS NOT NULL AND mongolian != ''
           ORDER BY RANDOM()
           LIMIT ?""",
        (count + len(exclude_words),),
    ).fetchall()
    conn.close()

    return [
        GameWord(word=r["word"], mongolian=r["mongolian"], category=r["category"] or "",
                 difficulty=r["difficulty"] or 0, semantic_group=r["semantic_group"] or "")
        for r in rows
        if r["word"] not in exclude_words
    ][:count]


def get_words_with_translation() -> int:
    """Return count of words that have Mongolian translations."""
    conn = sqlite3.connect(str(DB_PATH))
    result = conn.execute(
        "SELECT COUNT(*) FROM vocabulary WHERE mongolian IS NOT NULL AND mongolian != ''"
    ).fetchone()[0]
    conn.close()
    return result
