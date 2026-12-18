# Shared helpers for the Sightline asset scripts (Blender 2.92+, Python 3.7).
# Builds low-poly meshes with bmesh, so nothing depends on the viewport or edit mode.
import bpy, bmesh, math, os, random
from mathutils import Matrix, Vector, Euler

ROOT = os.path.join(os.path.expanduser("~"), "3D Objects", "sightline")
OUT = os.path.join(ROOT, "outbox")


def srgb(hexstr, alpha=1.0):
    """'#rrggbb' to a linear RGBA tuple, which is what Blender colour inputs expect."""
    h = hexstr.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (alpha,)


def material(name, hexcolor, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb(hexcolor)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular"].default_value = 0.2
    m.diffuse_color = srgb(hexcolor)
    m.use_backface_culling = False
    return m


def scene():
    """The 'Sightline' scene, shown in every Blender window."""
    sc = bpy.data.scenes.get("Sightline") or bpy.data.scenes.new("Sightline")
    for w in bpy.context.window_manager.windows:
        w.scene = sc
    sc.render.fps = 24
    return sc


def fresh_collection(sc, name):
    """A collection in the scene, emptied of anything a previous run made."""
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in sc.collection.children.keys():
        sc.collection.children.link(col)
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            for store in (bpy.data.meshes, bpy.data.armatures, bpy.data.cameras, bpy.data.lights):
                if data.name in store and store[data.name] == data:
                    store.remove(data)
                    break
    return col


def _create(fn, bm, size_kw, **kw):
    """bmesh primitives renamed diameter -> radius in Blender 3.0; accept either."""
    try:
        return fn(bm, **{k.replace("SIZE", size_kw[0]): v for k, v in kw.items()})
    except TypeError:
        return fn(bm, **{k.replace("SIZE", size_kw[1]): v for k, v in kw.items()})


class Builder:
    """Collects parts into one bmesh, with a material and a bone weight per part."""

    def __init__(self):
        self.bm = bmesh.new()
        self.deform = self.bm.verts.layers.deform.verify()
        self.mats, self.groups = [], []

    def _index(self, items, item):
        if item not in items:
            items.append(item)
        return items.index(item)

    def _finish(self, before_faces, mat, top_mat=None, group=None, smooth=False, weights=None):
        new_faces = [f for f in self.bm.faces if f not in before_faces]
        verts = {v for f in new_faces for v in f.verts}
        for f in new_faces:
            f.normal_update()
            use = top_mat if (top_mat is not None and f.normal.z > 0.5) else mat
            f.material_index = self._index(self.mats, use)
            f.smooth = smooth
        if group or weights:
            for v in verts:
                pairs = weights(v.co) if weights else [(group, 1.0)]
                for g, w in pairs:
                    if w > 0:
                        v[self.deform][self._index(self.groups, g)] = w
        return new_faces, list(verts)

    def box(self, center, size, mat, top_mat=None, group=None, bevel=0.0, matrix=None):
        before = set(self.bm.faces)
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        if matrix is not None:
            m = matrix @ m
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        if bevel > 0:
            edges = list({e for v in res["verts"] for e in v.link_edges})
            for extra in ({"affect": "EDGES"}, {"vertex_only": False}):
                try:
                    bmesh.ops.bevel(self.bm, geom=edges + res["verts"], offset=bevel, offset_type="OFFSET",
                                    segments=1, profile=0.5, **extra)
                    break
                except Exception:
                    continue
        return self._finish(before, mat, top_mat, group)

    def cone(self, center, r_bottom, r_top, depth, segments, mat, group=None, rot=(0, 0, 0), jitter=0.0, rnd=None):
        before = set(self.bm.faces)
        m = Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
        _create(bmesh.ops.create_cone, self.bm, ("radius", "diameter"), cap_ends=True, cap_tris=False,
                segments=segments, SIZE1=r_bottom, SIZE2=r_top, depth=depth, matrix=m)
        faces, verts = self._finish(before, mat, group=group)
        if jitter and rnd:
            for v in verts:
                v.co += Vector((rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter) * 0.5))
        return faces, verts

    def ball(self, center, radius, mat, scale=(1, 1, 1), group=None, subdiv=2, smooth=True, rot=(0, 0, 0)):
        before = set(self.bm.faces)
        m = (Matrix.Translation(Vector(center)) @ Euler(rot).to_matrix().to_4x4()
             @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0)))
        _create(bmesh.ops.create_icosphere, self.bm, ("radius", "diameter"), subdivisions=subdiv, SIZE=radius, matrix=m)
        return self._finish(before, mat, group=group, smooth=smooth)

    def grid(self, rows, cols, point, mat, weights):
        """A sheet of quads; point(r, c) gives each vertex position (used for the cape)."""
        before = set(self.bm.faces)
        vs = [[self.bm.verts.new(point(r, c)) for c in range(cols)] for r in range(rows)]
        for r in range(rows - 1):
            for c in range(cols - 1):
                self.bm.faces.new((vs[r][c], vs[r][c + 1], vs[r + 1][c + 1], vs[r + 1][c]))
        return self._finish(before, mat, weights=weights, smooth=True)

    def to_object(self, name, col):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        mesh = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        for g in self.groups:
            obj.vertex_groups.new(name=g)
        return obj


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def preview_setup(sc, col, cam_pos, target, lens=50, res=(900, 520)):
    """Camera, sun and sky for a quick preview render."""
    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    col.objects.link(cam)
    cam.location = cam_pos
    cam.data.lens = lens
    look_at(cam, target)
    sun = bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN"))
    col.objects.link(sun)
    sun.data.energy = 3.5
    sun.rotation_euler = Euler((math.radians(40), math.radians(15), math.radians(30)))
    sc.camera = cam
    if sc.world is None:
        sc.world = bpy.data.worlds.new("SightlineSky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = srgb("#8ccbf2")
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    try:
        sc.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    return cam


def render(sc, filename):
    sc.render.filepath = os.path.join(OUT, filename)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("rendered", sc.render.filepath)


def export_glb(sc, objects, filename, animations=False, apply=True):
    """Export just these objects as a .glb into the outbox."""
    view_layer = sc.view_layers[0]
    for o in view_layer.objects:
        o.select_set(False, view_layer=view_layer)
    for o in objects:
        o.select_set(True, view_layer=view_layer)
    view_layer.objects.active = objects[0]
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=apply,
                              export_yup=True, export_animations=animations, export_nla_strips=animations,
                              export_skins=True, export_cameras=False, export_lights=False)
    print("exported", path, os.path.getsize(path), "bytes")
