"""Seeded low-poly prop generator for Blender (headless). Copy to tools/blender/ and adapt.

Run:
  blender -b --python-exit-code 1 -P tools/blender/bpy_prop_generator.py -- \
      --seed 7 --kind crystal --palette palette.json --out assets/generated/props/crystal-7.glb

--palette: JSON from `python3 scripts/palette.py --format json` (uses tokens.*.hex). Optional.
Kinds: crystal | mushroom | rock | tree. Output: one GLB with applied transforms and flat materials.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy  # provided by Blender


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--kind", default="crystal", choices=["crystal", "mushroom", "rock", "tree"])
    p.add_argument("--palette")
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def hex_to_linear(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb] + [1.0]


def material(name, hex_color, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    col = hex_to_linear(hex_color)
    bsdf.inputs["Base Color"].default_value = col
    rough = bsdf.inputs.get("Roughness")
    if rough:
        rough.default_value = 0.8
    if emission > 0:
        # input names differ across versions ("Emission" < 4.0, "Emission Color" >= 4.0)
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = col
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def add(obj_op, mat, **kw):
    obj_op(**kw)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = False          # flat-shaded low-poly look
    return obj


def build(kind, rng, pal):
    a = pal.get("accent.player", "#3fc1d0")
    b = pal.get("accent.reward", "#ffaf78")
    d = pal.get("line", "#395e54")
    objs = []
    if kind == "crystal":
        m = material("crystal", a, emission=1.5)
        for i in range(rng.randint(3, 6)):
            h = rng.uniform(0.6, 1.6)
            o = add(bpy.ops.mesh.primitive_cone_add, m, vertices=rng.choice([4, 5, 6]), radius1=0.22 * h,
                    depth=h, location=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), h / 2))
            o.rotation_euler = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, math.pi))
            objs.append(o)
        objs.append(add(bpy.ops.mesh.primitive_cylinder_add, material("base", d), vertices=7, radius=0.55, depth=0.15, location=(0, 0, 0.07)))
    elif kind == "mushroom":
        stem = add(bpy.ops.mesh.primitive_cylinder_add, material("stem", pal.get("ink", "#e2f3ee")), vertices=8,
                   radius=0.12, depth=0.6, location=(0, 0, 0.3))
        cap = add(bpy.ops.mesh.primitive_uv_sphere_add, material("cap", b), segments=10, ring_count=6,
                  radius=0.42, location=(0, 0, 0.62))
        cap.scale = (1, 1, rng.uniform(0.45, 0.7))
        objs += [stem, cap]
    elif kind == "rock":
        o = add(bpy.ops.mesh.primitive_ico_sphere_add, material("rock", d), subdivisions=1, radius=0.5, location=(0, 0, 0.4))
        for v in o.data.vertices:
            v.co *= rng.uniform(0.75, 1.2)
        objs.append(o)
    else:  # tree
        objs.append(add(bpy.ops.mesh.primitive_cylinder_add, material("trunk", d), vertices=6, radius=0.1, depth=0.8, location=(0, 0, 0.4)))
        leaf = material("leaf", a)
        for i in range(3):
            objs.append(add(bpy.ops.mesh.primitive_cone_add, leaf, vertices=7, radius1=0.6 - i * 0.15,
                            depth=0.6, location=(0, 0, 0.9 + i * 0.35)))
    return objs


def main():
    a = args()
    rng = random.Random(a.seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pal = {}
    if a.palette and Path(a.palette).exists():
        data = json.loads(Path(a.palette).read_text())
        pal = {k: v["hex"] for k, v in data.get("tokens", {}).items()}
    objs = build(a.kind, rng, pal)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_apply=True)
    print(f"[prop-generator] wrote {out} kind={a.kind} seed={a.seed}")


main()
