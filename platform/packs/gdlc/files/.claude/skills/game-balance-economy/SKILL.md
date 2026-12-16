---
name: game-balance-economy
description: Balance and economy design — difficulty and reward curves (linear, polynomial, exponential, logistic), flow channel, progression pacing, faucets and sinks, drop tables and pity timers, build diversity and dominant strategies, simulation-based balancing, dynamic difficulty and assists, ethical monetization. Use for tuning numbers, progression, upgrades, currencies, or when a game is too easy/hard/grindy.
category: game
---

# Balance & Economy (GS-10)

## Curves as formulas in data

```text
Linear        cost = a + b·n                      simple, predictable (early game)
Polynomial    cost = a·n^p (p 1.5-2.5)            common for upgrades/XP; keeps pace with power
Exponential   cost = a·r^n (r 1.07-1.15)          idle/incremental games; pair with multipliers
Logistic      soft cap — growth that saturates    stats that must not run away
Piecewise     hand-tuned plateaus + spikes         boss gates, world transitions
```

Store parameters in `content/balance/*.json`; generate tables with a script so a change of `p` updates
everything; never hand-edit 50 numbers.

## Flow and difficulty

Keep challenge slightly above skill (flow channel). Use a sawtooth: each world ramps then resets lower
with a new mechanic. Expose difficulty knobs (enemy hp/damage/speed/aggression, timer length, spawn
rate) and assists (slow-mo, extra hits, skip) — assists are an accessibility feature (GS-08), not a
punishment. Dynamic difficulty: adjust subtly and boundedly (e.g. ±15 %) from recent deaths/time, never
invisibly in competitive modes.

## Economy (faucets and sinks)

```text
Faucets  rewards per minute by activity → map them; avoid one activity dominating
Sinks    upgrades, consumables, cosmetics, rerolls → must scale with faucets or inflation hits
Checks   time-to-next-unlock per stage (target band, e.g. 2-5 min early, 10-20 min late)
         currency on hand over time (no runaway hoarding, no starvation walls)
```

## Randomness that feels fair

Drop tables with weights in data; pity timers / bad-luck protection (guarantee after N misses);
shuffle-bag instead of pure random for critical drops; show odds when money is involved (store rules
and GS-10).

## Simulate before playtesting

Write a headless sim (reuse the game's core with the seeded RNG) or a spreadsheet to run 1000 runs per
build/strategy: win rates, time to complete, resource curves, dominant builds (one option picked > 60 %
by an optimiser = imbalance). Playtests then validate the *feel* of numbers the sim already sanity-checked.

## Ethical monetization (floor)

No pay-to-win in competitive modes; no fake urgency/confirm-shaming; prices in real currency visible;
no randomized paid rewards aimed at minors; the game is completable without paying; respect refund and
regional rules. Premium (one price) or cosmetics-only are the safest defaults for small teams.
