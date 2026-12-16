"""Render a GLB into N-direction sprite frames with an orthographic camera (headless Blender).

Run:
  blender -b --python-exit-code 1 -P tools/blender/bpy_render_sprites.py -- \
      --in model.glb --dirs 8 --size 128 --elev 32 --out assets/generated/sprites/model/
Optional: --frames 1-12 renders each animation frame per direction (requires an action on the model).
Then pack: magick montage out/*.png -tile 8x -geometry +0+0 -background none sheet.png
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--dirs", type=int, default=8)
    p.add_argument("--size", type=int, default=128)
    p.add_argument("--elev", type=float, default=32.0, help="camera elevation in degrees")
    p.add_argument("--frames", default=None, help="e.g. 1-12")
    return p.parse_args(argv)


def pick_engine():
    items = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    for name in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH", "CYCLES"):
        if name in items:
            return name
    return next(iter(items))


def main():
    a = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.inp)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise SystemExit("no mesh in " + a.inp)
    # bounds → camera framing
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center, radius = (lo + hi) / 2, max((hi - lo).length / 2, 0.01)

    scene = bpy.context.scene
    scene.render.engine = pick_engine()
    scene.render.resolution_x = scene.render.resolution_y = a.size
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = radius * 2.2
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))  # key light direction from the art bible
    scene.collection.objects.link(sun)

    frames = [scene.frame_current]
    if a.frames:
        s, e = (int(x) for x in a.frames.split("-"))
        frames = list(range(s, e + 1))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    elev = math.radians(a.elev)
    dist = radius * 6
    for d in range(a.dirs):
        az = 2 * math.pi * d / a.dirs
        cam.location = center + Vector((math.sin(az) * math.cos(elev), -math.cos(az) * math.cos(elev), math.sin(elev))) * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        for f in frames:
            scene.frame_set(f)
            scene.render.filepath = str(out / f"dir{d:02d}_f{f:03d}.png")
            bpy.ops.render.render(write_still=True)
    print(f"[render-sprites] {a.dirs} dirs x {len(frames)} frames -> {out}")


main()
