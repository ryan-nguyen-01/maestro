# Game Studio Guide — how Maestro GDLC makes a good, playable, original game

The one-page map of the studio: who does what, which tools, which gates, and where the knowledge lives.
Methodology: [playtest-driven-game-dev.md](../methodologies/playtest-driven-game-dev.md) · Standard:
[standards/game.md](../standards/game.md) · Tools: [game-toolchain.md](game-toolchain.md) · Code layout:
[code-layout.md](code-layout.md).

## 1. The path from idea to release

```text
"I want a game about …"            → /ideate        concept cards (.workspace/framework/scripts/ideate.py + research)
pick a card                        → CONCEPT GATE   pitch, pillars, originality table, engine, palette
                                                    (.workspace/framework/scripts/palette.py), motion seed, kill criteria
                                   → /toolchain     what to install for this engine and art style
greybox prototype of the core loop → FUN GATE       /playtest plan → run → report → pass/pivot/kill
look & motion identity             → /art-direction art bible + motion bible + theme tokens
one level at final quality         → /feel          juice pass + craft review (GS)
                                   → SLICE GATE     /playtest + craft review + perf + asset-check
content, balance, options, FTUE    → ALPHA → BETA
                                   → SHIP GATE      full /playtest + perf + asset-check + store kit
```

