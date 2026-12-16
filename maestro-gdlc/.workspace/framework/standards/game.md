# Game Standard (GS)

The house bar for every game Maestro GDLC concepts, prototypes, builds, or reviews. It sits on top of
code (CS), design (DS), architecture (AS), and writing (WS): DS still governs menus and forms, CS still
governs code, and GS adds what makes a *game* good — originality, a signature look and motion, feel,
clarity, fairness, and performance. Where GS and DS pull apart inside the game client (motion length, custom
fonts, signature UI), GS wins; DS floor items always hold. Levels: [README.md](README.md). Engine idioms come
from the engine skill (phaser, pixijs, threejs-games, godot, unity, canvas2d-game).

Owners: `game-director` (overall), `art-director` (GS-01..03, 09), `motion-designer` (GS-03, 05),
`game-feel-designer` (GS-04, 06), `game-designer` (GS-06, 07, 10), `accessibility-auditor` (GS-08),
`performance-engineer` (GS-11), `playtest-analyst` (GS-12).

## A. Originality and identity

```text
GS-01 MUST (floor) Original expression. The game never recreates a specific existing game: its name,
             characters, story, levels, art, music, UI, logo, or recognisable look — renamed or not.
             Genres, mechanics, and conventions are shared language and are fine. The pitch records the
             3 nearest games and what is ours. Reference boards inspire; nothing is traced or copied.
GS-02 MUST   Signature look. An art bible defines palette (from tokens), shape language, silhouette
             rules, lighting/value structure, texture/line treatment, and UI style. Every shipped
             screen passes the squint test (readable value hierarchy) and the silhouette test (each
             gameplay-relevant entity identifiable as a black shape). No engine-default UI skin, no
             system/default fonts in shipped screens.
GS-03 MUST   Signature motion. A motion bible defines motion tokens (durations, easing curves, spring
             constants), 2-3 signature moves that are unique to this game (e.g. how UI enters, how the
             hero lands, how rewards burst), and the rule for each motion family (UI, character, FX,
             camera). No linear tweens or stock default easings on anything the player sees, except
             where linear is the design (conveyor, timer bar). Every motion token is used from code
             (theme/), never re-typed as a literal.
```

## B. Feel and feedback

```text
GS-04 MUST   Every player action has feedback. Input → visible response on the next rendered frame;
             each action has at least two channels of feedback (motion + sound, plus haptic where the
             platform has it). Hits, pickups, damage, death, level-up, and UI confirms each have a
             designed feedback stack (see juice-checklist.template.yaml).
GS-05 MUST   Motion serves readability. Anticipation before big actions, follow-through after; squash
             and stretch preserve volume; screen shake and flashes scale with importance (trauma model)
             and never hide information the player needs. Feedback of the same importance looks the
             same everywhere.
GS-06 SHOULD Responsive controls. Coyote time, input buffering, and corner correction where the genre
             expects them; acceleration/deceleration curves tuned and recorded; input latency budget
             <= 1 frame of processing beyond the platform's own.
```

## C. Clarity, challenge, fairness

```text
GS-07 MUST   The player always knows: what the goal is, what just happened, why they failed, and what to
             try next. Teach → test → twist for every new mechanic; no unfair death (unseen off-screen
             hazards, hitboxes larger than the sprite that hurts the player).
GS-08 MUST (floor) Accessible by design: remappable controls, no information carried by colour alone,
             readable text (min 18 px at 1080p equivalent for body, scalable), subtitles/captions for
             speech, reduced-motion option that disables shake/flash/parallax, no flashing above
             3 Hz, pausable anywhere single-player, and difficulty assists where challenge is not the
             point. (Game Accessibility Guidelines "basic" tier as the floor.)
GS-09 MUST (floor) Asset provenance. Every file in assets/ is in assets/MANIFEST.yaml with origin,
             author/tool, license, and originality note; licenses are on the allowed list; AI-assisted
             assets players see/hear are marked, human-edited, and disclosed where the store requires.
GS-10 MUST (floor) Respect the player: no dark patterns (fake urgency, confirm-shaming, obscured costs),
             no pay-to-win in competitive modes, no randomized paid rewards targeted at minors, and
             progression that is completable without spending.
```

## D. Performance and evidence

```text
GS-11 MUST   Performance budget. Target fps (default 60) held on the declared min_device during the
             heaviest scene; no frame over 2x budget during gameplay peaks; object pooling for
             high-frequency spawns; draw calls/texture memory/bundle size budgets recorded in the README
             and checked at the slice and ship gates. Load to playable <= 5 s on web (stated target).
GS-12 MUST   Evidence. "Fun", "feels good", "balanced", "clear" are claims that need a playtest plan
             written before the session and a report after; thresholds are never changed after seeing
             results. Bot runs replay from a seed. Every gate decision cites its report.
```

## E. Polish details (SHOULD unless the pitch says otherwise)

```text
GS-13 SHOULD Scene transitions are designed (no hard cuts between menus and gameplay); loading states
             are themed; pause, game over, and victory screens are part of the art direction.
GS-14 SHOULD Audio is mixed in buses (music, sfx, ui, voice) with ducking; repeated sounds vary in pitch
             and sample; no sound clips at full scale.
GS-15 SHOULD The first 60 seconds are scripted for delight: the player performs the core verb within
             10 seconds of pressing start, and something surprising happens before the minute is up.
GS-16 SHOULD Idle and ambient life: nothing on screen is fully static for long (breathing idles,
             ambient particles, subtle parallax) — within the reduced-motion setting.
```

## Craft review checklist (used by /feel and the slice/ship gates)

```text
Originality   GS-01 nearest-games table present; name search done; no traced/ripped asset
Look          GS-02 squint + silhouette tests on 3 screenshots; palette tokens only; custom fonts
Motion        GS-03 tokens in theme/; signature moves implemented; no stray linear/default easing
Feel          GS-04/05/06 juice checklist MUST items green; shake/flash scaled; controls tuned
Clarity       GS-07 FTUE playtest: goal understood without help; deaths explained
A11y          GS-08 remap, colour-independent cues, text size, reduced motion, flashing
Provenance    GS-09 .workspace/framework/scripts/asset-check.py PASS
Ethics        GS-10 monetization/progression review (if any)
Performance   GS-11 profiler capture on min_device attached
Evidence      GS-12 plan before, report after, thresholds unchanged
```

## How a finding is written

```text
[GS-03][MUST] game/client/src/ui/menu.ts:42 — menu panel slides in with a linear 300 ms tween;
  the motion bible's ui-enter token is 420 ms easeOutBack(1.4) with a 40 ms stagger.
  Fix: use theme.motion.uiEnter and stagger children by theme.motion.stagger.
```
