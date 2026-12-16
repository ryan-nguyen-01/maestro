---
name: game-input-controls
description: Input and controls — action mapping across keyboard/mouse, gamepad, and touch; rebinding; input buffering and coyote time; dead zones and response curves; device glyph switching; virtual touch controls; latency measurement. Use when implementing controls, adding gamepad/touch support, remapping, or when controls feel unresponsive.
category: game
---

# Input & Controls (GS-06, GS-08)

## Action map (never read raw keys in gameplay code)

```ts
type Action = "move_x" | "move_y" | "jump" | "dash" | "attack" | "pause" | "confirm" | "back";
const bindings = {
  keyboard: { jump: ["Space", "KeyZ"], dash: ["ShiftLeft", "KeyX"], pause: ["Escape"] },
  gamepad:  { jump: ["A"], dash: ["RB"], pause: ["Start"] },   // standard mapping
};
// input layer → { pressed, held, released, value } per action per tick → commands to the sim
```

Engines: Godot InputMap actions; Unity Input System action assets; Phaser/Pixi — build this layer
(keyboard events + Gamepad API polled once per frame + pointer events).

## Responsiveness

```text
Buffer        store a press for 100-150 ms; execute when it becomes legal (landing, cooldown end)
Coyote        allow jump 80-120 ms after leaving ground
Corner fix    nudge the player around ledge corners by a few px on jump/dash
Latency       poll input at the start of the frame; act in the same tick; render next frame;
              measure with a high-speed capture or input-to-photon tooling when it matters
```

## Gamepad

Radial dead zone (~0.15-0.25) with rescaling so movement starts smoothly; response curve (squared) for
fine aim; trigger thresholds; rumble by importance; detect device changes and switch glyphs on the last
used device. Browser: Gamepad API requires a button press before the pad appears.

## Touch

Virtual stick (floating, appears where the thumb lands) or gesture controls designed for touch;
hit areas ≥ 44 px; never require multi-finger precision for core actions; handle pause on visibility
change and on incoming interruptions.

## Accessibility

Full remapping (including mouse buttons and pad), hold-to-toggle alternatives, one-handed presets where
feasible, adjustable repeat/hold timings, no required rapid tapping (offer hold), and no information
only in rumble (GS-08).
