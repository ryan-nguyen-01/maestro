---
name: core-loop-prototyping
description: Find the fun fast — greybox prototypes of the core loop, timeboxed experiments, kill criteria, tuning panels, seeded replays, FUN GATE evidence. Use for the prototype milestone, game jams, or testing whether a mechanic is fun before investing in art and content.
category: game
---

# Core Loop Prototyping (find the fun)

Goal: answer ONE question — *is the core verb satisfying and does the loop pull players back?* —
with the least work. Art, menus, save, meta-progression, and content wait for the FUN GATE.

## Rules of the prototype

```text
1. Timebox: hours to a few days per question. If it takes weeks, the question is too big.
2. Greybox: rectangles, circles, one font, placeholder synth sfx (jsfxr). But DO add basic juice —
   a prototype without feedback lies about the fun (minimal: squash on land, hit flash, 1 sfx per action).
3. Kill criteria are written BEFORE building (pitch §10) and judged after, unchanged.
4. Tunables on a live panel (dat.gui-style / engine inspector / debug keys) so feel is tuned in seconds.
5. One seeded RNG + fixed timestep from day one: every bug and every great moment can be replayed.
6. Throwaway is allowed: label the folder `prototype/` and keep the learning, not the code.
```

## Minimal skeleton (any engine)

```text
boot → (no title) → play scene → end state (win/lose/score) → instant restart (≤ 1 s, one key)
debug overlay: fps, seed, time-scale (0.25x/1x/2x), god-mode, tunables panel
```

Instant restart is critical: the faster the retry, the more iterations per playtest minute.

## What to measure at the FUN GATE (playtest-plan template)

```text
time-to-first-fun     seconds until the first successful core action
one-more-go           testers who replay unprompted
mastery signal        does performance improve over 5 tries? (skill expression exists)
confusion points      where testers stop or ask; what they think the goal is
```

Solo developer: the user + bots is valid evidence but labelled; recruit 3-5 outsiders when possible.

## Iteration loop

```text
hypothesis → smallest change → play 5 min → note feel (one sentence) → keep/revert → next
```

Change one parameter at a time. Keep a tuning log (parameter, old, new, why) — it becomes the motion
bible and balance tables later.

## Outcomes

```text
PASS   loop is fun in greybox → vertical slice (art, motion, audio on ONE level)
PIVOT  keep the verb, change the twist/structure/camera — new prototype, new kill criteria
KILL   back to /ideate; record what was learned (memory-update) — this is success, not failure
```

## Anti-patterns

Polishing art before the FUN GATE · building menus/save/settings in a prototype · testing with only
people who already know the game · moving kill criteria after the test · adding features to rescue an
unfun loop (fix the verb instead).
