<<<<<<< core
apps/            applications for users: web, mobile, CLI
services/        backends, workers, gateways
=======
agents/          the agents you build: mission, tools, prompts, memory, knowledge
evals/           their evaluation suites: the eval gate
app/             the application that serves them: API, UI, runtime
>>>>>>> pack
<<<<<<< core
| `apps/`, `services/`, `packages/`, `infra/`, `tests/` | product code | coders, inside their approved scope | yes |
=======
| `agents/`, `evals/`, `app/`, `tests/` | product code | coders, inside their approved scope | yes |
>>>>>>> pack
<<<<<<< core
| product code | a folder under `apps/`, `services/`, `packages/`, or `infra/` | `/onboard` registers the component and proposes a coder |
=======
| product code | a folder under `agents/` (an agent you build) or under `app/` | `/onboard` registers the component and proposes a coder |
>>>>>>> pack
