# The Sightline hero, version 2: a young warrior with a loose anime look. Spiky hair, a headband
# with trailing tails, a sword across his back, a pauldron, bracers, satchel and a gold-trimmed
# red cloak. About 1 unit tall, feet at z = 0, facing +Y.
# The cloak hangs on three bone chains (cloak_L/C/R) and the headband tails on one (band); the
# game simulates those as cloth, so the "Run" and "Idle" actions only animate the body.
import sys, importlib, math
sys.path.insert(0, ROOT)
import sightline_lib as L
importlib.reload(L)
import bpy
from mathutils import Euler, Matrix, Vector

sc = L.scene()
col = L.fresh_collection(sc, "Hero")
for name in ("Run", "Idle"):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])

skin = L.material("skin", "#f6c7a0", rough=0.65)
hair = L.material("hair_dark", "#6e3d20", rough=0.65)
eye = L.material("eye", "#1d1b26", rough=0.3)
white = L.material("eye_shine", "#ffffff", rough=0.3)
tunic = L.material("tunic_blue", "#2e5c9a", rough=0.8)
cream = L.material("cream", "#f4efe4", rough=0.8)
pants = L.material("pants_slate", "#3c3f55", rough=0.85)
boots = L.material("boots", "#3a2618", rough=0.7)
leather = L.textured("t_leather", "leather.jpg", rough=0.7)
cloak = L.textured("t_cloak", "cloak.jpg", rough=0.8)
gold = L.material("gold", "#f2c14e", rough=0.3, metal=0.8)
steel = L.material("steel", "#c6cfd8", rough=0.28, metal=0.85)
uv = L.box_uv(3.0)

# ----- skeleton: (name, head, tail, parent) -----
BODY = [
    ("root", (0, 0, 0), (0, 0, 0.12), None),
    ("hips", (0, 0, 0.34), (0, 0, 0.42), "root"),
    ("spine", (0, 0, 0.42), (0, 0, 0.6), "hips"),
    ("head", (0, 0, 0.6), (0, 0, 0.96), "spine"),
    ("arm_L", (-0.17, 0, 0.58), (-0.17, 0, 0.34), "spine"),
    ("arm_R", (0.17, 0, 0.58), (0.17, 0, 0.34), "spine"),
    ("thigh_L", (-0.075, 0, 0.34), (-0.075, 0, 0.19), "hips"),
    ("shin_L", (-0.075, 0, 0.19), (-0.075, 0, 0.03), "thigh_L"),
    ("thigh_R", (0.075, 0, 0.34), (0.075, 0, 0.19), "hips"),
    ("shin_R", (0.075, 0, 0.19), (0.075, 0, 0.03), "thigh_R"),
]
CLOAK_ROWS, CLOAK_COLS, SEGS = 9, 7, 4
CHAINS = (("L", -1.0), ("C", 0.0), ("R", 1.0))


def cloak_point_tu(t, u, hem=0.0):
    w = 0.17 + 0.11 * t
    return (u * w, -0.135 - 0.04 * t + 0.07 * u * u * (1 - t) ** 2, 0.62 - 0.5 * t + hem)


BONES = list(BODY)
for side, u in CHAINS:
    joints = [cloak_point_tu(k / SEGS, u * 0.75) for k in range(SEGS + 1)]
    for k in range(SEGS):
        parent = "spine" if k == 0 else "cloak_%s_%d" % (side, k)
        BONES.append(("cloak_%s_%d" % (side, k + 1), joints[k], joints[k + 1], parent))
    end = joints[-1]
    BONES.append(("cloak_%s_tip" % side, end, (end[0], end[1] - 0.01, end[2] - 0.06), "cloak_%s_%d" % (side, SEGS)))
BAND = [(0, -0.19, 0.81), (0, -0.24, 0.76), (0, -0.29, 0.71), (0, -0.33, 0.66), (0, -0.35, 0.61)]
for k in range(3):
    BONES.append(("band_%d" % (k + 1), BAND[k], BAND[k + 1], "head" if k == 0 else "band_%d" % k))
BONES.append(("band_tip", BAND[3], BAND[4], "band_3"))

b = L.Builder()

