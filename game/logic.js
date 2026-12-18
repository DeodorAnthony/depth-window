// Sightline: game rules and level data.
// Pure maths, no DOM and no three.js, so it runs in the browser and in Node (see tools/check-levels.mjs).
//
// Coordinates are in meters, with the origin at the centre of the screen:
// x to the right, y up, z out of the glass toward you. Blocks float below the glass (negative z).
// The rule of the game: two blocks are connected when, from where your eye is, they look like they touch.

// How far below the glass each layer's top face sits. Layer 0 is the highest (nearest you).
export const LAYER_DEPTHS = [0.012, 0.05, 0.095];
export const BLOCK_THICKNESS = 0.006;

// "Touching" tolerances, as fractions of a tile's on-screen size.
export const TOUCH = {
  gap: 0.15,      // a visible gap this small still counts as touching
  overlap: 0.45,  // one block may slide this far under the other and still count
  side: 0.5,      // the touching edges must share at least this much length
};

// Levels use "screen tiles": x across and y up, counted from the centre of the screen,
// where one tile is a sixth of the screen width. At your comfortable starting position every
// layer lines up exactly on this grid, so x: 0.4 on a deep layer looks 0.4 tiles off and needs
// a head move to close. Each block is [x, y, layer].
export const LEVELS = [
  {
    name: 'First step',
    hint: 'Tap the island next to the hero to run there. Reach the golden ring.',
    stuckHint: 'The hazier path is lower down. Move your head until it touches your path, then tap it.',
    start: 0,
    goal: 7,
    blocks: [
      [-0.5, -4, 0], [-0.5, -3, 0], [-0.5, -2, 0], [-0.5, -1, 0],
      [0.4, -0.15, 2], [0.4, 0.85, 2], [0.4, 1.85, 2], [0.4, 2.85, 2],
    ],
  },
  {
    name: 'Up and over',
    hint: 'Three heights now. Line up each step, then hold steady while the hero crosses.',
    stuckHint: 'Look for an island that is almost touching your path, and move your head to close the gap.',
    start: 0,
    goal: 13,
    blocks: [
      [-2.5, -3, 0], [-1.5, -3, 0], [-0.5, -3, 0],           // 0-2  high, start on the left
      [0.9, -3, 1], [0.9, -2, 1], [0.9, -1, 1],              // 3-5  middle, a small gap to the right
      [0.9, 0.3, 2], [0.9, 1.3, 2], [-0.1, 1.3, 2], [-1.1, 1.3, 2],  // 6-9  low, a gap above
      [1.9, 1.3, 2],                                         // 10   a dead end
      [-2.45, 1.3, 0], [-2.45, 2.3, 0], [-2.45, 3.3, 0],     // 11-13 high again, up to the goal
    ],
  },
];

const scaleAt = (eyeZ, depth) => eyeZ / (eyeZ + depth);   // how much a layer shrinks on screen

// Turn a level into world-space blocks. `tile` is the on-screen tile size (m), and `neutral`
// is the eye position at which every layer should line up on the grid.
export function buildWorld(level, tile, neutral) {
  return level.blocks.map(([gx, gy, layer], index) => {
    const depth = LAYER_DEPTHS[layer];
    const k = scaleAt(neutral.z, depth);
    const sx = gx * tile, sy = gy * tile;            // where it should appear at the neutral eye
    return {
      index, layer, depth,
      half: tile / 2 / k,                             // half the side, in world meters
      x: (sx - neutral.x * (1 - k)) / k,
      y: (sy - neutral.y * (1 - k)) / k,
    };
  });
}

// Where a block's top face appears on the glass from `eye`: centre and half-size, in meters.
export function project(block, eye) {
  const k = scaleAt(eye.z, block.depth);
  return { x: block.x * k + eye.x * (1 - k), y: block.y * k + eye.y * (1 - k), h: block.half * k };
}

// Inverse of project() for a single point: where on a plane `depth` below the glass a screen
// point lies, as seen from `eye`.
export function unproject(sx, sy, depth, eye) {
  const k = scaleAt(eye.z, depth);
  return { x: (sx - eye.x * (1 - k)) / k, y: (sy - eye.y * (1 - k)) / k };
}

// How two blocks sit relative to each other on screen, in tile fractions.
export function relation(a, b, eye) {
  const pa = project(a, eye), pb = project(b, eye);
  const size = 2 * Math.min(pa.h, pb.h), sum = pa.h + pb.h;
  const dx = pb.x - pa.x, dy = pb.y - pa.y;
  return {
    dx, dy,
    gapX: (Math.abs(dx) - sum) / size, sideX: (sum - Math.abs(dx)) / size,
    gapY: (Math.abs(dy) - sum) / size, sideY: (sum - Math.abs(dy)) / size,
  };
}

