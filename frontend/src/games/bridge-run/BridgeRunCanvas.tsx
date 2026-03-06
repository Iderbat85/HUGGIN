import { useRef, useEffect, useState } from "react";
import { loadGameSprites, drawFrame, getPlayerWalkFrame, getPlayerFrame, type GameSprites } from "../shared/sprites";

interface BridgeRunCanvasProps {
  state: "running" | "extend" | "crumble" | "fall" | "stumble" | "idle";
  tilesBuilt: number;
  lives: number;
  onReachEdge: () => void;
  distanceToEdgeRef?: React.MutableRefObject<number>;
}

const TILE_W = 70;
const GROUND_H = 70;
const PLANK_H = 22;
const BRIDGE_Y_RATIO = 0.62;
const PLAYER_SCALE = 0.7;
const RUNNER_SCREEN_X = 220;
const PLATFORM_TILES = 6;
const RUNNER_SPEED = 0.4;
const REVIVAL_RUNWAY = 3;

export default function BridgeRunCanvas({ state, tilesBuilt, lives, onReachEdge, distanceToEdgeRef }: BridgeRunCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animRef = useRef<number>(0);
  const runnerYRef = useRef(0);
  const fallVelRef = useRef(0);
  const frameRef = useRef(0);
  const shakeRef = useRef(0);
  const runnerWorldXRef = useRef(TILE_W);
  const reachedEdgeRef = useRef(false);
  const onReachEdgeRef = useRef(onReachEdge);
  const [sprites, setSprites] = useState<GameSprites | null>(null);

  useEffect(() => { loadGameSprites().then(setSprites); }, []);
  useEffect(() => { onReachEdgeRef.current = onReachEdge; });

  useEffect(() => {
    if (state === "stumble") shakeRef.current = 24;
  }, [state]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !sprites) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio;
    const resize = () => {
      canvas.width = canvas.clientWidth * dpr;
      canvas.height = canvas.clientHeight * dpr;
    };
    resize();
    window.addEventListener("resize", resize);

    reachedEdgeRef.current = false;
    fallVelRef.current = 0;

    const bridgeEndInit = (PLATFORM_TILES + tilesBuilt) * TILE_W;
    if (state === "running" && runnerWorldXRef.current >= bridgeEndInit) {
      runnerWorldXRef.current = Math.max(TILE_W, bridgeEndInit - TILE_W * REVIVAL_RUNWAY);
    }
    if (state === "idle") {
      runnerWorldXRef.current = TILE_W;
    }

    const draw = (): void => {
      const cw = canvas.clientWidth;
      const ch = canvas.clientHeight;
      const frame = ++frameRef.current;
      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, cw, ch);

      if (shakeRef.current > 0) {
        ctx.translate((Math.random() - 0.5) * 4, (Math.random() - 0.5) * 4);
        shakeRef.current--;
      }

      const bridgeY = ch * BRIDGE_Y_RATIO;
      const surfaceY = bridgeY;
      const bridgeEndWorld = (PLATFORM_TILES + tilesBuilt) * TILE_W;

      // ── Runner movement ──
      if (state === "running") {
        runnerWorldXRef.current += RUNNER_SPEED;
        if (runnerWorldXRef.current >= bridgeEndWorld && !reachedEdgeRef.current) {
          reachedEdgeRef.current = true;
          runnerWorldXRef.current = bridgeEndWorld;
          setTimeout(() => onReachEdgeRef.current(), 0);
        }
      }

      const runnerWorldX = runnerWorldXRef.current;
      if (distanceToEdgeRef) {
        distanceToEdgeRef.current = (bridgeEndWorld - runnerWorldX) / TILE_W;
      }
      const cameraX = Math.max(0, runnerWorldX - RUNNER_SCREEN_X);

      // ── Background layers ──
      drawSky(ctx, sprites, cameraX, cw, bridgeY, frame);
      drawAbyss(ctx, bridgeY, cw, ch);
      drawBridgeTiles(ctx, sprites, cameraX, cw, surfaceY, PLATFORM_TILES + tilesBuilt, state);

      // ── Runner ──
      const playerFrame = (state === "fall" || state === "stumble")
        ? getPlayerFrame("hurt")
        : state === "idle"
          ? getPlayerFrame("stand")
          : getPlayerWalkFrame(frame);

      const playerH = playerFrame.h * PLAYER_SCALE;
      const runnerScreenX = runnerWorldX - cameraX;
      const feetY = surfaceY + 4;
      const isActive = state === "running" || state === "extend";

      if (state === "fall") {
        fallVelRef.current += 0.8;
        runnerYRef.current += fallVelRef.current;
      } else if (isActive || state === "stumble") {
        const bob = state === "stumble" ? 0 : Math.sin(frame * 0.15) * 2;
        runnerYRef.current = feetY - playerH + bob;
        fallVelRef.current = 0;
      } else {
        runnerYRef.current = feetY - playerH;
      }

      if (state === "fall" && runnerYRef.current > ch * 0.5) {
        ctx.globalAlpha = Math.max(0, 1 - (runnerYRef.current - ch * 0.5) / (ch * 0.3));
      }

      drawFrame(ctx, sprites.player, playerFrame, runnerScreenX, runnerYRef.current, PLAYER_SCALE);
      ctx.globalAlpha = 1;

      if (isActive || state === "stumble") {
        drawTerrifiedFace(ctx, runnerScreenX, runnerYRef.current, playerFrame.w * PLAYER_SCALE, frame);
      }
      if (isActive) {
        drawSweatDrops(ctx, runnerScreenX + playerFrame.w * PLAYER_SCALE * 0.5, runnerYRef.current + 8, frame);
      }

      // ── Monster ──
      if (state !== "idle" && state !== "fall") {
        const gap = Math.min(110, runnerScreenX - 10);
        drawMonster(ctx, runnerScreenX - gap, surfaceY, frame);
      }

      // ── HUD ──
      drawHearts(ctx, lives);
      ctx.fillStyle = "#a1a1aa";
      ctx.font = "12px monospace";
      ctx.textAlign = "right";
      ctx.fillText(`${tilesBuilt}m`, cw - 12, 22);

      ctx.restore();
      animRef.current = requestAnimationFrame(draw);
    }

    draw();

    return () => {
      cancelAnimationFrame(animRef.current);
      window.removeEventListener("resize", resize);
    };
  }, [state, tilesBuilt, sprites, lives]);

  return <canvas ref={canvasRef} className="w-full h-full" />;
}

