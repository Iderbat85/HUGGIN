import type { GameResultResponse } from "./types";

interface GameResultCardProps {
  result: GameResultResponse;
  gameName: string;
  onPlayAgain: () => void;
  onBack: () => void;
}

export default function GameResultCard({ result, gameName, onPlayAgain, onBack }: GameResultCardProps) {
  const accuracyPct = Math.round(result.accuracy * 100);

  return (
    <div className="flex items-center justify-center h-full px-6">
      <div className="bg-zinc-900 rounded-2xl border border-zinc-800 p-6 w-full max-w-sm space-y-5">
        {/* High score banner */}
        {result.is_high_score && (
          <div className="text-center">
            <div className="text-amber-400 text-2xl mb-1">NEW HIGH SCORE!</div>
          </div>
        )}

        {/* Score */}
        <div className="text-center">
          <div className="text-xs text-zinc-500 uppercase tracking-wider mb-1">{gameName}</div>
          <div className="text-5xl font-bold text-white tabular-nums">{result.score}</div>
          <div className="text-sm text-zinc-400 mt-1">points</div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-3">
          <div className="text-center p-3 bg-zinc-800/60 rounded-xl">
            <div className="text-lg font-semibold text-emerald-400">{result.words_learned}</div>
            <div className="text-[11px] text-zinc-500">Words</div>
          </div>
          <div className="text-center p-3 bg-zinc-800/60 rounded-xl">
            <div className="text-lg font-semibold text-indigo-400">{accuracyPct}%</div>
            <div className="text-[11px] text-zinc-500">Accuracy</div>
          </div>
          <div className="text-center p-3 bg-zinc-800/60 rounded-xl">
            <div className="text-lg font-semibold text-amber-400">{result.progress.total_plays}</div>
            <div className="text-[11px] text-zinc-500">Plays</div>
          </div>
        </div>

        {/* All-time best */}
        <div className="text-center text-xs text-zinc-500">
          All-time best: <span className="text-zinc-300">{result.progress.high_score}</span>
        </div>

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={onPlayAgain}
            className="flex-1 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium py-3 rounded-xl transition-colors"
          >
            Play Again
          </button>
          <button
            onClick={onBack}
            className="flex-1 bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-sm font-medium py-3 rounded-xl transition-colors"
          >
            Back to Chat
          </button>
        </div>
      </div>
    </div>
  );
}