# ----- legs and boots -----
for side, x in (("L", -0.075), ("R", 0.075)):
    b.box((x, 0.015, 0.045), (0.105, 0.15, 0.09), boots, group="shin_" + side, bevel=0.015)
    b.box((x, 0, 0.1), (0.115, 0.115, 0.035), leather, group="shin_" + side, bevel=0.008, uv=uv)
    b.box((x, 0, 0.155), (0.085, 0.085, 0.12), pants, group="shin_" + side)
    b.box((x, 0, 0.265), (0.1, 0.1, 0.15), pants, group="thigh_" + side, bevel=0.01)

# ----- belt, tabard, satchel -----
b.box((0, 0, 0.352), (0.255, 0.165, 0.05), leather, group="hips", bevel=0.01, uv=uv)
b.box((0, 0.085, 0.355), (0.045, 0.012, 0.035), gold, group="hips", bevel=0.005)
for y in (0.072, -0.072):
    b.box((0, y, 0.285), (0.13, 0.022, 0.13), tunic, group="hips", bevel=0.008)
b.box((0.14, 0.02, 0.315), (0.06, 0.1, 0.085), leather, group="hips", bevel=0.015, uv=uv)
b.box((0.172, 0.02, 0.335), (0.008, 0.09, 0.045), gold, group="hips")

# ----- torso, collar, chest strap -----
b.box((0, 0, 0.47), (0.26, 0.165, 0.22), tunic, group="spine", bevel=0.03)
b.box((0, 0.07, 0.585), (0.13, 0.045, 0.035), cream, group="spine", bevel=0.01)
b.box((0, 0, 0.605), (0.075, 0.075, 0.05), skin, group="spine")
strap = Matrix.Translation((0, 0.087, 0.47)) @ Euler((0, 0.75, 0)).to_matrix().to_4x4()
b.box((0, 0, 0), (0.035, 0.012, 0.34), leather, group="spine", matrix=strap, uv=uv)

# ----- sword across the back: scabbard from left hip to right shoulder, hilt above the shoulder -----
d = Vector((math.sin(0.55), 0, math.cos(0.55)))
mid = Vector((0.01, -0.105, 0.47))
rot = Euler((0, 0.55, 0)).to_matrix().to_4x4()
b.box((0, 0, 0), (0.05, 0.035, 0.46), leather, group="spine", matrix=Matrix.Translation(mid) @ rot, uv=uv)
b.box((0, 0, 0), (0.054, 0.039, 0.04), gold, group="spine", matrix=Matrix.Translation(mid - d * 0.21) @ rot)   # chape
top = mid + d * 0.23
b.box((0, 0, 0), (0.12, 0.032, 0.026), gold, group="spine", matrix=Matrix.Translation(top + d * 0.015) @ rot, bevel=0.006)
b.cone(tuple(top + d * 0.075), 0.019, 0.019, 0.1, 8, leather, group="spine", rot=(0, 0.55, 0), uv=uv)
b.ball(tuple(top + d * 0.135), 0.026, gold, group="spine", subdiv=1)

# ----- arms: sleeve, bracer, hand; a steel pauldron on the left shoulder -----
for side, x in (("L", -0.17), ("R", 0.17)):
    b.box((x, 0, 0.52), (0.075, 0.08, 0.12), tunic, group="arm_" + side, bevel=0.012)
    b.box((x, 0, 0.41), (0.085, 0.09, 0.09), leather, group="arm_" + side, bevel=0.012, uv=uv)
    b.box((x, 0, 0.443), (0.09, 0.095, 0.012), gold, group="arm_" + side)
    b.ball((x, 0.005, 0.345), 0.043, skin, group="arm_" + side, subdiv=1)
b.ball((-0.178, 0, 0.6), 0.088, steel, scale=(1.0, 1.15, 0.62), group="arm_L", subdiv=2)
b.ball((-0.178, 0, 0.585), 0.09, leather, scale=(1.02, 1.17, 0.3), group="arm_L", subdiv=1, uv=uv)
for y in (-0.05, 0.05):
    b.ball((-0.24, y, 0.6), 0.012, gold, group="arm_L", subdiv=1)

