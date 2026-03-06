import { useState, useRef, useCallback } from "react";
import type { GameComponentProps, GameRound } from "../types";
import WordSearchGrid from "./WordSearchGrid";
import ScoreBar from "../shared/ScoreBar";

type Phase = "ready" | "playing" | "complete";

export default function WordSearch({ gameData, onComplete }: GameComponentProps) {
  const [phase, setPhase] = useState<Phase>("ready");
  const [currentRound, setCurrentRound] = useState(0);
  const [score, setScore] = useState(0);
  const [combo, setCombo] = useState(0);
  const [wordsCorrect, setWordsCorrect] = useState<string[]>([]);
  const [wordsWrong, setWordsWrong] = useState<string[]>([]);
  const [roundsCorrect, setRoundsCorrect] = useState(0);
  const [foundWord, setFoundWord] = useState<string | null>(null);
  const startTimeRef = useRef(Date.now());

  const rounds = gameData.rounds;
  const round: GameRound | undefined = rounds[currentRound];
  const grid = (round?.extra?.grid as string[][]) || [];
  const gridSize = (round?.extra?.grid_size as number) || 10;

  const startGame = useCallback(() => {
    setPhase("playing");
    startTimeRef.current = Date.now();
  }, []);

  function handleWordFound(word: string) {
    if (!round) return;
    const correct = word.toLowerCase() === round.answer.toLowerCase();
    if (correct) {
      setFoundWord(word);
      setCombo((c) => c + 1);
      setScore((s) => s + 100 + combo * 25);
      setRoundsCorrect((r) => r + 1);
      setWordsCorrect((w) => [...w, round.answer]);

      setTimeout(() => {
        setFoundWord(null);
        if (currentRound + 1 >= rounds.length) {
          finishGame();
        } else {
          setCurrentRound((r) => r + 1);
        }
      }, 600);
    } else {
      setCombo(0);
      setWordsWrong((w) => [...w, round.answer]);
    }
  }

  function handleSkip() {
    if (!round) return;
    setCombo(0);
    setWordsWrong((w) => [...w, round.answer]);
    if (currentRound + 1 >= rounds.length) {
      finishGame();
    } else {
      setCurrentRound((r) => r + 1);
    }
  }

  function finishGame() {
    const duration = (Date.now() - startTimeRef.current) / 1000;
    setPhase("complete");
    onComplete({
      score,
      wordsCorrect,
      wordsWrong,
      roundsTotal: rounds.length,
      roundsCorrect,
      duration,
    });
  }

  return (
    <div className="flex flex-col h-full bg-gradient-to-b from-zinc-950 via-zinc-900 to-zinc-950">
      {phase === "playing" && (
        <ScoreBar score={score} combo={combo} round={currentRound + 1} totalRounds={rounds.length} />
      )}

      <div className="flex-1 flex flex-col items-center justify-center p-4 gap-4">
        {/* Ready screen */}
        {phase === "ready" && (
          <div className="flex flex-col items-center gap-6">
            <div className="text-4xl font-bold text-white tracking-tight">Word Search</div>
            <div className="text-sm text-zinc-400 text-center max-w-xs leading-relaxed">
              Find the English translation hidden in the letter grid. Swipe or drag to select.
            </div>
            <button
              onClick={startGame}
              className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-8 py-3 rounded-xl text-lg transition-colors shadow-lg shadow-indigo-600/20"
            >
              Start
            </button>
          </div>
        )}

        {/* Playing */}
        {phase === "playing" && round && (
          <>
            {/* Mongolian prompt */}
            <div className="text-center mb-2">
              <div className="text-[10px] uppercase tracking-widest text-zinc-600 mb-1.5">Find the English word for</div>
              <div className="text-2xl font-bold text-white tracking-wide">{round.prompt}</div>
              {foundWord && (
                <div className="text-emerald-400 text-sm font-medium mt-1.5 animate-pulse">
                  Found it!
                </div>
              )}
            </div>

            {/* Grid */}
            <WordSearchGrid
              grid={grid}
              gridSize={gridSize}
              targetWord={round.answer.toUpperCase()}
              onWordFound={handleWordFound}
            />

            {/* Skip button */}
            <button
              onClick={handleSkip}
              className="text-zinc-600 hover:text-zinc-400 text-xs transition-colors mt-1"
            >
              Skip this word
            </button>
          </>
        )}
      </div>
    </div>
  );
}
