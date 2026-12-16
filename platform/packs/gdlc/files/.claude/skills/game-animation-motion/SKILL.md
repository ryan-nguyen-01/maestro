---
name: game-animation-motion
description: Design and implement the game's motion identity — the 12 animation principles applied to games, motion tokens (durations, easings, springs), signature moves, UI transitions and choreography, character animation timing, procedural animation (springs, IK, verlet, sine life), reduced-motion variants. Use for /art-direction motion bible, menus/HUD animation, character animation, or when motion looks stiff or generic.
category: game
---

# Game Animation & Motion Design (GS-03, GS-05, GS-08)

Beautiful motion is a SYSTEM: a small set of tokens, 2-3 signature moves, and rules — applied
everywhere through code. Token module reference: [references/motion-tokens.ts](references/motion-tokens.ts).

## The 12 principles, game edition

```text
Squash & stretch   volume-preserving deformation on impacts/jumps (sx = 1/sy)
Anticipation       wind-up before big actions; telegraphs for enemy attacks (fairness, GS-07)
Staging            one focal motion at a time; dim/blur what does not matter now
Pose-to-pose       key poses first; for games: readable key poses at gameplay-relevant frames
Follow-through     hair/cloth/tails/UI children lag and settle (springs)
Slow in / out      no linear motion except mechanical things (conveyors, timers)
Arcs               natural motion moves on arcs; tween x and y with different easings
Secondary action   blink, breathe, dust, ear twitch — life without changing gameplay
Timing             frames carry weight: fewer frames = snappy, more = heavy
Exaggeration       push poses 20-30 % beyond realistic for readability at game scale
Solid drawing      consistent volumes/perspective — silhouette stays readable while moving
Appeal             clear shapes, a recognisable signature in how THIS game moves
```

## Motion tokens (define once, use everywhere)

```text
Durations  instant 60-90 · quick 140-180 · base 240-320 · slow 420-520 · scene 600-900 ms
Easings    out (enter), in (exit), inOut (move between), overshoot/back (reward, pop),
           anticipate (pull back then go) — named after their ROLE, not their curve
Springs    snappy (k 500-700, d 24-30) · wobbly (k 250-350, d 10-14) · lazy (k 120, d 16)
Stagger    25-60 ms between siblings; cap total stagger at ~300 ms
Distance   entering elements travel 8-24 px (UI) — big travel feels slow
```

Choose a PERSONALITY and bias the tokens: snappy (short, outQuart, stiff springs), bouncy (overshoot,
wobbly springs), heavy (long anticipation, slow-in, hard stops + shake), floaty (long, sine, low
gravity), glitchy (stepped/quantised easing, RGB split, frame skips).

## Signature moves (what makes motion "ours")

Design 2-3 moves no default library would produce, tied to the theme, and reuse them across UI and
gameplay so the game has a motion "accent". Examples of the *kind* (invent your own):

```text
- Paper world: panels unfold corner-by-corner (rotateX/Y per corner, 40 ms stagger, easeOutBack 1.3)
- Liquid world: UI and pickups wobble with a 2-mode spring on contact; transitions are a ripple wipe
- Clockwork world: motion is stepped (6 steps per move) with a tiny overshoot tick and a click sfx
Spec each with: trigger, frames/timing, easing/spring, sound, reduced-motion variant.
```

## UI choreography

```text
Enter:  container first (fade+scale 0.96→1, base, out), children stagger in (8-16 px rise)
Exit:   faster than enter (≈ 70 %), use `in` easing, children leave together
Focus:  scale 1.04-1.08 with snappy spring + glow/outline; never only colour (GS-08)
Numbers: count up with outCubic, pop scale 1.15 on change, colour pulse by direction (+/-)
Hierarchy: the most important element arrives first or last — never all at once
Transitions between scenes: designed (wipes, irises, shape morph in the art bible's shapes), < 900 ms
```

## Character animation (2D frames or 3D clips)

```text
Idle      breathing 1.5-3 s loop (2-4 px / 2-3 %); blink every 2-6 s randomised
Run       6-8 frames at 10-14 fps (2D) — sync footstep sfx to contact frames
Jump      anticipation 2-3 frames · take-off stretch · apex hang pose · fall · land squash 2-4 frames
Attack    wind-up (telegraph) → active frames (hitbox) → recovery; readable from silhouette
Hurt/death clear, short, with hit-stop and flash; death has a beat of stillness before the result
```

Procedural animation adds life cheaply: springs on scale/rotation, sine "breathing", look-at with
spring, 2-bone IK for feet/arms, verlet chains for tails/ropes/cloth strips, procedural lean into
acceleration (rotation = velocity.x × k).

## Implementation rules

- Animation reads tokens from `theme/motion.*`; literals in feature code are GS-03 findings.
- Gameplay-relevant timing (hitboxes, i-frames) lives in data, not in animation curves alone.
- Prefer springs for interactive/interruptible motion; tweens for scripted sequences.
- Reduced motion: replace shake/parallax/large travel with fades and colour pulses; keep durations short.
- Engine idioms: GSAP / Phaser tweens & timelines / Pixi ticker / Godot Tween & AnimationPlayer /
  Unity Animator + DOTween-style tweens — always mapped to the same tokens.
