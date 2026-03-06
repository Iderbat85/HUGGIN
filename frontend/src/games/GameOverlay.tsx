import { useState, useEffect } from "react";
import { startGame, submitResult } from "./api";
import type { GameType, GameStartResponse, GameResultResponse } from "./types";
import GameResultCard from "./GameResultCard";

// Game components (lazy-loaded feel, but static imports for simplicity)
import BridgeRun from "./bridge-run/BridgeRun";
import ZombieHorde from "./zombie-horde/ZombieHorde";
import WordSearch from "./word-search/WordSearch";

const GAME_COMPONENTS: Partial<Record<GameType, React.ComponentType<{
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
}>>> = {
  bridge_run: BridgeRun,
  zombie_horde: ZombieHorde,
  zombie_escape: BridgeRun, // Reuse bridge run mechanics
  word_search: WordSearch,
};

type Phase = "loading" | "playing" | "result" | "error";

interface GameOverlayProps {
  gameType: GameType;
  chatSessionId?: string;
  onClose: () => void;
  onResult?: (result: GameResultResponse) => void;
}

export default function GameOverlay({ gameType, chatSessionId, onClose, onResult }: GameOverlayProps) {
  const [phase, setPhase] = useState<Phase>("loading");
  const [gameData, setGameData] = useState<GameStartResponse | null>(null);
  const [result, setResult] = useState<GameResultResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadGame();
  }, [gameType]);

  async function loadGame() {
    setPhase("loading");
    setError(null);
    try {
      const isMobile = window.innerWidth < 768 || "ontouchstart" in window;
      const data = await startGame(gameType, { mobile: isMobile });
      setGameData(data);
      setPhase("playing");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setPhase("error");
    }
  }

  async function handleComplete(gameResult: {
    score: number;
    wordsCorrect: string[];
    wordsWrong: string[];
    roundsTotal: number;
    roundsCorrect: number;
    duration: number;
  }) {
    if (!gameData) return;

    try {
      const response = await submitResult({
        game_id: gameData.game_id,
        game_type: gameData.game_type,
        score: gameResult.score,
        words_correct: gameResult.wordsCorrect,
        words_wrong: gameResult.wordsWrong,
        rounds_total: gameResult.roundsTotal,
        rounds_correct: gameResult.roundsCorrect,
        duration: gameResult.duration,
        chat_session_id: chatSessionId,
      });
      setResult(response);
      setPhase("result");
      onResult?.(response);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setPhase("error");
    }
  }

  const GameComponent = GAME_COMPONENTS[gameType];

  return (
    <div className="fixed inset-0 z-50 bg-zinc-950 flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-zinc-900/80 border-b border-zinc-800/60">
        <div className="text-sm font-semibold text-zinc-100">
          {gameData?.catalog?.name || gameType.replace("_", " ").toUpperCase()}
        </div>
        <button
          onClick={onClose}
          className="text-zinc-500 hover:text-zinc-300 transition-colors text-xs px-3 py-1.5 rounded-lg hover:bg-zinc-800/60"
        >
          Exit
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-hidden">
        {phase === "loading" && (
          <div className="flex items-center justify-center h-full">
            <div className="text-zinc-500 text-sm">Loading game...</div>
          </div>
        )}

        {phase === "error" && (
          <div className="flex flex-col items-center justify-center h-full gap-4 px-6">
            <div className="text-red-400 text-sm text-center">{error}</div>
            <button
              onClick={loadGame}
              className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm px-5 py-2 rounded-xl transition-colors"
            >
              Retry
            </button>
          </div>
        )}

        {phase === "playing" && gameData && GameComponent && (
          <GameComponent
            gameData={gameData}
            onComplete={handleComplete}
            onExit={onClose}
          />
        )}

        {phase === "playing" && gameData && !GameComponent && (
          <div className="flex flex-col items-center justify-center h-full gap-4 px-6">
            <div className="text-zinc-400 text-sm text-center">
              {gameType.replace("_", " ")} is coming soon!
            </div>
            <button
              onClick={onClose}
              className="bg-zinc-700 hover:bg-zinc-600 text-white text-sm px-5 py-2 rounded-xl transition-colors"
            >
              Back
            </button>
          </div>
        )}

        {phase === "result" && result && (
          <GameResultCard
            result={result}
            gameName={gameData?.catalog?.name || ""}
            onPlayAgain={loadGame}
            onBack={onClose}
          />
        )}
      </div>
    </div>
  );
}
