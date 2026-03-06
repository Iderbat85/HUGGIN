import { useState, useRef, useEffect } from "react";

interface TypeInputProps {
  onSubmit: (value: string) => void;
  disabled?: boolean;
  placeholder?: string;
  autoFocus?: boolean;
}

export default function TypeInput({ onSubmit, disabled, placeholder = "Type English word...", autoFocus = true }: TypeInputProps) {
  const [value, setValue] = useState("");
  const ref = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (autoFocus) ref.current?.focus();
  }, [autoFocus]);

  // Re-focus and clear after each submission
  useEffect(() => {
    if (!disabled) {
      setValue("");
      ref.current?.focus();
    }
  }, [disabled]);

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && value.trim()) {
      onSubmit(value.trim().toLowerCase());
      setValue("");
    }
  }

  return (
    <input
      ref={ref}
      type="text"
      value={value}
      onChange={(e) => setValue(e.target.value)}
      onKeyDown={handleKeyDown}
      disabled={disabled}
      placeholder={placeholder}
      autoComplete="off"
      autoCorrect="off"
      autoCapitalize="off"
      spellCheck={false}
      className="w-full bg-zinc-800/60 text-lg text-zinc-100 rounded-xl px-5 py-3 border border-zinc-700/50 focus:border-indigo-500/50 focus:outline-none placeholder:text-zinc-600 disabled:opacity-40 text-center"
    />
  );
}
