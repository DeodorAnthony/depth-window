// Checks every Sightline level in game/levels: run with `node tools/check-levels.mjs`.
// - The level file must make sense (islands not overlapping, start and goal set, on screen).
// - The goal must NOT be reachable from the comfortable starting view (otherwise there's no puzzle).
// - It MUST be reachable using head moves within 7 cm of the starting view, from a few different
//   starting positions (people hold their phones differently).
// - Lists every cross-height connection and the head move it needs, to catch accidental shortcuts.
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { loadLevels, levelProblems } from '../game/levels.js';
import { analyse, describeMove, NEUTRAL } from '../game/solve.js';

const read = async url => JSON.parse(await readFile(fileURLToPath(url), 'utf8'));
const levels = await loadLevels(new URL('../game/levels/', import.meta.url), read);
let failed = false;

for (const [n, level] of levels.entries()) {
  const title = `Level ${n + 1} "${level.name}" (${level.file})`;
  for (const p of levelProblems(level)) {
    console.log(`${p.level === 'error' ? 'FAIL' : 'warn'} ${title}: ${p.text}`);
    if (p.level === 'error') failed = true;
  }
  for (const neutral of [NEUTRAL, { x: 0.01, y: 0.03, z: 0.28 }, { x: 0, y: -0.02, z: 0.4 }]) {
    const label = `${title} from eye (${neutral.x}, ${neutral.y}, ${neutral.z})`;
    const r = analyse(level, { neutral, step: 0.002 });
    if (r.freeAtStart) { console.log(`FAIL ${label}: goal is reachable without moving your head`); failed = true; }
    if (!r.solvable) failed = true;
    console.log(`${r.solvable ? 'ok  ' : 'FAIL'} ${label}: goal ${r.solvable ? `reachable in ${r.solution.filter(s => s.cross).length} crossings` : 'NOT reachable'}`);
    if (neutral === NEUTRAL) {
      for (const l of r.links.filter(l => l.cross)) {
        console.log(`       islands ${l.a}-${l.b} (heights ${r.blocks[l.a].layer}/${r.blocks[l.b].layer}) connect after ${(l.move * 100).toFixed(1)} cm (${describeMove(l.dx, l.dy)})`);
      }
    }
  }
}
process.exit(failed ? 1 : 0);
