"""Generate wrong answer options (distractors) for multiple-choice games."""

import json
import random
import sqlite3
from pathlib import Path
from typing import Callable

from .types import GameWord

DB_PATH = Path(__file__).parent.parent.parent / "data" / "huginn.db"


def generate_distractors(
    correct: GameWord,
    pool: list[GameWord],
    count: int = 3,
) -> list[str]:
    """
    Generate plausible wrong answers for a multiple-choice round.

    First tries pre-generated distractors from the database (near-miss, medium, far).
    Falls back to tiered selection if pre-generated aren't available.
    Filters out distractors whose Mongolian translation matches the correct word's
    (otherwise MCQ would show two valid answers).
    """
    answer = correct.word.lower()
    used = {answer}
    result: list[str] = []

    # Build a translation lookup for collision checking
    correct_mn = correct.mongolian.strip().lower() if correct.mongolian else ""
    pool_mn = {w.word.lower(): (w.mongolian or "").strip().lower() for w in pool}

    # Track Mongolian translations already shown to avoid duplicates
    used_mn = {correct_mn} if correct_mn else set()

    # Try pre-generated distractors first
    pregenerated = _get_pregenerated(correct.word)
    if pregenerated:
        pool_words = {w.word.lower() for w in pool}
        for d in pregenerated:
            if len(result) >= count:
                break
            dl = d.lower()
            if dl in used or dl not in pool_words:
                continue
            d_mn = pool_mn.get(dl, "")
            # Skip if same Mongolian translation as correct answer
            if correct_mn and d_mn == correct_mn:
                continue
            # Skip if same Mongolian translation as another distractor already picked
            if d_mn and d_mn in used_mn:
                continue
            result.append(d)
            used.add(dl)
            if d_mn:
                used_mn.add(d_mn)

    # Fall back to tiered selection for any remaining slots
    if len(result) < count:
        _fill_from_tiers(correct, pool, count - len(result), used, result,
                         correct_mn=correct_mn, used_mn=used_mn)

    return result[:count]


def _get_pregenerated(word: str) -> list[str]:
    """Load pre-generated distractors from the database."""
    try:
        conn = sqlite3.connect(str(DB_PATH))
        row = conn.execute(
            "SELECT distractors FROM vocabulary WHERE word = ?", (word,)
        ).fetchone()
        conn.close()
        if row and row[0]:
            return json.loads(row[0])
    except Exception:
        pass
    return []


def _fill_from_tiers(
    correct: GameWord,
    pool: list[GameWord],
    count: int,
    used: set[str],
    result: list[str],
    correct_mn: str = "",
    used_mn: set[str] | None = None,
):
    """Fill remaining distractor slots using tiered selection."""
    if used_mn is None:
        used_mn = {correct_mn} if correct_mn else set()

    def _is_same_semantic_group(w: GameWord) -> bool:
        return bool(correct.semantic_group and w.semantic_group
                    and w.semantic_group == correct.semantic_group)

    def _is_same_category_and_difficulty(w: GameWord) -> bool:
        cat_match = bool(correct.category and w.category
                         and w.category.split("_")[0] == correct.category.split("_")[0])
        return cat_match and w.difficulty == correct.difficulty

    def _is_same_difficulty(w: GameWord) -> bool:
        return w.difficulty == correct.difficulty

    tiers: list[Callable[[GameWord], bool]] = [
        _is_same_semantic_group,
        _is_same_category_and_difficulty,
        _is_same_difficulty,
        lambda _: True,
    ]

    for tier_filter in tiers:
        if len(result) >= count:
            break
        candidates = [
            w for w in pool
            if w.word.lower() not in used
            and tier_filter(w)
            and _quality_check(w.word, correct.word, used)
            # Skip words with same Mongolian translation as correct answer or other distractors
            and not (correct_mn and (w.mongolian or "").strip().lower() == correct_mn)
            and not ((w.mongolian or "").strip().lower() in used_mn)
        ]
        random.shuffle(candidates)
        for w in candidates:
            if len(result) >= count:
                break
            result.append(w.word)
            used.add(w.word.lower())
            w_mn = (w.mongolian or "").strip().lower()
            if w_mn:
                used_mn.add(w_mn)


def _quality_check(candidate: str, answer: str, used: set[str]) -> bool:
    """Ensure distractor is plausible but not confusable."""
    c = candidate.lower()
    a = answer.lower()

    if c in used:
        return False
    if c in a or a in c:
        return False
    if len(c) > 0 and len(a) > 0:
        ratio = max(len(c), len(a)) / min(len(c), len(a))
        if ratio > 3:
            return False
    return True
