# Floating grass islands for Sightline, version 2: painted textures, turf lips, hanging vines.
# A 1 x 1 tile with its walkable top at z = 0. Three variants: island_a, island_b, island_c.
import sys, importlib, math, random
sys.path.insert(0, ROOT)
import sightline_lib as L
importlib.reload(L)

sc = L.scene()
col = L.fresh_collection(sc, "Islands")

grass = L.textured("t_grass_top", "grass_top.jpg", rough=0.9)
turf = L.textured("t_grass_side", "grass_side.jpg", rough=0.9)
dirt = L.textured("t_dirt", "dirt.jpg", rough=0.95)
rock = L.textured("t_rock", "rock.jpg", rough=0.9)
vine = L.material("vine", "#3f8f35", rough=0.8)
leaf = L.material("leaf", "#62b844", rough=0.8)
tuft = L.material("tuft", "#4fa634", rough=0.9)
petal = L.material("petal", "#ffffff", rough=0.7)
petal_pink = L.material("petal_pink", "#ff9ec4", rough=0.7)
pollen = L.material("pollen", "#ffcf3a", rough=0.7)

CAP = 0.13
top_uv = lambda co, n: (co.x + 0.5, co.y + 0.5)                       # one grass painting per tile top


def turf_uv(co, n):                                                    # bright edge at the top of the cap
    u = co.y if abs(n.x) > abs(n.y) else co.x
    return (u + 0.5, 1.0 + co.z / (CAP + 0.06))


def tuft_at(b, x, y, rnd, n=3):
    for i in range(n):
        a = rnd.uniform(0, math.tau)
        lean = rnd.uniform(0.15, 0.45)
        h = rnd.uniform(0.09, 0.15)
        b.cone((x + 0.025 * math.cos(a), y + 0.025 * math.sin(a), h / 2), 0.028, 0.0, h, 4, tuft,
               rot=(lean * math.cos(a + 1.57), lean * math.sin(a + 1.57), a))


def flower_at(b, x, y, color):
    b.box((x, y, 0.04), (0.016, 0.016, 0.08), tuft)
    for k in range(5):
        a = k * 2 * math.pi / 5
        b.ball((x + 0.032 * math.cos(a), y + 0.032 * math.sin(a), 0.085), 0.024, color,
               scale=(1, 1, 0.45), subdiv=1, smooth=False)
    b.ball((x, y, 0.09), 0.02, pollen, scale=(1, 1, 0.7), subdiv=1, smooth=False)


def vine_at(b, x, y, length, rnd):
    """A vine hanging off the island's edge, with a few leaves."""
    segs = 4
    for i in range(segs):
        z = -CAP - (i + 0.5) * length / segs
        sway = math.sin(i * 1.3 + x * 5) * 0.015
        b.box((x + sway, y, z), (0.022, 0.022, length / segs + 0.01), vine)
        if i % 2 == 0:
            side = 1 if i % 4 == 0 else -1
            b.ball((x + sway + side * 0.03, y, z), 0.03, leaf, scale=(1.3, 0.5, 0.8), subdiv=1, smooth=False)


def island(name, seed, x_offset, decorate):
    rnd = random.Random(seed)
    b = L.Builder()
    # Grass cap: exactly the tile, with softened edges.
    b.box((0, 0, -CAP / 2), (1.0, 1.0, CAP), turf, top_mat=grass, bevel=0.035, uv=turf_uv, top_uv=top_uv)
    # Little lips of turf hanging over the dirt.
    for side in range(4):
        for k in range(rnd.randint(2, 4)):
            along = rnd.uniform(-0.38, 0.38)
            w, drop = rnd.uniform(0.08, 0.2), rnd.uniform(0.04, 0.1)
            cx, cy = [(along, -0.48), (0.48, along), (along, 0.48), (-0.48, along)][side]
            size = (w, 0.05, drop) if side % 2 == 0 else (0.05, w, drop)
            b.box((cx, cy, -CAP - drop / 2 + 0.015), size, turf, bevel=0.012, uv=turf_uv)
    # Dirt body, slightly inset so the grass overhangs, then a lip of darker earth.
    b.box((0, 0, -0.25), (0.92, 0.92, 0.24), dirt, bevel=0.025, uv=L.box_uv(1.1))
    b.box((0, 0, -0.39), (0.8, 0.8, 0.06), dirt, bevel=0.015, uv=L.box_uv(1.1, (0.3, 0.1, 0.4)))
    # Rocky underside tapering to a point, plus a couple of smaller hanging rocks.
    b.cone((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), -0.66), 0.05, 0.44, 0.52, 8, rock,
           rot=(0, 0, rnd.uniform(0, 6.28)), jitter=0.05, rnd=rnd, uv=L.box_uv(1.6))
    for cx, cy in rnd.sample([(-0.26, -0.22), (0.25, -0.2), (0.22, 0.26), (-0.23, 0.25)], 2):
        b.cone((cx, cy, -0.5), 0.02, 0.16, rnd.uniform(0.2, 0.3), 6, rock, rot=(0, 0, rnd.uniform(0, 6.28)),
               jitter=0.03, rnd=rnd, uv=L.box_uv(1.6, (0.5, 0.5, 0.2)))
    # A vine or two off the edge.
    for _ in range(rnd.randint(1, 2)):
        side = rnd.randint(0, 3)
        along = rnd.uniform(-0.3, 0.3)
        x, y = [(along, -0.47), (0.47, along), (along, 0.47), (-0.47, along)][side]
        vine_at(b, x, y, rnd.uniform(0.25, 0.45), rnd)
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
    b.ball((-0.3, -0.3, 0.02), 0.075, rock, scale=(1.2, 1, 0.6), subdiv=1, smooth=False, uv=L.box_uv(2.0))
    b.ball((-0.2, -0.35, 0.01), 0.04, rock, scale=(1, 1, 0.6), subdiv=1, smooth=False, uv=L.box_uv(2.0))


def deco_c(b, rnd):
    tuft_at(b, -0.34, -0.3, rnd)
    tuft_at(b, 0.3, 0.34, rnd, 2)
    flower_at(b, -0.3, 0.32, petal_pink)
    flower_at(b, 0.34, -0.3, petal)


islands = [island("island_a", 11, -1.4, deco_a), island("island_b", 22, 0.0, deco_b), island("island_c", 33, 1.4, deco_c)]
L.export_glb(sc, islands, "islands.glb")

preview = L.fresh_collection(sc, "Preview")
L.preview_setup(sc, preview, (0.0, -4.4, 2.4), (0.0, 0.0, -0.35), lens=50)
L.render(sc, "islands_preview.png")
print("islands:", [(o.name, len(o.data.vertices)) for o in islands])