// ── Drawing helpers ──

function drawSky(ctx: CanvasRenderingContext2D, sprites: GameSprites, cameraX: number, cw: number, bridgeY: number, frame: number) {
  const bgW = 256, bgH = 256;
  const skyOffset = (cameraX * 0.1) % bgW;
  for (let bx = -skyOffset; bx < cw + bgW; bx += bgW) {
    for (let by = 0; by < bridgeY; by += bgH) {
      ctx.drawImage(sprites.bgSky, bx, by, bgW, bgH);
    }
  }
  ctx.fillStyle = "rgba(5, 5, 20, 0.5)";
  ctx.fillRect(0, 0, cw, bridgeY);

  // Stars
  ctx.fillStyle = "rgba(255, 255, 255, 0.6)";
  const starOffset = cameraX * 0.25;
  for (let i = 0; i < 40; i++) {
    const sx = ((i * 47 + 13) - starOffset) % cw;
    const sy = (i * 31 + 7) % (bridgeY - 20);
    ctx.globalAlpha = 0.3 + 0.3 * Math.sin(frame * 0.02 + i);
    ctx.fillRect(sx < 0 ? sx + cw : sx, sy, 1.5, 1.5);
  }
  ctx.globalAlpha = 1;
}

function drawAbyss(ctx: CanvasRenderingContext2D, bridgeY: number, cw: number, ch: number) {
  const grad = ctx.createLinearGradient(0, bridgeY, 0, ch);
  grad.addColorStop(0, "#0d0815");
  grad.addColorStop(1, "#000000");
  ctx.fillStyle = grad;
  ctx.fillRect(0, bridgeY, cw, ch - bridgeY);
}

