import { useState, useRef, useCallback } from "react";

export interface GameState {
  score: number;
  combo: number;
  wordsCorrect: string[];
  wordsWrong: string[];
  roundsCorrect: number;
  feedback: "correct" | "wrong" | null;
}

export function useGameState() {
  const [score, setScore] = useState(0);
  const [combo, setCombo] = useState(0);
  const [wordsCorrect, setWordsCorrect] = useState<string[]>([]);
  const [wordsWrong, setWordsWrong] = useState<string[]>([]);
  const [roundsCorrect, setRoundsCorrect] = useState(0);
  const [feedback, setFeedback] = useState<"correct" | "wrong" | null>(null);
  const startTimeRef = useRef(Date.now());

  const recordCorrect = useCallback((word: string, bonusPoints: number = 100) => {
    setFeedback("correct");
    setCombo((c) => c + 1);
    setScore((s) => s + bonusPoints + combo * 25);
    setRoundsCorrect((r) => r + 1);
    setWordsCorrect((w) => [...w, word]);
  }, [combo]);

  const recordWrong = useCallback((word: string, penalty: number = 0) => {
    setFeedback("wrong");
    setCombo(0);
    setWordsWrong((w) => [...w, word]);
    if (penalty > 0) setScore((s) => Math.max(0, s - penalty));
  }, []);

  const clearFeedback = useCallback(() => setFeedback(null), []);

  const addBonus = useCallback((points: number) => setScore((s) => s + points), []);

  const reset = useCallback(() => {
    setScore(0);
    setCombo(0);
    setWordsCorrect([]);
    setWordsWrong([]);
    setRoundsCorrect(0);
    setFeedback(null);
    startTimeRef.current = Date.now();
  }, []);

  const getDuration = useCallback(() => (Date.now() - startTimeRef.current) / 1000, []);

  return {
    score, combo, wordsCorrect, wordsWrong, roundsCorrect, feedback,
    recordCorrect, recordWrong, clearFeedback, addBonus, reset, getDuration,
  };
}
