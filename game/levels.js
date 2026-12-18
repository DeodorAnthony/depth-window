// Sightline level files: loading them, tidying and checking their shape, and packing one level
// into a short code for links. No DOM and no three.js, so the game, the editor and Node all use it.
//
// A level file is JSON:
//   { "name", "hint", "stuckHint", "notes", "start", "goal", "blocks": [[x, y, layer], ...] }
// x and y are in "screen tiles" from the centre of the screen (x right, y up; a tile is a sixth of
// the screen's width), as they appear from the comfortable starting view. layer is 0 (highest,
// nearest you), 1 or 2 (lowest). start and goal are indexes into blocks. notes are for designers
// and never shown in the game.

export const LAYERS = 3;
export const SCREEN_TILES = { w: 6, h: 6 * 932 / 430 };   // iPhone 15 Pro Max: 6 x 13 tiles

const text = (v, fallback = '') => (typeof v === 'string' ? v : fallback);
const round = v => Math.round(v * 1000) / 1000;

// A clean copy with every field present and numbers rounded.
export function normalizeLevel(raw = {}) {
  const blocks = Array.isArray(raw.blocks) ? raw.blocks : [];
  return {
    name: text(raw.name, 'Untitled'),
    hint: text(raw.hint),
    stuckHint: text(raw.stuckHint),
    notes: text(raw.notes),
    start: Number.isInteger(raw.start) ? raw.start : 0,
    goal: Number.isInteger(raw.goal) ? raw.goal : Math.max(0, blocks.length - 1),
    blocks: blocks.map(b => [round(+b[0] || 0), round(+b[1] || 0), Math.max(0, Math.min(LAYERS - 1, Math.round(+b[2] || 0)))]),
  };
}

// Problems that would stop a level working, or make it look wrong. Each is { level: 'error' |
// 'warning', text, blocks? }.
export function levelProblems(level) {
  const out = [], n = level.blocks.length;
  if (n < 2) out.push({ level: 'error', text: 'A level needs at least two islands.' });
  if (!(level.start >= 0 && level.start < n)) out.push({ level: 'error', text: 'Pick a start island.' });
  if (!(level.goal >= 0 && level.goal < n)) out.push({ level: 'error', text: 'Pick a goal island.' });
  if (n >= 2 && level.start === level.goal) out.push({ level: 'error', text: 'The start and the goal are the same island.' });
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const a = level.blocks[i], b = level.blocks[j];
    if (a[2] === b[2] && Math.abs(a[0] - b[0]) < 0.99 && Math.abs(a[1] - b[1]) < 0.99) {
      out.push({ level: 'error', text: `Islands ${i} and ${j} overlap on the same height.`, blocks: [i, j] });
    }
  }
  const W = SCREEN_TILES.w / 2, H = SCREEN_TILES.h / 2;
  level.blocks.forEach((b, i) => {
    if (Math.abs(b[0]) > W - 0.5 || Math.abs(b[1]) > H - 0.5) {
      out.push({ level: 'warning', text: `Island ${i} hangs off the edge of the screen.`, blocks: [i] });
    } else if (b[1] > H - 2.2 || b[1] < -H + 2) {
      out.push({ level: 'warning', text: `Island ${i} sits under the hint or the buttons.`, blocks: [i] });
    }
  });
  if (!level.hint.trim()) out.push({ level: 'warning', text: 'Add a hint: it shows at the top while the level is played.' });
  return out;
}

// Load the game's levels, in order, from levels/index.json. `read(url)` returns parsed JSON; the
// default uses fetch, and Node passes one that reads files.
export async function loadLevels(base = new URL('./levels/', import.meta.url), read = fetchJSON) {
  const index = await read(new URL('index.json', base));
  return Promise.all(index.levels.map(async file => ({ ...normalizeLevel(await read(new URL(file, base))), file })));
}

async function fetchJSON(url) {
  const res = await fetch(url, { cache: 'no-cache' });
  if (!res.ok) throw new Error(`Couldn't load ${url} (${res.status})`);
  return res.json();
}

// The JSON the level files are written in: one block per line, so diffs stay readable.
export function levelToJSON(level) {
  const l = normalizeLevel(level);
  const head = JSON.stringify({ name: l.name, hint: l.hint, stuckHint: l.stuckHint, notes: l.notes, start: l.start, goal: l.goal }, null, 2);
  const blocks = l.blocks.map(b => `    [${b.join(', ')}]`).join(',\n');
  return head.replace(/\n}$/, `,\n  "blocks": [\n${blocks}\n  ]\n}\n`);
}

// A level packed into URL-safe text, for "play this" and "share" links.
export function encodeLevel(level) {
  const bytes = new TextEncoder().encode(JSON.stringify(normalizeLevel(level)));
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function decodeLevel(code) {
  const bin = atob(code.replace(/-/g, '+').replace(/_/g, '/'));
  const bytes = Uint8Array.from(bin, c => c.charCodeAt(0));
  return normalizeLevel(JSON.parse(new TextDecoder().decode(bytes)));
}

export const slug = name => (name || 'level').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'level';
