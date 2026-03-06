import { useState, useEffect } from "react";
import { startGame, submitResult, getAvailable } from "./api";
import type { GameType, GameStartResponse, GameResultResponse, GameInfo } from "./types";
import GameResultCard from "./GameResultCard";

import BridgeRun from "./bridge-run/BridgeRun";
import ZombieHorde from "./zombie-horde/ZombieHorde";
import WordSearch from "./word-search/WordSearch";

const GAME_COMPONENTS: Partial<
  Record<
    GameType,
    React.ComponentType<{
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
    }>
  >
> = {
  bridge_run: BridgeRun,
  zombie_horde: ZombieHorde,
  zombie_escape: BridgeRun,
  word_search: WordSearch,
};

const GAME_ICONS: Record<string, string> = {
  bridge: "\u{1F309}",
  zombie: "\u{1F9DF}",
  search: "\u{1F50D}",
  drop: "\u{1FA82}",
  escape: "\u{1F6AA}",
  lava: "\u{1F30B}",
  crossword: "\u{1F9E9}",
  scrabble: "\u{1F4DD}",
};

type Phase =
  | { kind: "grid" }
  | { kind: "loading"; gameType: GameType }
  | { kind: "playing"; gameType: GameType; gameData: GameStartResponse }
  | { kind: "result"; gameType: GameType; gameData: GameStartResponse; result: GameResultResponse }
  | { kind: "error"; gameType: GameType; error: string };

interface GameTestPanelProps {
  onBack: () => void;
}

export default function GameTestPanel({ onBack }: GameTestPanelProps) {
  const [phase, setPhase] = useState<Phase>({ kind: "grid" });
  const [games, setGames] = useState<GameInfo[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(true);

  useEffect(() => {
    getAvailable()
      .then(setGames)
      .catch(() => setGames([]))
      .finally(() => setCatalogLoading(false));
  }, []);

  async function launchGame(gameType: GameType) {
    setPhase({ kind: "loading", gameType });
    try {
      const isMobile = window.innerWidth < 768 || "ontouchstart" in window;
      const data = await startGame(gameType, { mobile: isMobile });
      setPhase({ kind: "playing", gameType, gameData: data });
    } catch (e) {
      setPhase({ kind: "error", gameType, error: e instanceof Error ? e.message : String(e) });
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
    if (phase.kind !== "playing") return;
    try {
      const response = await submitResult({
        game_id: phase.gameData.game_id,
        game_type: phase.gameData.game_type,
        score: gameResult.score,
        words_correct: gameResult.wordsCorrect,
        words_wrong: gameResult.wordsWrong,
        rounds_total: gameResult.roundsTotal,
        rounds_correct: gameResult.roundsCorrect,
        duration: gameResult.duration,
      });
      setPhase({ kind: "result", gameType: phase.gameType, gameData: phase.gameData, result: response });
    } catch (e) {
      setPhase({ kind: "error", gameType: phase.gameType, error: e instanceof Error ? e.message : String(e) });
    }
  }

  function backToGrid() {
    setPhase({ kind: "grid" });
  }

  // ── Grid ───────────────────────────────────────────────
  if (phase.kind === "grid") {
    return (
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-zinc-100">Game Test</h2>
            <p className="text-xs text-zinc-500">Тоглоом сонгоод шууд тоглоорой.</p>
          </div>
          <button
            onClick={onBack}
            className="text-zinc-500 hover:text-zinc-300 text-xs px-3 py-1.5 rounded-lg hover:bg-zinc-800/60 transition-colors"
          >
            Back to Chat
          </button>
        </div>

        {catalogLoading ? (
          <div className="text-zinc-500 text-sm text-center py-12">Loading games...</div>
        ) : games.length === 0 ? (
          <div className="text-zinc-500 text-sm text-center py-12">No games available. Need translations first.</div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {games.map((game) => (
              <button
                key={game.game_type}
                onClick={() => game.available && launchGame(game.game_type)}
                disabled={!game.available}
                className={`text-left p-4 rounded-xl border transition-all ${
                  game.available
                    ? "bg-zinc-800/60 border-zinc-700/50 hover:bg-zinc-800 hover:border-indigo-500/30 active:scale-[0.98]"
                    : "bg-zinc-900/40 border-zinc-800/30 opacity-40 cursor-not-allowed"
                }`}
              >
                <div className="text-2xl mb-2">{GAME_ICONS[game.icon] || "\u{1F3AE}"}</div>
                <div className="text-sm font-medium text-zinc-100">{game.name}</div>
                <div className="text-xs text-zinc-500 mt-1 line-clamp-2">{game.description}</div>
                {game.total_plays > 0 && (
                  <div className="text-xs text-indigo-400 mt-2">
                    Best: {game.high_score} | Played: {game.total_plays}x
                  </div>
                )}
                {!game.available && (
                  <div className="text-xs text-amber-500/70 mt-2">Needs translations</div>
                )}
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  // ── Loading ────────────────────────────────────────────
  if (phase.kind === "loading") {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-zinc-500 text-sm">Loading game...</div>
      </div>
    );
  }

  // ── Error ──────────────────────────────────────────────
  if (phase.kind === "error") {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-4 px-6">
        <div className="text-red-400 text-sm text-center">{phase.error}</div>
        <div className="flex gap-3">
          <button
            onClick={() => launchGame(phase.gameType)}
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-sm px-5 py-2 rounded-xl transition-colors"
          >
            Retry
          </button>
          <button
            onClick={backToGrid}
            className="bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-sm px-5 py-2 rounded-xl transition-colors"
          >
            Өөр тоглоом
          </button>
        </div>
      </div>
    );
  }

  // ── Playing ────────────────────────────────────────────
  if (phase.kind === "playing") {
    const GameComponent = GAME_COMPONENTS[phase.gameType];
    if (!GameComponent) {
      return (
        <div className="flex-1 flex flex-col items-center justify-center gap-4 px-6">
          <div className="text-zinc-400 text-sm text-center">
            {phase.gameType.replace(/_/g, " ")} is coming soon!
          </div>
          <button
            onClick={backToGrid}
            className="bg-zinc-700 hover:bg-zinc-600 text-white text-sm px-5 py-2 rounded-xl transition-colors"
          >
            Өөр тоглоом
          </button>
        </div>
      );
    }

    return (
      <div className="flex-1 flex flex-col overflow-hidden">
        <div className="flex items-center justify-between px-4 py-2 bg-zinc-900/80 border-b border-zinc-800/60">
          <div className="text-sm font-semibold text-zinc-100">
            {phase.gameData.catalog?.name || phase.gameType.replace(/_/g, " ").toUpperCase()}
          </div>
          <button
            onClick={backToGrid}
            className="text-zinc-500 hover:text-zinc-300 text-xs px-3 py-1.5 rounded-lg hover:bg-zinc-800/60 transition-colors"
          >
            Өөр тоглоом
          </button>
        </div>
        <div className="flex-1 overflow-hidden">
          <GameComponent
            gameData={phase.gameData}
            onComplete={handleComplete}
            onExit={backToGrid}
          />
        </div>
      </div>
    );
  }

  // ── Result ─────────────────────────────────────────────
  return (
    <div className="flex-1 flex flex-col">
      <GameResultCard
        result={phase.result}
        gameName={phase.gameData.catalog?.name || ""}
        onPlayAgain={() => launchGame(phase.gameType)}
        onBack={backToGrid}
      />
    </div>
  );
}
