interface ScoreBarProps {
  score: number;
  combo: number;
  round: number;
  totalRounds: number;
}

export default function ScoreBar({ score, combo, round, totalRounds }: ScoreBarProps) {
  const pct = (round / totalRounds) * 100;

  return (
    <div className="bg-zinc-900/90 border-b border-zinc-800/60">
      {/* Progress bar */}
      <div className="h-1 bg-zinc-800">
        <div
          className="h-full bg-indigo-500 transition-all duration-500 ease-out"
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="flex items-center justify-between px-4 py-1.5 text-sm">
        <div className="flex items-center gap-3">
          <span className="text-xl font-bold text-white tabular-nums">{score}</span>
          {combo > 1 && (
            <span className="text-amber-400 font-bold text-xs px-1.5 py-0.5 bg-amber-400/10 rounded-md">
              {combo}x
            </span>
          )}
        </div>
        <div className="text-zinc-500 tabular-nums text-xs">
          {round}/{totalRounds}
        </div>
      </div>
    </div>
  );
}
