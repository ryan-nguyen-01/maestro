<<<<<<< core
apps/            applications for users: web, mobile, CLI
services/        backends, workers, gateways
=======
game/            the playable game: client, optional server, shared simulation
assets/          art, audio, fonts, shaders; every file is listed in assets/MANIFEST.yaml
tools/           generators, level editors, build and pack scripts
playtests/       plans, bots, scenarios, reports: the playtest gate
>>>>>>> pack
<<<<<<< core
| `apps/`, `services/`, `packages/`, `infra/`, `tests/` | product code | coders, inside their approved scope | yes |
=======
| `game/`, `assets/`, `tools/`, `playtests/`, `tests/` | product code | coders, inside their approved scope | yes |
>>>>>>> pack
<<<<<<< core
| product code | a folder under `apps/`, `services/`, `packages/`, or `infra/` | `/onboard` registers the component and proposes a coder |
=======
| product code | a folder under `game/` (client, server, shared) or `tools/` | `/onboard` registers the component and proposes a coder |
>>>>>>> pack
