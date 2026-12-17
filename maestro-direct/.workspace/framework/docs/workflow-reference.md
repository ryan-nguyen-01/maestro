# Workflow Reference

The states of a governed task: who works in each one, where it can go, and what must exist before it moves on.
Direct and assisted work does not walk through these states ([workflow.md](../workflow.md), section 1.2).

The transitions come from `allowed_transitions` in
[workflow-state.template.yaml](../templates/workflow-state.template.yaml). This table and the
[diagram](visual-flow.md#5-state-machine) must say the same; the health check compares them.

File names without a folder are in `.workspace/work/tasks/<task-id>/`.

| State | Who works | Next | Needed to move on |
| --- | --- | --- | --- |
| NEW | Coordinator | NEED_ONBOARDING, READY_FOR_ANALYSIS | the request is classified; onboarding comes first when product knowledge is missing or stale |
| NEED_ONBOARDING | Onboarding | ONBOARDED | `.workspace/knowledge/project.yaml`, `.workspace/registry/components.yaml`, `.workspace/knowledge/test-policy.yaml` |
| ONBOARDED | Coordinator | NEED_AGENT_CREATION_APPROVAL | the proposed coders and their scopes are shown to the user |
| NEED_AGENT_CREATION_APPROVAL | Coordinator | AGENTS_READY, READY_FOR_ANALYSIS | the user's decision (R-011-01); without new coders the task goes straight to analysis |
| AGENTS_READY | Agent Factory | READY_FOR_ANALYSIS | the approved coders are in `.workspace/registry/agents.yaml` |
| READY_FOR_ANALYSIS | Task Analysis | ANALYZED | `task-input.md`; `task-analysis.yaml` whose `context_plan` has medium or high confidence |
| ANALYZED | Coordinator | ARCHITECTURE_REVIEWING, PLANNED | a review when `architecture_review.required` is true; otherwise the user's approval (R-011-10, or fast-track: R-011-10b) |
| ARCHITECTURE_REVIEWING | Solution Architect | ANALYZED, PLANNED | `architecture-review.yaml`: `approved` goes to PLANNED, `changes_required` back to ANALYZED |
| PLANNED | Coder Leader | IN_DEV | `implementation-plan.yaml` (a fast-track task may skip it) and `service-assignments.yaml` |
| IN_DEV | Coder Leader, coders | DEV_VERIFYING, DEV_BLOCKED | `coder-results.yaml` |
| DEV_VERIFYING | Dev Verification | DEV_DONE, DEV_BLOCKED, IN_DEV | `dev-verification.yaml`; DEV_DONE needs at least 80% and every critical check passed |
| DEV_BLOCKED | Coder Leader | IN_DEV | the blocker is gone and `service-assignments.yaml` is updated |
| DEV_DONE | QC Handoff | QC_READY, QC_RETESTING | `qc-handoff.md`; after a blocker fix, QC retests instead |
| QC_READY | QC Runner | QC_TESTING | the test cases are derived from the handoff |
| QC_TESTING | QC Runner | BLOCKED_BY_BUG, QC_DONE | `qc-test-results.yaml`; the first blocker stops QC |
| BLOCKED_BY_BUG | Bug Router | FIXING | `.workspace/work/bugs/blockers/<bug-id>.yaml`, listed in `bugs.yaml` |
| FIXING | Coder Leader | DEV_VERIFYING | the fix, recorded in `coder-results.yaml` |
| QC_RETESTING | QC Runner | BLOCKED_BY_BUG, QC_DONE | the failed cases and their regression cases in `qc-test-results.yaml` |
| QC_DONE | QC Runner | MEMORY_SYNCING | no open blocker; `qc-delivery-report.md` for the user |
| MEMORY_SYNCING | Memory Update | DONE | `memory-updates.yaml` when durable facts changed |
| DONE | Coordinator | none | the task is closed |

## Where the details are

| Question | Read |
| --- | --- |
| When is code done? | [R-007](../rules/07-dev-verification-rules.md) |
| When is QC done, and what is a blocker? | [R-008](../rules/08-qc-rules.md), [R-009](../rules/09-bug-routing-rules.md) |
| What needs the user's approval? | [R-011](../rules/11-approval-gates.md) |
| Which file does a step have to write? | [R-012](../rules/12-artifact-contracts.md), formats in [templates/](../templates/) |
| Which rules exist? | [rules/README.md](../rules/README.md) |
| Which commands exist? | [COMMAND.md](../../../COMMAND.md) |
