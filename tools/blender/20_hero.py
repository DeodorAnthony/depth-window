# The Sightline hero: a small young man in a red cape. About 1 unit tall, feet at z = 0,
# facing +Y. Rigged with a simple skeleton and two looping actions, "Run" and "Idle".
import sys, importlib, math
sys.path.insert(0, ROOT)
import sightline_lib as L
importlib.reload(L)
import bpy
from mathutils import Euler

sc = L.scene()
col = L.fresh_collection(sc, "Hero")
for name in ("Run", "Idle"):
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])

skin = L.material("skin", "#f2c39b", rough=0.7)
hair = L.material("hair", "#5a341d", rough=0.8)
eye = L.material("eye", "#1d1b26", rough=0.4)
blush = L.material("blush", "#f29a8e", rough=0.8)
tunic = L.material("tunic", "#3e6fb8", rough=0.8)
belt = L.material("belt", "#5b3a21", rough=0.7)
pants = L.material("pants", "#6b5340", rough=0.85)
boots = L.material("boots", "#3a2618", rough=0.7)
cape = L.material("cape", "#d8322a", rough=0.75)
gold = L.material("gold", "#f2c14e", rough=0.35, metal=0.6)

# ----- skeleton: (name, head, tail, parent) -----
BONES = [
    ("root", (0, 0, 0), (0, 0, 0.12), None),
    ("hips", (0, 0, 0.34), (0, 0, 0.42), "root"),
    ("spine", (0, 0, 0.42), (0, 0, 0.6), "hips"),
    ("head", (0, 0, 0.6), (0, 0, 0.95), "spine"),
    ("arm.L", (-0.17, 0, 0.58), (-0.17, 0, 0.34), "spine"),
    ("arm.R", (0.17, 0, 0.58), (0.17, 0, 0.34), "spine"),
    ("thigh.L", (-0.075, 0, 0.34), (-0.075, 0, 0.19), "hips"),
    ("shin.L", (-0.075, 0, 0.19), (-0.075, 0, 0.03), "thigh.L"),
    ("thigh.R", (0.075, 0, 0.34), (0.075, 0, 0.19), "hips"),
    ("shin.R", (0.075, 0, 0.19), (0.075, 0, 0.03), "thigh.R"),
    ("cape_1", (0, -0.1, 0.6), (0, -0.11, 0.47), "spine"),
    ("cape_2", (0, -0.11, 0.47), (0, -0.12, 0.34), "cape_1"),
    ("cape_3", (0, -0.12, 0.34), (0, -0.13, 0.16), "cape_2"),
]

# ----- body, each part bound to one bone -----
b = L.Builder()
for side, x in (("L", -0.075), ("R", 0.075)):
    b.box((x, 0.015, 0.035), (0.1, 0.14, 0.07), boots, group="shin." + side, bevel=0.012)
    b.box((x, 0, 0.13), (0.085, 0.085, 0.13), pants, group="shin." + side)
    b.box((x, 0, 0.265), (0.095, 0.095, 0.16), pants, group="thigh." + side)
for side, x in (("L", -0.17), ("R", 0.17)):
    b.box((x, 0, 0.47), (0.07, 0.075, 0.21), tunic, group="arm." + side, bevel=0.01)
    b.ball((x, 0.005, 0.35), 0.042, skin, group="arm." + side, subdiv=1)
b.box((0, 0, 0.355), (0.245, 0.155, 0.055), belt, group="hips")
b.box((0, 0, 0.47), (0.26, 0.16, 0.22), tunic, group="spine", bevel=0.025)
b.box((0, 0.081, 0.36), (0.05, 0.01, 0.04), gold, group="hips")                  # buckle
b.box((0, 0, 0.6), (0.075, 0.075, 0.05), skin, group="spine")                    # neck
b.box((0, -0.005, 0.595), (0.23, 0.175, 0.035), cape, group="spine", bevel=0.01)  # collar
b.ball((0, 0.088, 0.592), 0.02, gold, group="spine", subdiv=1)                   # clasp
# head: a big round head reads well from above
b.ball((0, 0.01, 0.755), 0.17, skin, scale=(1, 0.95, 1.0), group="head", subdiv=3)
b.ball((0, -0.02, 0.81), 0.176, hair, scale=(1.06, 1.06, 0.82), group="head", subdiv=3)
for x, tilt in ((-0.08, 0.5), (-0.02, 0.2), (0.05, -0.3), (0.1, -0.55)):           # fringe
    b.cone((x, 0.125, 0.85), 0.045, 0.0, 0.1, 5, hair, group="head", rot=(math.pi - 0.45, tilt * 0.4, 0))
