"""Data types for the game engine."""

from dataclasses import dataclass, field
from enum import Enum


class GameType(str, Enum):
    BRIDGE_RUN = "bridge_run"
    ZOMBIE_HORDE = "zombie_horde"
    WORD_SEARCH = "word_search"
    WORD_DROP = "word_drop"
    ZOMBIE_ESCAPE = "zombie_escape"
    LAVA_TOWER = "lava_tower"
    CROSSWORD_SUDOKU = "crossword_sudoku"
    SCRABBLE = "scrabble"


GAME_CATALOG = {
    GameType.BRIDGE_RUN: {
        "name": "Bridge Run",
        "description": "Run across a crumbling bridge — translate words to extend the path!",
        "icon": "bridge",
        "min_words": 10,
    },
    GameType.ZOMBIE_HORDE: {
        "name": "Zombie Horde",
        "description": "Zombies approach through fog — translate to shoot, but spare civilians!",
        "icon": "zombie",
        "min_words": 15,
    },
    GameType.WORD_SEARCH: {
        "name": "Word Search",
        "description": "Find English translations hidden in a letter grid!",
        "icon": "search",
        "min_words": 8,
    },
    GameType.WORD_DROP: {
        "name": "Word Drop",
        "description": "Falling letter fragments — place them to complete words!",
        "icon": "drop",
        "min_words": 10,
    },
    GameType.ZOMBIE_ESCAPE: {
        "name": "Zombie Escape",
        "description": "Run through doors by solving word puzzles — zombies are right behind!",
        "icon": "escape",
        "min_words": 10,
    },
    GameType.LAVA_TOWER: {
        "name": "Lava Tower",
        "description": "Climb by finding WRONG word pairs — correct pairs burn!",
        "icon": "lava",
        "min_words": 12,
    },
    GameType.CROSSWORD_SUDOKU: {
        "name": "Crossword Sudoku",
        "description": "Fill a logic grid with English words from Mongolian clues!",
        "icon": "crossword",
        "min_words": 8,
    },
    GameType.SCRABBLE: {
        "name": "Scrabble",
        "description": "Classic word game — play against the character!",
        "icon": "scrabble",
        "min_words": 20,
    },
}


@dataclass
class GameWord:
    word: str
    mongolian: str
    category: str = ""
    example_sentence: str = ""
    difficulty: int = 0
    semantic_group: str = ""


@dataclass
class GameRound:
    id: int
    prompt: str           # What's shown to the player (usually Mongolian word)
    answer: str           # Correct English answer
    options: list[str] = field(default_factory=list)   # For tap/multiple choice
    extra: dict = field(default_factory=dict)          # Game-specific data


@dataclass
class GameConfig:
    rounds_count: int = 15
    time_limit: float = 0       # 0 = no time limit
    difficulty: int = -1        # -1 = auto, 0-2 = fixed
    mobile: bool = False


@dataclass
class GameResult:
    game_id: str
    game_type: str
    score: int
    words_correct: list[str]
    words_wrong: list[str]
    rounds_total: int
    rounds_correct: int
    duration: float = 0         # seconds
    is_high_score: bool = False