function drawBridgeTiles(
  ctx: CanvasRenderingContext2D, sprites: GameSprites,
  cameraX: number, cw: number, surfaceY: number,
  tileCount: number, state: string,
) {
  for (let i = 0; i < tileCount; i++) {
    const screenX = i * TILE_W - cameraX;
    if (screenX > cw + TILE_W) break;
    if (screenX < -TILE_W) continue;

    const isLast = i === tileCount - 1;
    const isCrumbling = (state === "crumble" || state === "stumble") && isLast;

    let offsetY = 0;
    if (isCrumbling) {
      offsetY = Math.random() * 6 - 3;
      ctx.globalAlpha = 0.6;
    }

    ctx.drawImage(sprites.tileStone, screenX, surfaceY + offsetY, TILE_W, GROUND_H);
    ctx.drawImage(sprites.tileStone, screenX, surfaceY + GROUND_H + offsetY, TILE_W, GROUND_H);
    ctx.drawImage(sprites.bridgeTile, screenX, surfaceY + offsetY - PLANK_H + 4, TILE_W, PLANK_H);

    if (state === "extend" && isLast) {
      ctx.fillStyle = "rgba(99, 102, 241, 0.25)";
      ctx.fillRect(screenX, surfaceY + offsetY - PLANK_H + 4, TILE_W, PLANK_H + GROUND_H);
    }

    ctx.globalAlpha = 1;
  }
}

