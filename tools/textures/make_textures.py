"""Paints Sightline's stylized textures: soft colour patches and simple painted marks,
tileable, in the clean bright look of modern Nintendo games. Run: python3 make_textures.py OUT_DIR
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
S = 256


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def noise(size, cells, seed):
    """Smooth tileable value noise in 0..1."""
    rng = np.random.default_rng(seed)
    grid = rng.random((cells, cells)).astype(np.float32)
    big = ndimage.zoom(np.tile(grid, (3, 3)), size / cells, order=3, mode="grid-wrap")
    return np.clip(big[size:2 * size, size:2 * size], 0, 1)


def fbm(size, base, seed, octaves=4):
    total, amp, norm = np.zeros((size, size), np.float32), 1.0, 0.0
    for o in range(octaves):
        total += amp * noise(size, base * 2 ** o, seed + o * 17)
        norm += amp
        amp *= 0.5
    return total / norm


def mix(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def wrap_draw(img, fn):
    """Draw marks so they wrap around the edges (keeps the texture tileable)."""
    for dx in (-S, 0, S):
        for dy in (-S, 0, S):
            fn(ImageDraw.Draw(img, "RGBA"), dx, dy)


def save(arr, name, quality=90):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=quality)
    print("wrote", name)


rng = np.random.default_rng(4)

# ---------- grass top: soft light/dark patches plus little painted blade ticks ----------
t = fbm(S, 3, 1) * 0.75 + fbm(S, 9, 2) * 0.25
t = np.clip((t - 0.35) * 1.8, 0, 1)
grass = mix(hexrgb("#3d8a32"), hexrgb("#5ca844"), t)   # a deep green, so haze shows on lower layers
img = Image.fromarray(grass.astype(np.uint8))
marks = []
for _ in range(520):
    x, y = rng.uniform(0, S, 2)
    ang = rng.uniform(-0.6, 0.6) - math.pi / 2
    ln = rng.uniform(4, 8)
    light = rng.random() < 0.55
    marks.append((x, y, ang, ln, light))


def blades(d, dx, dy):
    for x, y, ang, ln, light in marks:
        x2, y2 = x + dx + math.cos(ang) * ln, y + dy + math.sin(ang) * ln
        col = (130, 196, 88, 120) if light else (30, 92, 30, 110)
        d.line([(x + dx, y + dy), (x2, y2)], fill=col, width=2)


wrap_draw(img, blades)
img = img.filter(ImageFilter.GaussianBlur(0.6))
save(np.asarray(img).astype(np.float32), "grass_top.jpg")

# ---------- grass side (turf edge): bright at the top, deeper green below, with vertical strokes ----------
yy = np.linspace(0, 1, S)[:, None] * np.ones((1, S))
side = mix(hexrgb("#56a640"), hexrgb("#286626"), np.clip(yy * 1.1 + (fbm(S, 6, 5) - 0.5) * 0.3, 0, 1))
streak = noise(S, 32, 6)[0:1, :].repeat(S, 0)
side *= (0.92 + 0.12 * streak)[..., None]
save(side, "grass_side.jpg")

# ---------- dirt: warm layered bands, soft noise, pebbles ----------
yy = np.arange(S)[:, None] * np.ones((1, S))
wave = (np.sin((yy / S) * math.pi * 2 * 5 + fbm(S, 4, 8) * 4) * 0.5 + 0.5)
dirt = mix(hexrgb("#8a5a37"), hexrgb("#b27a4b"), np.clip(wave * 0.6 + fbm(S, 8, 9) * 0.5, 0, 1))
img = Image.fromarray(dirt.astype(np.uint8))
pebbles = [(rng.uniform(0, S), rng.uniform(0, S), rng.uniform(3, 7), rng.uniform(0.55, 0.85)) for _ in range(46)]


def draw_pebbles(d, dx, dy):
    for x, y, r, sq in pebbles:
        x, y = x + dx, y + dy
        d.ellipse([x - r, y - r * sq + 1.5, x + r, y + r * sq + 1.5], fill=(70, 42, 24, 110))   # shadow
        d.ellipse([x - r, y - r * sq, x + r, y + r * sq], fill=(198, 160, 118, 255))
        d.ellipse([x - r * 0.5, y - r * sq * 0.7, x + r * 0.2, y - r * sq * 0.1], fill=(226, 196, 156, 200))


wrap_draw(img, draw_pebbles)
save(np.asarray(img.filter(ImageFilter.GaussianBlur(0.5))).astype(np.float32), "dirt.jpg")


# ---------- rock: cool grey with soft facets and dark cracks (Voronoi edges) ----------
def voronoi(size, n, seed):
    r = np.random.default_rng(seed)
    pts = r.uniform(0, size, (n, 2))
    pts = np.concatenate([pts + [ox, oy] for ox in (-size, 0, size) for oy in (-size, 0, size)])
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx[..., None] - pts[:, 0]) ** 2 + (yy[..., None] - pts[:, 1]) ** 2)
    d.sort(axis=2)
    idx = np.argmin(np.sqrt((xx[..., None] - pts[:, 0]) ** 2 + (yy[..., None] - pts[:, 1]) ** 2), axis=2) % n
    return d[..., 0], d[..., 1], idx


d1, d2, cell = voronoi(S, 18, 11)
edge = np.clip((d2 - d1) / 6, 0, 1)
shade = (np.random.default_rng(12).random(18)[cell] * 0.35 + fbm(S, 6, 13) * 0.4)
rock = mix(hexrgb("#7c7b7c"), hexrgb("#b0afad"), np.clip(shade + 0.2, 0, 1))
rock *= (0.55 + 0.45 * edge)[..., None]
save(rock, "rock.jpg")

# ---------- ruin stone: pale warm blocks, mortar, chips and moss ----------
stone = np.zeros((S, S, 3), np.float32)
mortar = np.zeros((S, S), bool)
rows, blk = 4, S // 4
r2 = np.random.default_rng(21)
for row in range(rows):
    band = slice(row * blk, (row + 1) * blk)
    x = -int((blk // 2) * (row % 2))
    while x < S:
        w = int(r2.choice([blk - 10, blk, blk + 14, blk + 24]))
        tone = hexrgb("#d8cbb0") * r2.uniform(0.86, 1.04)
        cols = np.arange(x, x + w) % S
        stone[band][:, cols] = tone
        mortar[band, x % S:(x % S) + 3] = True             # the joint at this block's left edge
        x += w
mortar[np.arange(S) % blk < 3, :] = True                   # horizontal courses
grain = fbm(S, 10, 22)
stone *= (0.86 + 0.24 * grain)[..., None]
chips = np.clip((noise(S, 40, 25) - 0.8) * 6, 0, 1)
stone *= (1 - 0.18 * chips)[..., None]
stone[mortar] = hexrgb("#8f8371")
moss_mask = np.clip((fbm(S, 5, 23) - 0.52) * 5, 0, 1) * np.clip(1.2 - np.arange(S)[:, None] / S * 1.6, 0, 1)
stone = stone * (1 - moss_mask[..., None]) + mix(hexrgb("#3f8a35"), hexrgb("#5fae48"), fbm(S, 12, 24)) * moss_mask[..., None]
save(stone, "stone.jpg")

# ---------- cloak fabric: deep red with a soft weave and fold shading ----------
yy, xx = np.mgrid[0:S, 0:S]
weave = (np.sin(xx * math.pi / 2) * np.sin(yy * math.pi / 2)) * 0.5 + 0.5
folds = np.sin(xx / S * math.pi * 2 * 3 + fbm(S, 3, 31) * 2) * 0.5 + 0.5
cloth = mix(hexrgb("#8f1f22"), hexrgb("#c7382f"), np.clip(folds * 0.8 + fbm(S, 8, 32) * 0.3, 0, 1))
cloth *= (0.94 + 0.08 * weave)[..., None]
save(cloth, "cloak.jpg")

# ---------- leather: warm brown with grain ----------
leather = mix(hexrgb("#6b4428"), hexrgb("#8d5f38"), np.clip(fbm(S, 12, 41) * 1.1, 0, 1))
leather *= (0.9 + 0.15 * noise(S, 64, 42))[..., None]
save(leather, "leather.jpg")
