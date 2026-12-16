---
description: "maestro /toolchain — Let agents drive real creative tools — Blender for 3D, Godot/Unity for engines, Aseprite for pixel art, ffmpeg/ImageM..."
argument-hint: "[request or args]"
---

You are running the maestro `/toolchain` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/toolchain.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/toolchain.md)

# /toolchain

## Purpose

Let agents drive real creative tools — Blender for 3D, Godot/Unity for engines, Aseprite for pixel art,
ffmpeg/ImageMagick for media — directly (headless CLI scripts or MCP bridges), and tell the user exactly
which tools to install for the chosen game. Catalogue and install commands:
`.workspace/framework/docs/game-toolchain.md`.

## Responsible agent

coordinator (advisors: engine-architect, tech-artist)

## Subcommands

```text
/toolchain check         python3 .workspace/framework/scripts/toolchain-check.py — versions of every catalogued tool, missing
                         REQUIRED tools for this project's engine/pitch, written to
                         .workspace/local/toolchain.yaml (machine-local).
/toolchain plan <engine> The minimal tool set for this game (engine, 2D/3D, platforms), split into
                         required / recommended / optional, with the exact install command per tool.
/toolchain mcp           MCP bridges for live editor control (Blender, Godot, Unity): the `claude mcp add`
                         command, the editor-side add-on step, and a smoke test. Never installs on its own.
```

## Behavior

```text
1. Detection is read-only. Installing software is the USER's action: print commands, do not run them,
   unless the user explicitly asks for a specific install.
2. Prefer headless CLI (blender -b -P, godot --headless, aseprite -b) for reproducible pipelines; use MCP
   bridges for interactive, look-and-adjust work. Scripts that generate assets live in tools/ and every
   output gets an assets/MANIFEST.yaml entry (GS-09).
3. Verify versions against official release notes before relying on version-specific APIs (R-030-01).
4. Record the chosen tool versions in the GDD/README so builds are reproducible.
```

## Output format

```text
🧰 Toolchain: <present>/<catalogued> — engine <name> <version|missing>
✅ Ready: blender 5.x, ffmpeg …
⬇️ Install: <tool> — <command>   (required | recommended)
🔌 MCP: <bridge> — <status>
🔜 Next: <install then /toolchain check | proceed>
```