function drawTerrifiedFace(ctx: CanvasRenderingContext2D, runnerX: number, runnerY: number, pw: number, frame: number) {
  const cx = runnerX + pw * 0.48;
  const cy = runnerY + 14;

  // Skin patch over original face
  ctx.fillStyle = "#d4a574";
  ctx.beginPath();
  ctx.ellipse(cx, cy, 6, 5, 0, 0, Math.PI * 2);
  ctx.fill();

  // Wide eyes
  ctx.fillStyle = "#fff";
  ctx.beginPath();
  ctx.ellipse(cx - 3, cy - 1, 2.5, 2.8, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(cx + 3, cy - 1, 2.5, 2.8, 0, 0, Math.PI * 2);
  ctx.fill();

  // Darting pupils
  const shift = Math.sin(frame * 0.15) * 0.6;
  ctx.fillStyle = "#111";
  ctx.beginPath();
  ctx.arc(cx - 3 + shift, cy - 1, 0.9, 0, Math.PI * 2);
  ctx.arc(cx + 3 + shift, cy - 1, 0.9, 0, Math.PI * 2);
  ctx.fill();

  // Screaming mouth
  ctx.fillStyle = "#2a0a0a";
  ctx.beginPath();
  ctx.ellipse(cx, cy + 3.5, 2, 2.2 + Math.sin(frame * 0.18) * 0.5, 0, 0, Math.PI * 2);
  ctx.fill();
}

function drawSweatDrops(ctx: CanvasRenderingContext2D, cx: number, headY: number, frame: number) {
  ctx.fillStyle = "#60a5fa";
  for (let d = 0; d < 3; d++) {
    const phase = (frame * 0.06 + d * 2.1) % 1;
    const alpha = 1 - phase;
    if (alpha > 0.05) {
      ctx.globalAlpha = alpha * 0.55;
      ctx.beginPath();
      ctx.ellipse(cx + 8 + phase * 22, headY - 6 + phase * 14 - d * 4, 1.2, 2, 0.4, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  ctx.globalAlpha = 1;
}

function drawMonster(ctx: CanvasRenderingContext2D, mx: number, surfaceY: number, frame: number) {
  const W = 80, H = 90;
  const baseY = surfaceY - H + 8;
  const bob = Math.sin(frame * 0.18) * 4;
  const lunge = Math.sin(frame * 0.07) * 6;
  const x = mx + lunge;
  const by = baseY + bob;

  ctx.save();

  // Ground shadow
  ctx.globalAlpha = 0.3;
  ctx.fillStyle = "#000";
  ctx.beginPath();
  ctx.ellipse(x + W * 0.5, surfaceY + 4, W * 0.45, 6, 0, 0, Math.PI * 2);
  ctx.fill();

  // Body — jagged silhouette
  ctx.globalAlpha = 0.88;
  ctx.fillStyle = "#0d0520";
  ctx.beginPath();
  ctx.moveTo(x, by + H);
  const bodyPoints = [
    [5, 35], [10, 18], [18, 6], [25, -4],
    [32, -8], [40, -5], [48, -9], [55, -4],
    [62, 6], [70, 18], [76, 35], [W, H],
  ];
  for (const [px, py] of bodyPoints) ctx.lineTo(x + px, by + py);
  ctx.closePath();
  ctx.fill();

  // Inner glow
  ctx.globalAlpha = 0.3;
  ctx.fillStyle = "#2a0845";
  ctx.beginPath();
  ctx.ellipse(x + W * 0.5, by + H * 0.45, W * 0.28, H * 0.3, 0, 0, Math.PI * 2);
  ctx.fill();

  // Eyes
  const eyeY = by + 28;
  ctx.globalAlpha = 0.95;
  ctx.fillStyle = "#ff1133";
  ctx.shadowColor = "#ff0022";
  ctx.shadowBlur = 10;
  ctx.beginPath();
  ctx.ellipse(x + 28, eyeY, 4, 2.5, -0.3, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.ellipse(x + 50, eyeY, 4, 2.5, 0.3, 0, Math.PI * 2);
  ctx.fill();

  // Pupils
  ctx.fillStyle = "#220000";
  ctx.shadowBlur = 0;
  ctx.beginPath();
  ctx.arc(x + 30, eyeY, 1.3, 0, Math.PI * 2);
  ctx.arc(x + 52, eyeY, 1.3, 0, Math.PI * 2);
  ctx.fill();

  // Mouth
  const mouthY = by + 42;
  const mouthOpen = 3 + Math.sin(frame * 0.12) * 2;
  ctx.fillStyle = "#1a0000";
  ctx.beginPath();
  ctx.ellipse(x + 39, mouthY, 12, 5 + mouthOpen, 0, 0, Math.PI * 2);
  ctx.fill();

  // Fangs
  ctx.fillStyle = "#ccccaa";
  ctx.globalAlpha = 0.9;
  for (const fx of [-8, -3, 3, 8]) {
    ctx.beginPath();
    ctx.moveTo(x + 39 + fx - 1.5, mouthY - 4);
    ctx.lineTo(x + 39 + fx, mouthY + 1 + Math.abs(fx) * 0.3);
    ctx.lineTo(x + 39 + fx + 1.5, mouthY - 4);
    ctx.fill();
  }

  // Blood drips
  ctx.fillStyle = "#cc2244";
  for (let s = 0; s < 2; s++) {
    const dripPhase = (frame * 0.03 + s * 0.5) % 1;
    const dripLen = dripPhase * 18;
    ctx.globalAlpha = (1 - dripPhase) * 0.5;
    ctx.beginPath();
    ctx.ellipse(x + 33 + s * 14, mouthY + 6 + dripLen, 1, 2 + dripLen * 0.3, 0, 0, Math.PI * 2);
    ctx.fill();
  }

  // Trailing tendrils
  ctx.globalAlpha = 0.25;
  ctx.strokeStyle = "#1a0830";
  ctx.lineWidth = 3;
  for (let t = 0; t < 5; t++) {
    const tx = x - 10 - t * 12;
    const ty = by + 25 + t * 12;
    ctx.beginPath();
    ctx.moveTo(x + 8, by + 40);
    ctx.quadraticCurveTo(tx + 8, ty - 8 + Math.sin(frame * 0.12 + t * 1.3) * 7, tx, ty);
    ctx.stroke();
  }

  ctx.restore();
}

function drawHearts(ctx: CanvasRenderingContext2D, lives: number) {
  const size = 18;
  const s = size / 18;
  for (let i = 0; i < 3; i++) {
    const x = 12 + i * (size + 6);
    const y = 12;
    const filled = i < lives;
    ctx.save();
    ctx.translate(x, y);
    ctx.beginPath();
    ctx.moveTo(9 * s, 16 * s);
    ctx.bezierCurveTo(0, 10 * s, 0, 4 * s, 4.5 * s, 1.5 * s);
    ctx.bezierCurveTo(7 * s, 0, 9 * s, 2 * s, 9 * s, 4 * s);
    ctx.bezierCurveTo(9 * s, 2 * s, 11 * s, 0, 13.5 * s, 1.5 * s);
    ctx.bezierCurveTo(18 * s, 4 * s, 18 * s, 10 * s, 9 * s, 16 * s);
    ctx.closePath();
    if (filled) {
      ctx.fillStyle = "#ef4444";
      ctx.fill();
      ctx.strokeStyle = "#dc2626";
      ctx.lineWidth = 1;
      ctx.stroke();
    } else {
      ctx.strokeStyle = "#52525b";
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.restore();
  }
}
