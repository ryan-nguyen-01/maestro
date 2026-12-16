# Game Toolchain — what to install, and how agents drive each tool

Agents in this studio **use real tools directly**: they write scripts and run them headless (Blender,
Godot, Aseprite, Inkscape, ffmpeg …) or control an open editor through an MCP bridge. The user installs
the tools; agents detect them, drive them, and record every output in `assets/MANIFEST.yaml`.

```bash
python3 .workspace/framework/scripts/toolchain-check.py                  # what is installed, what is missing (table)
python3 .workspace/framework/scripts/toolchain-check.py --engine godot   # required set for a Godot project
python3 .workspace/framework/scripts/toolchain-check.py --path blender   # absolute path to the binary (for scripts)
```

Install commands below are for **macOS + Homebrew** (`/bin/bash -c "$(curl -fsSL https://brew.sh/install.sh)"`
if Homebrew is missing — check the official command at brew.sh). Windows/Linux equivalents are in each
tool's site. Versions move fast: confirm current versions on official release pages before relying on a
version-specific API (R-030-01). Snapshot verified 2026-12: Blender 5.x, Godot 4.6, Phaser 4.x,
PixiJS 8.x, three.js WebGPURenderer + TSL.

## Tier 1 — install for every game (the base kit)

| Tool | Install | Agents use it for |
| --- | --- | --- |
| Git | `xcode-select --install` | versioning, branches per task |
| Python 3.11+ | `brew install python` | framework scripts, generators in `tools/` |
| uv | `brew install uv` | runs Python MCP servers (`uvx …`) and tool scripts in isolated envs |
| Node.js LTS | `brew install node` | web games (Vite + Phaser/Pixi/Three), npm CLIs, Node MCP servers |
| ffmpeg | `brew install ffmpeg` | audio convert (wav→ogg/webm), gameplay capture → mp4/gif, trailers |
| ImageMagick | `brew install imagemagick` | resize, montage sprite sheets, palette quantize, previews |
| librsvg | `brew install librsvg` | `rsvg-convert` — fast SVG → PNG for procedural vector art |
| Playwright | `npx playwright install chromium` | headless smoke/bot runs + screenshots of web builds (playtest gate) |

## Tier 2 — pick the engine from the pitch (one)

