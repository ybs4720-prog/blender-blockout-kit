"""Blender helpers: build parts from primitives, check them, render 4 review views, export GLB.

Run inside Blender (tested headless with 5.0.1):
    blender --background --python your_build_script.py

Conventions: metres, floor at z = 0, character faces -Y, one flat-colour material per part.
"""
import json, math
import bpy
from mathutils import Vector
from . import ground

PARTS = []      # every character mesh created through the helpers below
_MATS = {}


def reset_scene():
    """Start from an empty scene so the build script can be re-run."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()
    _MATS.clear()
    return bpy.context.scene


def mat(name, rgb, rough=0.8):
    """Flat-colour material (created once per name)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    _MATS[name] = m
    return m


def _finish(o, name, material, smooth=True):
    o.name = name
    o.data.materials.append(material)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    PARTS.append(o)
    return o


def sphere(name, loc, scale, material, seg=24, rings=12):
    """Ellipsoid. `scale` is a radius or an (x, y, z) radius triple."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o = bpy.context.object
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    return _finish(o, name, material)


def limb(name, a, b, r1, r2, material, flat=(1, 1), verts=16):
    """Tapered cylinder from point a to point b. r1 = radius at a, r2 = radius at b.
    `flat` scales the cross-section (x, y) to make it oval."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=d.length,
                                    location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.scale = (flat[0], flat[1], 1)
    return _finish(o, name, material)


def box(name, loc, size, material):
    """Axis-aligned box. `size` is the full (x, y, z) size."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    return _finish(o, name, material, smooth=False)


def tube(name, points, radius, material, resolution=8):
    """Round tube through (co, radius_factor) points: long hair, tails, cables."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    cu.resolution_u = resolution
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, (co, r) in zip(sp.bezier_points, points):
        bp.co = co
        bp.radius = r
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return _finish(bpy.context.object, name, material)


def apply_all(parts=None):
    """Apply modifiers, rotation and scale so the check and the export see final geometry."""
    parts = PARTS if parts is None else parts
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()


def world_bbox(o):
    cs = [o.matrix_world @ v.co for v in o.data.vertices]
    return (tuple(min(c[i] for c in cs) for i in range(3)),
            tuple(max(c[i] for c in cs) for i in range(3)))


def ground_check(parts=None, feet_prefixes=("foot",), out_path=None, tol=ground.TOL, pad=ground.PAD):
    """Run blockout_kit.ground.check on the parts; optionally write the report as JSON."""
    parts = PARTS if parts is None else parts
    report = ground.check({o.name: world_bbox(o) for o in parts}, feet_prefixes, tol, pad)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
    print("GROUND_CHECK", json.dumps(report))
    return report


def export_glb(path, parts=None):
    """Export only the character parts (no floor, lights or camera)."""
    parts = PARTS if parts is None else parts
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True)


VIEWS = {  # name: camera offset direction from the target
    "front": (0, -1, 0),
    "side": (1, 0, 0),
    "top": (0, -0.0002, 1),
    "diag": (0.6, -0.72, 0.4),
}


def render_views(out_dir, parts=None, res=(800, 1000), prefix="render_"):
    """Render front / side / top / diagonal with an orthographic camera.

    Neutral review setup: EEVEE, two white sun lights, grey world, slightly darker
    floor plane, Standard view transform (so flat colours are not tone-mapped).
    The camera is framed from the bounding box of the parts. Returns the file paths.
    """
    import os
    parts = PARTS if parts is None else parts
    scene = bpy.context.scene
    boxes = [world_bbox(o) for o in parts]
    lo = Vector([min(b[0][i] for b in boxes) for i in range(3)])
    hi = Vector([max(b[1][i] for b in boxes) for i in range(3)])
    size, target = hi - lo, (lo + hi) / 2

    bpy.ops.mesh.primitive_plane_add(size=max(size) * 5, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = "review_floor"
    floor.data.materials.append(mat("review_floor", (0.32, 0.32, 0.32), 1.0))

    world = bpy.data.worlds.new("review_world")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    bg.inputs[1].default_value = 0.8

    for name, rot, energy in (("review_key", (50, 0, -35), 2.2), ("review_fill", (60, 0, 140), 1.0)):
        l = bpy.data.lights.new(name, "SUN")
        l.energy, l.color, l.angle = energy, (1, 1, 1), math.radians(8)
        o = bpy.data.objects.new(name, l)
        scene.collection.objects.link(o)
        o.rotation_euler = [math.radians(a) for a in rot]

    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):   # 4.2-4.5 call it BLENDER_EEVEE_NEXT (that path is untested here)
        try:
            scene.render.engine = eng
            break
        except TypeError:
            pass
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.image_settings.file_format = "PNG"

    cam_d = bpy.data.cameras.new("review_cam")
    cam_d.type = "ORTHO"
    cam = bpy.data.objects.new("review_cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    aspect = res[0] / res[1]
    long_side = max(1.0, aspect)          # ortho_scale spans the longer image side

    def scale_for(w, h):
        return 1.2 * max(w / aspect, h) * long_side

    dist = max(size) * 4
    paths = []
    for name, d in VIEWS.items():
        cam.location = target + Vector(d).normalized() * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        if name == "top":
            cam_d.ortho_scale = scale_for(size.x, size.y)
        else:
            cam_d.ortho_scale = scale_for(max(size.x, size.y), size.z)
        path = os.path.join(out_dir, f"{prefix}{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    return paths
