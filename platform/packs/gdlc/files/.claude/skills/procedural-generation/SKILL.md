---
name: procedural-generation
description: Procedural content generation for games — seeded RNG discipline, noise (value/Perlin/simplex, fBm, domain warping), cellular automata caves, BSP and room-graph dungeons, Wave Function Collapse, Poisson-disc placement, L-systems, grammar-based levels, solvability checks. Use for roguelike levels, terrain, item/creature variety, daily seeds, and procedural art.
category: game
---

# Procedural Generation

Procedural content is only good when it is **controlled**: designers set intent, the generator
varies within it, and a validator rejects bad outputs.

## Seeded RNG discipline

```text
- One RNG implementation (e.g. mulberry32 / sfc32 / PCG) — never Math.random in sim/generation.
- Derive sub-seeds per system: hash(worldSeed, "level", index) → independent, stable streams;
  adding a new random call in one system must not change another system's output.
- Store the seed in every bug report, replay, and playtest log. Daily seed = hash(date).
```

```ts
export function mulberry32(seed: number) {
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
```

## Techniques and when to use them

```text
Noise + fBm         terrain heights, biomes, cloud/water textures; octaves 4-6, lacunarity 2,
                    gain 0.5; domain warping (offset input by another noise) for organic shapes
Cellular automata   caves: 45 % fill, 4-5 iterations of "wall if >= 5 of 8 neighbours walls";
                    then flood-fill to keep the largest region / connect regions
BSP dungeons        split rect recursively, room per leaf, corridors between siblings — tidy
Room graph          build the GRAPH first (start, key, lock, boss, secrets — a lock-and-key
                    mission), then embed rooms → guarantees pacing and solvability
WFC                 tiles + adjacency rules from a sample; great for coherent local structure;
                    needs backtracking/restarts; constrain borders and key tiles first
Poisson-disc        natural-looking scattering (trees, rocks, enemies) with min distance
L-systems           plants, rivers, lightning; also great as procedural art
Grammars / chunks   hand-made chunks stitched by rules (difficulty-tagged) — best quality/effort
                    ratio for action games
```

## Validation (never ship unvalidated output)

```text
- Solvability: BFS/A* from start to exit with the player's movement metrics (jump arcs!).
- Pacing: difficulty tags ramp; no two hard chunks back to back; breathers present.
- Fairness: no spawn within N tiles of the player; no unavoidable damage; items reachable.
- Variety metrics: measure distribution over 1000 seeds (room counts, path length); reject outliers.
- Bot test: the playtest gate's solver bot runs N seeds (playtests/bots/).
```

## Procedural art & audio

Generators in `tools/` (python or node) write to `assets/generated/` with `generator` + `seed` in
MANIFEST: symmetric sprites, palette-swapped variants, noise textures, starfields, L-system foliage,
jsfxr sfx families. Always constrain by the art bible's palette tokens and shape language.
