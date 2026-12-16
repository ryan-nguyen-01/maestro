# Codex Adapter

This folder adapts `maestro` for OpenAI Codex.

## How Codex Reads This Repo

Codex reads `AGENTS.md` instruction files. It does not treat `.claude/commands/*.md` as Codex-native slash commands, and project-local custom slash commands are not currently auto-registered in the Codex `/` menu.

When working in Codex:

- Read `.codex/AGENTS.md`, root `AGENTS.md` (the one source of shared policy), `COMMAND.md`, and `.workspace/framework/workflow.md`.
- Route natural-language work through the Coordinator semantics from `/coord`.
- Use `.claude/commands/*.md` as workflow contracts, not as Codex TUI command registrations.
- Use Codex built-in slash commands only for Codex controls such as `/model`, `/review`, `/plan`, `/status`, `/skills`, `/hooks`, `/mcp`, `/apps`, and `/plugins`.
- Invoke workspace phases in Codex with natural language, for example `coord: onboard services` or `theo /coord: implement task X`; avoid bare leading `/coord` because the Codex TUI may intercept it.

## Guard hooks

`.codex/hooks.json` runs the same guards as Claude Code (`.workspace/framework/scripts/hooks/`): scope-guard + secret-guard on
`apply_patch`, destructive-guard + secret-guard on shell commands. Codex runs a new or changed hook only
after you trust it: start `codex` in this folder (the workspace root — trusting a parent folder does not
count), accept the project trust prompt, then type `/hooks` and trust the Maestro hooks. Until then the
agent enforces the same rules from `.codex/AGENTS.md` and says that the hooks are not active.
Check the guards anytime: `python3 .workspace/framework/scripts/selftest.py`.

## Sandbox Boundary

`.codex/config.toml` can tighten the default Codex session after the project is trusted, but it is not the source of truth for service-level permissions. The hard workflow contract remains `.workspace/local/workflow-state.yaml.active_task_id` plus `.workspace/registry/agents.yaml.allowed_write_paths`.

## Why `/coord` Does Not Appear

`/coord`, `/onboard`, `/dev`, `/qc`, and the other workspace commands are framework-level workflow intents. They are understood through repository instructions and `COMMAND.md`.

They will not appear when typing `/` in Codex unless Codex adds native support for project-defined slash commands in a future release.
