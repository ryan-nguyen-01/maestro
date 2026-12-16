<<<<<<< core
docs/                        Official product, requirements, UX, architecture, quality, delivery, operations, governance docs
deliverables/                Non-code work products: research, content, data outputs, reports
apps/                        Deployable user-facing applications
services/                    Deployable backend services, workers, and gateways
packages/                    Reusable libraries, contracts, shared types, and design system
infra/                       Infrastructure and delivery platform source
tests/                       Cross-component contract, integration, E2E, performance, and security suites
inputs/                      External or user-provided source material awaiting distillation
=======
source/                      The existing project's code (one folder per service/app/package;
                             the project keeps its own internal layout, see components.yaml)
intake/                      Raw user-provided material awaiting triage (specs, bug reports, logs, dumps)
>>>>>>> pack
<<<<<<< core
Agents must read `.workspace/registry/components.yaml` before scanning component roots. Source code never belongs under `.workspace/`. Official product documentation belongs under `docs/`; `.workspace/registry/artifacts.yaml` indexes it without duplicating the content.
=======
Agents must read `.workspace/registry/components.yaml` before scanning component roots. Source code never belongs under `.workspace/`. This layout is deliberately minimal: no `docs/`, `deliverables/`, `apps/`, `packages/`, `infra/`, or `tests/` at the workspace root; the project has its own inside `source/<component>/`. A document that a task must produce goes where the project keeps such documents; only when it keeps none does `docs/` come into being. `.workspace/registry/artifacts.yaml` indexes it.
>>>>>>> pack
