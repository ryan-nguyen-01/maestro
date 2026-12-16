---
name: game-shaders-vfx
description: Shaders and visual effects for games — fragment/vertex shader patterns (GLSL, WGSL, three.js TSL, Godot shading language, Phaser 4 filters), particles, post-processing (bloom, vignette, chromatic aberration, CRT, colour grading), dissolve, outlines, palette swap, distortion, trails; performance budgets and fallbacks. Use for VFX, stylised rendering, or when effects are slow.
category: game
---

# Shaders & VFX

## Effect anatomy (design before code)

```text
Layers      core (bright, small) · body (shape/colour) · secondary (sparks, smoke) · aftermath (decal)
Timing      anticipation glow → burst (frames 0-3) → dissipate (ease-out) — follow motion tokens
Blend       additive for light/energy, alpha for smoke/dust, multiply for shadows/burns
Colour      from palette tokens; hot core near white, falloff into accent hue
Readability effects never hide threats (GS-05); no flashing > 3 Hz (GS-08)
```

## Shader recipes (portable ideas; port to the engine's language)

```glsl
// Dissolve: discard by noise threshold, glowing edge
float n = texture(noiseTex, uv).r;
if (n < uDissolve) discard;
vec3 edge = uEdgeColor * smoothstep(uDissolve + 0.06, uDissolve, n);
fragColor = vec4(base.rgb + edge, base.a);

// Hit flash: mix to white by uniform 0..1 (set 1 for 1-2 frames, then 0)
fragColor = vec4(mix(base.rgb, vec3(1.0), uFlash), base.a);

// Palette swap: grayscale index → palette texture lookup (pixel art variants, team colours)
vec3 c = texture(paletteTex, vec2(base.r, uRow)).rgb;

// 2D outline: sample alpha in 4/8 neighbours, outline where self alpha=0 and neighbour>0
```

Other staples: UV scroll (water, conveyor), sine vertex wobble (foliage, jelly), radial blur on
impact, screen-space distortion (shockwave ring), rim light (3D toon), posterize/dither (stylised),
SDF shapes (crisp procedural UI and effects at any resolution).

## Engine notes (verify against the installed version)

```text
three.js     WebGPURenderer + TSL node materials (`three/webgpu`) with WebGLRenderer fallback;
             post-processing via the RenderPipeline API in recent releases (replaced the older
             PostProcessing class around r183) — check the version's docs before coding.
Phaser 4     new WebGL renderer; filters/shaders API differs from Phaser 3 FX/postFX — read the v4
             changelog/migration notes for the installed minor version.
PixiJS 8     Filter + GlProgram/GpuProgram (WebGL + WebGPU); check the v8 filter docs.
Godot 4      .gdshader (canvas_item / spatial / particles); GPUParticles2D/3D; CompositorEffects for post.
Unity 6      URP Shader Graph / HLSL; VFX Graph (GPU) or Particle System (CPU); URP post volume.
```

## Particles

CPU pools (see game-feel-juice juice-kit) for ≤ a few thousand; GPU particles for more. Emit along hit
normals; vary size/rotation/lifetime; curve size and alpha over life (ease-out); sort or use additive to
avoid sorting cost.

## Performance

```text
- Budget per effect (ms on min_device); profile overdraw (big transparent quads are the usual killer).
- Batch: atlases, shared materials, instancing; avoid per-sprite unique shaders.
- Half-resolution buffers for bloom/blur; limit full-screen passes on mobile (2-3 max).
- Provide a "low" quality path (fewer particles, no post) and auto-select on weak devices.
```
