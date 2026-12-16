---
name: game-ui-hud
description: In-game UI design and implementation — HUD hierarchy and placement, diegetic/spatial/meta UI, menus (title, pause, settings, results), inventory and dialogue boxes, controller/keyboard focus navigation, safe areas and aspect ratios, readability at a glance, themed UI animation with motion tokens, no default widget skins. Use for any game screen, HUD, or menu.
category: game
---

# Game UI & HUD (GS-02, GS-03, GS-08, GS-13)

## HUD hierarchy

```text
Glance (< 0.5 s)   health/danger, ammo/resource, critical timer — near the player's focus or corners
Check (1-2 s)      score, objective, minimap, cooldowns
Menu (paused)      inventory, map, quests, settings
```

Rules: show only what changes decisions; animate changes (number pop, meter drain with a delayed
"ghost" bar); fade the HUD when irrelevant; keep the centre clear for play. Consider diegetic UI (health
as the character's glow, ammo on the weapon) when it fits the pillars — it is more immersive but must
stay readable.

## Screens every game needs (themed, not default)

```text
Boot/splash (short) → Title (press to start — also unlocks web audio) → Main menu → Play →
Pause (resume, settings, restart, quit) → Results / Game over (stats, retry in one press) →
Settings: controls remap, audio buses, display (fullscreen, scale), accessibility (text size,
reduced motion, colour-blind aids, subtitles, difficulty assists), language
```

## Focus navigation (keyboard, gamepad, touch)

```text
- Every interactive element is in a focus graph (explicit up/down/left/right neighbours for grids).
- Visible focus: scale + outline/glow from the art bible (never colour only).
- Confirm/back are consistent on every screen; back always works and never loses progress silently.
- Gamepad: show the right glyphs for the active device (switch automatically on last input).
- Touch: hit areas ≥ 44 px (≈ 7-9 mm); thumb zones for mobile controls; no hover-only info.
```

## Layout

Design at 1920x1080 and check 1280x720, 2560x1440, 4:3, ultrawide, and mobile portrait/landscape as
targeted. Anchor HUD to safe areas (notches, TV overscan ~5 %). Scale text with the text-size option;
test +30 % text expansion for localisation.

## Making UI feel like the game

```text
- Panel shapes, borders, and icon style come from the art bible's shape language.
- Motion from tokens: enter/exit choreography, stagger, focus spring, button press squash (0.94)
  with release overshoot, number count-ups — see game-animation-motion.
- Sound for every UI action (uiTick, confirm, back, error) on the UI bus.
- Background of menus is alive (parallax, ambient particles, the game world blurred) — GS-16.
```

## Implementation notes

Web: DOM/CSS overlay for menus (accessible, crisp text) + canvas HUD for in-world elements, OR fully
in-engine; keep one approach per screen. Phaser/Pixi: bitmap or MSDF fonts for crisp scaling. Godot:
Control nodes + Theme resource built from tokens; focus neighbours set explicitly. Unity: UI Toolkit or
uGUI with a theme ScriptableObject.
