# Floating grass islands for Sightline: a 1 x 1 tile with its walkable top at z = 0.
# Three variants (island_a, island_b, island_c) so paths don't look copy-pasted.
import sys, importlib, math, random
sys.path.insert(0, ROOT)
import sightline_lib as L
importlib.reload(L)

sc = L.scene()
col = L.fresh_collection(sc, "Islands")

grass = L.material("grass", "#7ccf54", rough=0.9)
grass_side = L.material("grass_side", "#58a83e", rough=0.9)
dirt = L.material("dirt", "#9b6b43", rough=0.95)
dirt_dark = L.material("dirt_dark", "#7a5233", rough=0.95)
rock = L.material("rock", "#8c8378", rough=0.9)
rock_dark = L.material("rock_dark", "#6f675e", rough=0.9)
tuft = L.material("tuft", "#4fa634", rough=0.9)
petal = L.material("petal", "#ffffff", rough=0.7)
petal_pink = L.material("petal_pink", "#ff9ec4", rough=0.7)
pollen = L.material("pollen", "#ffcf3a", rough=0.7)
pebble = L.material("pebble", "#b3aa9c", rough=0.85)


def tuft_at(b, x, y, rnd, n=3):
    for i in range(n):
        a = rnd.uniform(0, math.tau)
        lean = rnd.uniform(0.15, 0.45)
        h = rnd.uniform(0.09, 0.15)
        b.cone((x + 0.025 * math.cos(a), y + 0.025 * math.sin(a), h / 2), 0.028, 0.0, h, 4, tuft,
               rot=(lean * math.cos(a + 1.57), lean * math.sin(a + 1.57), a))


def flower_at(b, x, y, color):
    b.box((x, y, 0.04), (0.016, 0.016, 0.08), tuft)                     # stem
    for k in range(5):                                                    # petals
        a = k * 2 * math.pi / 5
        b.ball((x + 0.032 * math.cos(a), y + 0.032 * math.sin(a), 0.085), 0.024, color,
               scale=(1, 1, 0.45), subdiv=1, smooth=False)
    b.ball((x, y, 0.09), 0.02, pollen, scale=(1, 1, 0.7), subdiv=1, smooth=False)


def island(name, seed, x_offset, decorate):
    rnd = random.Random(seed)
    b = L.Builder()
    # Grass cap: exactly the tile, with softened edges.
    b.box((0, 0, -0.065), (1.0, 1.0, 0.13), grass_side, top_mat=grass, bevel=0.035)
    # Little lips of turf hanging over the dirt.
    for side in range(4):
        for k in range(rnd.randint(2, 3)):
            along = rnd.uniform(-0.36, 0.36)
            w, drop = rnd.uniform(0.1, 0.2), rnd.uniform(0.05, 0.09)
            cx, cy = [(along, -0.475), (0.475, along), (along, 0.475), (-0.475, along)][side]
            size = (w, 0.06, drop) if side % 2 == 0 else (0.06, w, drop)
            b.box((cx, cy, -0.13 - drop / 2 + 0.01), size, grass_side)
    # Dirt body, slightly inset so the grass overhangs.
    b.box((0, 0, -0.245), (0.92, 0.92, 0.24), dirt, bevel=0.02)
    b.box((0, 0, -0.38), (0.8, 0.8, 0.06), dirt_dark)
    # Rocky underside tapering to a point, plus a smaller hanging rock.
    b.cone((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), -0.64), 0.05, 0.43, 0.5, 7, rock,
           rot=(0, 0, rnd.uniform(0, 6.28)), jitter=0.045, rnd=rnd)
    cx, cy = rnd.choice([(-0.25, -0.22), (0.24, -0.2), (0.22, 0.25), (-0.23, 0.24)])
    b.cone((cx, cy, -0.5), 0.02, 0.17, 0.26, 6, rock_dark, rot=(0, 0, rnd.uniform(0, 6.28)), jitter=0.03, rnd=rnd)
    decorate(b, rnd)
    obj = b.to_object(name, col)
    obj.location.x = x_offset          # spread out for the preview only; the game ignores it
    return obj


def deco_a(b, rnd):
    tuft_at(b, -0.32, 0.3, rnd)
    tuft_at(b, 0.34, -0.28, rnd, 2)
    flower_at(b, 0.3, 0.3, petal)


def deco_b(b, rnd):
    tuft_at(b, 0.33, 0.32, rnd)
    b.ball((-0.3, -0.3, 0.02), 0.075, pebble, scale=(1.2, 1, 0.6), subdiv=1, smooth=False)
    b.ball((-0.2, -0.35, 0.01), 0.04, pebble, scale=(1, 1, 0.6), subdiv=1, smooth=False)


def deco_c(b, rnd):
    tuft_at(b, -0.34, -0.3, rnd)
    tuft_at(b, 0.3, 0.34, rnd, 2)
    flower_at(b, -0.3, 0.32, petal_pink)
    flower_at(b, 0.34, -0.3, petal)


islands = [island("island_a", 11, -1.4, deco_a), island("island_b", 22, 0.0, deco_b), island("island_c", 33, 1.4, deco_c)]
L.export_glb(sc, islands, "islands.glb")

preview = L.fresh_collection(sc, "Preview")
L.preview_setup(sc, preview, (0.0, -4.4, 2.6), (0.0, 0.0, -0.3), lens=50)
L.render(sc, "islands_preview.png")
print("islands:", [(o.name, len(o.data.vertices)) for o in islands])
