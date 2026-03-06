interface WordPromptProps {
  word: string;
  label?: string;
  feedback?: "correct" | "wrong" | null;
}

export default function WordPrompt({ word, label, feedback }: WordPromptProps) {
  const bg =
    feedback === "correct"
      ? "bg-emerald-900/60 border-emerald-500/50"
      : feedback === "wrong"
      ? "bg-red-900/60 border-red-500/50"
      : "bg-zinc-800/80 border-zinc-700/50";

  return (
    <div className={`text-center py-4 px-6 rounded-2xl border ${bg} transition-colors duration-300`}>
      {label && <div className="text-xs text-zinc-500 mb-1">{label}</div>}
      <div className="text-2xl font-semibold text-white">{word}</div>
    </div>
  );
}
