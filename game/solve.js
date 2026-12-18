// Sightline puzzle analysis: is a level a real puzzle, can it be solved, and how?
// Shared by the level editor and tools/check-levels.mjs. Pure maths, no DOM.
import { buildWorld, touching, findPath, alignment } from './logic.js';

const M = 0.0254 / (460 / 3);                  // meters per screen point on an iPhone 15 Pro Max
export const PHONE = { width: 430 * M, height: 932 * M };
export const TILE = PHONE.width / 6;
export const NEUTRAL = { x: 0, y: 0, z: 0.32 };
export const MAX_MOVE = 0.07;                  // 7 cm of head movement is comfortable

// Every head position on a grid `step` apart, within `maxMove` of the neutral eye.
export function headSamples(maxMove = MAX_MOVE, step = 0.0025) {
  const out = [], n = Math.round(maxMove / step);
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const dx = i * step, dy = j * step, move = Math.hypot(dx, dy);
    if (move <= maxMove + 1e-9) out.push({ i, j, dx, dy, move });
  }
  return out;
}

// Analyse a level. Returns:
//   blocks       the world-space blocks (see logic.buildWorld)
//   freeAtStart  true if the goal can be reached without moving your head (no puzzle)
//   links        every pair of islands that can connect: { a, b, cross, move, dx, dy, cells }
//                move/dx/dy: the smallest head move that connects them (m, from neutral);
//                cells: for pairs at different heights, every head sample where they touch
//   reachable    islands the hero can get to, using any head positions along the way
//   solvable     whether the goal is among them
//   solution     the easiest route: [{ from, to, cross, dx, dy, move }] (empty if unsolvable)
//   samples      the head samples used, `step` apart (for drawing a map of where links switch on)
export function analyse(level, { tile = TILE, neutral = NEUTRAL, maxMove = MAX_MOVE, step = 0.0025 } = {}) {
  const blocks = buildWorld(level, tile, neutral);
  const n = blocks.length;
  const ok = level.start >= 0 && level.start < n && level.goal >= 0 && level.goal < n;
  const samples = headSamples(maxMove, step);
  const links = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const a = blocks[i], b = blocks[j];
    if (a.layer === b.layer) {                   // same height: the head doesn't change anything
      if (touching(a, b, neutral)) links.push({ a: i, b: j, cross: false, move: 0, dx: 0, dy: 0, cells: [] });
      continue;
    }
    let best = null;
    const cells = [];
    for (let k = 0; k < samples.length; k++) {
      const s = samples[k];
      const eye = { x: neutral.x + s.dx, y: neutral.y + s.dy, z: neutral.z };
      if (!touching(a, b, eye)) continue;
      cells.push(k);
      if (!best || s.move < best.move) best = s;
    }
    if (best) links.push({ a: i, b: j, cross: true, move: best.move, dx: best.dx, dy: best.dy, cells });
  }

  // The easiest route: fewest crossings between heights first, then the smallest head moves, then
  // the fewest steps (Dijkstra over the links; levels are small).
  const cost = l => (l.cross ? 1000 + l.move * 10000 : 1);
  const dist = new Map(), prev = new Map(), done = new Set();
  if (ok) {
    dist.set(level.start, 0); prev.set(level.start, null);
    for (;;) {
      let at = -1;
      for (const [i, d] of dist) if (!done.has(i) && (at < 0 || d < dist.get(at))) at = i;
      if (at < 0) break;
      done.add(at);
      for (const l of links) {
        const other = l.a === at ? l.b : l.b === at ? l.a : -1;
        if (other < 0 || done.has(other)) continue;
        const d = dist.get(at) + cost(l);
        if (!dist.has(other) || d < dist.get(other)) { dist.set(other, d); prev.set(other, { from: at, link: l }); }
      }
    }
  }
  const reachable = [...done];
  const solvable = ok && done.has(level.goal);
  const solution = [];
  if (solvable) {
    for (let at = level.goal; prev.get(at); at = prev.get(at).from) {
      const { from, link } = prev.get(at);
      solution.unshift({ from, to: at, cross: link.cross, dx: link.dx, dy: link.dy, move: link.move });
    }
  }
  const freeAtStart = ok && findPath(blocks, level.start, level.goal, neutral) !== null;
  return { blocks, freeAtStart, links, reachable, solvable, solution, samples, step };
}

// Which islands the hero can reach from `from` with the head held at `eye`.
export function reachableAt(blocks, from, eye) {
  if (!blocks[from]) return [];
  return [from, ...blocks.filter(b => b.index !== from && findPath(blocks, from, b.index, eye)).map(b => b.index)];
}

// Pairs at different heights that touch at `eye`, with how well they line up (0 to 1).
export function crossLinksAt(blocks, eye) {
  const out = [];
  for (let i = 0; i < blocks.length; i++) for (let j = i + 1; j < blocks.length; j++) {
    if (blocks[i].layer === blocks[j].layer) continue;
    const q = alignment(blocks[i], blocks[j], eye);
    if (q >= 0) out.push({ a: i, b: j, quality: q });
  }
  return out;
}

// "right 2.1 cm and down 0.5 cm"
export function describeMove(dx, dy) {
  const part = (v, pos, neg) => (Math.abs(v) < 0.0005 ? '' : `${v > 0 ? pos : neg} ${(Math.abs(v) * 100).toFixed(1)} cm`);
  return [part(dx, 'right', 'left'), part(dy, 'up', 'down')].filter(Boolean).join(' and ') || 'no head move';
}
