---
name: game-performance
description: Game performance — frame budgets (16.6 ms at 60 fps), profiling CPU/GPU, draw calls and batching, texture atlases and memory, overdraw, object pooling and GC spikes, physics and collision costs (broadphase), asset loading and bundle size for web games, mobile thermals, quality tiers. Use when the game stutters, before the slice/ship gates, or when targeting low-end devices.
category: game
---

# Game Performance (GS-11)

## Budget first

```text
60 fps = 16.6 ms per frame (30 fps = 33.3; 120 fps = 8.3). Typical split on min_device:
sim/logic 3-4 ms · physics 2 ms · rendering submit 4-5 ms · GPU ≤ 12 ms · audio/other 1 ms · headroom 2 ms
Track p95 and p99 frame time, not just average fps — stutter is what players feel.
```

Record budgets in `game/client/README.md`: fps target, draw calls, texture memory, JS heap, bundle size,
load-to-playable time.

## Measure

Web: Chrome DevTools Performance (frames, long tasks, GC), Memory panel, `performance.now()` markers,
engine stats (Phaser/Pixi renderer stats; three.js `renderer.info`). Godot: Profiler + Monitors + visual
profiler. Unity: Profiler + Frame Debugger + Memory Profiler. Always profile a release build on the
min_device profile.

## Common fixes (in order of usual payoff)

```text
Draw calls      texture atlases, shared materials, sprite batching, instancing (3D), fewer
                unique shaders/blend modes, static geometry merging
Overdraw        avoid large transparent layers; trim sprites; fewer full-screen post passes
GC spikes       pools for bullets/particles/damage numbers; no allocation in update loops
                (reuse vectors/arrays); avoid closures created per frame
Physics         broadphase (spatial hash/grid), sleep resting bodies, simplify colliders,
                fixed step at 60 (or 30 for physics with interpolation)
Logic           update off-screen/dormant entities less often; cache queries; avoid O(n²) checks
Assets (web)    compress textures (webp/avif; KTX2/Basis for 3D), opus audio, code-split, lazy load
                later worlds, preload only the first scene; gltf-transform for 3D
Mobile          cap at 60, offer 30; reduce resolution scale; watch thermal throttling over 10 min
```

## Quality tiers

Low/medium/high presets (particles count, post-fx, shadow quality, resolution scale) chosen
automatically from a quick benchmark or device class, overridable in settings.

## Gate evidence

A profiler capture (or exported trace) from the heaviest scene on min_device, with p95/p99 and the
budget table, attached to the playtest report.
