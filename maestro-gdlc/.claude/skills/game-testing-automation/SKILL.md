---
name: game-testing-automation
description: Automated testing for games — deterministic simulation unit tests, seeded replays, headless smoke tests (Playwright for web builds, Godot --headless, Unity batchmode), bot players and soak tests, softlock detection, golden screenshots, performance capture in CI, save-compatibility tests. Use for the playtest gate's automated part, CI for games, or reproducing bugs.
category: game
---

# Game Testing Automation

## Test the core headless

Because rules live in a pure simulation core (game-architecture), most logic is unit-testable: given
seed + state + command stream → expect state. Vitest/Jest (TS), GUT/gdUnit4 (Godot), Unity Test
Framework (edit/play mode), cargo test (Bevy).

## Smoke test a web build (Playwright)

```ts
import { test, expect } from "@playwright/test";
test("boot → play → end state", async ({ page }) => {
  await page.goto("http://localhost:5173/?seed=1&bot=scripted&fast=1");
  await page.keyboard.press("Enter");                       // title → play (also unlocks audio)
  await expect.poll(() => page.evaluate(() => (window as any).__game?.state), { timeout: 30_000 })
    .toMatch(/won|lost|results/);
  await page.screenshot({ path: "playtests/smoke/results.png" });
  const errors = await page.evaluate(() => (window as any).__game?.errors ?? []);
  expect(errors).toEqual([]);
});
```

Expose a tiny test hook in dev/test builds only: `window.__game = { state, seed, errors, fps }`, query
params for seed, bot policy, and speed (time-scale) — never in release builds.

## Engine CLIs

```text
Godot   godot --headless --path game/client res://tests/smoke.tscn  (or --script for a runner); exit code
        from the test script; GUT/gdUnit4 have CLI runners
Unity   Unity -batchmode -nographics -projectPath game/client -runTests -testPlatform PlayMode
        -testResults results.xml -quit
```

## Bots & soak

Input policies: random (fuzz), scripted (route), solver (A*/search for puzzles). Detect: crash/exception,
softlock (no progress metric change for T seconds), NaN/out-of-bounds positions, stuck AI, frame spikes.
Run N seeds per build; failing seed → bug with seed + replay file attached.

## Visual & performance checks

Golden screenshots of key screens at fixed seed/time (tolerate small diffs); fps/frame-time capture via
the debug hook or engine profiler in a fixed benchmark scene; fail CI if p95 exceeds budget by > 10 %.

## Save compatibility

Keep sample saves from each released version in `tests/fixtures/saves/`; test that migrations load
them. A failing old save is a blocker.
