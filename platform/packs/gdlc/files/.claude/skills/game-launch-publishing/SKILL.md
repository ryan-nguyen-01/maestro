---
name: game-launch-publishing
description: Ship and publish a game — build pipelines per platform (web/PWA, desktop via Electron/Tauri or engine export, mobile), itch.io with butler, Steam basics (store page, capsules, AI disclosure, playtest), web hosting, store page assets (capsule art, screenshots, GIFs, trailer), pricing, press kit, release checklist, post-launch patches. Use for the SHIP GATE, building releases, or preparing a store page. All outward actions are user-gated.
category: game
---

# Launch & Publishing

Outward actions (uploading builds, publishing pages, pushing tags) are user-gated (R-020): prepare
everything, show the exact command, wait for explicit approval.

## Builds

```text
Web       vite build (or engine HTML5 export) → static files; set correct MIME (wasm), gzip/brotli,
          cache-busting; test on Chrome, Firefox, Safari, and a mid-range phone
PWA       manifest + service worker for offline play (optional)
Desktop   engine export (Godot/Unity) or web wrapped with Tauri/Electron; code signing/notarisation
          on macOS for distribution outside stores
Mobile    engine export; store accounts, signing keys (never in the repo — R-013)
```

Version every build (semver + build number shown on the title screen) and keep release notes.

## itch.io

`butler push build/web <user>/<game>:html5 --userversion <v>` (channels per platform); page with GIFs at
the top, short pitch, controls, credits, and asset licenses (from MANIFEST attributions).

## Steam (when targeted)

Steamworks account + app fee; store page "coming soon" early (wishlists); capsule art sizes per the
current Steamworks docs; content survey including the AI disclosure (content players see/hear or on the
store page — pre-generated and live-generated); Steam Playtest for external tests; builds via SteamPipe.
Check current Steamworks documentation — requirements change.

## Store page assets (made from the game itself — GS-01)

```text
Capsule/key art     strongest silhouette + logo in the art bible style; readable at small sizes
Screenshots         5-10, real gameplay, no UI clutter, each shows a different verb/moment
GIF/short clips     3-6 s loops of the great moment (ffmpeg from captures)
Trailer             60-90 s: gameplay in the first 5 s, the hook, 3 escalating moments, title, CTA
Description         hook line, 3 bullet pillars, features, accessibility options list
Press kit           fact sheet, screenshots zip, logo, trailer link, contact
```

## Release checklist (SHIP GATE)

Playtest gate PASS · perf budget evidence · asset-check PASS + credits/attributions · accessibility
settings verified · save compatibility with previous versions · crash/error reporting (opt-in) · build
number visible · store/legal texts · backup of source and keys (outside the repo) · user approval.
