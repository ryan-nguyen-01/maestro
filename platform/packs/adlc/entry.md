# coders list
3 built-in cross-cutting coders: `coder-infra`, `coder-database`, `coder-data`

# reference docs
PRD, HLD, ADR, OpenAPI, glossary, runbooks

# direction gate
Idea/greenfield product → Direction gate (Blueprint) approved first, even in plain chat (R-019-0a, workflow.md §6.0). A raw idea never jumps straight to coding.

# data and asset coders
- `coder-data`: seeds, fixtures, factories, synthetic sample/eval datasets.

# just talk
| "xây cho tôi agent ...", "build cho tôi app ..." (new idea) | Direction gate (blueprint) first, then the pipeline |
| "chạy eval", "agent X còn đạt không?" | evals (eval gate) |

# direction step
idea/greenfield → blueprint approved before coding (R-019-0a).

# qc step
ADLC: behavior eval suites (/evals) must pass thresholds too.

# commands
/evals            Run/inspect agent behavior eval suites — the ADLC eval gate

# product folders
agents/                  The agents you build (one folder per agent: agent.md, tools.yaml, prompts/, memory.yaml, knowledge/)
evals/                   Behavior eval suites (the EVAL GATE): task success, trajectory, tool-call, safety
app/                     The host application that serves/exposes the agents: API, UI, runtime
tests/                   Cross-component code test suites
docs/                    PRD, requirements, UX, HLD/LLD/ADR, quality, delivery

# not a sandbox
- Not a sandbox. Agents live under `agents/`, the host app under `app/`, eval suites under `evals/`;
  each component is registered in `components.yaml` and follows the project's own strategy.

# designer route
coordinator (UI task → coder-leader after analysis)

# work roots
`agents/`, `evals/`, `app/`
