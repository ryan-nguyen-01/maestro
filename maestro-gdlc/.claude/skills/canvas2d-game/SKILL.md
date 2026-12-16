---
name: canvas2d-game
description: Zero-dependency HTML5 Canvas 2D games for jams and fast prototypes — single-file loop, fixed timestep, input, seeded RNG, simple collision, camera with shake, pixel-perfect scaling, sprites from code, WebAudio sfx, and a path to grow into Phaser/Pixi. Use for greybox prototypes, game jams, tiny web games, or teaching.
category: game
---

# Canvas 2D (vanilla) games

The fastest route to a playable greybox: one HTML file, no build step, iterate in seconds. Grow into
Phaser/Pixi when you need atlases, scenes, or heavy rendering.

## Skeleton

```html
<canvas id="c" width="320" height="180"></canvas>
<script type="module">
import { GameClock, Shake, Particles, Spring } from "./fx/juice-kit.js";   // from game-feel-juice
const cv = document.getElementById("c"), g = cv.getContext("2d");
g.imageSmoothingEnabled = false;                              // pixel crisp
function fit() { const s = Math.max(1, Math.floor(Math.min(innerWidth / cv.width, innerHeight / cv.height)));
  cv.style.width = cv.width * s + "px"; cv.style.height = cv.height * s + "px"; }
addEventListener("resize", fit); fit();
const keys = new Set(); addEventListener("keydown", e => keys.add(e.code)); addEventListener("keyup", e => keys.delete(e.code));
const clock = new GameClock(), shake = new Shake(4, 1), fx = new Particles(256);
const STEP = 1 / 60; let acc = 0, last = performance.now();
function frame(now) {
  const dt = Math.min((now - last) / 1000, 0.25); last = now;
  acc += clock.simDt(dt); while (acc >= STEP) { update(STEP); acc -= STEP; }
  shake.update(dt); fx.update(dt); draw(); requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
</script>
```

## Rendering tips

Draw world with `g.save(); g.translate(Math.round(-camX + off.x), Math.round(-camY + off.y)); g.rotate(off.angle) … g.restore()`
then HUD without the shake transform. Pre-render static layers to offscreen canvases. Sprites from code:
draw paths/rects into an offscreen canvas once, then `drawImage`. Use palette tokens only.

## Collision

AABB for most jam games; circle-circle for bullets; spatial grid when > 200 entities; resolve axis by
axis for platformers (move x → resolve, move y → resolve).

## Growing up

When the prototype passes the FUN GATE, keep the pure sim core and port the view/feel layer to the
chosen engine; the juice kit and motion tokens move with it.
