---
description: "maestro /art-direction — Give the game a look and a way of moving that belong to it alone (GS-01..03), decided before the vertical slice and e..."
argument-hint: "[request or args]"
---

You are running the maestro `/art-direction` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/art-direction.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/art-direction.md)

# /art-direction

## Purpose

Give the game a look and a way of moving that belong to it alone (GS-01..03), decided before the
vertical slice and enforced through tokens in code — so beauty is a system, not a lucky screen.

## Responsible agent

coordinator (advisors: art-director, motion-designer; tech-artist, audio-designer, game-ui-designer)

## Subcommands

```text
/art-direction explore   3 contrasting style directions from the pillars (style matrix: rendering x shape
                         x palette x texture x motion personality); each with palette (.workspace/framework/scripts/palette.py),
                         shape thumbnails as SVG, one animated motion sample (HTML/canvas) -> user picks.
/art-direction define    Write docs/game-design/art-bible.md + motion-bible.md from the chosen direction
                         (templates: art-bible, motion-bible): palette tokens, shape language, silhouettes,
                         value plan, UI style, fonts (licensed), motion tokens, 2-3 signature moves.
/art-direction tokens    Emit theme tokens for the engine: palette + motion + typography
                         (game/client/src/theme/ or engine equivalent) — the ONLY source of colours,
                         durations, easings, and springs in code.
/art-direction review    Screens/captures vs the bibles: squint, silhouette, colour-blind, motion-token
                         usage; findings cite GS ids.
```

## Behavior

```text
1. Start from pillars + player fantasy, never from "make it look like <game>".
2. Exploration artefacts are real and viewable (SVG/PNG/HTML in docs/game-design/art/), not adjectives.
3. Signature moves are specified with frame timing and easing (e.g. "card lands: 90 ms drop with
   easeInQuad, 40 ms squash 1.15/0.85, 160 ms spring settle k=420 d=18").
4. Reduced-motion variants are part of the motion bible from day one (GS-08).
5. Fonts and any third-party asset get a MANIFEST entry and a license on the allowed list (GS-09).
```

## Output format

```text
🎨 Direction: <name> — <3 adjectives>
🖌️ Palette: <n> tokens (contrast ✓, colour-blind ✓) | Shapes: <family> | Fonts: <names + license>
🌀 Motion: tokens <n> | signature moves: <list>
📁 Files: art-bible.md, motion-bible.md, theme tokens
🔜 Next: <vertical slice tasks | review fixes>
```
