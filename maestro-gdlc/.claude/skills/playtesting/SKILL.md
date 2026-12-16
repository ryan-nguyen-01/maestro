---
name: playtesting
description: Playtest design, execution, and analysis — one question per playtest, plans with thresholds set in advance, silent observation and think-aloud protocols, surveys, FTUE tests, telemetry events, heatmaps and funnels, bot/soak runs, small-sample honesty, synthesizing findings into a gate recommendation. Use for /playtest, FUN/SLICE/SHIP gates, or any "is it fun / clear / balanced?" question.
category: game
---

# Playtesting (GS-12)

Templates: `playtest-plan.template.yaml` (before) and `playtest-report.template.yaml` (after).

## Plan before you play

```text
1. One question ("Do first-time players understand the swap mechanic within 2 minutes?").
2. Observable behaviours that answer it (they swap deliberately at least 3 times without prompts).
3. Metrics + thresholds written now; they never move after results (R-019-QC4).
4. Tasks for the tester; what the observer will record; survey; telemetry events.
5. Build id + device profile; seeds for bots.
```

## Running human sessions

```text
- Say: "We are testing the game, not you. Please think aloud if you can." Then stay silent.
- Do NOT help, explain, or defend. Note timestamp + what happened + what they said.
- Watch for: hesitation, repeated failures at one spot, ignored UI, surprise, laughter, "one more".
- After: short survey (fun 1-7, clarity 1-7, would play again, what was the goal?, best/worst moment).
- 5 testers find most major usability problems; fun signals need more — say so when n is small.
- Solo dev: the user's own sessions + bots are valid but labelled; never invent testers or quotes.
```

## Bots and automation (every build)

```text
Smoke     boot → first playable frame → scripted inputs → end state; screenshot each stage
Soak      N seeded runs with random/scripted/solver input policies; detect crash, softlock (no progress
          for T seconds), NaN positions, out-of-bounds, frame spikes
Solver    for puzzles/levels: verify solvability per seed
Perf      capture fps/frame-time p50/p95/p99 in the heaviest scene on the device profile
```

See game-testing-automation for implementation.

## Telemetry (opt-in, no PII — R-013)

Minimal events: session_start/end, level_start, death{cause, x, y, t}, level_complete{time}, quit{where},
option_changed. Analyse: funnels (where players stop), death heatmaps (where it is too hard or unfair),
time-per-level vs brief, option usage (are assists needed?).

## Synthesis

Rank findings by severity × frequency; attach evidence (clip timestamp, seed, metric). Separate
OBSERVATION ("4/5 missed the door") from INTERPRETATION ("the door blends into the wall") from
RECOMMENDATION ("accent.info rim on exits"). Feed the gate: pass / pivot / kill / not-ready —
game-director recommends, the user decides.
