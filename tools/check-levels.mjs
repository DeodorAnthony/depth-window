// Checks every Sightline level: run with `node tools/check-levels.mjs`.
// - The goal must NOT be reachable from the comfortable starting view (otherwise there's no puzzle).
// - It MUST be reachable using head moves within MAX_MOVE of the starting view.
// - Lists every cross-height connection and the head move it needs, to catch accidental shortcuts.
import { LEVELS, buildWorld, touching, findPath } from '../game/logic.js';

const SCREEN_W = 430 * 0.0254 / (460 / 3);   // iPhone 15 Pro Max width in meters
const TILE = SCREEN_W / 6;
const MAX_MOVE = 0.07;                       // 7 cm of head movement is comfortable
const STEP = 0.002;
let failed = false;

for (const [n, level] of LEVELS.entries()) {
  for (const neutral of [{ x: 0, y: 0, z: 0.32 }, { x: 0.01, y: 0.03, z: 0.28 }, { x: 0, y: -0.02, z: 0.4 }]) {
    const blocks = buildWorld(level, TILE, neutral);
    const label = `Level ${n + 1} "${level.name}" from eye (${neutral.x}, ${neutral.y}, ${neutral.z})`;

    if (findPath(blocks, level.start, level.goal, neutral)) {
      console.log(`FAIL ${label}: goal is reachable without moving your head`);
      failed = true;
    }

    // For every pair of blocks, the smallest head move that connects them (Infinity if none).
    const need = new Map();
    for (let dx = -MAX_MOVE; dx <= MAX_MOVE + 1e-9; dx += STEP) {
      for (let dy = -MAX_MOVE; dy <= MAX_MOVE + 1e-9; dy += STEP) {
        const move = Math.hypot(dx, dy);
        if (move > MAX_MOVE) continue;
        const eye = { x: neutral.x + dx, y: neutral.y + dy, z: neutral.z };
        for (const a of blocks) for (const b of blocks) {
          if (b.index <= a.index || !touching(a, b, eye)) continue;
          const key = `${a.index}-${b.index}`;
          if (!need.has(key) || need.get(key).move > move) need.set(key, { move, dx, dy });
        }
      }
    }

    // Is the goal reachable if each step can use its own head position?
    const seen = new Set([level.start]), queue = [level.start];
    while (queue.length) {
      const at = queue.shift();
      for (const key of need.keys()) {
        const [a, b] = key.split('-').map(Number);
        const other = a === at ? b : b === at ? a : -1;
        if (other >= 0 && !seen.has(other)) { seen.add(other); queue.push(other); }
      }
    }
    const ok = seen.has(level.goal);
    if (!ok) failed = true;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${label}: goal ${ok ? 'reachable' : 'NOT reachable'}`);

    if (neutral.y === 0) {
      for (const [key, v] of [...need].sort()) {
        const [a, b] = key.split('-').map(Number);
        if (blocks[a].layer === blocks[b].layer) continue;
        const dir = `${v.dx < -0.001 ? 'left ' : v.dx > 0.001 ? 'right ' : ''}${v.dy < -0.001 ? 'down' : v.dy > 0.001 ? 'up' : ''}`.trim() || 'none';
        console.log(`       blocks ${key} (layers ${blocks[a].layer}/${blocks[b].layer}) connect after ${(v.move * 100).toFixed(1)} cm (${dir})`);
      }
    }
  }
}
process.exit(failed ? 1 : 0);
