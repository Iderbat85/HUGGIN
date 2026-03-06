import { useRef, useCallback } from "react";

/**
 * Procedural audio for Bridge Run.
 *
 * Background music layers (ominous):
 *   1. Bass drone — low sine that bends DOWN with urgency
 *   2. Heartbeat — two quick low thuds ("lub-dub"), rate increases with urgency
 *   3. Dissonant hum — tritone interval that fades in at high urgency
 *
 * One-shot SFX:
 *   playCorrect()  — ascending two-note chime
 *   playWrong()    — descending dissonant buzz
 *   playDeath()    — deep rumble + descending wail + impact thud
 */

function getOrCreateCtx(ref: React.MutableRefObject<AudioContext | null>): AudioContext {
  const ac = ref.current ?? new AudioContext();
  ref.current = ac;
  if (ac.state === "suspended") ac.resume();
  return ac;
}

/** Create an oscillator→gain→destination chain, auto-stopping after `duration` seconds. */
function playTone(
  ac: AudioContext,
  type: OscillatorType,
  freq: number,
  vol: number,
  duration: number,
  setup?: (osc: OscillatorNode, gain: GainNode, now: number) => void,
) {
  const now = ac.currentTime;
  const osc = ac.createOscillator();
  osc.type = type;
  osc.frequency.value = freq;
  const gain = ac.createGain();
  gain.gain.setValueAtTime(vol, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(gain).connect(ac.destination);
  setup?.(osc, gain, now);
  osc.start(now);
  osc.stop(now + duration + 0.05);
}

export function useBridgeMusic() {
  const ctxRef = useRef<AudioContext | null>(null);
  const nodesRef = useRef<{
    bass: OscillatorNode;
    bassGain: GainNode;
    heartbeat: OscillatorNode;
    heartbeatGain: GainNode;
    dissonant: OscillatorNode;
    dissonantGain: GainNode;
    master: GainNode;
  } | null>(null);
  const urgencyRef = useRef(0);
  const beatTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const runningRef = useRef(false);
  const beatPhaseRef = useRef(0);

  // ── Background music ──

  const start = useCallback(() => {
    if (runningRef.current) return;
    runningRef.current = true;

    const ac = getOrCreateCtx(ctxRef);

    const master = ac.createGain();
    master.gain.value = 0.2;
    master.connect(ac.destination);

    // Layer 1: Bass drone — C2 sine, bends to ~Gb1 with urgency
    const bass = ac.createOscillator();
    bass.type = "sine";
    bass.frequency.value = 65.41;
    const bassGain = ac.createGain();
    bassGain.gain.value = 0.3;
    bass.connect(bassGain).connect(master);
    bass.start();

    // Layer 2: Heartbeat — low triangle oscillator, gain-pulsed
    const heartbeat = ac.createOscillator();
    heartbeat.type = "triangle";
    heartbeat.frequency.value = 45;
    const heartbeatGain = ac.createGain();
    heartbeatGain.gain.value = 0;
    heartbeat.connect(heartbeatGain).connect(master);
    heartbeat.start();

    // Layer 3: Dissonant hum — tritone above bass (Gb2), fades in at high urgency
    const dissonant = ac.createOscillator();
    dissonant.type = "sawtooth";
    dissonant.frequency.value = 92.5;
    const dissonantGain = ac.createGain();
    dissonantGain.gain.value = 0;
    dissonant.connect(dissonantGain).connect(master);
    dissonant.start();

    nodesRef.current = { bass, bassGain, heartbeat, heartbeatGain, dissonant, dissonantGain, master };
    beatPhaseRef.current = 0;
    scheduleBeat();
  }, []);

  function scheduleBeat() {
    if (!runningRef.current) return;
    const nodes = nodesRef.current;
    const ac = ctxRef.current;
    if (!nodes || !ac) return;

    const u = urgencyRef.current;
    const now = ac.currentTime;

    // Bass drone: C2 (65Hz) bends down to ~46Hz as urgency rises
    nodes.bass.frequency.setValueAtTime(65.41 - u * 19, now);
    nodes.bassGain.gain.setValueAtTime(0.2 + u * 0.2, now);

    // Dissonant layer: silent at u<0.3, fades in after
    const dissonantVol = u > 0.3 ? (u - 0.3) * 0.22 : 0;
    nodes.dissonantGain.gain.setValueAtTime(dissonantVol, now);
    nodes.dissonant.frequency.setValueAtTime(92.5 + Math.sin(now * 3) * 2 + u * 10, now);

    // Heartbeat: "lub-dub ... lub-dub" — 60 BPM (calm) → 150 BPM (frantic)
    const bpm = 60 + u * 90;
    const phase = beatPhaseRef.current % 3;

    if (phase === 0 || phase === 1) {
      const thudVol = 0.15 + u * 0.35;
      const vol = phase === 1 ? thudVol * 0.7 : thudVol;
      const decay = phase === 1 ? 0.1 : 0.12;
      nodes.heartbeatGain.gain.setValueAtTime(vol, now);
      nodes.heartbeatGain.gain.exponentialRampToValueAtTime(0.001, now + decay);
    }

    beatPhaseRef.current++;
    beatTimer.current = setTimeout(scheduleBeat, phase === 0 ? 120 : 60000 / bpm);
  }

  const stop = useCallback(() => {
    runningRef.current = false;
    if (beatTimer.current) {
      clearTimeout(beatTimer.current);
      beatTimer.current = null;
    }
    const nodes = nodesRef.current;
    if (!nodes) return;

    const ac = ctxRef.current;
    if (ac) {
      const now = ac.currentTime;
      nodes.master.gain.setValueAtTime(nodes.master.gain.value, now);
      nodes.master.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
    }
    setTimeout(() => {
      try { nodes.bass.stop(); nodes.heartbeat.stop(); nodes.dissonant.stop(); } catch { /* already stopped */ }
      nodesRef.current = null;
    }, 400);
  }, []);

  const setUrgency = useCallback((value: number) => {
    urgencyRef.current = Math.max(0, Math.min(1, value));
  }, []);

  // ── One-shot SFX ──

  const playCorrect = useCallback(() => {
    const ac = getOrCreateCtx(ctxRef);
    // Ascending chime: C5 → E5
    playTone(ac, "sine", 523.25, 0.18, 0.4, (osc) => {
      osc.frequency.setValueAtTime(659.25, ac.currentTime + 0.12);
    });
    // Shimmer overtone
    playTone(ac, "sine", 1046.5, 0.08, 0.5);
  }, []);

  const playWrong = useCallback(() => {
    const ac = getOrCreateCtx(ctxRef);
    // Descending buzz: E3 → C3
    playTone(ac, "square", 164.81, 0.12, 0.35, (osc) => {
      osc.frequency.linearRampToValueAtTime(130.81, ac.currentTime + 0.2);
    });
    // Dissonant second voice: Eb3 → B2
    playTone(ac, "sawtooth", 155.56, 0.06, 0.3, (osc) => {
      osc.frequency.linearRampToValueAtTime(123.47, ac.currentTime + 0.2);
    });
  }, []);

  const playDeath = useCallback(() => {
    const ac = getOrCreateCtx(ctxRef);
    // Deep rumble: A1 → sub-bass
    playTone(ac, "sawtooth", 55, 0.2, 1.5, (osc) => {
      osc.frequency.linearRampToValueAtTime(30, ac.currentTime + 1.2);
    });
    // Descending wail: A4 → A1
    playTone(ac, "sine", 440, 0.14, 1.0, (osc) => {
      osc.frequency.exponentialRampToValueAtTime(55, ac.currentTime + 1.0);
    });
    // Impact thud
    playTone(ac, "triangle", 40, 0.25, 0.3);
  }, []);

  return { start, stop, setUrgency, playCorrect, playWrong, playDeath };
}
