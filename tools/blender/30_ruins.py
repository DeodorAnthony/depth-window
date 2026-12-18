# Floating ruins and rubble for Sightline: scenery that hangs at many depths to sell the 3D.
# Sizes are in tiles (one island is 1 x 1). Pieces: rubble_a/b/c, pillar, pillar_short, arch, block.
import sys, importlib, math, random
import bpy
sys.path.insert(0, ROOT)
import sightline_lib as L
importlib.reload(L)
from mathutils import Matrix, Euler, Vector

sc = L.scene()
col = L.fresh_collection(sc, "Ruins")

stone = L.textured("t_stone", "stone.jpg", rough=0.85)
rock = L.textured("t_rock", "rock.jpg", rough=0.9)
grass = L.textured("t_grass_top", "grass_top.jpg", rough=0.9)
dirt = L.textured("t_dirt", "dirt.jpg", rough=0.95)
uv_stone = L.box_uv(1.6)
uv_rock = L.box_uv(2.2)


def rubble(name, seed, x, grassy):
    rnd = random.Random(seed)
    b = L.Builder()
    b.ball((0, 0, 0), 0.22, rock, scale=(1.2, 1.0, 0.8), subdiv=1, smooth=False, uv=uv_rock, jitter=0.05, rnd=rnd)
    for _ in range(2):
        b.ball((rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), rnd.uniform(-0.18, -0.08)), rnd.uniform(0.08, 0.12),
               rock, subdiv=1, smooth=False, uv=uv_rock, jitter=0.03, rnd=rnd)
    if grassy:
        b.box((0, 0, 0.16), (0.36, 0.3, 0.05), dirt, top_mat=grass, bevel=0.015, uv=uv_rock,
              top_uv=lambda co, n: (co.x + 0.5, co.y + 0.5))
    o = b.to_object(name, col)
    o.location.x = x
    return o


def pillar(name, x, height, broken_top, seed):
    """A fluted column on a square plinth, snapped off at the top."""
    rnd = random.Random(seed)
    b = L.Builder()
    b.box((0, 0, 0.05), (0.42, 0.42, 0.1), stone, bevel=0.02, uv=uv_stone)
    b.box((0, 0, 0.13), (0.36, 0.36, 0.06), stone, bevel=0.015, uv=uv_stone)
    faces, verts = b.cone((0, 0, 0.16 + height / 2), 0.15, 0.14, height, 10, stone, uv=uv_stone)
    if broken_top:                                       # jag the top ring of vertices
        top_z = max(v.co.z for v in verts)
        for v in verts:
            if v.co.z > top_z - 1e-4:
                v.co.z -= rnd.uniform(0.0, 0.12)
                v.co.x *= rnd.uniform(0.85, 1.0)
    else:
        b.box((0, 0, 0.16 + height + 0.04), (0.38, 0.38, 0.08), stone, bevel=0.02, uv=uv_stone)
    o = b.to_object(name, col)
    o.location.x = x
    return o


def arch(name, x):
    """A fallen archway fragment: one leg and half the curve, in cut stone blocks."""
    b = L.Builder()
    b.box((-0.45, 0, 0.3), (0.22, 0.24, 0.6), stone, bevel=0.02, uv=uv_stone)       # leg
    b.box((-0.45, 0, 0.03), (0.3, 0.3, 0.06), stone, bevel=0.015, uv=uv_stone)       # foot
    r, cx, cz = 0.45, 0.0, 0.6
    for k in range(4):                                                               # voussoirs, half the arch
        a0, a1 = math.pi - k * math.pi / 8, math.pi - (k + 1) * math.pi / 8
        am = (a0 + a1) / 2
        px, pz = cx + math.cos(am) * r, cz + math.sin(am) * r
        rot = Matrix.Translation((px, 0, pz)) @ Euler((0, -(am - math.pi / 2), 0)).to_matrix().to_4x4()
        b.box((0, 0, 0), (0.17, 0.24, 0.22), stone, bevel=0.015, matrix=rot, uv=uv_stone)
    o = b.to_object(name, col)
    o.location.x = x
    return o


def block(name, x, seed):
    rnd = random.Random(seed)
    b = L.Builder()
    b.box((0, 0, 0), (0.34, 0.34, 0.3), stone, bevel=0.03, uv=uv_stone)
    b.box((0.08, -0.04, 0.2), (0.16, 0.18, 0.1), stone, bevel=0.02, uv=L.box_uv(1.6, (0.3, 0.2, 0.1)))
    o = b.to_object(name, col)
    o.location.x = x
    o.rotation_euler = Euler((0, 0, rnd.uniform(0, 1)))
    return o


pieces = [
    rubble("rubble_a", 1, -3.0, False),
    rubble("rubble_b", 2, -2.2, True),
    rubble("rubble_c", 3, -1.4, False),
    pillar("pillar", -0.4, 0.9, True, 4),
    pillar("pillar_short", 0.5, 0.35, True, 5),
    arch("arch", 1.7, ),
    block("block", 2.8, 6),
]
for p in pieces:
    p.rotation_euler = (0, 0, 0)       # placed and turned in the game
L.export_glb(sc, pieces, "ruins.glb")

preview = L.fresh_collection(sc, "Preview")
L.preview_setup(sc, preview, (0.0, -6.5, 2.8), (0.0, 0.0, 0.35), lens=45, res=(1000, 480))
hidden = [c for c in (bpy.data.collections.get(n) for n in ("Islands", "Hero")) if c]
for c in hidden:
    c.hide_render = True               # just the ruins in this picture
L.render(sc, "ruins_preview.png")
for c in hidden:
    c.hide_render = False
for p in pieces:
    p.location.y = 3.0                 # step them back from the islands in the Blender view
print("ruins:", [(p.name, len(p.data.vertices)) for p in pieces])
