import { useState, useEffect } from "react";
import TypeInput from "./TypeInput";
import TapGrid from "./TapGrid";

interface InputAdapterProps {
  options: string[];
  correctAnswer: string;
  onAnswer: (answer: string, correct: boolean) => void;
  disabled?: boolean;
}

export default function InputAdapter({ options, correctAnswer, onAnswer, disabled }: InputAdapterProps) {
  const [isMobile, setIsMobile] = useState(false);
  const [selected, setSelected] = useState<string | undefined>();

  useEffect(() => {
    const check = () => setIsMobile(window.innerWidth < 768 || "ontouchstart" in window);
    check();
    window.addEventListener("resize", check);
    return () => window.removeEventListener("resize", check);
  }, []);

  // Reset selection when answer changes
  useEffect(() => {
    setSelected(undefined);
  }, [correctAnswer]);

  function handleAnswer(answer: string) {
    const correct = answer.toLowerCase() === correctAnswer.toLowerCase();
    setSelected(answer);
    // Brief delay for visual feedback
    setTimeout(() => {
      onAnswer(answer, correct);
    }, correct ? 200 : 800);
  }

  if (isMobile) {
    return (
      <TapGrid
        options={options}
        onSelect={handleAnswer}
        disabled={disabled || !!selected}
        correctAnswer={selected ? correctAnswer : undefined}
        selectedAnswer={selected}
      />
    );
  }

  return (
    <TypeInput
      onSubmit={handleAnswer}
      disabled={disabled}
    />
  );
}
