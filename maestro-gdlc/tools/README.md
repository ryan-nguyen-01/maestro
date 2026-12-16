# tools/

In-house tools that make the game: level editors, procedural generators (sprites, palettes, sfx,
levels), importers (LDtk/Tiled → runtime JSON), texture packers, build and release scripts.

A tool earns its place when it shortens an iteration loop the team repeats many times (tune → see).
Each tool has a README with: what it does, how to run it, its inputs/outputs, and its seed so every
generated asset in `assets/generated/` is reproducible.

Framework-level helpers already ship in `scripts/`:

```bash
python3 .workspace/framework/scripts/ideate.py --count 5 --seed 42           # concept cards from verb × twist × theme × feeling decks
python3 .workspace/framework/scripts/palette.py --hue 205 --mood dusk        # original OKLCH palette + CSS/JSON tokens
python3 .workspace/framework/scripts/asset-check.py                          # every asset has provenance + allowed license
```
