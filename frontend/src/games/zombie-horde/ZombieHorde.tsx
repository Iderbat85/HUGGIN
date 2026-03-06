import { useState, useCallback } from "react";
import type { GameComponentProps, GameRound } from "../types";
import ZombieHordeCanvas from "./ZombieHordeCanvas";
import ScoreBar from "../shared/ScoreBar";
import WordPrompt from "../shared/WordPrompt";
import InputAdapter from "../shared/InputAdapter";
import { useGameState } from "../shared/useGameState";

const INITIAL_LIVES = 3;

type Phase = "ready" | "playing" | "gameover";

export default function ZombieHorde({ gameData, onComplete }: GameComponentProps) {
  const [phase, setPhase] = useState<Phase>("ready");
  const [currentRound, setCurrentRound] = useState(0);
  const [lives, setLives] = useState(INITIAL_LIVES);
  const [canvasAction, setCanvasAction] = useState<"idle" | "shoot" | "spare" | "hit" | "civilian_hit">("idle");
  const gs = useGameState();

  const rounds = gameData.rounds;
  const round: GameRound | undefined = rounds[currentRound];
  const isZombie = (round?.extra?.is_zombie as boolean) ?? true;
  const wave = (round?.extra?.wave as number) || 1;

  const startGame = useCallback(() => {
    setPhase("playing");
    setLives(INITIAL_LIVES);
    gs.reset();
  }, [gs]);

  function finishGame() {
    onComplete({
      score: gs.score,
      wordsCorrect: gs.wordsCorrect,
      wordsWrong: gs.wordsWrong,
      roundsTotal: rounds.length,
      roundsCorrect: gs.roundsCorrect,
      duration: gs.getDuration(),
    });
  }

  function handleAnswer(_answer: string, correct: boolean) {
    if (!round) return;
    let died = false;

    if (correct) {
      setCanvasAction(isZombie ? "shoot" : "spare");
      gs.recordCorrect(round.answer, isZombie ? 100 : 150);
    } else {
      if (isZombie) {
        gs.recordWrong(round.answer, 10);
        setCanvasAction("hit");
      } else {
        gs.recordWrong(round.answer, 50);
        setCanvasAction("civilian_hit");
      }
      setLives((prev) => {
        const next = prev - 1;
        if (next <= 0) died = true;
        return next;
      });
    }

    setTimeout(() => {
      gs.clearFeedback();
      setCanvasAction("idle");
      if (died) {
        setPhase("gameover");
        return;
      }
      if (currentRound + 1 >= rounds.length) {
        finishGame();
        return;
      }
      setCurrentRound((r) => r + 1);
    }, correct ? 400 : 900);
  }

  return (
    <div className="flex flex-col h-full">
      {phase === "playing" && (
        <div>
          <ScoreBar score={gs.score} combo={gs.combo} round={currentRound + 1} totalRounds={rounds.length} />
          <div className="flex items-center justify-between px-4 py-1 bg-zinc-900/60 text-xs">
            <span className="text-zinc-500">Wave {wave}</span>
            <div className="flex gap-1">
              {Array.from({ length: INITIAL_LIVES }).map((_, i) => (
                <span key={i} className={i < lives ? "text-red-500" : "text-zinc-700"}>{"\u2764"}</span>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="flex-1 relative overflow-hidden">
        <ZombieHordeCanvas action={canvasAction} isZombie={isZombie} wave={wave} progress={currentRound / rounds.length} />

        {phase === "ready" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/70 backdrop-blur-sm gap-6 px-6">
            <div className="text-3xl font-bold text-red-400">Zombie Horde</div>
            <div className="text-sm text-zinc-400 text-center max-w-xs">
              Translate words to shoot zombies. But watch out for civilians — don't shoot them!
            </div>
            <button onClick={startGame} className="bg-red-600 hover:bg-red-500 text-white font-semibold px-8 py-3 rounded-xl text-lg transition-colors">
              Start
            </button>
          </div>
        )}

        {phase === "gameover" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/70 backdrop-blur-sm gap-4 px-6">
            <div className="text-3xl font-bold text-red-400">Game Over</div>
            <div className="text-xl text-zinc-300 tabular-nums">{gs.score} points</div>
            <div className="text-sm text-zinc-500">Wave {wave} | {gs.roundsCorrect} correct</div>
            {round && (
              <div className="text-sm text-zinc-400">
                <span className="text-zinc-500">Answer:</span>{" "}
                <span className="text-emerald-400">{round.answer}</span>
              </div>
            )}
            <button onClick={finishGame} className="bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-2.5 rounded-xl transition-colors mt-2">
              Finish
            </button>
          </div>
        )}
      </div>

      {phase === "playing" && round && (
        <div className="p-4 bg-zinc-900/90 border-t border-zinc-800/60 space-y-3">
          <div className="flex items-center gap-2 justify-center">
            <span className={`text-xs px-2 py-0.5 rounded-full ${isZombie ? "bg-red-900/50 text-red-400" : "bg-emerald-900/50 text-emerald-400"}`}>
              {isZombie ? "ZOMBIE" : "CIVILIAN"}
            </span>
          </div>
          <WordPrompt word={round.prompt} feedback={gs.feedback} />
          <InputAdapter options={round.options} correctAnswer={round.answer} onAnswer={handleAnswer} disabled={!!gs.feedback} />
        </div>
      )}
    </div>
  );
}
