---
name: game-architecture
description: Game architecture fundamentals — fixed-timestep loop with interpolation, simulation core separated from rendering, entity models (ECS vs component-on-node vs OOP), scene/state machines, typed event bus, object pooling, data-driven tunables, deterministic seeded simulation, save/load with versioned migrations, debug overlay. Use when structuring a new game, refactoring a messy one, or adding save/replay/determinism.
category: game
---

# Game Architecture

Layout: `.claude/engine/docs/code-layout.md`. Principle: **rules in a pure core, views render, feel
amplifies** — so rules are testable headless, feel is tunable, and rendering can change.

## The loop (fixed timestep + interpolation)

```ts
const STEP = 1 / 60; let acc = 0, last = performance.now();
function frame(now: number) {
  let dt = Math.min((now - last) / 1000, 0.25); last = now;      // clamp: avoid spiral of death
  acc += clock.simDt(dt);                                          // hit-stop/time-scale aware
  while (acc >= STEP) { sim.update(STEP); acc -= STEP; }           // deterministic simulation
  render(sim, acc / STEP);                                         // interpolate visuals by alpha
  fx.update(dt);                                                   // particles/tweens use real dt
  requestAnimationFrame(frame);
}
```

Engines: Phaser/Pixi — drive your sim from the ticker with this accumulator; Godot — `_physics_process`
is fixed (set physics ticks), render in `_process`; Unity — `FixedUpdate` for sim, `Update` for input
and visuals.

## Entity model — pick by scale

```text
OOP/scene nodes   small games, few entity types; fastest to write (Godot nodes, Phaser GameObjects)
Components        mid-size; composition over inheritance (Unity MonoBehaviours, Godot child nodes)
ECS               many similar entities (bullets, swarms, sims) or strict determinism — bitecs/miniplex
                  (TS), Bevy (Rust), Unity Entities; adds ceremony, pays off at scale
```

## Core building blocks

```text
State machine   game flow (boot/title/play/pause/results) and per-entity states (idle/run/attack)
Event bus       typed events (hit, pickup, died, levelComplete) — sim emits, feel/audio/UI subscribe;
                this is how juice stays decoupled from rules
Pools           bullets, particles, enemies, damage numbers — preallocate, recycle, no GC spikes
Data            tunables/balance/levels in content files, hot-reloadable in dev
RNG             one seeded RNG passed to systems (never Math.random in sim)
Clock           one clock with time-scale and hit-stop; pausing = time-scale 0 for sim
Commands        input → commands (jump, dash) → sim; enables buffering, replays, rebinding, netcode
```

## Determinism & replays

Same seed + same command stream ⇒ same result. Avoid: unordered iteration over hash maps in sim,
floating-point differences across platforms (fine for single-player replays on one platform; lockstep
multiplayer needs fixed-point or careful constraints), wall-clock time in sim. Record (seed, commands per
tick) for bug repro and bots.

## Save/load

Versioned JSON (or binary) with `version` field and migration functions `v1→v2→…`; save atomically
(write temp, then rename); autosave at safe points; corrupted save → recover to last good + tell the
player. Never save transient visual state.

## Debug overlay (dev builds)

FPS/frame time graph, entity counts, seed, time-scale controls, hitbox/collider draw, god mode, level
skip, tunables panel. It pays for itself in the first week.