| Engine | Install | Headless / CLI use by agents |
| --- | --- | --- |
| Web (Phaser 4 / PixiJS 8 / three.js) | Node only — `npm create vite@latest game/client -- --template vanilla-ts` then `npm i phaser` (or `pixi.js`, `three`) | `npm run dev/build`, Playwright smoke, Vitest for sim core |
| Godot 4.x | `brew install --cask godot` (C#: `godot-mono`) | `godot --headless --path game/client --script res://tools/x.gd`; export: `godot --headless --path game/client --export-release "Web" build/web/index.html` (export templates installed once from the editor) |
| Unity 6 | `brew install --cask unity-hub` → install editor + modules from Hub | `Unity -batchmode -nographics -projectPath game/client -executeMethod Build.Web -quit -logFile -` |
| Canvas2D (jam speed) | nothing beyond Node | single-file loop, fastest prototype |

## Tier 3 — art, 3D, audio, levels (install what the art bible needs)

### 3D

| Tool | Install | How agents drive it |
| --- | --- | --- |
| **Blender 5.x** (free) | `brew install --cask blender` | Headless: `"$(python3 .workspace/framework/scripts/toolchain-check.py --path blender)" -b -P tools/blender/<script>.py -- --out assets/generated/...` — procedural models, materials, lighting, glTF export, render 8-direction sprite sheets from 3D. Live: MCP bridge (below). Skill: `blender-3d-pipeline`. |
| glTF Transform | `npm i -g @gltf-transform/cli` | `gltf-transform optimize in.glb out.glb --compress meshopt --texture-compress webp` |
| Blockbench (free) | `brew install --cask blockbench` | low-poly / voxel-style models by hand (GUI); exports glTF |

### 2D art

| Tool | Install | How agents drive it |
| --- | --- | --- |
| **Aseprite** (paid, ~US$20) | buy on aseprite.org / Steam / itch.io (or compile from source) | `aseprite -b art.aseprite --sheet out.png --data out.json --format json-array --sheet-pack --list-tags`; Lua scripts with `--script` for palette swaps/batch export. Free alternative: LibreSprite (similar CLI subset). |
| Inkscape (free) | `brew install --cask inkscape` | `inkscape in.svg --export-type=png --export-width=512 -o out.png` (batch export of procedural SVG) |
| Krita (free) | `brew install --cask krita` | hand-painted backgrounds/concepts (GUI; agents prepare canvases + palettes) |
| free-tex-packer-cli | `npm i -g free-tex-packer-cli` | texture atlases for Phaser/Pixi from `assets/art/**` exports |

### Levels

| Tool | Install | How agents drive it |
| --- | --- | --- |
| LDtk (free) | download the macOS build from ldtk.io / github.com/deepnight/ldtk releases (not on Homebrew) | agents read/write the `.ldtk` JSON directly; importer in `tools/` → runtime JSON |
| Tiled (free) | `brew install --cask tiled` | `tiled --export-map json in.tmx out.json`; `.tmj` is JSON agents can generate |

### Audio

| Tool | Install | How agents drive it |
| --- | --- | --- |
| jsfxr (npm) | `npm i jsfxr` in the game or `tools/` | procedural SFX from parameter JSON (stored in `assets/audio/sfx/*.json`) — original, tiny, re-tunable |
| SoX | `brew install sox` | normalize, trim, fade, pitch variants in batch |
| Audacity (free) | `brew install --cask audacity` | manual cleanup/recording (GUI) |
| LMMS (free, optional) | Homebrew cask disabled since 2026-09 (fails Gatekeeper); unsigned build from lmms.io only if you accept that, otherwise GarageBand (free, Apple) for hand-made music | music sketches; `lmms --render song.mmpz -o song.wav` |

### Motion / UI (optional)

| Tool | Install | Notes |
| --- | --- | --- |
| GSAP | `npm i gsap` | free incl. plugins; DOM/canvas UI motion with motion tokens |
| Rive | rive.app (editor) + `npm i @rive-app/canvas` | interactive vector animation with state machines (UI, characters) |
| Spine (paid) | esotericsoftware.com | skeletal 2D animation; runtimes for Phaser/Pixi/Godot/Unity |

### Publishing

| Tool | Install | Use |
| --- | --- | --- |
| butler (itch.io) | download from itch.io/docs/butler | `butler push build/web <user>/<game>:html5` — outward, user-gated (R-020) |
| Steamworks SDK | partner.steamgames.com | Steam builds (later; needs a Steamworks account) |

## MCP bridges — live control of an open editor

Headless scripts are the default (reproducible, reviewable). Use MCP when the work is "look and adjust"
inside the editor. Each bridge = an MCP server + an editor-side add-on/plugin. Commands below follow the
projects' READMEs at the time of writing — **check the repo README before installing**; installing is the
user's action.

| Bridge | Setup (Claude Code) | Gives agents |
| --- | --- | --- |
| Blender — `ahujasid/blender-mcp` (PyPI `mcp-for-blender`) | `uvx mcp-for-blender install-addon`, enable the add-on in Blender, click *Connect*; then `claude mcp add blender uvx mcp-for-blender` | scene inspection, create/modify objects and materials, run Python in the live session, viewport screenshots |
| Godot — `Coding-Solo/godot-mcp` | `claude mcp add godot -- npx @coding-solo/godot-mcp` (set `GODOT_PATH` if Godot is not found) | launch editor/project, run scenes, read debug output, create scenes/nodes |
| Playwright — `@playwright/mcp` | `claude mcp add playwright -- npx @playwright/mcp@latest` | drive the web build in a browser, screenshots for craft reviews |
| Unity — community bridges (e.g. unity-mcp) | follow the bridge README (Unity package + MCP server) | scene/asset operations inside the Unity editor |

Rules for MCP use: one server instance per tool; the bridge can run arbitrary code inside the editor, so
it is used only on this project's files; every asset produced through a bridge is saved to `assets/`
and gets a MANIFEST entry, the same as headless output (GS-09).

## Minimal sets by game type

```text
2D web game (fastest to ship)    Tier 1 + Aseprite (or procedural) + jsfxr + LDtk/Tiled
2D/3D Godot game                 Tier 1 + Godot + Blender (3D) or Aseprite (2D) + jsfxr/SoX + LDtk
3D web game (three.js)           Tier 1 + Blender + glTF Transform + jsfxr
Unity game                       Tier 1 + Unity Hub/Unity 6 + Blender + Aseprite as needed
Jam / prototype                  Tier 1 only — greybox shapes + synth sfx, no art tools yet
```

## Where tool scripts live

```text
tools/blender/*.py          bpy scripts (headless) — one generator per asset family, seed as argument
tools/aseprite/*.lua        Aseprite batch scripts
tools/pipeline/*.{py,mjs}   import/export/pack scripts (LDtk → JSON, atlases, audio batch)
assets/generated/           outputs (reproducible), each listed in assets/MANIFEST.yaml
```

## Optional — let agents run the tools without a prompt each time

Claude Code asks before each Bash command it has not been allowed to run. If you want agents to drive the
creative tools freely, **you** add an allow-list to your personal, git-ignored
`.claude/settings.local.json` (agents never grant themselves permissions):

```json
{
  "permissions": {
    "allow": [
      "Bash(python3 .workspace/framework/scripts/toolchain-check.py:*)", "Bash(python3 .workspace/framework/scripts/ideate.py:*)",
      "Bash(python3 .workspace/framework/scripts/palette.py:*)", "Bash(python3 .workspace/framework/scripts/asset-check.py:*)",
      "Bash(/Applications/Blender.app/Contents/MacOS/Blender:*)", "Bash(blender:*)",
      "Bash(/Applications/Godot.app/Contents/MacOS/Godot:*)", "Bash(godot:*)",
      "Bash(aseprite:*)", "Bash(inkscape:*)", "Bash(rsvg-convert:*)", "Bash(magick:*)",
      "Bash(ffmpeg:*)", "Bash(ffprobe:*)", "Bash(sox:*)", "Bash(gltf-transform:*)",
      "Bash(free-tex-packer-cli:*)", "Bash(tiled:*)"
    ]
  }
}
```

Trade-off: Blender/Godot scripts can run arbitrary Python/GDScript, so only allow them in a workspace you
trust; the destructive-guard and scope hooks still apply to everything agents write.
