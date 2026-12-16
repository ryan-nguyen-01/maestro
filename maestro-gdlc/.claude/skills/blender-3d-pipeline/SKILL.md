---
name: blender-3d-pipeline
description: Drive Blender (5.x; 4.x compatible) directly for game 3D — headless bpy scripts (blender -b -P) that generate procedural models and materials, apply palette tokens, export optimized glTF/GLB, bake, and render 2D sprite sheets (8-direction, turnarounds) from 3D; plus the Blender MCP bridge for live look-and-adjust work. Use whenever a game needs 3D models, 3D-to-2D sprites, or the user asks agents to work in Blender.
category: game
---

# Blender 3D pipeline (agents drive Blender)

Install and bridge setup: `.claude/engine/docs/game-toolchain.md`. Locate the binary:

```bash
BLENDER="$(python3 scripts/toolchain-check.py --path blender)"   # e.g. /Applications/Blender.app/Contents/MacOS/Blender
"$BLENDER" --version                                              # check before using version-specific bpy APIs
```

## Two modes

```text
HEADLESS (default)  scripts in tools/blender/*.py run with: "$BLENDER" -b -P <script> -- <args>
                    reproducible, reviewable, seedable; outputs to assets/generated/ + MANIFEST entry
LIVE (MCP bridge)   Blender open with the MCP add-on connected (ahujasid/blender-mcp): inspect scene,
                    create/modify objects, run Python, take viewport screenshots — for art-direction
                    iteration with the user watching. Save the .blend into assets/art/ and export.
```

Script conventions: start from an empty factory scene; parse args after `--`; take `--seed`; read
palette tokens from a JSON file (scripts/palette.py --format json); never depend on the user's startup
file; exit non-zero on error (`--python-exit-code 1`).

## Reference scripts (copy into tools/blender/ and adapt)

- [references/bpy_prop_generator.py](references/bpy_prop_generator.py) — seeded low-poly prop/creature
  generator: primitives + modifiers + flat palette materials → applied transforms → GLB export.
- [references/bpy_render_sprites.py](references/bpy_render_sprites.py) — import a GLB, orthographic
  camera, transparent film, render N directions (and optional animation frames) to PNG frames, then pack
  with ImageMagick/free-tex-packer.

```bash
"$BLENDER" -b --python-exit-code 1 -P tools/blender/bpy_prop_generator.py -- \
  --seed 7 --kind crystal --palette assets/generated/palette.json --out assets/generated/props/crystal-7.glb
"$BLENDER" -b --python-exit-code 1 -P tools/blender/bpy_render_sprites.py -- \
  --in assets/generated/props/crystal-7.glb --dirs 8 --size 128 --out assets/generated/sprites/crystal-7/
magick montage assets/generated/sprites/crystal-7/*.png -tile 8x -geometry +0+0 -background none \
  assets/generated/sprites/crystal-7-sheet.png
```

## Game-ready rules

```text
Scale & axes   1 unit = 1 m; glTF export converts Z-up → Y-up (+Y up in three.js/Godot); apply
               transforms (location/rotation/scale) before export; origin at the base/pivot
Budget         poly/material/texture budgets from the art bible; low-poly flat colours = vertex
               colours or one palette texture (1 material per model ideally)
Naming         objects/bones/animations named for gameplay hooks (e.g. "socket_hand_R", "anim_run")
Animation      actions per clip; NLA strips or "export all actions"; consistent frame rate (24/30)
Export         bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_apply=True)
Optimize       gltf-transform optimize in.glb out.glb --compress meshopt --texture-compress webp
Sprites        orthographic camera, fixed angle (e.g. 30-35° isometric-ish), film_transparent, no AA
               for pixel art (render small, nearest), consistent lighting from the art bible
```

## Version-robust bpy notes

- Render engine identifiers changed across 4.x/5.x (EEVEE naming): pick from the available enum at
  runtime instead of hard-coding (the reference scripts do this).
- Principled BSDF input names changed in 4.0 (e.g. "Emission Color"); look inputs up defensively.
- Prefer data API (`bpy.data`, bmesh) over `bpy.ops` where possible; ops need the right context in
  background mode.
- Verify against the Python API docs for the installed version (docs.blender.org/api/<version>/).

## Originality

Models come from code, primitives, and the art bible's shape language. No downloading models of
existing characters/brands; third-party models need a license + MANIFEST entry (GS-09).
