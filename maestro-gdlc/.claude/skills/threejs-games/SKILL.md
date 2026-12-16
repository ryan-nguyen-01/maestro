---
name: threejs-games
description: Build 3D (and 2.5D) web games with three.js — WebGPURenderer + TSL node materials with WebGL2 fallback, scene/camera/renderer setup, fixed-step loop with setAnimationLoop, glTF assets from Blender optimized with gltf-transform, instancing, physics (Rapier), stylised looks (toon, outlines, low-poly flat shading), post-processing, performance budgets. Use for three.js projects, React Three Fiber games, or 3D web prototypes.
category: game
---

# three.js for games

**Version check** (`npm view three version`): the WebGPU path (`three/webgpu`, TSL) evolves quickly;
post-processing moved to the RenderPipeline API around r183. Read the docs/examples of the installed
release before coding; pin the version.

## Setup (WebGPU with fallback)

```ts
import * as THREE from "three/webgpu";            // WebGPURenderer falls back to a WebGL2 backend
const renderer = new THREE.WebGPURenderer({ antialias: true });
await renderer.init();
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 200);
renderer.setAnimationLoop(frame);                 // drive the fixed-step accumulator inside `frame`
```

Use classic `import * as THREE from "three"` + WebGLRenderer when you rely on GLSL ShaderMaterial or
libraries that do not support the WebGPU path yet.

## Assets

Blender (blender-3d-pipeline) → `.glb` → `gltf-transform optimize in.glb out.glb --compress meshopt
--texture-compress webp` → `GLTFLoader` (+ MeshoptDecoder). Keep scale (1 unit = 1 m), +Y up, applied
transforms, named nodes for gameplay hooks. Animations via `AnimationMixer`; blend with crossFade.

## Stylised looks (cheap and distinctive)

Flat-shaded low-poly (`flatShading: true`), toon (MeshToonMaterial / TSL step lighting with a gradient
map), inverted-hull outlines or post outline pass, vertex colours instead of textures, fog for depth and
palette unity, emissive accents + selective bloom, orthographic camera for diorama/isometric looks.

## Physics & performance

Rapier (`@dimforge/rapier3d-compat`) for rigid bodies; or simple custom kinematics for arcade feel.
InstancedMesh for repeated props; merge static geometry; frustum culling on; LOD; texture atlases; cap
pixel ratio at 2 (lower on mobile); watch `renderer.info` draw calls; shadows only from one light, small
map, baked where possible.

## React Three Fiber

R3F + drei is fine for UI-heavy 3D; keep the simulation outside React state (refs/stores) and step it in
`useFrame` with the accumulator — React re-renders must never drive gameplay.
