---
name: game-ideation
description: Generate, research, and score ORIGINAL game concepts — verb-first design, twist/constraint decks, genre x unexpected-domain mashups, toy-first and emotion-first methods, concept cards, distance-from-nearest-games check. Use for /ideate, brainstorming game ideas, game jams, or when a pitch feels derivative.
category: game
---

# Game Ideation

Ideas are cheap; the skill is generating MANY, killing most quickly, and developing the few with a
clear fun hypothesis and real distance from existing games (GS-01). Output: concept cards in
`docs/game-design/concepts/` (format in `/ideate`).

## Engines of ideas (use 3+ per session, not just one)

```text
1. Verb-first       Pick a satisfying physical verb (swing, stack, fold, rewind…). Ask: what is the
                    best 1-second version of doing this? Build the world around that moment.
2. Twist decks      python3 scripts/ideate.py --count 12 — verb x twist x world x feeling x constraint.
                    Treat a card as a provocation; keep any fragment that sparks, discard the rest.
3. Constraint first One button / no text / single screen / 3 colours / no fail state. Constraints
                    force invention and shrink scope.
4. Domain transplant A real activity with an inner game (bonsai pruning, train dispatch, knitting,
                    tide charts) + a known genre grammar = fresh but learnable.
5. Inversion        Take a genre convention and flip it: you are the dungeon; winning makes things
                    calmer; the enemy is the timer; you play the level backwards.
6. Emotion first    Start from a feeling (tense bluff, cosy order) → which verbs/systems produce it (MDA).
7. Toy first        Make something fun to poke with no goal (springy blob, sand, light beams); add rules
                    only after people play with it unprompted.
8. System collision Two systems that rarely meet (rhythm + tactics, gardening + stealth); find the
                    single rule where they interlock.
```

## Developing a seed into a card

```text
Hook          one sentence a stranger repeats correctly ("Rewind the tide to rescue sea creatures
              before the pool dries").
Fun hypothesis "The fun is <specific moment>, because <why it is satisfying>." Must be testable in a
              greybox prototype within days.
30-s loop     verb → feedback → micro-reward → next decision.
Great moment  the juice beat in frames + sound (this is what the trailer would show).
Look & motion one palette mood (scripts/palette.py), one shape family, one signature move.
Distance      nearest 3 games: what we share (genre/mechanic — fine) vs what is ours.
Scope tier    jam | prototype | slice | full — and what would be cut first.
Biggest risk  the assumption most likely to be false.
```

## Research (lightweight, cited)

- Search for the hook in plain words + the genre: are there many near-identical games? (saturation)
- Look at what players praise/complain about in the genre (reviews, forums) — needs, not features.
- Check the working title and character names for collisions (stores, trademarks search) — GS-01.
- Never paste numbers without a source; "unknown" is acceptable.

## Scoring (1-5 each, write one line of reason)

```text
Hook clarity · Fun hypothesis strength · Originality distance · Juice potential · Art/motion
opportunity · Scope fit (team/time) · Audience pull
```

Recommend ONE with reasons; present 3-5. The user decides; then CONCEPT GATE (game-pitch template).

## Anti-patterns

- "X but with Y" where X is a specific game — that is a clone with a hat. Rewrite using the genre
  grammar, not the title.
- Feature lists instead of a moment. If you cannot describe the great moment, there is no game yet.
- Big-scope ideas for a jam (open world, MMO, 40 hours). Scope tier is part of the idea.
- Theme-only ideas (cool setting, no verb). The verb carries the fun; theme makes it memorable.
