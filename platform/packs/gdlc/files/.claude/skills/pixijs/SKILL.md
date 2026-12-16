---
name: pixijs
description: Build 2D web games and rich interactive graphics with PixiJS 8 (WebGL + WebGPU renderer) — async Application init, ticker-driven fixed-step loop, Assets loader and spritesheets, Containers and render groups, Graphics v8 API, filters, BitmapText, particle containers, pixel-art scaling, performance. Use for PixiJS projects or custom engines needing fast 2D rendering.
category: game
---

# PixiJS 8

Pixi is a renderer, not a full engine: you bring the loop, scenes, input, physics, audio. That makes it
ideal for bespoke visual styles and juicy UI-heavy games. **Check the installed version** (`npm view
pixi.js version`; 8.x line in 2026) and the v8 migration guide — v7 snippets often break.

## Setup

```ts
import { Application, Assets, Sprite, Container, Graphics } from "pixi.js";
const app = new Application();
await app.init({ width: 1280, height: 720, background: theme.color.bgDeep, antialias: true,
                 resolution: devicePixelRatio, autoDensity: true });        // preference: "webgpu" | "webgl"
document.getElementById("app")!.appendChild(app.canvas);
await Assets.load(["atlas.json", "font.fnt"]);
```

## Loop

```ts
let acc = 0; const STEP = 1 / 60;
app.ticker.add((ticker) => {
  const dt = Math.min(ticker.deltaMS / 1000, 0.25);
  acc += clock.simDt(dt);
  while (acc >= STEP) { sim.update(STEP); acc -= STEP; }
  view.sync(sim, acc / STEP); fx.update(dt);
});
```

## v8 essentials

```text
Graphics      new Graphics().rect(x, y, w, h).fill(color) / .circle(...).stroke({ width, color })
              (shape first, then fill/stroke — the v7 beginFill/drawRect API is gone)
Text          BitmapText for HUD numbers (fast); Text for menus; load fonts via Assets
Containers    scene graph; isRenderGroup for big static/moving layers (GPU transforms)
Particles     ParticleContainer + Particle for thousands of simple sprites
Filters       built-in (blur, color matrix, displacement) + custom Filter with GlProgram/GpuProgram
Pixel art     TextureStyle default scaleMode 'nearest' (check API name in the installed version),
              integer scaling of a low-res render texture
```

## Feel

Use the juice kit (tweens/springs/shake/particles) on container properties; GSAP also works with Pixi
objects (PixiPlugin). Keep a UI layer Container above the world; apply camera shake to the world
container only so the HUD stays readable (GS-05).
