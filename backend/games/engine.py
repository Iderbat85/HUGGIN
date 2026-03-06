"""Game lifecycle — start games, process results."""

import uuid
from dataclasses import asdict
from datetime import datetime

import database
from .types import GameType, GameConfig, GameResult, GAME_CATALOG
from .word_picker import pick_words, pick_words_ramped, get_distractor_pool, get_words_with_translation
from .round_builders import (
    build_translation_rounds,
    build_zombie_horde_rounds,
    build_word_search_grid,
    build_lava_tower_rounds,
)


def get_available_games() -> list[dict]:
    """Return list of games with their info and whether they're playable."""
    translated_count = get_words_with_translation()
    result = []
    for game_type, info in GAME_CATALOG.items():
        progress = database.get_game_progress(game_type.value)
        result.append({
            "game_type": game_type.value,
            **info,
            "available": translated_count >= info["min_words"],
            "high_score": progress.get("high_score", 0) if isinstance(progress, dict) else 0,
            "total_plays": progress.get("total_plays", 0) if isinstance(progress, dict) else 0,
        })
    return result


def start_game(game_type: str, config_dict: dict | None = None) -> dict:
    """
    Build rounds for a game and return the full game data.
    The frontend runs the game entirely client-side, then submits results.
    """
    gt = GameType(game_type)
    config = GameConfig(**(config_dict or {}))

    # Pick words — use ramped difficulty when auto (-1)
    if config.difficulty == -1:
        words = pick_words_ramped(count=config.rounds_count * 2)
    else:
        words = pick_words(count=config.rounds_count * 2, difficulty=config.difficulty)

    if len(words) < GAME_CATALOG[gt]["min_words"]:
        return {"error": f"Not enough translated words. Need {GAME_CATALOG[gt]['min_words']}, have {len(words)}."}

    # Sort by difficulty so early rounds are easier
    words.sort(key=lambda w: w.difficulty)

    # Get distractor pool (300 for better semantic group coverage)
    word_set = {w.word for w in words}
    pool = get_distractor_pool(exclude_words=word_set, count=300)

    # Build rounds based on game type
    if gt in (GameType.BRIDGE_RUN, GameType.ZOMBIE_ESCAPE):
        rounds = build_translation_rounds(words, pool, config)
    elif gt == GameType.ZOMBIE_HORDE:
        rounds = build_zombie_horde_rounds(words, pool, config)
    elif gt == GameType.WORD_SEARCH:
        rounds = build_word_search_grid(words, config)
    elif gt == GameType.LAVA_TOWER:
        rounds = build_lava_tower_rounds(words, pool, config)
    else:
        # Default to translation rounds for unimplemented games
        rounds = build_translation_rounds(words, pool, config)

    game_id = uuid.uuid4().hex[:12]

    return {
        "game_id": game_id,
        "game_type": game_type,
        "rounds": [asdict(r) for r in rounds],
        "config": asdict(config),
        "catalog": GAME_CATALOG[gt],
    }


def submit_results(
    game_id: str,
    game_type: str,
    score: int,
    words_correct: list[str],
    words_wrong: list[str],
    rounds_total: int,
    rounds_correct: int,
    duration: float = 0,
    chat_session_id: str | None = None,
) -> dict:
    """Save game results and update progress."""
    now = datetime.now().isoformat()

    # Save game session
    database.save_game_session(
        game_id=game_id,
        game_type=game_type,
        started_at=now,
        ended_at=now,
        score=score,
        words_tested=words_correct + words_wrong,
        words_correct=words_correct,
        words_wrong=words_wrong,
        rounds_total=rounds_total,
        rounds_correct=rounds_correct,
        chat_session_id=chat_session_id,
    )

    # Mark correct words as produced (same as chat)
    if words_correct:
        database.record_words_produced(words_correct)

    # Update aggregate progress
    is_high = database.update_game_progress(
        game_type=game_type,
        score=score,
        words_correct=len(words_correct),
        words_tested=len(words_correct) + len(words_wrong),
    )

    progress = database.get_game_progress(game_type)

    return {
        "game_id": game_id,
        "score": score,
        "is_high_score": is_high,
        "words_learned": len(words_correct),
        "accuracy": rounds_correct / rounds_total if rounds_total > 0 else 0,
        "progress": progress,
    }
