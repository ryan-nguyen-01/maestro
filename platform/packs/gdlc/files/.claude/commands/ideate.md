---
description: "Generate and research original game concepts as concept cards; the user picks"
argument-hint: "[seed idea | theme | constraint] [--count N]"
---

# /ideate

## Purpose

Turn a vague wish ("a cozy game", "something with gravity", "a game for my kid") — or nothing at all —
into 5-10 **original** concept cards the user can compare and pick from. Ideation is cheap; committing is
expensive. This command never writes code.

## Responsible agent

coordinator (advisors: game-director, game-designer, discovery-analyst; tech-researcher for tool/engine fit)

## Behavior

```text
1. Read the seed (user words, constraints: platform, session length, team size, deadline, audience).
2. Generate candidates from several engines of ideas (skill: game-ideation):
   - decks: python3 .workspace/framework/scripts/ideate.py --count 12 --seed <n> [--theme <t>] [--verb <v>]
   - verb-first, constraint cards, genre x unexpected-domain, mechanic inversion, "real activity as game",
     emotion-first, toy-first (a thing that is fun to poke before it has rules).
3. Quick research per surviving card (discovery-analyst): nearest existing games (for DISTANCE, never to
   copy), audience signals, current genre saturation. Cite sources; mark unknowns.
4. Score each card: hook clarity, fun hypothesis, originality distance (GS-01), scope fit, juice
   potential (does the core verb have a satisfying moment?), art/motion opportunity.
5. Write cards to docs/game-design/concepts/<date>-<slug>.md (card format below) and present the top 3-5
   with one recommendation and why. The user picks / merges / asks for more.
6. Picked card -> CONCEPT GATE (pitch via game-pitch.template.md) — not code.
```

## Concept card format

```text
Title (working)       | Hook (one sentence)
Core verb + twist     | Feeling we want      | Player fantasy
30-second loop        | What makes a great moment (the juice beat)
Look & motion seed    | palette mood + shape family + one signature move
Nearest games (3)     | shared: genre/mechanic  | ours: twist/setting/characters/look
Scope tier            | jam | prototype | slice | full     | Biggest risk
```

## Must not

```text
Do not propose a recreation of a specific existing game (name, characters, art, music, levels, look).
Do not present research numbers without a source.
Do not start building; ideation ends at a user choice.
```

## Output format

```text
💡 Ideas: <n> cards written to docs/game-design/concepts/
🏆 Top picks: 1) <title> — <hook> (why)  2) …  3) …
🎯 Recommendation: <title> because <reason>
🔜 Next: pick one (or merge) → CONCEPT GATE pitch
```