You can say all of this in plain language ("cho tôi vài ý tưởng game", "làm game về …", "game chưa
đã tay", "cho người chơi thử") — the coordinator maps it to the flow.

## 2. The studio (who advises at which moment)

| Moment | Advisors | Builders |
| --- | --- | --- |
| Ideas & pitch | game-director, game-designer, discovery-analyst, narrative-designer | — |
| Engine & architecture | engine-architect, solution-architect, multiplayer-architect | — |
| Prototype | game-designer, game-feel-designer, playtest-analyst | component coder(s) |
| Look & motion | art-director, motion-designer, tech-artist, audio-designer, game-ui-designer | coder-assets, component coders |
| Content | level-designer, economy-designer, gameplay-ai-designer | coder-data, component coders |
| Quality | accessibility-auditor, performance-engineer, code-reviewer, qa-strategist | qc-runner (playtest gate) |
| Release | product-strategist, technical-writer | coder-infra (hosting), the user (outward actions) |

## 3. Engine choice (2026 snapshot — verify versions before starting)

| Need | Good default | Why |
| --- | --- | --- |
| 2D web game, fast to ship and share | **Phaser 4** (stable since Apr 2026; 4.x releases through 2026) | batteries included: scenes, physics, tweens, cameras, input, audio |
| Bespoke 2D look, UI-heavy, custom engine | **PixiJS 8** (8.x line) | fast WebGL/WebGPU renderer; you own loop/physics |
| 3D or 2.5D on the web | **three.js** with WebGPURenderer + TSL, WebGL2 fallback | broad browser WebGPU support in 2026; huge ecosystem |
| Desktop/mobile 2D or 3D, free and open | **Godot 4.6** (Jan 2026: Jolt default 3D physics, IK returns, new editor theme) | light, scriptable headless CLI, web export, MCP bridge |
| Large 3D, console ambitions, asset store | **Unity 6** | mature tooling; check licence terms |
| Jam / greybox in hours | **Canvas2D vanilla** | zero setup; port the sim core later |

Pick the boring engine that fits the scope; novelty belongs in the game. The engine-architect writes
the recommendation with the reason and the reversibility cost.

## 4. Where good ideas come from (summary of game-ideation)

- **Verb first**: a satisfying physical verb and its best one-second moment.
- **One mechanic, one twist, one feeling**: a widely used jam heuristic — the twist is what sets the game
  apart.
- **Constraints as fuel**: one button, no text, single screen, three colours — shrink scope, force
  invention (verbs-nouns-adjectives card methods were studied at Global Game Jam).
- **Inversion**: flip a genre convention (you are the dungeon; win by calming things down).
- **Domain transplant**: a real activity with an inner game + a learnable genre grammar.
- **Market reality** (2025-2026 trade coverage): indie games drive most breakout launches; roguelikes,
  deckbuilders, simulation/management, cosy and co-op games are strong — but derivative entries struggle;
  a good version of a popular genre is no longer enough. Distance from the nearest games is a feature.

## 5. What makes it feel and look great (summary)

```text
Feel     feedback stack per action (anticipation → impact → follow-through → aftermath); hit-stop,
         trauma shake (shake = trauma²), squash/stretch, particles on the hit normal, layered sfx
         with variation; coyote time + input buffering; numbers recorded in the motion bible.
         Classic references: "Juice it or lose it" (Jonasson & Purho), "The Art of Screenshake"
         (Vlambeer), "Game Feel" (Swink); and the warning that shaking on everything becomes noise.
Look     strong constraints: limited palette with roles (OKLCH), one dominant shape family, one
         rendering trick done well; squint/silhouette/value/colour-blind tests on real captures.
Motion   tokens (durations, easings, springs), 2-3 signature moves unique to the game, UI
         choreography (stagger, hierarchy), reduced-motion variants from day one.
Sound    a sonic palette that matches the art; procedural sfx from parameters; buses + ducking.
```

## 6. Originality and AI content

Genres and mechanics are shared; names, characters, art, music, levels, and look are not (GS-01).
Every asset has provenance (`assets/MANIFEST.yaml`, `.workspace/framework/scripts/asset-check.py`). Steam's AI disclosure
(rewritten January 2026) covers AI content players see/hear and store-page content, pre-generated or
live-generated, and asks for guardrails on live generation; behind-the-scenes dev tools are out of
scope. Prefer procedural, code-generated assets (original by construction).

## 7. Tools agents can drive

Headless CLIs (Blender `-b -P`, Godot `--headless`, Aseprite `-b`, Inkscape, ImageMagick, ffmpeg, SoX,
gltf-transform, Playwright) and MCP bridges for live editor work (Blender MCP, Godot MCP, Playwright
MCP). Full list, install commands, and the optional permission allow-list you can add yourself:
[game-toolchain.md](game-toolchain.md). Check this machine: `python3 .workspace/framework/scripts/toolchain-check.py`.

## 8. Skills index (game)

```text
Design      game-ideation · game-design-document · core-loop-prototyping · level-design ·
            game-balance-economy · game-narrative · gameplay-ai · game-originality-ip
Feel & art  game-feel-juice · game-animation-motion · game-art-direction · pixel-art-sprites ·
            game-shaders-vfx · game-audio · game-ui-hud · procedural-generation
Tech        game-architecture · game-input-controls · game-performance · game-accessibility ·
            multiplayer-netcode · game-testing-automation · playtesting · game-launch-publishing
Engines     phaser · pixijs · threejs-games · godot · unity · canvas2d-game
Tools       blender-3d-pipeline · asset-pipeline-cli  (+ existing: gsap, framer-motion, vite,
            webapp-testing, websocket-development, llm-evals for LLM-driven NPCs)
```

## 9. Research sources (snapshot 2026-12, re-verify before relying on versions)

- Phaser 4 releases: phaser.io/download/stable; Phaser v4.0.0 changelog (April 2026); gamedev.net news.
- Godot 4.6 release notes: godotengine.org/releases/4.6/ (January 2026).
- three.js WebGPURenderer manual: threejs.org/manual/en/webgpurenderer; utsubo.com WebGPU migration guide (2026).
- PixiJS versions and blog: pixijs.com/versions, pixijs.com/blog.
- Blender 5.0 command-line arguments: docs.blender.org/manual/en/5.0/advanced/command_line/arguments.html.
- Blender MCP: github.com/ahujasid/blender-mcp · Godot MCP: github.com/Coding-Solo/godot-mcp.
- Steam AI disclosure update (January 2026): PC Gamer, VGC, TechPowerUp coverage of the Steamworks change.
- Indie market 2025-2026: PC Gamer (Sensor Tower breakout analysis), HowToMarketAGame, Super Jump Magazine.
- Game feel: Wikipedia "Game feel" (talk references), Game Developer "Squeezing more juice out of your game design".
- Ideation: DiGRA paper on VNA ideation at Global Game Jam; Game Developer "Coming up with ideas for a game jam game".
