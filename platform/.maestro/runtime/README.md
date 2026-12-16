# Local Runtime

This directory contains machine- and session-local execution state. Its contents are ignored by
Git except for this file.

Typical files:

- `workflow-state.yaml`: active task, mode, state machine position, and local approvals.
- `agent-activity.yaml`: transient activity and telemetry.
- `active-context.yaml`: current session, subtask, checkpoint, and verification owner.
- `cache/generated.json`: SHA-256 of what the generators wrote last, so that a file you edited by hand is reported, not overwritten.
- `cache/`, `locks/`, `reports/`: generated local data.

Canonical operating domains live in `.maestro/engine/` (workflow, rules, templates), `.maestro/work/`,
`.maestro/observability/`, and `.maestro/governance/`. Shared facts belong in `.maestro/knowledge/`, registries in
`.maestro/registry/`, and auditable work evidence in `.maestro/work/` or `.maestro/observability/`.
