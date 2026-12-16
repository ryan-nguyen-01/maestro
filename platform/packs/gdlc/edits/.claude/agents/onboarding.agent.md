<<<<<<< core
apps/
services/
packages/
infra/
tests/
=======
game/       the playable game (engine project or client/, server/, shared/ sim core)
assets/     art, audio, fonts, shaders + assets/MANIFEST.yaml provenance
tools/      in-house generators, editors, build/pack scripts
playtests/  playtest plans, bots, smoke scenarios, reports
tests/      cross-cutting tests

Game signature to record: engine + version (project.godot, ProjectSettings/ProjectVersion.txt,
package.json phaser/pixi.js/three), target fps, input devices, art pipeline (Aseprite/Blender files),
docs/game-design/ (pitch, GDD, art bible, motion bible) → .workspace/project.yaml game: block.
>>>>>>> pack
<<<<<<< core
maestro/
  .claude/            ← native tool layer
  .workspace/                ← product control plane
  apps/               ← user-facing applications
  services/           ← deployable services/workers/gateways
  packages/           ← shared libraries/contracts/design system
  infra/              ← infrastructure
  tests/              ← cross-component test suites
=======
maestro-gdlc/
  .claude/            ← native tool layer
  .workspace/                ← product control plane
  game/               ← the playable game: client/, optional server/, shared/ sim core
  assets/             ← art, audio, fonts, shaders (provenance in assets/MANIFEST.yaml)
  tools/              ← in-house generators, level editors, build/pack scripts
  playtests/          ← the PLAYTEST GATE: plans, bots, smoke scenarios, reports
  tests/              ← cross-component test suites
  docs/               ← game-design/ (pitch, GDD, bibles) + product docs
>>>>>>> pack
<<<<<<< core
Use the registered component path; never infer a component's folder from its kind.
=======
Use the registered component path from `components.yaml`; the game client lives under `game/client/` (or the engine
project folder under `game/`), code-generated assets under `assets/`, generators under `tools/`.
>>>>>>> pack
