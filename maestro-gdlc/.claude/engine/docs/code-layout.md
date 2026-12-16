# Code Layout Standard — Game (Scene/Feature-based + Systems)

The folder architecture every Maestro GDLC game follows. solution-architect (with the `engine-architect`
advisor) designs the concrete layout per the approved concept; agent-factory scopes coders to these
paths; coders keep code inside them. Adapt names to the engine idiom (Phaser scenes, Godot scenes,
Unity assemblies, Bevy plugins) but keep the shape below.

Principle: **organize gameplay by feature (a mechanic, an entity family, a screen), keep engine-agnostic
rules in a pure simulation core, and keep "feel" (juice, motion, audio feedback) in its own layer** so
it can be tuned without touching rules. Data (levels, balance tables, dialogue) is content, not code.

## Workspace roots

```text
game/        the playable product: one folder per deliverable (client, server for online play)
assets/      source + exported art, audio, fonts, shaders — every file listed in assets/MANIFEST.yaml
tools/       in-house tools: level editors, generators, importers, build/pack scripts
playtests/   the PLAYTEST GATE: plans, bot scripts, smoke scenarios, telemetry, reports
tests/       cross-component tests (simulation determinism, save compat, e2e smoke)
docs/        game-design/ (pitch, GDD, art + motion bible, levels, economy, narrative), product docs
infra/       optional: CI, web hosting, backend deploy (online games only)
```

## Game client — `game/client/` (web example: Vite + TypeScript + Phaser/Pixi/Three)

```text
game/client/
├── src/
│   ├── core/                       engine-agnostic SIMULATION: rules, state, RNG, no rendering
│   │   ├── sim/                    fixed-timestep update, world state, systems (pure functions)
│   │   ├── rng.ts                  seeded RNG — every random roll goes through it (replays, tests)
│   │   └── events.ts               typed game-event bus (hit, pickup, death, level-up …)
│   ├── features/<feature>/         one folder per mechanic/entity family (vertical slice)
│   │   ├── <feature>.logic.ts      rules (calls core, no engine imports)
│   │   ├── <feature>.view.ts       rendering/sprites/scene nodes for this feature
│   │   ├── <feature>.feel.ts       juice for this feature: shake, hit-stop, particles, sfx cues
│   │   ├── <feature>.data.ts       tunables (speed, damage, cooldowns) — read from balance tables
│   │   └── <feature>.test.ts       logic tests (deterministic, headless)
│   ├── scenes/                     boot, title, game, pause, results — flow + transitions only
│   ├── ui/                         HUD + menus: components, layout, focus/controller navigation
│   ├── fx/                         reusable feel kit: tween/easing, springs, shake, hit-stop,
│   │                               particles, post-fx, screen transitions (the house motion system)
│   ├── audio/                      mixer buses, sfx/music manager, adaptive layers, ducking
│   ├── input/                      action map (keyboard/gamepad/touch), buffering, rebinding
│   ├── save/                       versioned save/load + migrations
│   ├── platform/                   web/desktop/mobile adapters, storage, analytics opt-in
│   ├── content/                    levels, waves, dialogue, balance tables (JSON/YAML/LDtk exports)
│   ├── theme/                      motion tokens, palette tokens, typography (from the bibles)
│   └── main.ts                     bootstrap: config, scene list, debug overlay toggle
├── public/                         processed assets copied by the asset pipeline (never hand-edit)
├── tests/                          headless smoke: boot → play → win/lose → results
└── README.md                       run, build, debug keys, performance budget
```

Godot: `scenes/<feature>/` (scene + script + feel script), `autoload/` for buses, `core/` scripts with
no node dependencies. Unity: `Assets/_Game/{Core,Features/<Feature>,Feel,UI,Audio}` with asmdefs per
folder. Bevy: one plugin per feature; `core` crate without rendering for deterministic tests.

## Online games — `game/server/`

```text
game/server/
├── src/rooms/<mode>/               authoritative simulation per mode (reuses client core/)
├── src/net/                        protocol, snapshot/delta encoding, rate limits, anti-cheat checks
├── src/services/                   accounts, leaderboards, persistence (backend layering)
└── tests/                          deterministic sim + protocol contract tests
```

Share `core/` between client and server (workspace package) so rules never fork.

## Assets — `assets/`

```text
assets/
├── MANIFEST.yaml                   provenance for EVERY file: source, author/tool, license, originality
├── art/<set>/                      source files (.aseprite, .svg, .blend, .kra) + exports
├── audio/{sfx,music}/              sources (.sfxr/.json params, DAW stems) + exports (.ogg/.webm)
├── fonts/                          licensed fonts only (OFL/commercial with license file)
├── shaders/                        GLSL/WGSL/TSL/gdshader sources
└── generated/                      outputs of tools/ generators (reproducible from a seed + script)
```

## Naming & conventions

```text
- kebab-case folders; file names follow the engine idiom.
- Rules never import rendering; views never decide outcomes; feel never changes game state
  (exception: hit-stop/time-scale, which goes through the core clock).
- All tunables live in content/ or <feature>.data — no magic numbers in logic or feel code.
- One random source (seeded). One clock (fixed timestep for sim, render interpolates).
- Every interaction has feedback (visual + audio + optionally haptic) — see standards/game.md GS-04.
- Debug overlay (FPS, entity count, hitboxes, seed, time-scale) ships behind a key in dev builds.
```

## Right-sizing (prototype vs production)

```text
Prototype (find the fun): one scene, greybox shapes, hard-coded tunables, NO menus/save/audio mixer.
                          Throw-away code is allowed and labelled; the learning is kept, not the code.
Vertical slice:          the layout above, feel kit + motion tokens in place, one finished level.
Production:              content pipeline, save migrations, accessibility options, perf budgets in CI.
Pick the depth from the milestone in the concept/GDD; do not build menus before the core loop is fun.
```

## Engine mapping (keep the shape, use the idiom)

```text
Phaser 4      : scenes/ + features/<f> (logic/view/feel); Arcade/Matter physics behind features.
PixiJS 8      : your own scene manager in scenes/; ticker drives core fixed step.
Three.js      : features/<f> own meshes/materials; WebGPURenderer + TSL with WebGL2 fallback.
Godot 4.x     : scenes/<feature>/ with *.tscn + *.gd; autoloads for event bus, audio, save.
Unity 6       : Assets/_Game/ with asmdefs; ScriptableObjects for tunables; Input System actions.
Bevy          : plugins per feature; core crate pure; states for scenes.
Canvas2D/vanilla: same folders; a tiny loop + renderer in core/ — fastest path for jams/prototypes.
```