# ----- head: anime proportions, spiky hair, determined brows -----
b.ball((0, 0.01, 0.76), 0.175, skin, scale=(1, 0.95, 1.0), group="head", subdiv=3)
hc = Vector((0, -0.02, 0.8))
b.ball(tuple(hc + Vector((0, 0, 0.01))), 0.18, hair, scale=(1.07, 1.1, 0.86), group="head", subdiv=3)
# Swept back and out, so from above it reads as a shock of anime hair rather than a ball of spikes.
SPIKES = [(180, 40, 0.2), (150, 32, 0.19), (210, 32, 0.19), (125, 22, 0.16), (235, 22, 0.16),
          (165, 58, 0.15), (195, 58, 0.15), (95, 18, 0.12), (265, 18, 0.12), (20, 55, 0.11)]
for az, el, ln in SPIKES:
    a, e = math.radians(az), math.radians(el)
    dirv = Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))
    base = hc + dirv * 0.14
    rq = Vector((0, 0, 1)).rotation_difference(dirv).to_euler()
    b.cone(tuple(base + dirv * ln / 2), 0.06, 0.0, ln, 5, hair, group="head", rot=tuple(rq))
for x, tilt in ((-0.09, 0.5), (-0.03, 0.2), (0.04, -0.25), (0.1, -0.5)):         # bangs over the forehead
    b.cone((x, 0.13, 0.85), 0.05, 0.0, 0.11, 5, hair, group="head", rot=(math.pi - 0.5, tilt * 0.4, 0))
for x in (-0.066, 0.066):
    b.ball((x, 0.158, 0.736), 0.034, eye, scale=(0.72, 0.45, 1.3), group="head", subdiv=1)
    b.ball((x + (0.008 if x > 0 else -0.008), 0.172, 0.756), 0.01, white, group="head", subdiv=1)
    brow = Matrix.Translation((x, 0.164, 0.795)) @ Euler((0, 0.3 if x < 0 else -0.3, 0)).to_matrix().to_4x4()
    b.box((0, 0, 0), (0.055, 0.012, 0.013), hair, group="head", matrix=brow)

# ----- headband, knot and two trailing tails -----
b.cone((0, -0.005, 0.805), 0.187, 0.187, 0.04, 20, cream, group="head", cap=False)
b.ball((0, -0.19, 0.81), 0.03, cream, group="head", subdiv=1)


def band_weights(r, c):
    keys = ["head", "band_1", "band_2", "band_3"]
    return [(keys[min(r, 3)], 1.0)]


for xo, spread in ((-0.018, -0.012), (0.018, 0.016)):
    b.grid(4, 2, lambda r, c, xo=xo, spread=spread: (xo + spread * r + (c - 0.5) * 0.035,
                                                     BAND[r][1], BAND[r][2]),
           cream, band_weights)

# ----- cloak: a curved, tattered sheet on three bone chains, gold trim at the hem, a bunched hood -----


def cloak_point(r, c):
    t, u = r / (CLOAK_ROWS - 1), c / ((CLOAK_COLS - 1) / 2) - 1
    hem = 0.03 * (c % 2) if r == CLOAK_ROWS - 1 else 0.0
    return cloak_point_tu(t, u, hem)


def cloak_weights(r, c):
    if r == 0:
        return [("spine", 1.0)]
    t, u = r / (CLOAK_ROWS - 1), c / ((CLOAK_COLS - 1) / 2) - 1
    chain_w = {"L": max(0.0, -u), "C": 1 - abs(u), "R": max(0.0, u)}
    s = t * SEGS
    seg_w = {k: max(0.0, 1 - abs(s - (k - 0.5))) for k in range(1, SEGS + 1)}
    out = [("cloak_%s_%d" % (ch, k), cw * sw) for ch, cw in chain_w.items() for k, sw in seg_w.items() if cw * sw > 0]
    total = sum(w for _, w in out)
    return [(g, w / total) for g, w in out]


b.grid(CLOAK_ROWS, CLOAK_COLS, cloak_point, cloak, cloak_weights,
       mat_of=lambda r, c: gold if r == CLOAK_ROWS - 2 else cloak)
b.ball((0, -0.12, 0.63), 0.11, cloak, scale=(1.35, 0.75, 0.55), group="spine", subdiv=2, uv=uv)    # hood
b.ball((0, 0.088, 0.6), 0.022, gold, group="spine", subdiv=1)                                         # clasp
body = b.to_object("hero", col)

