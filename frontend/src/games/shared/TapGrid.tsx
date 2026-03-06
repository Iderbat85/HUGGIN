interface TapGridProps {
  options: string[];
  onSelect: (value: string) => void;
  disabled?: boolean;
  correctAnswer?: string;
  selectedAnswer?: string;
}

export default function TapGrid({ options, onSelect, disabled, correctAnswer, selectedAnswer }: TapGridProps) {
  function getStyle(opt: string) {
    if (!selectedAnswer) {
      return "bg-zinc-800/90 border-zinc-700/60 hover:bg-zinc-700 hover:border-zinc-500 active:scale-[0.97] shadow-md shadow-black/20";
    }
    if (opt === correctAnswer) {
      return "bg-emerald-600/80 border-emerald-400/60 text-white shadow-lg shadow-emerald-500/20 scale-[1.02]";
    }
    if (opt === selectedAnswer && opt !== correctAnswer) {
      return "bg-red-600/80 border-red-400/60 text-white shadow-lg shadow-red-500/20";
    }
    return "bg-zinc-800/30 border-zinc-700/20 text-zinc-600";
  }

  return (
    <div className="grid grid-cols-2 gap-2.5 w-full max-w-md mx-auto">
      {options.map((opt) => (
        <button
          key={opt}
          onClick={() => !disabled && onSelect(opt)}
          disabled={disabled}
          className={`px-3 py-3.5 rounded-xl border text-[15px] font-medium transition-all duration-200 ${getStyle(opt)}`}
        >
          {opt}
        </button>
      ))}
    </div>
  );
}
