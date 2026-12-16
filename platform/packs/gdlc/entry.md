# advisors split
 (20 core + 15 game studio)

# coders list
4 built-in cross-cutting coders: `coder-infra`, `coder-database`, `coder-data`, `coder-assets`

# extra standard
, game

# reference docs
pitch, GDD, art/motion bibles, PRD, ADR

# extra in this repo
- Studio guide: tools landscape, idea playbook, gate checklists at [.workspace/framework/docs/game-studio-guide.md](.workspace/framework/docs/game-studio-guide.md)

# direction gate
Idea/greenfield game → Direction gate = CONCEPT GATE (pitch + originality + art/motion direction) approved first, even in plain chat (R-019-0a, workflow.md §6.0). A raw idea never jumps straight to coding; the first code is a greybox prototype for the FUN GATE.

# data and asset coders
- `coder-data`: seeds, fixtures, factories, level/balance data tables, synthetic sample datasets.
- `coder-assets`: original code-generated assets — procedural sprites/SVG, palettes, tilesets, synth
  SFX, shaders as files, texture atlases — written to `assets/` + `tools/` with manifest entries.

# advisors intro
20 core advisors (architecture, quality/security, product, data/AI, ops, research/QA) plus the
**15-person game studio** — catalog and routing in [SPECIALISTS.md](.claude/agents/SPECIALISTS.md):

```text
game-design : game-director · game-designer · level-designer · narrative-designer · economy-designer ·
              game-feel-designer
game-art    : art-director · motion-designer · tech-artist · audio-designer · game-ui-designer
game-tech   : engine-architect · gameplay-ai-designer · multiplayer-architect
research-qa : + playtest-analyst
```

# just talk
| "cho tôi vài ý tưởng game", "nghĩ giúp game về ...", "brainstorm" | ideate: concept cards + research; the user picks |
| "làm cho tôi game ...", "build a game where ..." (new idea) | CONCEPT GATE (pitch + originality + art/motion direction) first, then the prototype |
| "phong cách hình ảnh / chuyển động / màu sắc", "art direction" | art-direction: art bible + motion bible + palette |
| "game cảm giác cứng / chưa đã tay", "thêm juice", "polish animation" | feel pass: juice checklist + motion tokens + craft review |
| "cho người chơi thử", "playtest", "game đã vui chưa?" | playtest gate (bots + smoke + human protocol) |
| "cần cài công cụ gì", "dùng Blender làm model 3D", "kiểm tra công cụ" | toolchain: detect → install plan → agent drives tools via CLI/MCP |

# direction step
idea/greenfield → /ideate (optional) → CONCEPT GATE: pitch + originality + art/motion
                  direction approved before coding (R-019-0a); first build = greybox for the FUN GATE.

# qc step
GDLC: the PLAYTEST GATE (/playtest) must pass its plan thresholds too; at the
                  slice/ship milestones the craft review (/feel) and asset-check must pass as well.

# commands
/ideate           Generate + research original game concepts (concept cards)
/art-direction    Art bible + motion bible + palette: the game's signature look and motion
/feel             Juice/feel pass + craft review against standards/game.md
/playtest         Run the PLAYTEST GATE: bots, smoke, human protocol, report
/toolchain        Detect game tools (Blender, Godot, Aseprite …), install plan, MCP bridges

# archetypes
`game-client`, `game-server`, `game-tool`, 

# product folders
game/                    The playable product: client/, optional server/ and shared/ sim core
assets/                  Art, audio, fonts, shaders — provenance for every file in assets/MANIFEST.yaml
tools/                   In-house tools: generators, level editors, importers, build/pack scripts
playtests/               The PLAYTEST GATE: plans, bots, smoke scenarios, telemetry, reports
tests/                   Cross-component code test suites (determinism, save compat, e2e smoke)
docs/                    game-design/ (pitch, GDD, bibles, levels, economy, narrative) + product docs

# not a sandbox
- Not a sandbox. The game lives under `game/`, assets under `assets/`, tools under `tools/`, playtest
  evidence under `playtests/`; each component is registered in `components.yaml`.
- Not a clone factory. It never recreates a specific existing game (name, characters, art, music,
  levels, or look), even renamed — genres and mechanics yes, someone else's expression no.

# designer route
coordinator (game UI/art/motion → art-director,
                                                             motion-designer, game-ui-designer advisors)

# work roots
`game/`, `assets/`, `tools/`, `playtests/`
