---
name: pixel-art-sprites
description: Pixel art and sprite production — base resolution and integer scaling, limited palettes, sprite sheets and frame timing, Aseprite CLI export and Lua batch scripts, procedural sprite generation (symmetric creatures, tiles, items) in Python/SVG, atlases, nearest-neighbour rendering. Use for 2D sprite work, tilesets, procedural characters/items, or pixel-art pipelines.
category: game
---

# Pixel Art & Sprites

## Technical foundations

```text
Base resolution   choose once: e.g. 320x180 or 480x270 (16:9) — scale ×4/×6 to 1080p/1440p
Integer scaling   render to a low-res target, scale by integers; nearest-neighbour filtering;
                  no sub-pixel positions for sprites (round at render), camera snaps to pixels
Tile size         8, 16, or 32 px — character height usually 1-2 tiles
Palette           16-32 colours (from art bible tokens); ramps of 3-5 values per hue with hue
                  shifting (shadows cooler/hue-shifted, highlights warmer) instead of just darker
Outlines          1 px; coloured (darker shade of fill) for softer look, black for punch; consistent
Engine settings   Phaser: pixelArt: true, roundPixels: true · Pixi: TextureStyle scaleMode 'nearest'
                  · Godot: Texture filter Nearest, stretch mode canvas_items/viewport, snap 2D
                  · Unity: Point filter, no compression, Pixel Perfect Camera
```

## Animation frames (10-14 fps typical for pixel characters)

```text
Idle 2-6 frames · Walk 4-8 · Run 6-8 · Jump 1 up + 1 apex + 1 fall + 2 land · Attack 3-6 (1-2 anticipation,
1-2 active, 2 recovery) · Hurt 2 · Death 4-8. Hold key frames longer (frame durations per frame in
Aseprite tags) rather than adding in-betweens.
```

## Aseprite CLI (when installed — see game-toolchain.md)

```bash
ASE="$(python3 scripts/toolchain-check.py --path aseprite)"
# sheet + JSON (array) with tags, trimmed and packed
"$ASE" -b assets/art/hero/hero.aseprite --sheet assets/generated/hero.png \
  --data assets/generated/hero.json --format json-array --sheet-pack --trim --list-tags
# split layers / export each tag
"$ASE" -b hero.aseprite --split-tags --save-as "out/hero-{tag}-{frame}.png"
# scripted batch (palette swap, recolour): Lua API
"$ASE" -b --script tools/aseprite/recolor.lua --script-param in=hero.aseprite --script-param pal=night
```

## Procedural sprite generation (original by construction)

```text
Symmetric creatures  random fill on a half-grid (e.g. 6x12) with cell rules (body/border/empty),
                     mirror horizontally, add 1 px outline, shade from light direction, palette
                     from tokens; seed per creature → reproducible variety.
Items/weapons        part kits (handle + guard + blade) recombined; palette swaps per rarity.
Tiles                Wang/blob autotile sets generated from 2-3 base materials + edge masks.
Characters           layered parts (body, head, outfit) composited; animation via per-part offsets.
Output               PNG via Pillow or SVG rects → rsvg-convert; atlas via free-tex-packer-cli;
                     MANIFEST entry with generator + seed (GS-09).
```

Python sketch (Pillow optional; pure SVG works without dependencies):

```python
import random
def creature(seed, w=6, h=12):
    rng = random.Random(seed)
    half = [[rng.random() < 0.45 if 0 < x and 0 < y < h - 1 else False for x in range(w)] for y in range(h)]
    return [row[::-1] + row for row in half]   # mirror → 12x12 symmetric body mask
```

## Quality checklist

Readable silhouette at 1× · no jaggies/orphan pixels on curves · consistent light direction · palette
tokens only · animation contact frames synced to sfx · sheet trimmed/packed · nearest filtering verified
in the build.
