<<<<<<< core
Game Development Lifecycle: an AI game studio that turns ideas into original, polished, playable games — concept gate, fun gate, vertical-slice craft gate, and a playtest gate before done.
=======
Game Development Lifecycle: a multi-agent game studio that turns an idea into an **original, polished,
playable game** — idea → concept → greybox prototype → vertical slice → content → ship, with a
playtest gate at every milestone. Fun first, feel always, original everywhere.
>>>>>>> pack
<<<<<<< core
## Start a new product
=======
## Start a new game
>>>>>>> pack
<<<<<<< core
1. **Copy** this folder and name it after your product: `cp -R maestro-gdlc ~/work/my-app`
2. **Add what you have.** Nothing is required:
=======
1. **Copy** this folder and name it after your game: `cp -R maestro-gdlc ~/work/my-game`
2. **Check your tools.** Nothing is installed for you: `python3 .workspace/framework/scripts/toolchain-check.py --engine phaser` shows what is
   missing. How to install each one: [game-toolchain.md](.workspace/framework/docs/game-toolchain.md).
3. **Add what you have.** Nothing is required:
>>>>>>> pack
<<<<<<< core
| Only an idea | Nowhere: describe it in the chat. Maestro drafts a blueprint and a clickable UI prototype, and asks you to approve it before any code |
| Documents: requirements, API contracts, designs, a glossary | `docs/`, or paste the text into the chat |
=======
| No idea yet | Nowhere: say "give me some game ideas". Maestro shows concept cards, and you pick one |
| An idea | Nowhere: describe it in the chat. Maestro writes a pitch (hook, pillars, core loop, originality, art and motion), and asks you to approve it before any code |
| A pitch, a design document, art references | `docs/game-design/` |
| A game project (Godot, Unity, web) | `game/` |
| Your own art, audio, fonts | `assets/`, with an entry in `assets/MANIFEST.yaml` (licence and origin) |
>>>>>>> pack
<<<<<<< core
3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "analyze this project",
   "build me an app that …", "fix this bug: …", "what is the status?". You need no commands; the shortcuts are in
   [COMMAND.md](COMMAND.md).
=======
4. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "make me a game about
   …", "the jump does not feel good yet", "let us test it with players", "what is the status?". You need no commands;
   the shortcuts are in [COMMAND.md](COMMAND.md).
>>>>>>> pack
<<<<<<< core
secrets and destructive commands do not run.
=======
secrets and destructive commands do not run.

## What makes the games good

```text
Ideas       verb × twist × world × feeling decks, research, originality table (GS-01)
Fun         greybox the core loop first; the FUN GATE playtest decides pass / pivot / kill
Look        art bible + OKLCH palette with roles, contrast and colour-blind checks (.workspace/framework/scripts/palette.py)
Motion      motion bible + motion tokens + 2-3 signature moves; reduced-motion variants
Feel        juice kit: hit-stop, trauma shake, squash/stretch, particles, layered procedural SFX
Craft gate  standards/game.md (GS-01..16) reviewed by game-director and art-director
Evidence    playtests/ plans with thresholds set in advance; bots + smoke + human sessions
Clean IP    every asset has provenance; never a clone of an existing game, even renamed
```

The studio: 15 game specialists (game-director, game-designer, game-feel-designer, art-director,
motion-designer, audio-designer, game-ui-designer, level/economy/narrative designers, tech-artist,
engine-architect, gameplay-AI, multiplayer, playtest-analyst) advise inside the pipeline;
`coder-assets` builds code-generated assets; 32 game skills cover Phaser 4, PixiJS 8, three.js,
Godot 4.6, Unity 6, Canvas2D, Blender, the asset pipeline, feel, shaders, audio, UI, levels, balance,
AI, netcode, accessibility, performance, testing, and publishing. The map:
[.workspace/framework/docs/game-studio-guide.md](.workspace/framework/docs/game-studio-guide.md).

## Folder tree

```text
game/        the playable game: engine project, or client/ + optional server/ + shared/ sim core
assets/      art, audio, fonts, shaders — provenance in assets/MANIFEST.yaml (.workspace/framework/scripts/asset-check.py)
tools/       in-house generators, level editors, build/pack scripts (Blender, Aseprite, ffmpeg …)
playtests/   the PLAYTEST GATE: plans, bots, smoke scenarios, reports
tests/       cross-component tests (determinism, save compatibility, e2e smoke)
docs/        game-design/ (pitch, GDD, art bible, motion bible, levels, economy, narrative)
```
>>>>>>> pack
<<<<<<< core
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app             # do it
=======
python3 .workspace/framework/scripts/apply-to.py ~/work/my-game --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-game             # do it
>>>>>>> pack
<<<<<<< core
Every conversation loads the description of every installed skill. After onboarding, keep only what your stack needs:
=======
Every conversation loads the description of every installed skill. After onboarding, keep only what your engine needs:
>>>>>>> pack
<<<<<<< core
| how to add your own agent, skill, rule, or command | [customization-guide.md](.workspace/framework/docs/customization-guide.md) |
| whether the workspace is in order | `python3 .workspace/framework/scripts/selftest.py` |
=======
| how to add your own agent, skill, rule, or command | [customization-guide.md](.workspace/framework/docs/customization-guide.md) |
| which specialists and game skills there are | [game-studio-guide.md](.workspace/framework/docs/game-studio-guide.md) |
| whether the workspace is in order | `python3 .workspace/framework/scripts/selftest.py` |
| whether every asset has a known origin | `python3 .workspace/framework/scripts/asset-check.py` |
>>>>>>> pack
