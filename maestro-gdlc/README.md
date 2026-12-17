# Maestro GDLC

Game Development Lifecycle: a multi-agent game studio that turns an idea into an **original, polished,
playable game** — idea → concept → greybox prototype → vertical slice → content → ship, with a
playtest gate at every milestone. Fun first, feel always, original everywhere.

You need Claude Code or Codex, Git, and Python 3.9 or newer.

## Start a new game

1. **Copy** this folder and name it after your game: `cp -R maestro-gdlc ~/work/my-game`
2. **Check your tools.** Nothing is installed for you: `python3 .workspace/framework/scripts/toolchain-check.py --engine phaser` shows what is
   missing. How to install each one: [game-toolchain.md](.workspace/framework/docs/game-toolchain.md).
3. **Add what you have.** Nothing is required:

| You have | Put it in |
| --- | --- |
| No idea yet | Nowhere: say "give me some game ideas". Maestro shows concept cards, and you pick one |
| An idea | Nowhere: describe it in the chat. Maestro writes a pitch (hook, pillars, core loop, originality, art and motion), and asks you to approve it before any code |
| A pitch, a design document, art references | `docs/game-design/` |
| A game project (Godot, Unity, web) | `game/` |
| Your own art, audio, fonts | `assets/`, with an entry in `assets/MANIFEST.yaml` (licence and origin) |
| Passwords and keys | Your local `.env`, which Git ignores. Never a document, never the chat |

4. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "make me a game about
   …", "the jump does not feel good yet", "let us test it with players", "what is the status?". You need no commands;
   the shortcuts are in [COMMAND.md](COMMAND.md).

**With Codex:** accept the trust prompt, then type `/hooks` and trust the Maestro hooks. Until then, the guards that block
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

## Add it to a project that already exists

Your code stays where it is:

```bash
python3 .workspace/framework/scripts/apply-to.py ~/work/my-game --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-game             # do it
```

Only Maestro's own files are replaced. Your code, documents, `CLAUDE.md`, `README.md`, agents, commands, skills, hooks, and
settings stay, and so does everything that Maestro has learned about your product. A backup is in
`.workspace/local/apply-backups/`. To change to another template, run that template's `apply-to.py` with
`--switch-variant`.

### Update it later

With a copy of the Maestro repository on your machine: `git pull` there, then `python3 maestro/update.py <your project>`. Or in
your project, on any machine:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update
```

`.workspace/install.json` records the template, the version, and the source. Keep it in Git.

## Keep it fast

Every conversation loads the description of every installed skill. After onboarding, keep only what your engine needs:

```bash
python3 .workspace/framework/scripts/skills-focus.py --suggest       # show which skills would stay
python3 .workspace/framework/scripts/skills-focus.py --apply         # set the others aside
python3 .workspace/framework/scripts/skills-focus.py --restore all   # bring them back
```

## Find your way

| You want to know | Look at |
| --- | --- |
| what each folder holds | [folder-guide.md](.workspace/framework/docs/folder-guide.md) |
| how a request becomes a finished result | [visual-flow.md](.workspace/framework/docs/visual-flow.md) |
| how to add your own agent, skill, rule, or command | [customization-guide.md](.workspace/framework/docs/customization-guide.md) |
| which specialists and game skills there are | [game-studio-guide.md](.workspace/framework/docs/game-studio-guide.md) |
| whether the workspace is in order | `python3 .workspace/framework/scripts/selftest.py` |
| whether every asset has a known origin | `python3 .workspace/framework/scripts/asset-check.py` |

An upgrade replaces Maestro's own files, so add files of your own instead of changing those. Your own instructions go at
the end of `AGENTS.md`, below the last line: they stay.
