import { useState, useEffect } from "react";
import { getAvailable } from "./api";
import type { GameInfo, GameType } from "./types";

const GAME_ICONS: Record<string, string> = {
  bridge: "\u{1F309}",   // bridge at night
  zombie: "\u{1F9DF}",   // zombie
  search: "\u{1F50D}",   // magnifying glass
  drop: "\u{1FA82}",     // parachute
  escape: "\u{1F6AA}",   // door
  lava: "\u{1F30B}",     // volcano
  crossword: "\u{1F9E9}", // puzzle piece
  scrabble: "\u{1F4DD}",  // memo
};

interface GameMenuProps {
  onSelectGame: (gameType: GameType) => void;
  onClose: () => void;
}

export default function GameMenu({ onSelectGame, onClose }: GameMenuProps) {
  const [games, setGames] = useState<GameInfo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAvailable()
      .then(setGames)
      .catch(() => setGames([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="fixed inset-0 z-40 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-zinc-900 rounded-2xl border border-zinc-800 w-full max-w-lg max-h-[80vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-zinc-800">
          <h2 className="text-lg font-semibold text-zinc-100">Games</h2>
          <button
            onClick={onClose}
            className="text-zinc-500 hover:text-zinc-300 transition-colors p-1"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 6L6 18M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Games grid */}
        <div className="p-4 grid grid-cols-2 gap-3">
          {loading && (
            <div className="col-span-2 text-center py-8 text-zinc-500 text-sm">
              Loading games...
            </div>
          )}
          {games.map((game) => (
            <button
              key={game.game_type}
              onClick={() => game.available && onSelectGame(game.game_type)}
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
                <div className="text-xs text-amber-500/70 mt-2">
                  Needs translations
                </div>
              )}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
