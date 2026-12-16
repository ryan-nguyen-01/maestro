# Folder Guide

Where everything is, who writes it, and what belongs in Git. [`.claude/README.md`](../../README.md) and [`.maestro/README.md`](../../../.maestro/README.md) describe the two control folders.

## The workspace

```text
.claude/         Maestro itself: agents, skills, commands, engine, settings (permissions, hooks)
.codex/          the same workflow for Codex: AGENTS.md, config.toml, hooks.json
.maestro/        what Maestro knows about your product, and the record of its work
scripts/         health check, self-test, status dashboard, guards, generators
game/            the playable game: client, optional server, shared simulation
assets/          art, audio, fonts, shaders; every file is listed in assets/MANIFEST.yaml
tools/           generators, level editors, build and pack scripts
playtests/       plans, bots, scenarios, reports: the playtest gate
tests/           tests that span components
docs/            official documents; docs/README.md explains its folders. Put the material you bring here too
deliverables/    results that are not code: research, content, data
```

## Who writes what

| Path | Holds | Written by | In Git |
| --- | --- | --- | --- |
| `game/`, `assets/`, `tools/`, `playtests/`, `tests/` | product code | coders, inside their approved scope | yes |
| `docs/` | requirements, designs, decisions, reports, and your own material | the agent that owns the document, with your approval where a gate asks for it; nobody changes the files you put there | yes |
| `deliverables/` | results that are not code | the task that produces them | yes |
| `.maestro/project.yaml`, `.maestro/methodology.yaml`, `.maestro/config/` | product identity, default process, model and reply settings | you, or onboarding after you confirm | yes |
| `.maestro/registry/` | addresses of components, coders, skills, documents | Onboarding, Agent Factory, `scripts/build-skill-catalog.py` | yes |
| `.maestro/knowledge/` | facts about the product and each component | Onboarding, Memory Update | yes |
| `.maestro/work/` | one folder per task, and the bugs, epics, and runs | the agent that works in the current state | yes |
| `.maestro/memory/project/`, `.maestro/memory/tasks/` | lessons to reuse, summaries for the next conversation | Memory Update, Coordinator | yes |
| `.maestro/design/`, `.maestro/decision/` | indexes of designs and decisions; the documents are in `docs/` | the agent that writes the design or the decision | yes |
| `.maestro/observability/` | traces, evaluations, audit views | the run that produces them | yes |
| `.maestro/history/` | event log and timeline | the agent that changes a task | yes |
| `.maestro/runtime/`, `.maestro/memory/sessions/` | current state, cache, locks, generated reports | agents and scripts | no: local to one machine |
| `.claude/`, `.codex/`, `scripts/` | Maestro itself | maintenance that you asked for, or an upgrade with `scripts/apply-to.py` | yes |

## Files worth knowing

| File | What it tells you |
| --- | --- |
| `.maestro/runtime/workflow-state.yaml` | the current state and the active task; the first task creates it |
| `.maestro/knowledge/index.yaml` | which knowledge file holds what; agents read it first |
| `.maestro/registry/components.yaml` | each component, its folder, and its boundary |
| `.maestro/registry/agents.yaml` | each coder and the paths it may write |
| `.maestro/knowledge/test-policy.yaml` | which components need which tests |
| `.maestro/work/tasks/<task-id>/task.yaml` | the manifest of one task; [R-012](../rules/12-artifact-contracts.md) lists the files beside it |
| `.maestro/memory/project/feedback/` | `inbox.md` collects feedback; `patterns.md` and `anti-patterns.md` keep what was confirmed |
| `.maestro/runtime/reports/status.html` | the status dashboard; `python3 scripts/status-dashboard.py --write` creates it |

## Where a new thing goes

| You have | Put it in | Then |
| --- | --- | --- |
| product code | a folder under `game/` (client, server, shared) or `tools/` | `/onboard` registers the component and proposes a coder |
| a specification, an API contract, any reference document | `docs/` | `/intake` classifies and indexes it; nothing is moved without your approval |
| a decision about the product | say it | Memory Update records it; a large one becomes an ADR |
| a rule, skill, command, template, or coder | see [customization-guide.md](customization-guide.md) | the same page names the check to run |
| a secret | your local `.env`, never a file of this table | Maestro asks when a step needs one |

The layout inside a component: [code-layout.md](code-layout.md). Two documents disagree:
[doc-precedence.md](doc-precedence.md).
