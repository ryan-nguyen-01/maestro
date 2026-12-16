---
name: game-art-direction
description: Create a unique, beautiful, readable visual identity for a game — style exploration matrix, palette design in OKLCH with roles, shape language, silhouette and value tests, lighting, UI style, art bible, and review of screens against it. Use for /art-direction, when a game looks generic or noisy, when choosing an art style, or for craft reviews.
category: game
---

# Game Art Direction (GS-01, GS-02)

A memorable look comes from STRONG CONSTRAINTS applied consistently, not from detail. Output: the art
bible (`art-bible.template.md`) + palette/typography tokens in code.

## 1. From pillars to visual adjectives

Turn each game pillar into 1-2 visual adjectives (e.g. "cosy order" → soft, tidy, warm). Every later
choice is judged against these adjectives.

## 2. Style exploration matrix (produce 3 contrasting directions)

```text
Rendering   flat vector · pixel (resolution!) · low-poly flat-shaded · toon/cel 3D · painterly ·
            paper/cut-out · ink/line · voxel · claymation-look · monochrome + one accent
Shape       round/soft · angular/sharp · blocky · organic · geometric-modular
Palette     mood (scripts/palette.py --list-moods) + harmony; value range (high-key / low-key)
Texture     none · grain/noise · halftone · hatching · dithering · paper fibre
Lighting    flat · rim-lit · strong key + coloured shadow · emissive-on-dark
Motion      (from the motion personality — art and motion are designed together)
```

Pick combinations that are rarely seen together (e.g. halftone + low-poly, dithering + pastel
high-key). Make each direction REAL: palette swatch SVG, 3 shape thumbnails, one mock screen.

## 3. Palette with roles (tokens, not swatches)

```bash
python3 scripts/palette.py --hue 205 --mood dusk --harmony split --format css --svg docs/game-design/art/palette.svg
```

Roles: bg.deep / bg / surface / line / muted / ink / accent.player / accent.danger / accent.reward /
accent.info / glow. Rules: the gameplay layer is the most saturated; backgrounds lower in contrast and
saturation; danger also differs by SHAPE/pattern (never colour only, GS-08); ≤ 5-7 hues per scene.
The script checks WCAG contrast and protan/deutan/tritan separation of player vs danger.

## 4. Shape language

```text
circles/soft   friendly, safe, collectable      → player, allies, pickups
triangles/spikes danger, speed, aggression       → enemies, hazards, projectiles
squares/blocks stability, structure, obstacles    → terrain, UI frames
```

Mix rule: each family has a dominant shape plus ≤ 1 secondary. Exaggerate proportions for game scale.

## 5. Readability tests (run on real captures)

```text
Squint test      blur/downscale the screenshot: gameplay-relevant things still pop, background recedes
Silhouette test  fill every entity black on white: each type identifiable; player unique
Value test       greyscale screenshot: 3-4 clear value groups; foreground vs background separated
Colour-blind     simulate protan/deutan/tritan: cues still distinguishable
Motion test      in motion at full speed: can you track the player and threats?
```

## 6. Typography and UI style

Licensed display font with character (OFL from Google Fonts or purchased) + a highly legible text
font; never system defaults in shipped screens. UI frames reuse the shape language; icons on a grid
with consistent stroke; numbers have their own style (tabular, bold) because games are full of them.

## 7. Making it beautiful (polish layer)

```text
- Lighting tricks: coloured shadows (not black), rim light on the player, emissive accents on dark
- Depth: 3+ parallax layers or atmospheric perspective (desaturate + lighten with distance)
- Texture: subtle grain/noise overlay unifies flat shapes; dithering for gradients in pixel art
- Composition: leave negative space around the action; frame with foreground silhouettes
- Ambient life: particles (dust, fireflies, snow), swaying foliage, idle breathing (GS-16)
- Post-fx (sparingly): bloom on emissive only, vignette, colour grading LUT per world
```

## 8. Review (art-director)

Findings cite GS ids with screen + location + fix. Check also: palette tokens only, fonts licensed,
MANIFEST entries for every asset, no element that imitates another game's recognisable style.