# ----- armature (needs edit mode for a moment) -----
arm = bpy.data.armatures.new("hero_rig")
rig = bpy.data.objects.new("hero_rig", arm)
col.objects.link(rig)
vl = sc.view_layers[0]
vl.objects.active = rig
win = bpy.context.window_manager.windows[0]
area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), win.screen.areas[0])
override = {"window": win, "screen": win.screen, "area": area, "scene": sc, "view_layer": vl,
            "active_object": rig, "object": rig, "edit_object": rig, "selected_objects": [rig]}
region = next((r for r in area.regions if r.type == "WINDOW"), None)
if region:
    override["region"] = region
bpy.ops.object.mode_set(override, mode="EDIT")
for name, head, tail, parent in BONES:
    eb = arm.edit_bones.new(name)
    eb.head, eb.tail, eb.roll = head, tail, 0.0
    if parent:
        eb.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(override, mode="OBJECT")
body.parent = rig
mod = body.modifiers.new("Armature", "ARMATURE")
mod.object = rig

# ----- body animation (the cloak and headband are left to the game's cloth simulation) -----
body_bones = [n for n, *_ in BODY]
pb = rig.pose.bones
for p in pb:
    p.rotation_mode = "QUATERNION"
rig.animation_data_create()


def key(frame, rot, lift):
    for n in body_bones:
        pb[n].rotation_quaternion = Euler(rot.get(n, (0, 0, 0))).to_quaternion()
        pb[n].keyframe_insert("rotation_quaternion", frame=frame, group=n)
    pb["hips"].location = (0, lift, 0)
    pb["hips"].keyframe_insert("location", frame=frame, group="hips")


def action(name, first, last, step, pose):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    for f in range(first, last + 1, step):
        rot, lift = pose((f - first) / (last - first) * 2 * math.pi)
        key(f, rot, lift)
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, first, act)
    rig.animation_data.action = None
    return act


def run_pose(p):
    s, c = math.sin(p), math.cos(p)
    return ({
        "thigh_L": (0.8 * s, 0, 0), "thigh_R": (-0.8 * s, 0, 0),
        "shin_L": (-(0.12 + 1.15 * max(0.0, c)), 0, 0), "shin_R": (-(0.12 + 1.15 * max(0.0, -c)), 0, 0),
        "arm_L": (-0.95 * s, 0, 0.12), "arm_R": (0.95 * s, 0, -0.12),
        "spine": (-0.24, 0, 0.08 * s), "head": (0.16, 0, -0.06 * s),
    }, 0.028 * abs(s))


def idle_pose(p):
    s = math.sin(p)
    return ({
        "spine": (0.025 * s, 0, 0), "head": (-0.03 * s, 0.03 * math.sin(p * 0.5), 0),
        "arm_L": (0.04 * s, 0, 0.1), "arm_R": (0.04 * s, 0, -0.1),
        "thigh_L": (0, 0, -0.04), "thigh_R": (0, 0, 0.04),
    }, 0.006 * s)


run = action("Run", 1, 17, 2, run_pose)
idle = action("Idle", 1, 49, 4, idle_pose)

# ----- preview renders: front, back and the game's top-down view -----
preview = L.fresh_collection(sc, "Preview")
hidden = [c for c in (bpy.data.collections.get(n) for n in ("Islands", "Ruins")) if c]
for c in hidden:
    c.hide_render = True
cam = L.preview_setup(sc, preview, (1.3, 2.2, 1.15), (0, 0, 0.5), lens=55, res=(560, 660))
tracks = rig.animation_data.nla_tracks
for t in tracks:
    t.mute = True
rig.animation_data.action = idle
sc.frame_set(1)
L.render(sc, "hero_front.png")
cam.location = (-1.4, -2.2, 1.3)
L.look_at(cam, (0, 0, 0.5))
rig.animation_data.action = run
sc.frame_set(5)
L.render(sc, "hero_back_run.png")
cam.location = (0.2, -0.7, 3.2)
L.look_at(cam, (0, 0, 0.4))
L.render(sc, "hero_top.png")
rig.animation_data.action = None
for t in tracks:
    t.mute = False
for c in hidden:
    c.hide_render = False
sc.frame_set(1)

L.export_glb(sc, [rig, body], "hero.glb", animations=True, apply=False)
print("hero verts:", len(body.data.vertices), "bones:", len(arm.bones))
