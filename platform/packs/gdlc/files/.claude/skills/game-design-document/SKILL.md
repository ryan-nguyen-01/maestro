---
name: game-design-document
description: Write the pitch and the living GDD — pillars, MDA analysis, core loop at three scales, mechanics specs with tunables, systems, interactions matrix, content plan. Use when turning a concept into buildable design, adding a mechanic, or when design and code disagree.
category: game
---

# Game Design Document (lean, living)

Templates: `.claude/engine/templates/game-pitch.template.md` (CONCEPT GATE) and `gdd.template.md`.
A GDD is a *decision record for builders*, not a novel. Every section answers: what does the player
do, why is it interesting, what numbers control it, how will we know it works?

## Pillars

Three short statements that RULE THINGS OUT. Test: for each pillar, name a tempting feature it rejects.

```text
Good: "Every action is one touch."  → rejects combo inputs, menus mid-play.
Weak: "Fun gameplay."               → rejects nothing.
```

## MDA (Mechanics → Dynamics → Aesthetics)

Design backwards from the aesthetic (feeling) the player should have, through the dynamics (behaviour
that emerges in play) that produce it, to the mechanics (rules) that create those dynamics.

```text
Aesthetic target   e.g. "tense bluff"
Dynamics needed    hidden information, commitment before reveal, readable tells
Mechanics          face-down plays, a timer to commit, an animation tell 300 ms before reveal
```

The 8 common aesthetics: sensation, fantasy, narrative, challenge, fellowship, discovery, expression,
submission (relaxation). Pick 1-2 primary; the rest are secondary.

## Core loop at three scales

```text
30 s     input → action → feedback → small reward/information → next decision
5 min    a run/level/round: goal, escalation, climax, result screen
Session  progression and reasons to return (unlocks, mastery, story, daily seed)
```

## Mechanic spec (one table row + notes per mechanic)

```text
Verb | Input (per device) | Rules (states, conditions) | Success/failure | Feedback (→ motion bible)
| Tunables (name = start value, file) | Teach → test → twist | Edge cases | Debug view
```

Tunables are NAMED and live in data (`content/balance/*.json` or engine resources): `jump.height = 3.2
tiles`, `dash.cooldown = 0.45 s`. No unnamed magic numbers in code.

## Interactions matrix

List every mechanic on both axes; each cell says what happens when they meet. Empty cells are design
holes; cells that trivialise challenge are dominant strategies to fix.

## Decision density

Count meaningful decisions per minute in the 5-minute loop. Too few → boring; too many → exhausting.
A decision is meaningful when options differ in outcome AND the player can read the difference.

## Keep it living

- When a playtest changes design, update the GDD in the same change (R-026).
- Mark speculative sections `status: hypothesis` until a prototype proves them.
- Cut sections that nobody reads; link to level briefs, economy sheets, bibles instead of duplicating.
