<!--
Maintainers: shared instructions live in AGENTS.md (single source for Claude Code, Codex, and other AGENTS.md readers).
This file imports it and adds what only Claude Code needs.
-->
@AGENTS.md

# Claude Code adapter

This project wins over the user-global `~/.claude/CLAUDE.md`. Agents, routing aliases (`sa:`, `ba:`, `qa:`, `dev:`, …), and
bootstrap steps such as `.agent/` from that file do not apply here.

- Subagents: `.claude/agents/*.agent.md`. Use them for large work that splits into independent parts; do the rest yourself.
- Model profiles: `.workspace/config/model-routing.yaml`. Telemetry: `.workspace/local/agent-activity.yaml`. Layout of
  answers: `.workspace/config/response-ui.yaml` (R-015-01..22).
- Claude Code asks for its own permission before some tool calls. That is the client, not Maestro. A user who is tired of it
  can say so: `/access-mode full` turns the prompts off, `/access-mode guarded` turns them on again.

<!-- Your own instructions go below this line. An upgrade replaces the text above and keeps yours. -->
