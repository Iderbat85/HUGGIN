"""Build game rounds for each game type."""

import random
import string
from typing import Callable

from .types import GameWord, GameRound, GameConfig
from .distractors import generate_distractors


def _build_mcq_rounds(
    words: list[GameWord],
    pool: list[GameWord],
    config: GameConfig,
    extra_fn: Callable[[int, GameWord], dict] | None = None,
) -> list[GameRound]:
    """
    Shared builder for multiple-choice translation rounds.
    Mongolian prompt → English answer with 4 options.
    extra_fn(index, word) returns game-specific extra fields.
    """
    rounds = []
    for i, w in enumerate(words[:config.rounds_count]):
        distractors = generate_distractors(w, pool, count=3)
        options = [w.word] + distractors
        random.shuffle(options)

        extra = {"category": w.category, "example": w.example_sentence, "difficulty": w.difficulty,
                 "semantic_group": w.semantic_group}
        if extra_fn:
            extra.update(extra_fn(i, w))

        rounds.append(GameRound(id=i, prompt=w.mongolian, answer=w.word, options=options, extra=extra))
    return rounds


def build_translation_rounds(
    words: list[GameWord],
    pool: list[GameWord],
    config: GameConfig,
) -> list[GameRound]:
    """Bridge Run, Zombie Escape — pure translation rounds."""
    return _build_mcq_rounds(words, pool, config)


def build_zombie_horde_rounds(
    words: list[GameWord],
    pool: list[GameWord],
    config: GameConfig,
) -> list[GameRound]:
    """Zombie Horde — 60% zombies, 40% civilians, wave system."""
    def extras(i: int, _w: GameWord) -> dict:
        return {"is_zombie": random.random() < 0.6, "wave": i // 5 + 1}
    return _build_mcq_rounds(words, pool, config, extra_fn=extras)


def build_word_search_grid(
    words: list[GameWord],
    config: GameConfig,
    grid_size: int = 10,
) -> list[GameRound]:
    """Word Search: letter grid with hidden English words."""
    usable = [w for w in words if len(w.word) <= grid_size][:config.rounds_count]
    rounds = []
    for i, w in enumerate(usable):
        grid, placement = _place_word_in_grid(w.word.upper(), grid_size)
        rounds.append(GameRound(
            id=i, prompt=w.mongolian, answer=w.word,
            extra={"grid": grid, "grid_size": grid_size, "placement": placement},
        ))
    return rounds


_DIRECTIONS = [(0, 1), (1, 0), (1, 1), (0, -1), (-1, 0)]


def _place_word_in_grid(word: str, size: int) -> tuple[list[list[str]], dict]:
    """Place a single word in a grid and fill remaining with random letters."""
    grid = [["" for _ in range(size)] for _ in range(size)]
    placement = {"row": 0, "col": 0, "dr": 0, "dc": 1}

    for _ in range(100):
        dr, dc = random.choice(_DIRECTIONS)
        row = random.randint(0, size - 1)
        col = random.randint(0, size - 1)
        end_row, end_col = row + dr * (len(word) - 1), col + dc * (len(word) - 1)
        if not (0 <= end_row < size and 0 <= end_col < size):
            continue
        if any(grid[row + dr * j][col + dc * j] not in ("", ch) for j, ch in enumerate(word)):
            continue
        for j, ch in enumerate(word):
            grid[row + dr * j][col + dc * j] = ch
        placement = {"row": row, "col": col, "dr": dr, "dc": dc}
        break
    else:
        # Fallback: place horizontally at row 0
        for j, ch in enumerate(word[:size]):
            grid[0][j] = ch

    for r in range(size):
        for c in range(size):
            if grid[r][c] == "":
                grid[r][c] = random.choice(string.ascii_uppercase)

    return grid, placement


def build_lava_tower_rounds(
    words: list[GameWord],
    pool: list[GameWord],
    config: GameConfig,
    pairs_per_round: int = 6,
) -> list[GameRound]:
    """Lava Tower: grid of word pairs — find the WRONG ones to climb."""
    rounds = []
    for i in range(min(config.rounds_count, len(words) // pairs_per_round)):
        round_words = words[i * pairs_per_round:(i + 1) * pairs_per_round]
        pairs = []
        wrong_count = 0
        for w in round_words:
            if random.random() < 0.35:
                swap = random.choice([p for p in pool if p.word != w.word])
                pairs.append({"english": w.word, "mongolian": swap.mongolian, "correct": False})
                wrong_count += 1
            else:
                pairs.append({"english": w.word, "mongolian": w.mongolian, "correct": True})
        random.shuffle(pairs)
        rounds.append(GameRound(
            id=i, prompt=f"Level {i + 1}", answer=str(wrong_count),
            extra={"pairs": pairs, "wrong_count": wrong_count},
        ))
    return rounds
