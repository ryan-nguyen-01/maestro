---
name: gameplay-ai
description: Gameplay AI for enemies, NPCs, companions, and bosses — finite state machines, hierarchical FSMs, behaviour trees, utility AI, GOAP, pathfinding (A*, navmesh, flow fields), steering behaviours, perception, squad tactics, AI directors, telegraphing and fairness, performance and debug views. Use when designing or implementing non-LLM game AI.
category: game
---

# Gameplay AI

Fun AI is READABLE and BEATABLE: players should see intent before action and learn patterns.

## Pick the decision model

```text
FSM / HFSM       few clear states (patrol → chase → attack → flee); easiest to debug; most enemies
Behaviour tree   many conditional behaviours, reusable subtrees; bosses, NPC routines
Utility AI       choose by scored desires (hunger, threat, ammo); emergent, organic NPCs
GOAP             planning toward goals with actions/preconditions; simulation-heavy games; costly
Scripted pattern bosses/shmups: timelines of attack patterns with telegraphs — often the most fun
```

## Movement

A* on grids (with jump-point search for open grids), navmesh for complex 3D/2D spaces, flow fields for
many agents to one goal; steering (seek, arrive, flee, separation, obstacle avoidance) layered on top
of paths for natural motion.

## Perception & fairness

Vision cones and line of sight, hearing radius from player noise; reaction time 150-400 ms (tunable by
difficulty); telegraph every attack (anticipation pose, sound, flash) — GS-07; limit simultaneous
attackers (token system: only N enemies may attack at once); AI "misses" deliberately on first shots in
action games; never punish the player for things off-screen.

## Directors

An AI director paces encounters: tracks player stress (damage taken, time since last fight) and
schedules spawns/items to create peaks and breathers (feeds the pacing curve from level-design).

## Implementation

Decision ticks at 5-10 Hz (not every frame); stagger agents across frames; data-driven parameters per
enemy type; deterministic with the seeded RNG; debug overlay draws state names, paths, vision cones,
and utility scores. Test with bots: the soak run should not find stuck agents or unreachable targets.

LLM-driven NPC dialogue is a different problem — route to ml-ai-architect + eval-engineer (llm-evals,
llm-security) and keep it out of the deterministic sim.
