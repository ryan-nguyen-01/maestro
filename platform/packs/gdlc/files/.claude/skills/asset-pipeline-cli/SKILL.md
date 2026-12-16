---
name: asset-pipeline-cli
description: Command-line asset pipeline for games driven by agents — ImageMagick (resize, montage sprite sheets, quantize to palette, previews), rsvg-convert/Inkscape (SVG export), Aseprite CLI, free-tex-packer-cli (atlases), ffmpeg (gameplay capture to mp4/gif, audio to opus/ogg), SoX (normalize, variants), gltf-transform (3D optimize), reproducible tools/ scripts and MANIFEST entries. Use when converting, packing, compressing, or batch-processing game assets.
category: game
---

# Asset Pipeline (CLI)

Check tools first: `python3 scripts/toolchain-check.py`. Every output under `assets/` gets a MANIFEST
entry (`generator` = the exact command). Keep pipelines as scripts in `tools/pipeline/` so they re-run.

## Images

```bash
rsvg-convert -w 512 in.svg -o out.png                                   # SVG → PNG (fast)
inkscape in.svg --export-type=png --export-width=512 -o out.png         # SVG → PNG (full SVG support)
magick in.png -filter point -resize 400% out@4x.png                     # pixel-art upscale (nearest)
magick in.png -remap palette.png -dither None out.png                   # quantize to palette image
magick montage frames/*.png -tile 8x -geometry +0+0 -background none sheet.png   # sprite sheet
magick in.png -trim +repage trimmed.png                                 # trim transparent borders
magick montage *.png -tile 6x -geometry 128x128+8+8 -label '%f' preview.png       # contact sheet for review
free-tex-packer-cli --project atlas.ftpp --output assets/generated/atlas   # atlases (or its CLI flags)
```

Aseprite: see pixel-art-sprites (`aseprite -b … --sheet … --data …`).

## Video (captures for reviews, GIFs, trailers)

```bash
ffmpeg -i capture.mov -vf "fps=30,scale=960:-1:flags=lanczos" -c:v libx264 -crf 20 -pix_fmt yuv420p clip.mp4
ffmpeg -i clip.mp4 -vf "fps=15,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" loop.gif
ffmpeg -ss 00:00:03 -i clip.mp4 -frames:v 1 frame.png                    # screenshot from a capture
```

Web builds can be captured headlessly with Playwright's video recording (game-testing-automation).

## Audio

```bash
ffmpeg -i in.wav -c:a libopus -b:a 96k out.webm        # web (opus)
ffmpeg -i in.wav -c:a libvorbis -q:a 5 out.ogg          # ogg vorbis (Godot, many engines)
ffmpeg -i in.wav -c:a aac -b:a 128k out.m4a             # Safari fallback if needed
sox in.wav out.wav norm -1                              # normalize to -1 dBFS
sox in.wav up.wav pitch 80 ; sox in.wav down.wav pitch -80   # pitch variants (cents)
sox in.wav out.wav silence 1 0.01 1% reverse silence 1 0.01 1% reverse   # trim silence both ends
```

## 3D

```bash
gltf-transform inspect model.glb
gltf-transform optimize model.glb model.opt.glb --compress meshopt --texture-compress webp
```

## Rules

- Never overwrite sources; write exports next to them or into `assets/generated/`.
- Deterministic outputs (fixed seeds, sorted inputs) so re-runs produce identical files.
- After a batch: `python3 scripts/asset-check.py` must pass.
