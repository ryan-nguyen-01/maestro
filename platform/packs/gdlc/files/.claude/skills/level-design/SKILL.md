---
name: level-design
description: Level and encounter design — teach/test/twist, pacing curves and breathers, player metrics (jump arcs, speeds), critical path and optional content, landmarks and guidance, checkpoints and fairness, wave/encounter composition, LDtk/Tiled pipelines, procedural chunk design. Use for level briefs, building levels, fixing difficulty spikes or players getting lost.
category: game
---

# Level Design

## Start from metrics

Measure the player's abilities in the prototype and put them in data: max jump height/distance (with
and without run), dash distance, reach, enemy speeds, projectile ranges. Gaps and platforms are built
from these numbers (comfortable = 70-80 % of max; challenging = 90-95 %; never 100 %).

## Teach → test → twist (per mechanic)

```text
TEACH   safe space, no failure cost, the environment demonstrates the mechanic (show, don't tell)
TEST    the mechanic under light pressure; failure is cheap (checkpoint nearby)
TWIST   combine with another mechanic or change context (timing, verticality, enemy)
MASTER  (optional) a hard variant for skilled players, often off the critical path
```

## Pacing

Draw the intensity curve of the level: rising peaks with breathers in between; the climax near the end;
a calm moment right after. Alternate challenge types (precision, timing, combat, puzzle, exploration)
to avoid fatigue. Average expected time per level in the brief.

## Guidance without text

Landmarks visible from afar; light and colour lead the eye (accent tokens on the path); lines and
shapes point to exits; enemies/pickups as breadcrumbs; first-time camera framing of the goal; dead ends
reward with secrets so exploration never feels wasted.

## Fairness (GS-07)

```text
- Nothing that can kill the player appears without a readable telegraph or prior teach.
- Leaps of faith only with visible landing; camera shows what is below when falling.
- Checkpoints before every hard section; retry time ≤ 5 s; no repeated long walk-backs.
- Hitboxes forgiving for the player (slightly smaller than sprite), generous for pickups.
```

## Encounters / waves

Compose by roles (rusher, ranged, tank, support), not by count. Introduce one new enemy type at a time in
a teach encounter. Use spawn telegraphs. Difficulty knobs in data: count, speed, aggression, spawn
interval — tuned with economy-designer's curve.

## Tools & pipeline

LDtk or Tiled → JSON committed under `game/client/src/content/levels/` via an importer in `tools/`
(coder-data writes level data; component coder writes the loader). Entities carry typed fields;
validation script checks: start/exit present, path solvable by the solver bot, all keys reachable.
Procedural levels: design hand-made chunks tagged by difficulty and stitch them (see procedural-generation).
