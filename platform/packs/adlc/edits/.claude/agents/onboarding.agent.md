<<<<<<< core
apps/
services/
packages/
infra/
tests/
=======
agents/   the agents you build (mission, tools, prompts, memory, knowledge)
app/      the host application that serves/exposes the agents
tests/    cross-cutting tests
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
maestro-adlc/
  .claude/            ← native tool layer
  .workspace/                ← product control plane
  agents/             ← the agents you build (mission, tools, prompts, memory, knowledge)
  evals/              ← behavior eval suites (the eval gate)
  app/                ← the host application that serves/exposes the agents
  tests/              ← cross-component test suites
  docs/               ← product/requirements/design/quality/delivery docs
>>>>>>> pack
