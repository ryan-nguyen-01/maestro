---
name: game-feel-juice
description: Engineer game feel — input responsiveness, feedback stacks, hit-stop, trauma-based screen shake, squash and stretch, particles, camera kick, coyote time, input buffering, haptics — with numbers and a reusable engine-agnostic juice kit. Use when controls feel floaty/stiff, impacts feel weak, for /feel passes, and for every new player action.
category: game
---

# Game Feel & Juice (GS-04..06)

Juice = amplified, layered feedback that makes actions feel immediate and meaningful. It amplifies
clarity; it never replaces it. Reference implementation (TypeScript, engine-agnostic):
[references/juice-kit.ts](references/juice-kit.ts) — easing, springs, trauma shake, hit-stop clock,
particle pool, flash, number pop. Copy into `game/client/src/fx/` and drive it from theme tokens.

## The feedback stack (design every action with it)

```text
INPUT        response on the next rendered frame (pressed state, pose change, sound start)
ANTICIPATION 2-6 frames wind-up for big actions (pull back, crouch, charge glow)
IMPACT       contact frame: flash (1-2 frames white/tint), scale punch, hit-stop, particles on the
             hit normal, impact sfx (layered: transient + body + tail), camera kick, haptic pulse
FOLLOW       recoil/knockback, settle with spring overshoot, dust, debris decay, UI echo (number
THROUGH      pop, combo tick, meter fill)
AFTERMATH    persistent trace: scorch, dent, shell casing, score change — the world remembers
```

Scale every channel by IMPORTANCE (low / medium / high). If everything shakes, nothing matters.

## Numbers that usually work (starting points — tune in playtests, record in motion bible)

```text
Hit-stop         light 30-50 ms · medium 60-90 ms · heavy/kill 100-160 ms (freeze sim, keep
                 render + particles + sfx). Implement via the core clock's time-scale, not sleeps.
Screen shake     trauma model: trauma 0..1, add 0.2-0.6 per event, decay ~1.5-2.5 /s;
                 shake = trauma² × max; offset max 8-16 px (1080p), rotation max 1-3°; use smooth
                 noise (Perlin/sin-sum), not white noise. Off in reduced-motion.
Squash/stretch   land: scaleY 0.7-0.8, scaleX 1.2-1.3 (preserve area), recover with spring
                 (k≈400-600, d≈15-25) in 120-200 ms. Jump take-off: stretch 1.2 on Y.
Flash            1-2 frames full white/tint on the hit sprite; screen flash only for heavy events
                 and never more than 3 per second (GS-08).
Particles        burst 6-20 along the hit normal, lifetime 200-500 ms, ease-out speed, shrink to 0.
Camera           follow with critically damped spring or lerp 8-12 /s; look-ahead 10-20 % of
                 screen in move direction; kick 2-6 px opposite to the hit.
Coyote time      80-120 ms after leaving a ledge, jump still allowed.
Input buffer     100-150 ms: a press slightly early still executes when legal.
Jump             variable height (release early → cut upward velocity ×0.5); higher gravity on fall
                 (×1.5-2.5) for a snappy arc; apex hang (gravity ×0.5 near zero vertical velocity).
Acceleration     reach top speed in 4-8 frames (snappy) or 12-20 (weighty); decelerate faster than
                 you accelerate for precise control.
SFX variation    pitch ±5-10 % and 2-4 sample variants per frequent sound; never retrigger the
                 identical sample within 50 ms.
Haptics          gamepad rumble 40-120 ms, intensity by importance; mobile: short taps only.
```

## Process (/feel tune <action>)

```text
1. Capture before (video/gif via ffmpeg or engine recorder) + measure input→response frames.
2. Fill the juice-checklist row for the action (MUST items first).
3. Add ONE channel at a time, tune, compare captures side by side.
4. Check readability: can the player still see threats during the effect? (GS-05)
5. Record final numbers in motion-bible.md §5 and as tokens/data — never as literals in feature code.
6. Verify reduced-motion variant and performance (pooling, no per-frame allocation).
```

## Anti-patterns

Shake on every event · long hit-stop on frequent hits (feels laggy) · particles that hide enemies ·
linear tweens · identical sound repeated · effects that change game state (except hit-stop through the
clock) · juice added before the core loop is fun (it can mask an unfun loop).
