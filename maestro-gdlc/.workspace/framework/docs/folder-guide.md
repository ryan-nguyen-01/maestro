# Folder Guide

Where everything is, who writes it, and what belongs in Git. [`.workspace/README.md`](../../README.md) describes the control folder in detail.

## The workspace

```text
.claude/         agents, skills, commands, settings (permissions, hooks)
.codex/          the same workflow for Codex: AGENTS.md, config.toml, hooks.json
.workspace/      framework/ is Maestro itself, local/ belongs to this machine; the rest is what the agents know about your
                 product, and the record of their work
game/            the playable game: client, optional server, shared simulation
assets/          art, audio, fonts, shaders; every file is listed in assets/MANIFEST.yaml
tools/           generators, level editors, build and pack scripts
playtests/       plans, bots, scenarios, reports: the playtest gate
tests/           tests that span components
docs/            official documents, and the material you bring: specifications, API contracts, glossaries
deliverables/    results that are not code: research, content, data
```

## Who writes what

| Path | Holds | Written by | In Git |
| --- | --- | --- | --- |
| `game/`, `assets/`, `tools/`, `playtests/`, `tests/` | product code | coders, inside their approved scope | yes |
| `docs/` | requirements, designs, decisions, reports, and your own material | the agent that owns the document, with your approval where a gate asks for it; nobody changes the files you put there | yes |
| `deliverables/` | results that are not code | the task that produces them | yes |
| `.workspace/project.yaml`, `.workspace/methodology.yaml`, `.workspace/config/` | product identity, default process, model and reply settings | you, or onboarding after you confirm | yes |
| `.workspace/registry/` | addresses of components, coders, skills, documents | Onboarding, Agent Factory, `.workspace/framework/scripts/build-skill-catalog.py` | yes |
| `.workspace/knowledge/` | facts about the product and each component | Onboarding, Memory Update | yes |
| `.workspace/work/` | one folder per task, and the bugs, epics, and runs | the agent that works in the current state | yes |
| `.workspace/memory/project/`, `.workspace/memory/tasks/` | lessons to reuse, summaries for the next conversation | Memory Update, Coordinator | yes |
| `.workspace/design/`, `.workspace/decision/` | indexes of designs and decisions; the documents are in `docs/` | the agent that writes the design or the decision | yes |
| `.workspace/observability/` | traces, evaluations, audit views | the run that produces them | yes |
| `.workspace/history/` | event log and timeline | the agent that changes a task | yes |
| `.workspace/local/` | current state, cache, locks, sessions, generated reports | agents and scripts | no: local to one machine |
| `.claude/`, `.workspace/framework/`, `.codex/` | Maestro itself | maintenance that you asked for, or an update with `.workspace/framework/scripts/maestro-update.py` | yes |

## Files worth knowing

| File | What it tells you |
| --- | --- |
| `.workspace/local/workflow-state.yaml` | the current state and the active task; the first task creates it |
| `.workspace/knowledge/index.yaml` | which knowledge file holds what; agents read it first |
| `.workspace/registry/components.yaml` | each component, its folder, and its boundary |
| `.workspace/registry/agents.yaml` | each coder and the paths it may write |
| `.workspace/knowledge/test-policy.yaml` | which components need which tests |
| `.workspace/work/tasks/<task-id>/task.yaml` | the manifest of one task; [R-012](../rules/12-artifact-contracts.md) lists the files beside it |
| `.workspace/memory/project/feedback/` | `inbox.md` collects feedback; `patterns.md` and `anti-patterns.md` keep what was confirmed |
| `.workspace/local/reports/status.html` | the status dashboard; `python3 .workspace/framework/scripts/status-dashboard.py --write` creates it |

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
