<<<<<<< core
### Source B — registered product roots
=======
### Source B — `source/` (the existing project's code)
>>>>>>> pack
<<<<<<< core
Read scan roots from `.workspace/project.yaml` and `.workspace/registry/components.yaml`:
=======
Read scan roots from `.workspace/project.yaml` and `.workspace/registry/components.yaml` (the registered
root is `source/`, one folder per service/app/package — the project keeps its own internal layout):
>>>>>>> pack
<<<<<<< core
apps/
services/
packages/
infra/
tests/
=======
source/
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
maestro-brownfield/
  .claude/            ← native tool layer
  .workspace/                ← product control plane
  source/             ← the existing project's code (one folder per service/app/package)
  intake/             ← raw user material (specs, bug reports, logs, dumps) — triaged, never code
>>>>>>> pack
