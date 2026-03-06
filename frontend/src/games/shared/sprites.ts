/**
 * Sprite loading, caching, and animation for canvas-based games.
 * Uses Kenney CC0 assets from /assets/sprites/.
 */

export interface SpriteFrame {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface SpriteSheet {
  image: HTMLImageElement;
  frames: Record<string, SpriteFrame>;
}

// ── Image cache ─────────────────────────────────────────────

const imageCache = new Map<string, HTMLImageElement>();

export function loadImage(src: string): Promise<HTMLImageElement> {
  const cached = imageCache.get(src);
  if (cached?.complete) return Promise.resolve(cached);

  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => { imageCache.set(src, img); resolve(img); };
    img.onerror = reject;
    img.src = src;
  });
}

// ── Player sprite sheet (Kenney TXT format) ─────────────────

// Hardcoded from player_frames.txt — avoids runtime fetch
const PLAYER_FRAMES: Record<string, SpriteFrame> = {
  duck:   { x: 365, y: 98,  w: 69, h: 71 },
  front:  { x: 0,   y: 196, w: 66, h: 92 },
  hurt:   { x: 438, y: 0,   w: 69, h: 92 },
  jump:   { x: 438, y: 93,  w: 67, h: 94 },
  stand:  { x: 67,  y: 196, w: 66, h: 92 },
  walk01: { x: 0,   y: 0,   w: 72, h: 97 },
  walk02: { x: 73,  y: 0,   w: 72, h: 97 },
  walk03: { x: 146, y: 0,   w: 72, h: 97 },
  walk04: { x: 0,   y: 98,  w: 72, h: 97 },
  walk05: { x: 73,  y: 98,  w: 72, h: 97 },
  walk06: { x: 146, y: 98,  w: 72, h: 97 },
  walk07: { x: 219, y: 0,   w: 72, h: 97 },
  walk08: { x: 292, y: 0,   w: 72, h: 97 },
  walk09: { x: 219, y: 98,  w: 72, h: 97 },
  walk10: { x: 365, y: 0,   w: 72, h: 97 },
  walk11: { x: 292, y: 98,  w: 72, h: 97 },
};

const WALK_FRAMES = ["walk01", "walk02", "walk03", "walk04", "walk05",
  "walk06", "walk07", "walk08", "walk09", "walk10", "walk11"];

// ── Alien sprite sheets (Kenney XML format) ─────────────────

// Green alien = zombie, Blue alien = civilian
const ALIEN_GREEN_FRAMES: Record<string, SpriteFrame> = {
  stand:  { x: 69,  y: 379, w: 66, h: 92 },
  walk1:  { x: 69,  y: 193, w: 68, h: 93 },
  walk2:  { x: 0,   y: 0,   w: 70, h: 96 },
  hurt:   { x: 0,   y: 288, w: 69, h: 92 },
  jump:   { x: 69,  y: 286, w: 67, h: 93 },
  duck:   { x: 0,   y: 380, w: 69, h: 71 },
  swim1:  { x: 0,   y: 193, w: 69, h: 95 },
  swim2:  { x: 0,   y: 96,  w: 70, h: 97 },
};

const ALIEN_BLUE_FRAMES: Record<string, SpriteFrame> = {
  stand:  { x: 67,  y: 378, w: 66, h: 92 },
  walk1:  { x: 67,  y: 285, w: 66, h: 93 },
  walk2:  { x: 0,   y: 356, w: 67, h: 96 },
  hurt:   { x: 0,   y: 192, w: 67, h: 92 },
  jump:   { x: 67,  y: 192, w: 66, h: 93 },
  duck:   { x: 0,   y: 284, w: 67, h: 72 },
  swim1:  { x: 0,   y: 97,  w: 69, h: 95 },
  swim2:  { x: 0,   y: 0,   w: 70, h: 97 },
};

// ── Preloaded sprite sets ───────────────────────────────────

export interface GameSprites {
  player: HTMLImageElement;
  zombie: HTMLImageElement;
  civilian: HTMLImageElement;
  bridgeTile: HTMLImageElement;
  tileStone: HTMLImageElement;
  bgSky: HTMLImageElement;
}

let _sprites: GameSprites | null = null;

export async function loadGameSprites(): Promise<GameSprites> {
  if (_sprites) return _sprites;

  const [player, zombie, civilian, bridgeTile, tileStone, bgSky] = await Promise.all([
    loadImage("/assets/sprites/player.png"),
    loadImage("/assets/sprites/zombie.png"),
    loadImage("/assets/sprites/civilian.png"),
    loadImage("/assets/sprites/bridge_tile.png"),
    loadImage("/assets/sprites/tile_stone.png"),
    loadImage("/assets/sprites/bg_sky.png"),
  ]);

  _sprites = { player, zombie, civilian, bridgeTile, tileStone, bgSky };
  return _sprites;
}

// ── Drawing helpers ─────────────────────────────────────────

/**
 * Draw a single frame from a sprite sheet onto the canvas.
 */
export function drawFrame(
  ctx: CanvasRenderingContext2D,
  image: HTMLImageElement,
  frame: SpriteFrame,
  dx: number, dy: number,
  scale = 1,
  flipX = false,
) {
  ctx.save();
  if (flipX) {
    ctx.translate(dx + frame.w * scale, dy);
    ctx.scale(-1, 1);
    dx = 0;
    dy = 0;
  }
  ctx.drawImage(
    image,
    frame.x, frame.y, frame.w, frame.h,
    dx, dy, frame.w * scale, frame.h * scale,
  );
  ctx.restore();
}

/**
 * Get the player walk frame for a given animation tick.
 */
export function getPlayerWalkFrame(tick: number): SpriteFrame {
  const idx = Math.floor(tick / 4) % WALK_FRAMES.length;
  return PLAYER_FRAMES[WALK_FRAMES[idx]];
}

export function getPlayerFrame(name: string): SpriteFrame {
  return PLAYER_FRAMES[name] || PLAYER_FRAMES.stand;
}

/**
 * Get alien frame (zombie or civilian).
 */
export function getAlienFrame(isZombie: boolean, name: string): SpriteFrame {
  const frames = isZombie ? ALIEN_GREEN_FRAMES : ALIEN_BLUE_FRAMES;
  return frames[name] || frames.stand;
}

/**
 * Get alien walk frame for animation.
 */
export function getAlienWalkFrame(isZombie: boolean, tick: number): SpriteFrame {
  const frames = isZombie ? ALIEN_GREEN_FRAMES : ALIEN_BLUE_FRAMES;
  const idx = Math.floor(tick / 12) % 2;
  return idx === 0 ? frames.walk1 : frames.walk2;
}
