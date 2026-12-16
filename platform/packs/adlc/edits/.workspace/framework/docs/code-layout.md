<<<<<<< core
apps/        user-facing applications (web, mobile, admin)
services/    deployable backend services / APIs / workers
packages/    shared libraries reused across apps/services (ui, config, types, sdk)
infra/       IaC, docker, CI/CD, deployment manifests
=======
agents/      the agents you build: one folder per agent (mission, tool contracts, prompts, memory, knowledge)
evals/       behavior eval suites: the eval gate
app/         the host application that serves the agents: API, UI, workers
>>>>>>> pack
<<<<<<< core
Monolith → one service (or app) with many feature modules. Microservices → one folder per service under
`services/`, each self-contained with the same internal layout; shared contracts/types live in
`packages/`.
=======
Prompts, tool contracts, and memory bounds belong to the agent in `agents/<agent>/` (`agent.md`, `tools.yaml`,
`prompts/`, `memory.yaml`, `knowledge/`); the host loads them and never holds a second copy.
>>>>>>> pack
<<<<<<< core
## Backend service — `services/<service>/`
=======
A host with one deployable unit lives directly in `app/` with many feature modules. Several units → one
folder each (`app/<service>/`, `app/<frontend>/`), self-contained with the same internal layout; contracts
and types they share live in `app/<package>/`.

## Backend service — `app/<service>/`
>>>>>>> pack
<<<<<<< core
services/<service>/
=======
app/<service>/
>>>>>>> pack
<<<<<<< core
## Frontend app — `apps/<app>/`
=======
## Frontend app — `app/<frontend>/`
>>>>>>> pack
<<<<<<< core
apps/<app>/
=======
app/<frontend>/
>>>>>>> pack
<<<<<<< core
## Shared package — `packages/<package>/`
=======
## Shared package — `app/<package>/`
>>>>>>> pack
<<<<<<< core
packages/<package>/
=======
app/<package>/
>>>>>>> pack
<<<<<<< core
## Infra & cross-component tests
=======
## Deployment files & cross-component tests

Dockerfile and local compose sit next to the unit they run, in `app/`. Create a root `infra/` (docker, ci,
deploy manifests) only when several units share a deployment, and register it in
`.workspace/registry/components.yaml`; it is used in the deploy phase only (R-019-00c).
>>>>>>> pack
<<<<<<< core
infra/
├── docker/                         Dockerfiles, compose for local
├── ci/                             pipeline definitions
└── deploy/                         IaC / manifests (used only in the deploy phase, R-019-00c)

=======
>>>>>>> pack
<<<<<<< core
- Public contracts (API DTOs, shared types) are explicit; shared code goes to shared/ or packages/.
=======
- Public contracts (API DTOs, shared types) are explicit; shared code goes to shared/ or app/<package>/.
>>>>>>> pack