b.cone((0.02, -0.03, 0.96), 0.05, 0.0, 0.12, 5, hair, group="head", rot=(-0.5, 0.35, 0))   # cowlick
for x in (-0.062, 0.062):
    b.ball((x, 0.158, 0.735), 0.024, eye, scale=(0.8, 0.5, 1.25), group="head", subdiv=1)
    b.ball((x * 1.6, 0.135, 0.69), 0.024, blush, scale=(1, 0.4, 0.7), group="head", subdiv=1)

# ----- cape: a curved sheet that flares out, weighted down a three-bone chain -----
ROWS, COLS, TOP, BOTTOM = 6, 5, 0.6, 0.16


def cape_point(r, c):
    t, u = r / (ROWS - 1), (c / (COLS - 1)) * 2 - 1
    half = 0.13 + 0.08 * t
    return (u * half, -0.092 - 0.025 * t - 0.035 * (1 - u * u), TOP - (TOP - BOTTOM) * t)


def cape_weights(co):
    t = max(0.0, min(1.0, (TOP - co.z) / (TOP - BOTTOM)))
    keys = [(0.0, "spine"), (0.2, "cape_1"), (0.6, "cape_2"), (1.0, "cape_3")]
    for (t0, g0), (t1, g1) in zip(keys, keys[1:]):
        if t <= t1 + 1e-6:
            k = (t - t0) / (t1 - t0)
            return [(g0, 1 - k), (g1, k)]
    return [("cape_3", 1.0)]


b.grid(ROWS, COLS, cape_point, cape, cape_weights)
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

# ----- animation -----
names = [n for n, *_ in BONES]
pb = rig.pose.bones
for p in pb:
    p.rotation_mode = "QUATERNION"
rig.animation_data_create()


def key(frame, rot, lift):
    for n in names:
        pb[n].rotation_quaternion = Euler(rot.get(n, (0, 0, 0))).to_quaternion()
        pb[n].keyframe_insert("rotation_quaternion", frame=frame, group=n)
    pb["hips"].location = (0, lift, 0)          # this bone's local Y points up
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
        "thigh.L": (0.75 * s, 0, 0), "thigh.R": (-0.75 * s, 0, 0),
        "shin.L": (-(0.1 + 1.1 * max(0.0, c)), 0, 0), "shin.R": (-(0.1 + 1.1 * max(0.0, -c)), 0, 0),
        "arm.L": (-0.85 * s, 0, 0.15), "arm.R": (0.85 * s, 0, -0.15),
        "spine": (-0.18, 0, 0.06 * s), "head": (0.12, 0, -0.05 * s),
        "cape_1": (-(0.55 + 0.08 * math.sin(2 * p)), 0, 0),
        "cape_2": (-(0.2 + 0.15 * math.sin(2 * p - 0.9)), 0, 0),
        "cape_3": (-(0.15 + 0.2 * math.sin(2 * p - 1.8)), 0, 0),
    }, 0.025 * abs(s))


def idle_pose(p):
    s = math.sin(p)
    return ({
        "spine": (0.03 * s, 0, 0), "head": (-0.03 * s, 0, 0),
        "arm.L": (0.05 * s, 0, 0.08), "arm.R": (0.05 * s, 0, -0.08),
        "cape_1": (-0.08 - 0.04 * s, 0, 0),
        "cape_2": (-0.05 - 0.05 * math.sin(p - 0.8), 0, 0),
        "cape_3": (-0.04 - 0.06 * math.sin(p - 1.6), 0, 0),
    }, 0.006 * s)


run = action("Run", 1, 17, 2, run_pose)     # 16 frames at 24 fps: about 2/3 of a second per stride
idle = action("Idle", 1, 49, 4, idle_pose)  # a slow two-second breathe

# ----- preview renders: a few run frames from the side, and the game's top-down view -----
preview = L.fresh_collection(sc, "Preview")
cam = L.preview_setup(sc, preview, (1.5, 2.1, 1.25), (0, 0, 0.47), lens=55, res=(520, 620))
tracks = rig.animation_data.nla_tracks
for t in tracks:
    t.mute = True
rig.animation_data.action = run
for f in (1, 5, 9, 13):
    sc.frame_set(f)
    L.render(sc, "hero_run_%02d.png" % f)
cam.location = (0.25, -0.9, 3.2)
L.look_at(cam, (0, 0, 0.35))
sc.frame_set(5)
L.render(sc, "hero_top.png")
rig.animation_data.action = None
for t in tracks:
    t.mute = False
sc.frame_set(1)

L.export_glb(sc, [rig, body], "hero.glb", animations=True, apply=False)
print("hero verts:", len(body.data.vertices), "bones:", len(arm.bones))
