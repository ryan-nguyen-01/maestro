# Local Runtime

This directory contains machine- and session-local execution state. Its contents are ignored by
Git except for this file.

Typical files:

- `workflow-state.yaml`: active task, mode, state machine position, and local approvals. **Authoritative** for workflow position.
- `session-handoff.yaml`: cross-adapter resume pointer (R-027) — last adapter, last completed step, next command, and the minimal `read_next` list. Derived, never authoritative; regenerate with `python3 scripts/session-handoff.py`.
- `agent-activity.yaml`: transient activity and telemetry.
- `active-context.yaml`: current session, subtask, checkpoint, and verification owner.
- `cache/generated.json`: SHA-256 of what the generators wrote last, so that a file you edited by hand is reported, not overwritten.
- `cache/`, `locks/`, `reports/`: generated local data.

Canonical operating domains live in `.claude/engine/` (workflow, rules, templates), `.maestro/work/`,
`.maestro/observability/`, and `.maestro/governance/`. Shared facts belong in `.maestro/knowledge/`, registries in
`.maestro/registry/`, and auditable work evidence in `.maestro/work/` or `.maestro/observability/`.
