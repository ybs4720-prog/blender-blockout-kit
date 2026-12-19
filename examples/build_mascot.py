"""Example: a small original robot mascot built only from primitives.

    blender --background --python examples/build_mascot.py
    blender --background --python examples/build_mascot.py -- --float   (deliberately broken, to see the gate fail)

Writes into examples/out/: ground_check.json, mascot.glb, render_*.png, mascot.blend.
Re-runnable: it starts from an empty scene and overwrites its own outputs.
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from blockout_kit import bl

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
BROKEN = "--float" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False

bl.reset_scene()
SHELL = bl.mat("shell", (0.90, 0.62, 0.12))
DARK = bl.mat("dark", (0.10, 0.11, 0.14))
JOINT = bl.mat("joint", (0.42, 0.44, 0.48))
GLOW = bl.mat("glow", (0.20, 0.75, 0.85), 0.3)

# Proportions (metres). About 2.5 heads tall, total height ~0.95 m including the antenna.
HEAD_Z = 0.66

# legs and feet: soles exactly on z = 0
for s, side in ((-1, "R"), (1, "L")):
    x = s * 0.075
    bl.box(f"foot_{side}", (x, -0.02, 0.03), (0.10, 0.16, 0.06), DARK)
    bl.limb(f"leg_{side}", (x, 0, 0.05), (x, 0, 0.25), 0.030, 0.036, JOINT)

# body
bl.limb("hips", (0, 0, 0.23), (0, 0, 0.30), 0.105, 0.115, DARK, flat=(1, 0.8), verts=24)
bl.limb("torso", (0, 0, 0.29), (0, 0, 0.47), 0.120, 0.095, SHELL, flat=(1, 0.8), verts=24)
bl.sphere("chest_light", (0, -0.085, 0.39), (0.030, 0.012, 0.030), GLOW, 16, 8)
bl.limb("neck", (0, 0, 0.46), (0, 0, 0.53), 0.035, 0.035, JOINT)

# arms in A-pose
for s, side in ((-1, "R"), (1, "L")):
    shoulder, hand = (s * 0.125, 0, 0.44), (s * 0.27, 0, 0.25)
    bl.sphere(f"shoulder_{side}", shoulder, 0.040, JOINT, 16, 8)
    bl.limb(f"arm_{side}", shoulder, hand, 0.026, 0.030, SHELL)
    bl.sphere(f"hand_{side}", hand, 0.042, DARK, 16, 8)

# head: wide ellipsoid, visor, two eyes, ear caps, antenna
bl.sphere("head", (0, 0, HEAD_Z), (0.19, 0.16, 0.15), SHELL, 32, 16)
bl.sphere("visor", (0, -0.085, HEAD_Z - 0.005), (0.145, 0.085, 0.075), DARK, 32, 16)
for s, side in ((-1, "R"), (1, "L")):
    bl.sphere(f"eye_{side}", (s * 0.058, -0.160, HEAD_Z), (0.024, 0.012, 0.030), GLOW, 16, 8)
    bl.limb(f"ear_{side}", (s * 0.175, 0, HEAD_Z), (s * 0.215, 0, HEAD_Z), 0.050, 0.040, JOINT)
bl.limb("antenna", (0, 0, HEAD_Z + 0.14), (0, 0, HEAD_Z + 0.25), 0.008, 0.008, JOINT, verts=8)
tip_z = HEAD_Z + 0.27 + (0.15 if BROKEN else 0.0)      # --float lifts the tip off the antenna
bl.sphere("antenna_tip", (0, 0, tip_z), 0.025, GLOW, 16, 8)

bl.apply_all()

# Gate: do not render or export until the numbers are right.
report = bl.ground_check(feet_prefixes=("foot",), out_path=os.path.join(OUT, "ground_check.json"))
if not report["pass"]:
    print("GROUND_CHECK_FAILED: fix the part positions before rendering")
    sys.exit(1)

bl.export_glb(os.path.join(OUT, "mascot.glb"))
bl.render_views(OUT)
import bpy
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "mascot.blend"))
print("DONE", len(bl.PARTS), "parts")
