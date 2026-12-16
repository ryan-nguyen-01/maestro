---
name: game-narrative
description: Narrative design for games — original worlds and characters, tone, story structure tied to gameplay beats, environmental storytelling, ludonarrative harmony, branching dialogue with Ink or Yarn Spinner, barks, text length and localisation, naming. Use for story, lore, dialogue, quests, characters, or naming — always original IP.
category: game
---

# Game Narrative (original IP only — GS-01)

## Story through play

Order of preference: verbs (what the player does tells the story) → spaces (environmental
storytelling: arrangements, traces, before/after) → short barks and visual moments → text/dialogue.
Keep ludonarrative harmony: the mechanics should not contradict the story (a pacifist hero who earns
points for killing is a conflict to resolve).

## World & characters

```text
World rules     3-5 rules that make this world different (what is scarce, what is magic, who rules)
Tone            3 adjectives + 1 reference feeling (not a reference game)
Characters      want (external goal) · need (inner change) · voice (3 speech traits) · silhouette
                note for art · relationship to the player's verb
Names           invent with a naming scheme (language roots, sound palette); search them (stores,
                trademarks) before proposing — no collisions with known characters
```

## Structure tied to gameplay

Map story beats onto the level/world pacing curve: inciting moment early (in the first 60 s — GS-15),
reveals at world transitions, climax with the boss, resolution on the results/ending screen. Each new
mechanic can carry a story reason.

## Dialogue implementation

Ink (inkle) or Yarn Spinner for branching dialogue — both have runtimes for web/Godot/Unity; store
scripts in `game/client/src/content/dialogue/`. Variables shared with game state through a narrow API.
Barks (short lines) for reactions, randomised with no immediate repeats.

## Writing for games

Lines ≤ 2 short sentences per box; ≤ 3 boxes before the player acts again; skippable and replayable
from a log; speaker names; +30 % length budget for localisation; no text baked into images; strings in
localisation files from day one.
