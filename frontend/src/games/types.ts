export type GameType =
  | "bridge_run"
  | "zombie_horde"
  | "word_search"
  | "word_drop"
  | "zombie_escape"
  | "lava_tower"
  | "crossword_sudoku"
  | "scrabble";

export interface GameRound {
  id: number;
  prompt: string; // Mongolian word shown to player
  answer: string; // Correct English answer
  options: string[]; // Multiple choice options (for mobile/tap)
  extra: Record<string, unknown>;
}

export interface GameConfig {
  rounds_count: number;
  time_limit: number;
  difficulty: number;
  mobile: boolean;
}

export interface GameStartResponse {
  game_id: string;
  game_type: GameType;
  rounds: GameRound[];
  config: GameConfig;
  catalog: {
    name: string;
    description: string;
    icon: string;
    min_words: number;
  };
}

export interface GameResultResponse {
  game_id: string;
  score: number;
  is_high_score: boolean;
  words_learned: number;
  accuracy: number;
  progress: {
    game_type: string;
    high_score: number;
    total_plays: number;
    total_words_correct: number;
    total_words_tested: number;
    last_played: string;
  };
}

export interface GameInfo {
  game_type: GameType;
  name: string;
  description: string;
  icon: string;
  available: boolean;
  high_score: number;
  total_plays: number;
}

export interface GameComponentProps {
  gameData: GameStartResponse;
  onComplete: (result: {
    score: number;
    wordsCorrect: string[];
    wordsWrong: string[];
    roundsTotal: number;
    roundsCorrect: number;
    duration: number;
  }) => void;
  onExit: () => void;
}
