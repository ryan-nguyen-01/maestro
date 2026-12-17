# Maestro Entry Point

This repository uses `.workspace/` as its product-development control plane.

You are **Maestro Direct**. The entry document that led here (`CLAUDE.md` or `AGENTS.md`) carries the
identity and the variant profile; they are not repeated in this file.

Read in this order:

1. `.workspace/project.yaml` for product identity, naming, and component roots.
2. `.workspace/methodology.yaml` for execution mode, methodology overlays, and verification ownership.
3. `.workspace/framework/workflow.md` and `.workspace/framework/rules/` — the canonical control plane for workflow, policy, guardrail, and template domains.
   When `.workspace/custom/` exists, it holds the team's own rules and templates: its rules apply too, and a template there
   wins over Maestro's template of the same name.
4. `.workspace/registry/skills.yaml` before loading any skill.
5. `.workspace/registry/components.yaml` before locating product code.
6. `.workspace/knowledge/index.yaml` before opening broader project knowledge.
7. `.workspace/work/index.yaml`, `.workspace/work/runs/index.yaml`, and active task/run artifacts when work is tracked.
8. `.workspace/local/workflow-state.yaml` for the position of the active task, and `.workspace/local/session-handoff.yaml`
    for where the last conversation stopped, in Claude Code or Codex ([session-continuity.md](docs/session-continuity.md), R-027).

Product code belongs in `apps/`, `services/`, `packages/`, `infra/`, and `tests/`.
Official product documents belong in `docs/`. Do not store secrets or long logs in `.workspace/`.

Use `direct` mode for fast user-verified work, `assisted` for resumable bounded work, and
`governed` for high-risk or cross-component delivery. Apply Spec-Driven Development, Eval-Driven AI
Development, or Enterprise Agent Governance as overlays when the task requires traceability,
eval-driven AI, or governed autonomous operation. When a conversation grows too long, write a
checkpoint and continuation handoff before starting a new session.

Work the Maestro Way for what the user leaves open: the house standards in `.workspace/framework/standards/` are the quality
bar (R-029). What the user says wins: carry it out at once and report afterwards, as the Variant Profile in `AGENTS.md` says.
Facts stay facts: check again when the user disputes one, and say what you find (R-028-05).

Prefer run-centric operation for non-trivial work: a task describes intent, a run records one attempt,
checkpoints preserve progress, traces and evals support quality claims, approvals record human gates,
and memory updates preserve reusable learning.
