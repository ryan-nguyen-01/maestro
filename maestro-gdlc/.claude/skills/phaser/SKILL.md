---
name: phaser
description: Build 2D web games with Phaser 4 (stable since April 2026; also covers Phaser 3 projects) — game config, scenes and transitions, Arcade/Matter physics, tweens/timelines with motion tokens, cameras (follow, shake, flash), input incl. gamepad, texture atlases, pixel-art settings, filters, audio unlock, Vite + TypeScript setup, headless smoke hooks. Use for Phaser projects or when choosing a fast 2D web stack.
category: game
---

# Phaser (4.x; 3.x notes)

**Version check first** (R-030-01): `npm view phaser version`; read the installed version's changelog in
`node_modules/phaser/changelog/` before using APIs that changed in v4 (renderer rewrite; the v3 FX/
postFX + mask systems were reworked into filters; several Geom/legacy classes removed). Do not port v3
snippets blindly.

## Setup (Vite + TypeScript)

```bash
npm create vite@latest game/client -- --template vanilla-ts && cd game/client && npm i phaser
```

```ts
import Phaser from "phaser";
new Phaser.Game({
  type: Phaser.AUTO, parent: "app", width: 480, height: 270,          // low-res base for pixel art
  pixelArt: true, roundPixels: true, backgroundColor: theme.color.bgDeep,
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 900 }, debug: false } },
  input: { gamepad: true },
  scene: [BootScene, TitleScene, PlayScene, UIScene, ResultsScene],
});
```

## Structure (code-layout.md)

Scenes = flow only (boot/title/play/results); a parallel `UIScene` for HUD; gameplay in
`features/<f>/{logic,view,feel}`; the simulation core runs on a fixed step driven from `update(time,
delta)` with the accumulator (game-architecture). Use the scene's event emitter or your typed bus.

## Feel with Phaser APIs (values from motion tokens)

```ts
this.tweens.add({ targets: hero, scaleX: 1.25, scaleY: 0.78, duration: dur.instant, yoyo: true, ease: "Quad.easeOut" });
this.cameras.main.startFollow(hero, true, 0.12, 0.12);   // lerp — or drive scroll with your own spring
this.cameras.main.shake(dur.quick, 0.004);               // or apply juice-kit Shake offsets to camera scroll
this.cameras.main.flash(60, 255, 255, 255);              // heavy events only (GS-08)
this.tweens.chain({ targets: panel, tweens: [/* enter choreography */] });   // timelines/chains
```

Prefer the juice kit's trauma shake + GameClock hit-stop for full control; map easings to tokens (no
default "Linear" on visible motion).

## Assets

Texture atlases (free-tex-packer-cli / Aseprite JSON) → `this.load.atlas(...)`; Aseprite tags →
`this.anims.createFromAseprite(key)`; bitmap fonts for crisp HUD; audio as webm/ogg + m4a fallback;
first user input unlocks audio (title "press to start").

## Physics

Arcade for platformers/top-down (AABB, fast); Matter for rotation/joints (heavier). Tune gravity and
velocities from GDD tunables; use `setMaxVelocity`, custom acceleration/deceleration for feel; coyote and
buffer live in your input/feature logic, not physics.

## Testing hook

Expose `window.__game` (state, seed, errors) in dev/test builds; read `?seed=&bot=&fast=` params;
Playwright smoke per game-testing-automation.
