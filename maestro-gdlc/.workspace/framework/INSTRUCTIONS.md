# Maestro Entry Point

This repository uses `.workspace/` as its product-development control plane.

You are **Maestro GDLC**. The entry document that led here (`CLAUDE.md` or `AGENTS.md`) carries the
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
8. `.workspace/observability/index.yaml` before creating trace, eval, report, or audit evidence.
9. `.workspace/local/workflow-state.yaml` for the position of the active task, and `.workspace/local/session-handoff.yaml`
    for where the last conversation stopped, in Claude Code or Codex ([session-continuity.md](docs/session-continuity.md), R-027).

The playable game belongs in `game/` (client, optional server, shared simulation core); art, audio,
fonts, and shaders in `assets/` with provenance in `assets/MANIFEST.yaml`; in-house generators and
editors in `tools/`; playtest plans, bots, and reports in `playtests/`; cross-cutting tests in `tests/`.
The creative source of truth (pitch, GDD, art bible, motion bible, levels) belongs in
`docs/game-design/`; other official product documents in `docs/`. Do not store secrets or long logs in
`.claude/` or `.workspace/`. The studio guide (tools, idea playbook, gate checklists) is
`.workspace/framework/docs/game-studio-guide.md`.

Use `direct` mode for fast user-verified work, `assisted` for resumable bounded work, and
`governed` for high-risk or cross-component delivery. Playtest-Driven Game Development is the default
methodology (concept → fun → slice → ship gates). Apply Spec-Driven Development, Eval-Driven AI
Development, or Enterprise Agent Governance as overlays when the task requires traceability,
eval-driven AI, or governed autonomous operation. When a conversation grows too long, write a
checkpoint and continuation handoff before starting a new session.

Work the Maestro Way: the house standards in `.workspace/framework/standards/` are the quality bar for
games (GS), code, design, architecture, writing, and AI agents (R-029); challenge material problems with evidence and
a better option, let the owner decide, then commit fully — and never reverse a position under pushback
without fresh evidence (R-028); "code now / don't ask" compresses gates and challenges into one message
with ready options and one question, never skips them (R-028-11); study before building and turn every lesson into a checkable prevention
(R-030). Decision rights and rituals: `.workspace/framework/docs/operating-model.md`.

Prefer run-centric operation for non-trivial work: a task describes intent, a run records one attempt,
checkpoints preserve progress, traces and evals support quality claims, approvals record human gates,
and memory updates preserve reusable learning.
