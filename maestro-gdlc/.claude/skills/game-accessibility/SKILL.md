---
name: game-accessibility
description: Game accessibility by design — remapping and alternative inputs, text size and readability, colour-independent cues and colour-blind support, subtitles and captions, reduced motion and photosensitivity (flashing limits), difficulty assists, cognitive load and reminders, audio cues, accessibility settings menu and testing. Use for every game screen and mechanic, the slice/ship gates, and accessibility reviews.
category: game
---

# Game Accessibility (GS-08 floor)

Floor = the "basic" tier of the Game Accessibility Guidelines plus the items below; aim higher where
cheap. Accessibility helps everyone: remapping, subtitles, and assists are used by many non-disabled
players too.

## Motor

Full remap for every input device; hold ↔ toggle options; no required rapid repeated presses (offer
hold); adjustable timing windows (QTEs off or slowed); one-handed or simplified presets where possible;
pause anywhere in single-player; aim assist / auto-target options when aiming is not the point.

## Vision

```text
Text      body ≥ 18 px at 1080p equivalent, scalable (100-200 %), high contrast on a backing plate
Colour    never the only cue — add shape, icon, pattern, or position (danger = red AND spikes)
          colour-blind filters are a fallback; designing colour-independent cues is the fix
          (scripts/palette.py checks player vs danger under protan/deutan/tritan)
Clarity   high-contrast mode/outlines option; adjustable HUD scale and opacity; screen shake off
```

## Hearing

Subtitles on by default for speech with speaker names, background box, size options; captions for
important sounds ([footsteps behind]); visual indicators for directional audio; separate volume sliders
(music/sfx/voice/ui); no gameplay information conveyed by sound alone.

## Photosensitivity and motion (reduced motion)

No full-screen flashing above 3 Hz; avoid large high-contrast red flashes; reduced-motion setting
(respects OS `prefers-reduced-motion` by default) disables shake, parallax, large camera moves, and
replaces flashes with soft pulses; FOV/motion-blur options in 3D; optional camera smoothing.

## Cognitive

Clear objectives and reminders (pause screen shows current goal); consistent controls; tutorials
replayable; difficulty assists (slow-mo, extra health, skip section) without shaming; save often;
avoid time pressure in menus; simple language.

## Settings menu (minimum)

Controls (remap, toggles, sensitivity) · Audio (bus sliders, subtitles, captions) · Display (text size,
HUD scale, contrast, colour aids) · Motion (reduced motion, shake, flashes) · Difficulty/assists.
Accessible on first launch (before gameplay) and navigable with every input device.

## Testing

Play the slice with: keyboard only, gamepad only, sound off, greyscale + colour-blind simulation, 200 %
text, reduced motion on. accessibility-auditor reviews; findings cite GS-08 / DS ids.
