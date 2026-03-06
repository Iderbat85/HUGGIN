import { useState, useCallback, useEffect, useRef, useMemo } from "react";
import type { GameComponentProps, GameRound } from "../types";
import BridgeRunCanvas from "./BridgeRunCanvas";
import ScoreBar from "../shared/ScoreBar";
import { useGameState } from "../shared/useGameState";
import { useBridgeMusic } from "./useBridgeMusic";

type Phase = "ready" | "playing" | "dead" | "complete";
type CanvasState = "running" | "extend" | "crumble" | "fall" | "stumble" | "idle";

const MAX_LIVES = 3;

function pickTwoOptions(round: GameRound): [string, string] {
  const distractors = round.options.filter((o) => o !== round.answer);
  const distractor = distractors[Math.floor(Math.random() * distractors.length)];
  return Math.random() < 0.5
    ? [round.answer, distractor]
    : [distractor, round.answer];
}

export default function BridgeRun({ gameData, onComplete }: GameComponentProps) {
  const [phase, setPhase] = useState<Phase>("ready");
  const [currentRound, setCurrentRound] = useState(0);
  const [canvasState, setCanvasState] = useState<CanvasState>("idle");
  const [lives, setLives] = useState(MAX_LIVES);
  const [tilesBuilt, setTilesBuilt] = useState(0);
  const [picked, setPicked] = useState(false);
  const roundStartRef = useRef(Date.now());
  const distanceToEdgeRef = useRef(10);
  const gs = useGameState();
  const music = useBridgeMusic();

  const rounds = gameData.rounds;
  const round: GameRound | undefined = rounds[currentRound];

  const options = useMemo(() => {
    if (!round) return ["", ""] as [string, string];
    return pickTwoOptions(round);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentRound, round?.answer]);

  function resetState() {
    setCurrentRound(0);
    setCanvasState("idle");
    setLives(MAX_LIVES);
    setTilesBuilt(0);
    setPicked(false);
    gs.reset();
  }

  const startGame = useCallback(() => {
    setPhase("playing");
    setCanvasState("running");
    setLives(MAX_LIVES);
    setTilesBuilt(0);
    setPicked(false);
    roundStartRef.current = Date.now();
    gs.reset();
    music.start();
  }, [gs, music]);

  function finishGame(completed: boolean) {
    onComplete({
      score: gs.score + (completed ? 200 : 0),
      wordsCorrect: gs.wordsCorrect,
      wordsWrong: gs.wordsWrong,
      roundsTotal: rounds.length,
      roundsCorrect: gs.roundsCorrect,
      duration: gs.getDuration(),
    });
  }

  function advanceRound() {
    gs.clearFeedback();
    if (currentRound + 1 >= rounds.length) {
      setPhase("complete");
      finishGame(true);
    } else {
      setCurrentRound((r) => r + 1);
      setCanvasState("running");
      setPicked(false);
      roundStartRef.current = Date.now();
    }
  }

  /** Shared wrong-answer logic for both manual picks and edge-falls. */
  function applyWrong(fellOffEdge: boolean) {
    if (!round) return;
    gs.recordWrong(round.answer);
    music.playWrong();
    const newLives = lives - 1;
    setLives(newLives);

    if (newLives > 0) {
      if (fellOffEdge) {
        setCanvasState("fall");
        setTimeout(advanceRound, 800);
      } else {
        setCanvasState("stumble");
        setTimeout(advanceRound, 600);
      }
    } else {
      if (fellOffEdge) {
        setCanvasState("fall");
        music.playDeath();
        setTimeout(() => setPhase("dead"), 1200);
      } else {
        setCanvasState("crumble");
        setTimeout(() => {
          setCanvasState("fall");
          music.playDeath();
          setTimeout(() => setPhase("dead"), 800);
        }, 600);
      }
    }
  }

  function handlePick(option: string) {
    if (picked || phase !== "playing" || !round) return;
    setPicked(true);

    if (option === round.answer) {
      const elapsed = Date.now() - roundStartRef.current;
      const speedBonus = elapsed < 2000 ? 50 : 0;
      gs.recordCorrect(round.answer, 100 + speedBonus);
      music.playCorrect();
      setTilesBuilt((t) => t + 1);
      setCanvasState("extend");
      setTimeout(advanceRound, 500);
    } else {
      applyWrong(false);
    }
  }

  const handleReachEdge = useCallback(() => {
    if (picked) return;
    setPicked(true);
    applyWrong(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [picked, lives, round, currentRound, music]);

  // Stop music when leaving playing phase
  useEffect(() => {
    if (phase !== "playing") music.stop();
  }, [phase, music]);

  // Update music urgency based on distance to edge
  useEffect(() => {
    if (phase !== "playing") return;
    const id = setInterval(() => {
      const tilesAhead = distanceToEdgeRef.current;
      const urgency = 1 - Math.max(0, Math.min(1, tilesAhead / 5));
      music.setUrgency(urgency);
    }, 200);
    return () => clearInterval(id);
  }, [phase, music]);

  // Keyboard controls
  useEffect(() => {
    if (phase !== "playing" || picked) return;

    function onKey(e: KeyboardEvent) {
      if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") {
        e.preventDefault();
        handlePick(options[0]);
      } else if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") {
        e.preventDefault();
        handlePick(options[1]);
      }
    }

    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, picked, options]);

  return (
    <div className="flex flex-col h-full">
      {phase === "playing" && (
        <ScoreBar score={gs.score} combo={gs.combo} round={currentRound + 1} totalRounds={rounds.length} />
      )}

      <div className="flex-1 relative overflow-hidden">
        <BridgeRunCanvas
          state={canvasState}
          tilesBuilt={tilesBuilt}
          lives={lives}
          onReachEdge={handleReachEdge}
          distanceToEdgeRef={distanceToEdgeRef}
        />

        {phase === "ready" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/60 backdrop-blur-sm gap-6 px-6">
            <div className="text-3xl font-bold text-white">Bridge Run</div>
            <div className="text-sm text-zinc-400 text-center max-w-xs">
              Build the bridge before you fall! Pick the right plank to keep running. 3 lives!
            </div>
            <button onClick={startGame} className="bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-8 py-3 rounded-xl text-lg transition-colors">
              Start Running
            </button>
          </div>
        )}

        {phase === "dead" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/70 backdrop-blur-sm gap-4 px-6">
            <div className="text-4xl font-bold text-red-400">You fell!</div>
            <div className="text-xl text-zinc-300 tabular-nums">{gs.score} points</div>
            <div className="text-sm text-zinc-500">
              {tilesBuilt} tiles | {gs.roundsCorrect} correct | {MAX_LIVES - lives} lives lost
            </div>
            <div className="text-sm text-zinc-400 mt-2">
              <span className="text-zinc-500">The word was:</span>{" "}
              <span className="text-emerald-400 font-medium">{round?.answer}</span>
              <span className="text-zinc-600 mx-2">|</span>
              <span className="text-zinc-300">{round?.prompt}</span>
            </div>
            <div className="flex gap-3 mt-4">
              <button onClick={() => finishGame(false)} className="bg-indigo-600 hover:bg-indigo-500 text-white font-medium px-6 py-2.5 rounded-xl transition-colors">Finish</button>
              <button onClick={() => { setPhase("ready"); resetState(); }} className="bg-zinc-800 hover:bg-zinc-700 text-zinc-300 font-medium px-6 py-2.5 rounded-xl transition-colors">Retry</button>
            </div>
          </div>
        )}
      </div>

      {phase === "playing" && round && (
        <div className="p-4 bg-zinc-900/90 border-t border-zinc-800/60 space-y-3">
          <div className="text-center">
            <span className="text-xs text-zinc-500 uppercase tracking-wider">Translate</span>
            <div className="text-2xl font-bold text-white mt-1">{round.prompt}</div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            {options.map((opt, i) => (
              <button
                key={opt}
                onClick={() => handlePick(opt)}
                disabled={picked}
                className="relative bg-zinc-800 hover:bg-zinc-700 disabled:opacity-50 text-white font-semibold py-4 px-4 rounded-xl text-lg transition-colors border border-zinc-700 active:scale-95"
              >
                <span className="absolute top-1.5 left-3 text-xs text-zinc-500 font-mono">{i === 0 ? "A" : "B"}</span>
                {opt}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
