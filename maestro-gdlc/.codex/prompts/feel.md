---
description: "maestro /feel — Make the game feel alive and responsive: every action has a designed feedback stack, motion uses the house tokens, an..."
argument-hint: "[request or args]"
---

You are running the maestro `/feel` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/feel.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/feel.md)

# /feel

## Purpose

Make the game feel alive and responsive: every action has a designed feedback stack, motion uses the
house tokens, and the result is reviewed against the Game Standard before a milestone closes.

## Responsible agent

dev-verification (review) with coder-leader (fixes); advisors: game-feel-designer, motion-designer,
art-director, audio-designer

## Subcommands

```text
/feel audit              Inventory player actions + events; for each, list feedback channels present
                         (motion, sound, particles, camera, haptic, UI) vs juice-checklist.template.yaml.
                         Scan code for literal durations/easings/colours and linear tweens (GS-03).
/feel tune <action>      Propose a feedback stack with numbers (anticipation, impact, hit-stop ms, trauma,
                         particles, sfx cue, follow-through), implement in <feature>.feel.* behind
                         tunables, capture before/after, record final numbers in motion-bible.md.
/feel review             Blind craft review in a fresh context (R-028) using the GS checklist; writes
                         craft-review.yaml; MUST findings block Code Done at slice/ship milestones.
```

## Behavior

```text
1. Clarity first: juice amplifies information, never hides it (GS-05). Shake/flash scale with importance.
2. One parameter at a time; compare captures; keep a debug panel to tweak live when the engine allows.
3. Every change respects reduced-motion (GS-08) and the performance budget (GS-11).
4. Feel numbers live in data/theme and the motion bible — never as scattered literals.
```

## Output format

```text
✨ Feel: <n> actions audited — <k> missing feedback, <m> literal motion values
🎛️ Tuned: <action>: hit-stop <ms>, trauma +<x>, particles <n>, sfx <cue>
🧾 Craft review: MUST open <n> | SHOULD <n> (GS ids)
🔜 Next: <fixes | gate>
```