const edgeTouch = (gap, side) => gap <= TOUCH.gap && gap >= -TOUCH.overlap && side >= TOUCH.side;

export function touching(a, b, eye) {
  if (a === b) return false;
  const r = relation(a, b, eye);
  return edgeTouch(r.gapX, r.sideY) || edgeTouch(r.gapY, r.sideX);
}

// How well two blocks line up, for the glow: 0 when they don't touch or only just do (at the edge
// of the valid range), rising to 1 when their edges meet exactly and run fully side by side.
export function alignment(a, b, eye) {
  const r = relation(a, b, eye);
  const score = (gap, side) => {
    if (!edgeTouch(gap, side)) return -1;
    const g = gap >= 0 ? 1 - gap / TOUCH.gap : 1 - -gap / TOUCH.overlap;
    const s = (side - TOUCH.side) / (1 - TOUCH.side);
    return Math.max(0, Math.min(1, Math.min(g, s)));
  };
  return Math.max(score(r.gapX, r.sideY), score(r.gapY, r.sideX));   // -1 means not touching
}

// Where two touching blocks meet on screen: the middle of their shared edge, its length,
// and which way it runs ('x' means the blocks sit side by side, so the seam runs along y).
export function seam(a, b, eye) {
  const pa = project(a, eye), pb = project(b, eye), r = relation(a, b, eye);
  if (edgeTouch(r.gapX, r.sideY)) {
    const s = Math.sign(r.dx) || 1;
    const lo = Math.max(pa.y - pa.h, pb.y - pb.h), hi = Math.min(pa.y + pa.h, pb.y + pb.h);
    return { x: (pa.x + s * pa.h + pb.x - s * pb.h) / 2, y: (lo + hi) / 2, length: hi - lo, axis: 'x' };
  }
  const s = Math.sign(r.dy) || 1;
  const lo = Math.max(pa.x - pa.h, pb.x - pb.h), hi = Math.min(pa.x + pa.h, pb.x + pb.h);
  return { x: (lo + hi) / 2, y: (pa.y + s * pa.h + pb.y - s * pb.h) / 2, length: hi - lo, axis: 'y' };
}

// Whether a screen point lies over a block's top face.
export function over(block, sx, sy, eye) {
  const p = project(block, eye);
  return Math.abs(sx - p.x) <= p.h && Math.abs(sy - p.y) <= p.h;
}

export function neighbours(blocks, from, eye) {
  return blocks.filter(b => touching(blocks[from], b, eye)).map(b => b.index);
}

// Shortest walk from one block to another over blocks that touch right now (null if none).
export function findPath(blocks, from, to, eye) {
  const prev = new Map([[from, -1]]), queue = [from];
  while (queue.length) {
    const at = queue.shift();
    if (at === to) {
      const path = [];
      for (let n = to; n !== from; n = prev.get(n)) path.unshift(n);
      return path;
    }
    for (const n of neighbours(blocks, at, eye)) if (!prev.has(n)) { prev.set(n, at); queue.push(n); }
  }
  return null;
}

// If `b` is nearly touching `a`, which way should the player move their head to connect them?
// Returns 'left' | 'right' | 'up' | 'down', or null when they're unrelated or already touching.
export function headHint(a, b, eye) {
  if (a.layer === b.layer || touching(a, b, eye)) return null;
  const r = relation(a, b, eye);
  const alongX = r.sideY >= r.sideX;                   // which edge would they meet along?
  const gap = alongX ? r.gapX : r.gapY, side = alongX ? r.sideY : r.sideX;
  if (gap > 1.5 || side < -0.6) return null;           // too far apart to be a sensible move
  // Screen direction b needs to move, relative to a.
  let move;
  if (gap > TOUCH.gap) move = alongX ? { x: -Math.sign(r.dx), y: 0 } : { x: 0, y: -Math.sign(r.dy) };
  else if (gap < -TOUCH.overlap) move = alongX ? { x: Math.sign(r.dx), y: 0 } : { x: 0, y: Math.sign(r.dy) };
  else move = alongX ? { x: 0, y: -Math.sign(r.dy) } : { x: -Math.sign(r.dx), y: 0 };
  // Deeper layers slide the same way your head moves, relative to higher ones.
  const sign = b.depth > a.depth ? 1 : -1;
  const hx = move.x * sign, hy = move.y * sign;
  if (hx) return hx > 0 ? 'right' : 'left';
  if (hy) return hy > 0 ? 'up' : 'down';
  return null;
}
