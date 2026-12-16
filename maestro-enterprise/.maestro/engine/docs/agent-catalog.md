# Agent Catalog

What each agent owns, what it writes, and what it never does. The agent files hold the full instructions;
[agent-taxonomy.md](agent-taxonomy.md) explains the classes. Diagram: [System overview](visual-flow.md#1-system-overview).

## Workflow agents

They run the process and never write product code. File names without a folder are in `.maestro/work/tasks/<task-id>/`.

| Agent | Owns | Writes | Never | Rule |
| --- | --- | --- | --- | --- |
| [coordinator](../../../.claude/agents/workflow/coordinator.agent.md) | the entry point: classification, routing, gates, workflow state | `.maestro/runtime/workflow-state.yaml`, `task.yaml` | does another agent's work | [R-000](../rules/00-core-rules.md) |
| [onboarding](../../../.claude/agents/workflow/onboarding.agent.md) | the scan of code and documents; the proposal of coders | `.maestro/knowledge/`, `.maestro/registry/components.yaml` | creates a coder or changes code | [R-002](../rules/02-onboarding-rules.md) |
| [agent-factory](../../../.claude/agents/workflow/agent-factory.agent.md) | one coder per approved component | `coder-<component>.agent.md`, `.maestro/registry/agents.yaml` | creates a coder that nobody approved, or one for the whole repository | [R-003](../rules/03-agent-factory-rules.md) |
| [task-analysis](../../../.claude/agents/workflow/task-analysis.agent.md) | the specification: acceptance criteria, impact, context plan | `task-input.md`, `task-analysis.yaml` | plans the implementation | [R-004](../rules/04-task-analysis-rules.md) |
| [solution-architect](../../../.claude/agents/workflow/solution-architect.agent.md) | the architecture review, when the task needs one | `architecture-review.yaml` | assigns coders | [R-004](../rules/04-task-analysis-rules.md), [R-005](../rules/05-coder-leader-rules.md) |
| [coder-leader](../../../.claude/agents/workflow/coder-leader.agent.md) | the plan, the assignments, the integration, the code review | `implementation-plan.yaml`, `service-assignments.yaml`, `coder-results.yaml` | declares the code done | [R-005](../rules/05-coder-leader-rules.md) |
| [dev-verification](../../../.claude/agents/workflow/dev-verification.agent.md) | Code Done | `dev-verification.yaml` | lowers a requirement to reach the score | [R-007](../rules/07-dev-verification-rules.md) |
| [qc-handoff](../../../.claude/agents/workflow/qc-handoff.agent.md) | what QC needs to start | `qc-handoff.md` | runs the tests | [R-008](../rules/08-qc-rules.md) |
| [qc-runner](../../../.claude/agents/workflow/qc-runner.agent.md) | the test run and its verdict | `qc-test-results.yaml`, `qc-delivery-report.md` | fixes code, or goes on after a blocker | [R-008](../rules/08-qc-rules.md) |
| [bug-router](../../../.claude/agents/workflow/bug-router.agent.md) | the severity of a bug and its way back to development | `.maestro/work/bugs/`, `bugs.yaml` | downgrades a blocker | [R-009](../rules/09-bug-routing-rules.md) |
| [memory-update](../../../.claude/agents/workflow/memory-update.agent.md) | what the product learned | `memory-updates.yaml`, `.maestro/knowledge/`, `.maestro/memory/` | stores secrets, logs, or guesses | [R-010](../rules/10-memory-rules.md) |
| [workflow-policy](../../../.claude/agents/workflow/workflow-policy.agent.md) | the check of a transition, its artifacts, and its approvals | nothing: it answers allow, deny, or needs approval | replaces the user's approval | [R-011](../rules/11-approval-gates.md) |

## Coders

Only coders write product code, each inside the paths that `.maestro/registry/agents.yaml` gives it
([R-006](../rules/06-service-coder-rules.md)).

| Agent | Writes |
| --- | --- |
| [coder-infra](../../../.claude/agents/coders/coder-infra.agent.md) | infrastructure as code, Kubernetes, Docker, CI/CD |
| [coder-database](../../../.claude/agents/coders/coder-database.agent.md) | schema, migrations, queries, indexes |
| [coder-data](../../../.claude/agents/coders/coder-data.agent.md) | seeds, fixtures, factories, synthetic sample data |
| `coder-<component>` | one component of your product; created after onboarding, with your approval |

A coder stops and asks Coder Leader when the task needs another component, a shared package, or a change of
authentication. Its part of `coder-results.yaml` says what changed, what it reused, which conventions it followed, and
what it needs from other components.

## Specialist advisors

They advise and decide nothing: [the list, and when to call each](../../../.claude/agents/specialists/README.md), [R-016](../rules/16-specialist-advisory-rules.md).
