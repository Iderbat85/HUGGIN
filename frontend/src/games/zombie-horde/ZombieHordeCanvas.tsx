import { useRef, useEffect, useState } from "react";
import { loadGameSprites, drawFrame, getAlienWalkFrame, getAlienFrame, type GameSprites } from "../shared/sprites";

interface ZombieHordeCanvasProps {
  action: "idle" | "shoot" | "spare" | "hit" | "civilian_hit";
  isZombie: boolean;
  wave: number;
  progress: number;
}

export default function ZombieHordeCanvas({ action, isZombie, wave, progress }: ZombieHordeCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animRef = useRef<number>(0);
  const frameRef = useRef(0);
  const flashRef = useRef(0);
  const figureXRef = useRef(0);
  const [sprites, setSprites] = useState<GameSprites | null>(null);

  useEffect(() => { loadGameSprites().then(setSprites); }, []);

  useEffect(() => {
    if (action === "shoot" || action === "civilian_hit") {
      flashRef.current = 10;
    }
  }, [action]);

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

    figureXRef.current = canvas.clientWidth * 0.5;

    const GROUND_Y = 0.72;
    const SPRITE_SCALE = 1.1;

    const draw = (): void => {
      const cw = canvas.clientWidth;
      const ch = canvas.clientHeight;
      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, cw, ch);
      frameRef.current++;

      const groundY = ch * GROUND_Y;

      // ── Night background with radial fog ──
      const fogIntensity = Math.min(0.6, 0.2 + wave * 0.05);
      const bgGrad = ctx.createRadialGradient(cw / 2, ch / 2, 50, cw / 2, ch / 2, cw * 0.7);
      bgGrad.addColorStop(0, `rgba(20, 30, 20, ${1 - fogIntensity})`);
      bgGrad.addColorStop(1, "rgba(5, 5, 5, 1)");
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, cw, ch);

      // ── Fog particles ──
      ctx.fillStyle = "rgba(100, 120, 100, 0.04)";
      for (let i = 0; i < 25; i++) {
        const fx = (i * 73 + frameRef.current * 0.3) % (cw + 100) - 50;
        const fy = ch * 0.35 + Math.sin(frameRef.current * 0.01 + i) * 70;
        const fs = 30 + i * 8;
        ctx.beginPath();
        ctx.arc(fx, fy, fs, 0, Math.PI * 2);
        ctx.fill();
      }

      // ── Ground with stone tiles ──
      const tileW = 70;
      for (let gx = 0; gx < cw; gx += tileW) {
        ctx.drawImage(sprites.tileStone, gx, groundY, tileW, tileW);
        ctx.drawImage(sprites.tileStone, gx, groundY + tileW, tileW, tileW);
      }
      // Darken ground
      ctx.fillStyle = "rgba(0, 0, 0, 0.4)";
      ctx.fillRect(0, groundY, cw, ch - groundY);
      // Ground edge highlight
      ctx.fillStyle = "#2a3a2a";
      ctx.fillRect(0, groundY, cw, 2);

      // ── Draw figure (zombie or civilian sprite) ──
      const targetX = cw * 0.5;
      figureXRef.current += (targetX - figureXRef.current) * 0.1;

      const isHit = action === "shoot" || action === "civilian_hit";
      const spriteImg = isZombie ? sprites.zombie : sprites.civilian;

      // Choose frame
      let frame;
      if (isHit) {
        frame = getAlienFrame(isZombie, "hurt");
      } else if (action === "idle") {
        frame = getAlienWalkFrame(isZombie, frameRef.current);
      } else {
        frame = getAlienFrame(isZombie, "stand");
      }

      const spriteH = frame.h * SPRITE_SCALE;
      const spriteW = frame.w * SPRITE_SCALE;
      const fx = figureXRef.current - spriteW / 2;
      const fy = groundY - spriteH;

      // Approach sway
      const sway = Math.sin(frameRef.current * 0.05) * 2;

      ctx.save();
      ctx.translate(sway, 0);

      // Hit/death animation - fade and fall
      if (isHit && flashRef.current < 8) {
        ctx.globalAlpha = Math.max(0, flashRef.current / 8);
        ctx.translate(0, (8 - flashRef.current) * 3);
      }

      drawFrame(ctx, spriteImg, frame, fx, fy, SPRITE_SCALE);

      // Zombie: red glow under feet
      if (isZombie && !isHit) {
        ctx.fillStyle = "rgba(200, 50, 50, 0.08)";
        ctx.beginPath();
        ctx.ellipse(figureXRef.current, groundY, spriteW * 0.6, 8, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // Civilian: blue glow under feet
      if (!isZombie && !isHit) {
        ctx.fillStyle = "rgba(50, 100, 200, 0.08)";
        ctx.beginPath();
        ctx.ellipse(figureXRef.current, groundY, spriteW * 0.6, 8, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.restore();

      // ── Muzzle flash effect ──
      if (flashRef.current > 0) {
        flashRef.current--;
        const flashSize = flashRef.current * 6;
        const flashAlpha = flashRef.current / 10;

        // Central flash
        ctx.fillStyle = `rgba(255, 220, 80, ${flashAlpha * 0.8})`;
        ctx.beginPath();
        ctx.arc(cw * 0.5, groundY - spriteH * 0.5, flashSize, 0, Math.PI * 2);
        ctx.fill();

        // Screen flash
        ctx.fillStyle = `rgba(255, 255, 200, ${flashAlpha * 0.15})`;
        ctx.fillRect(0, 0, cw, ch);
      }

      // ── Red overlay for civilian hit ──
      if (action === "civilian_hit") {
        ctx.fillStyle = `rgba(255, 0, 0, ${Math.max(0, 0.15 - progress * 0.08)})`;
        ctx.fillRect(0, 0, cw, ch);
      }

      ctx.restore();
      animRef.current = requestAnimationFrame(draw);
    }

    draw();

    return () => {
      cancelAnimationFrame(animRef.current);
      window.removeEventListener("resize", resize);
    };
  }, [action, isZombie, wave, progress, sprites]);

  return <canvas ref={canvasRef} className="w-full h-full" />;
}
