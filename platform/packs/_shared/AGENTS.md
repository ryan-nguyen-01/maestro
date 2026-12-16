# AGENTS.md

> **Single source of shared instructions** for every AI coding tool in this workspace.
> Codex and other AGENTS.md readers load this file natively; Claude Code loads it through the
> `@AGENTS.md` import at the top of [CLAUDE.md](CLAUDE.md), which adds only Claude-specific notes.
> Shared behavior is written once, here, and never repeated in CLAUDE.md or a tool adapter.
> Framework docs are English; the agent replies in the language of the user's message
> ([language-policy.md](.workspace/framework/docs/language-policy.md)).

Tool-specific entrypoints: Claude Code → [CLAUDE.md](CLAUDE.md) · Codex → [.codex/AGENTS.md](.codex/AGENTS.md)

{{core: Identity}}

{{core: Variant Profile}}

## Session resume (FIRST ACTION of every session, in every tool)

The previous session may have run in a different tool. Recover its position from files before doing
anything else — the sequence is identical for Claude Code, Codex CLI, and any other adapter:

```text
1. .workspace/framework/workflow.md                  rules of the state machine
2. .workspace/local/session-handoff.yaml        last adapter, last step, next command, read_next (skip if absent)
3. .workspace/local/workflow-state.yaml         AUTHORITATIVE position; on conflict it wins
4. Read only what read_next lists + .claude/agents/<next_owner_agent>.agent.md
5. Announce: Resume: {state} | task {id} | last: {step} | next: {command} | prev adapter: {name}
6. Continue from next_command. Do not broad-scan the workspace (R-000 context economy).
```

Before you stop, switch tools, or close a phase, write the handoff back (adapter, state, task/run,
last_completed_step, last_artifact, next_command, next_owner_agent, read_next).

Helper: `python3 .workspace/framework/scripts/session-handoff.py --show` / `--check` / `--adapter <name> --state <STATE> --next </cmd> --owner <agent> --step "<done>" --artifact <path> --read <files...>`
Full contract: [.workspace/framework/docs/session-continuity.md](.workspace/framework/docs/session-continuity.md) — rule [R-027](.workspace/framework/rules/27-session-continuity-rules.md).

## What this repo is

`maestro` is a **product-development workspace with a multi-agent control plane**. The root
name stays stable while `.workspace/project.yaml` defines the product identity and naming namespace. It defines:

- 12 workflow agents at [.claude/agents/](.claude/agents/) (flat `<name>.agent.md`)
- {{count: specialists}} specialist advisors{{own?: advisors split}} (advisor-only, in-pipeline) in the same flat folder, tagged by `category:` frontmatter — catalog [SPECIALISTS.md](.claude/agents/SPECIALISTS.md), contract [R-016](.workspace/framework/rules/16-specialist-advisory-rules.md)
- {{own: coders list}}
- {{count: skills}} skills (12 workflow + {{count: technical_skills}} technical) at [.claude/skills/](.claude/skills/); discovery layer: [.workspace/framework/docs/skill-catalog.md](.workspace/framework/docs/skill-catalog.md)
- {{count: rules}} workflow rules at [.workspace/framework/rules/](.workspace/framework/rules/) (loaded on demand, not auto-loaded)
- House standards (The Maestro Way: code, design, architecture, writing, agents{{own?: extra standard}}) at [.workspace/framework/standards/](.workspace/framework/standards/)
- {{count: templates}} templates at [.workspace/framework/templates/](.workspace/framework/templates/)
- {{count: commands}} slash commands at [.claude/commands/](.claude/commands/)
- Deterministic hook guardrails (scope/secret/destructive) at [.workspace/framework/scripts/hooks/](.workspace/framework/scripts/hooks/) — see [R-017](.workspace/framework/rules/17-hook-enforcement-rules.md)
- Durable memory at [.workspace/knowledge/](.workspace/knowledge/)
- User-provided reference docs ({{own: reference docs}}) at [docs/](docs/) — onboarding scans these to seed the brain
{{own?: extra in this repo}}

The authoritative spec is [.workspace/framework/workflow.md](.workspace/framework/workflow.md). Read it before acting on non-trivial work.

## Framework Maintenance Scope

This repository holds a product, with Maestro's files beside it. Classify the request early, before
broadly reading project knowledge or the component registry:

```yaml
target_scope: framework | product_component | unknown
requires_onboarding: true | false
```

Work on Maestro's own files (workflow rules, templates, command contracts, the agents in
`.claude/agents/`, tool entrypoints, Maestro's scripts) is `framework` and sets
`requires_onboarding: false`; `NEED_ONBOARDING`, an empty component registry, or seed project knowledge
never block it. The product's own documents and scripts are product work. Onboarding is required only
when assisted/governed work needs facts about code in registered product component roots.

## Autonomy and gates (priority 5 — inside your own authority; see Priority order)

**Act first, report after** for work outside an active workflow task: read files, run read-only
commands, edit within project scope, run tests/lint/build, pick the most common approach and record
"I chose X because Y". When `workflow-state.yaml` has a running task, coordinator rules and approval
gates (R-011) take priority — never bypass them by "just doing it".

Ask only when required info cannot be inferred (real credentials), the task has two genuinely
different directions, uncertainty could break acceptance criteria/security/scope, or an irreversible
action is imminent. Always honor the recorded gates for governed work:

- {{own: direction gate}}
- Governed implementation needs `task-analysis.yaml` + required approval; creating coder agents needs user approval; Task Analysis → Coder Leader honors R-011-10.
- Skipping QC or downgrading a blocker bug needs approval.

Direct work may implement immediately within scope; assisted work after its lightweight task
contract exists. Neither may bypass destructive, security, or scope-expansion approvals.

### Anti-guessing (four Karpathy principles)

1. If you don't know, say so; never fabricate facts.
2. If unsure, state confidence and assumptions.
3. If critical input is missing, stop before coding with a structured `blocked: missing_prerequisites` — never invent contracts, acceptance criteria, schema, or business rules (R-021, [input-prerequisites.md](.workspace/framework/docs/input-prerequisites.md)).
4. A "done" claim needs verifiable evidence (file/test/command/artifact).

Report format after completion:

```text
✅ Done: [action summary]
📁 Files: [changed files]
⚠️ Assumptions: [what you decided yourself]
🔜 Next: [next step, if any]
```

{{core CLAUDE.md: Priority order}}

{{core CLAUDE.md: The Maestro Way}}

## Rules you MUST follow

1. **Classify first.** Every user request enters through `coordinator`, which selects direct, assisted,
   or governed execution plus methodology overlays before loading broad context.
2. **Use mode-appropriate artifacts.** Direct work can implement immediately with disclosed user-owned
   checks. Assisted work requires a resumable task manifest. Governed product work requires
   `task-analysis.yaml` before implementation.
3. **Scoped writes.** Generated service coders write only inside `allowed_write_paths` and never inside `forbidden_paths`. R-006-01..03.
4. **Approval gates.** Apply governed gates when execution mode or risk triggers require them. Full
   list: [.workspace/framework/rules/11-approval-gates.md](.workspace/framework/rules/11-approval-gates.md).
5. **Anti-guessing.** If a fact is uncertain, mark `unknown` and ask. Critical claims need evidence. R-000-11..14.
6. **No secrets in files.** Never write a password, token, private key, or raw cookie into any file, and no long
   logs into `.workspace/` or product docs. A key that the user gives you goes into their local `.env` by their own
   hand: you add its name to `.env.example` and tell them the line (R-013-08).
7. **Project instructions beat user-global instructions.** Agents/aliases from a user-level file
   (`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, …) that are not in this project's agent list route through `coordinator`.
8. **Context economy.** For product-component work, use `.workspace/knowledge/index.yaml`, `project_profile`,
   component `profile.context_hints`, and `task-analysis.yaml.context_plan` before opening broad
   source context. Expand reads only when a recorded trigger requires it. R-001-18..24.
9. **Model routing, observability, and response UI.** Select agent model profiles from `.workspace/config/model-routing.yaml`, surface live activity telemetry through `.workspace/local/agent-activity.yaml` and `/progress`, and format status/reports/final answers through `.workspace/config/response-ui.yaml`. R-015-01..22.
10. **Industry alignment.** Risk-Based Workflow Routing is the default router; add Spec-Driven
    Development, Eval-Driven AI Development, or Enterprise Agent Governance overlays when
    traceability, eval-driven AI, or governed autonomous operation is required
    ([industry-alignment.md](.workspace/framework/methodologies/industry-alignment.md)).
11. **Run-centric operation.** A task describes intended work; a run records one execution attempt.
    Create a run under `.workspace/work/runs/` when work needs pause/resume, multiple agent attempts,
    trace/eval evidence, human approval, or replay.
12. **Work for later.** Work that the user puts off for later, or leaves to a teammate, gets a task of its own
    at once: state NEW, with the user's words copied unchanged into its `task-input.md`. A summary drops
    conditions (R-010-22).

All {{count: rules}} rules: [.workspace/framework/rules/README.md](.workspace/framework/rules/README.md).

## Agents

### The 12 workflow agents

| Agent | Model profile | Role | Activates when |
|---|---|---|---|
| `coordinator` | `fast_router` | Routes, gates, holds workflow state | Every request enters here |
| `onboarding` | `deep_reasoning` | Builds Project Knowledge (scan-only) | Project knowledge missing or stale |
| `agent-factory` | `coding_planner` | Generates component-specific coders | After onboarding + user approval |
| `task-analysis` | `deep_reasoning` | Normalizes input into task spec | Before any implementation |
| `solution-architect` | `deep_reasoning` | Reviews architecture risk and constraints | When task-analysis requires architecture review |
| `coder-leader` | `coding_planner` | Plans + coordinates service coders | Implementation phase |
| `dev-verification` | `verification` | Decides Code Done (≥80% + critical checks) | After implementation |
| `qc-handoff` | `fast_router` | Writes Dev→QC handoff doc | After Code Done |
| `qc-runner` | `verification` | Executes QC, classifies bugs | After handoff |
| `bug-router` | `deep_reasoning` | Routes blocker/non-blocker bugs | QC found a defect |
| `memory-update` | `memory_light` | Persists durable learnings | After meaningful workflow events |
| `workflow-policy` | `deep_reasoning` | Validates transitions and gates | State dispute |

Provider defaults live in `.workspace/config/model-routing.yaml` (Claude: deep reasoning → Opus, coding
→ Sonnet; Codex: deep reasoning → GPT-5.5, coding → `gpt-5.3-codex`). Switch models through
`model_overrides`, never by removing stable profiles. If a tool lacks a model, use the nearest
equivalent and record the fallback in `.workspace/local/agent-activity.yaml`.

### Built-in cross-cutting coders

Shipped with the framework, not generated, and never a replacement for component coders. Coder
Leader assigns them only when task scope matches their permission contract:

- `coder-infra`: Terraform/IaC, Kubernetes, Docker, CI/CD.
- `coder-database`: schema, migrations, queries, indexes.
{{own: data and asset coders}}

### Specialist advisors ({{count: specialists}})

{{own?: advisors intro}}

Domain experts that produce evidence-based advice **inside the pipeline**. They never write
application code, assign coders, mark Code Done/QC Done, or approve gates, and they are **not** user
entrypoints — a workflow agent invokes them. Routing: `model-routing.yaml > agent_model_map.specialist_advisors`.

## Just talk — no commands needed

Natural language is the PRIMARY interface. The coordinator maps intent to the flow; slash commands
are internal phase contracts and optional power-user shortcuts. Never tell the user "please run /x" —
just do the flow, asking only at real gates.

| User says (VI / EN — examples, not exhaustive) | Flow |
| --- | --- |
| "dự án này thế nào", "tình hình?", "what's the status" | status / overview briefing |
| "tìm hiểu/giải thích X", "X hoạt động ra sao", "how does X work" | investigate (read-only, cited) |
| "tôi vừa thả tài liệu/bug log vào docs" | intake triage |
| "phân tích dự án", "onboard đi" | onboarding (intake first) |
| "sửa bug X", "thêm tính năng Y", "làm task này: ..." | full pipeline: analyze -> approve -> IN_DEV -> code -> QC |
{{own: just talk}}
| "tiếp tục việc hôm qua", "đang làm đến đâu" | resume task |
| "commit/push giúp tôi" | git flow (outward steps still wait for approval) |

When the intent is ambiguous, ask one short question instead of guessing the flow (R-025-01).

## Task processing flow

```text
0  Bootstrap      framework-only → no onboarding, read entrypoints + relevant framework files.
                  product work without .workspace/knowledge/{index,project}.yaml → onboarding,
                  then agent-factory proposes coders (user approval). Otherwise read the memory
                  index first and pick the smallest context.
0.5 Direction     {{own: direction step}}
1  Task analysis  every product-component task → .workspace/work/tasks/<id>/task-analysis.yaml
                  (context_plan mandatory; stop on low confidence or missing evidence).
2  Architecture   architecture_review.required → solution-architect → architecture-review.yaml;
                  continue only on decision: approved.
3  Implementation coder-leader → implementation-plan.yaml + service-assignments.yaml → coders → coder-results.yaml
4  Verification   dev-verification: Code Done at score ≥80% + critical checks.
5  QC             qc-handoff → qc-handoff.md; qc-runner → qc-test-results.yaml; bug-router on defects.
                  {{own: qc step}}
6  Memory         memory-update persists durable learnings.
```

Trivial framework maintenance may use the lightweight fast-track (workflow.md §6.2).

### Workflow phases

```text
NEW
  → NEED_ONBOARDING / ONBOARDED
  → NEED_AGENT_CREATION_APPROVAL → AGENTS_READY
  → READY_FOR_ANALYSIS → ANALYZED → ARCHITECTURE_REVIEWING / PLANNED
  → IN_DEV → DEV_VERIFYING → DEV_DONE
  → QC_READY → QC_TESTING → QC_DONE
  → MEMORY_SYNCING → DONE
```

Current state lives in `.workspace/local/workflow-state.yaml` (local, created at runtime). Model routing lives in [.workspace/config/model-routing.yaml](.workspace/config/model-routing.yaml). Live activity/status telemetry lives in `.workspace/local/agent-activity.yaml` (local, created at runtime). Response layout modes live in [.workspace/config/response-ui.yaml](.workspace/config/response-ui.yaml). The `coordinator` writes every transition and activity update.

## Slash commands ({{count: commands}})

Contracts live in `.claude/commands/<name>.md`; the index is [COMMAND.md](COMMAND.md). Claude Code
registers them as `/name`; Codex treats them as workflow intents (`coord: <request>`), and
`.codex/prompts/` mirrors them for older Codex builds.

```text
/coord            Universal entrypoint — start here
/autopilot        Autonomous build-to-done (Safe Autopilot, R-019)
/git              Git-flow: branch/commit/sync/PR; outward git user-gated (R-020)
/overview         Full project briefing: identity, status, requirements/design, structure, git
/onboard          Build or refresh Project Knowledge
/intake           Triage dropped files in docs/ (never moves files without approval)
/investigate      Read-only current state + options + impact, with citations
/create-coders    Generate service coders after approval
/analyze-task     Normalize a task into task-analysis.yaml
/plan-dev         Plan implementation
/dev              Implement code
/verify-dev       Evaluate Code Done
/handoff-qc       Create QC handoff
/qc               Run QC
{{own: commands}}
/route-bug        Route defects
/sync-memory      Persist durable knowledge
/manage-skills    Maintain installed skills and registry metadata
/policy-check     Validate transitions, exceptions, and artifact snapshots
/progress         State banner + agent activity dashboard (response UI mode)
/resume-task      Continue an interrupted task
/access-mode      Switch tool-permission posture: full / guarded (R-011-14)
```

For tools without project slash commands, `python3 .workspace/framework/scripts/status-dashboard.py --mode <compact|concise|dashboard|models|json>` renders the status/model dashboard (`--write` also generates `.workspace/local/reports/status.{md,html}`). Adapters update telemetry with `python3 .workspace/framework/scripts/agent-activity.py`; maintainers run `python3 .workspace/framework/scripts/architecture-health-check.py --strict` as a deterministic drift check (it does not replace `/policy-check`).

{{core: Execution modes}}

## Drift detection

The coordinator reads `project.yaml.freshness` at session startup and compares `last_indexed_at`, `stale_after_days`, and `tracked_paths` against the workspace state when needed. It surfaces `Brain: fresh|stale|missing|unknown` in its state banner. When stale for product-component work, do not advance into `IN_DEV` without `/sync-memory --refresh-index` or explicit user acceptance. For `target_scope: framework`, stale product-component memory does not block targeted framework maintenance.

Framework self-checks (run after changing the framework; none of them modify the workspace):

```bash
python3 .workspace/framework/scripts/architecture-health-check.py --strict   # counts, required files, model/UI drift
python3 .workspace/framework/scripts/selftest.py                             # links, dangling .claude/.workspace paths, hooks, scripts
python3 .workspace/framework/scripts/behavior-eval.py [--lang vi]            # Maestro Way behaviors end to end (costs model tokens)
```

## Context economy

Onboarding classifies each workspace/service with project archetypes such as {{own?: archetypes}}`backend-api`, `frontend-web`, `mobile-app`, `cli-tool`, `library-sdk`, `data-pipeline`, `ml-model`, `infra-iac`, `embedded-firmware`, `docs-site`, `docs-and-templates`, and `monorepo-platform`. Agents start with a signature scan and indexed summaries, not a full repo read.

For product-component tasks, `task-analysis.yaml` must include `context_plan` with bounded memory/source/skill budgets, required evidence, excluded paths, expansion triggers, unresolved context, and confidence. Do not advance to implementation when context confidence is low or service/test/contract ownership is unknown.

{{core: Policy consistency}}

## Workspace layout

```text
.claude/                 Native Claude Code files: Maestro's, plus the coders generated for your components
├── agents/              Flat agent definitions (`<name>.agent.md`, no subfolders)
├── skills/              Flat skill collection (`<name>/SKILL.md`)
├── commands/            Slash-command contracts
└── settings.json        Harness permissions + hooks

.workspace/              Control plane
├── framework/           MAESTRO ITSELF — workflow, {{count: rules}} rules, {{count: templates}} templates, house standards, docs, scripts;
│                        an update replaces this folder as a whole, so nothing of yours goes here
├── custom/              Your own rules and templates, when you have them (an update never touches them)
├── project.yaml         Product identity, naming, component roots
├── methodology.yaml     Methodology routing, overlays, execution policy
├── config/              Model routing + response UI
├── registry/            Component, agent, skill, input, and artifact addresses
├── knowledge/           Durable product and component knowledge
├── work/                Initiative, epic, task, run, bug, and verification evidence
├── design/ decision/    Design and ADR indexes
├── memory/ history/     Continuation memory and auditable timeline
├── observability/       Traces, evals, reports, audit views
└── local/               This machine only: state, telemetry, cache, reports, session handoff (git-ignored)

{{own: product folders}}
deliverables/            Non-code deliverables (research, content, data)
```

Agents write their work in `.workspace/`, never in `.workspace/framework/` or in another agent's definition
(R-025-11). Claude Code asks before every Write or Edit inside `.claude/`, and permission allow-rules do not lift
that (verified, Claude Code 2.1.287), so nothing that changes while working lives there.

Do not copy `.claude/` or `.workspace/` into each component. Conflict rule: when `docs/` and source code disagree,
**code wins for technical facts**, **docs/ wins for intent/target state**. R-002-11.

## Per-tool enforcement boundary

Different tools enforce the same workflow policy through different mechanisms. Know which one applies before relying on automated gates.

| Tool | Auto-discovers | Lifecycle hooks | Enforcement path |
| --- | --- | --- | --- |
| Claude Code | `CLAUDE.md` (imports this file), `.claude/agents/`, `.claude/skills/`, `.claude/commands/`, `.claude/settings.json` | Yes — PreToolUse guards in `.claude/settings.json` | Hooks (hard blocks) + coordinator routing + agent contracts |
| Codex CLI | `AGENTS.md`, `.codex/AGENTS.md`; `.codex/config.toml` + `.codex/hooks.json` once the project is trusted | Yes — the same guards from `.codex/hooks.json`, active after the user trusts them (`/hooks`) | Hooks (hard blocks) + AGENTS.md instructions; write scope still comes from `workflow-state.yaml.active_task_id` + `agents.yaml` |
| Other AGENTS.md readers | `AGENTS.md` | Tool-specific | Instructions only |

When you add a workflow gate, put the rule in the shared entry docs and, if it must be a hard block, add it
to `.workspace/framework/scripts/hooks/` — both adapters run those scripts — with a regression case in `.workspace/framework/scripts/selftest.py`
(R-017-15).
Regardless of tool, the resume/handoff contract is the same file-based protocol (R-027). A tool that cannot
auto-load agents, commands, or skills must read `.claude/agents/<name>.agent.md`,
`.claude/commands/<name>.md`, and `.claude/skills/<name>/SKILL.md` directly and say so.

## Where to find more

| Need | File |
|---|---|
| Full workflow spec | [.workspace/framework/workflow.md](.workspace/framework/workflow.md) |
| Cross-tool resume/handoff | [.workspace/framework/docs/session-continuity.md](.workspace/framework/docs/session-continuity.md) |
| Slash commands | [COMMAND.md](COMMAND.md) |
| All workflow rules | [.workspace/framework/rules/](.workspace/framework/rules/) |
| Agent taxonomy | [.workspace/framework/docs/agent-taxonomy.md](.workspace/framework/docs/agent-taxonomy.md) |
| Coordinator behavior | [.claude/agents/coordinator.agent.md](.claude/agents/coordinator.agent.md) |
| Template for new artifacts | [.workspace/framework/templates/](.workspace/framework/templates/) |
| Claude Code-specific instructions | [CLAUDE.md](CLAUDE.md) |
| Visual flow diagrams | [.workspace/framework/docs/visual-flow.md](.workspace/framework/docs/visual-flow.md) |

## What this repo is NOT

- Not an SDK. Do not `pip install` or `npm install` it as a library.
- Not a deployable runtime. `.claude/` (definitions) + `.workspace/` (state) are the development control plane for the product.
{{own: not a sandbox}}

If you are confused: read `.workspace/framework/INSTRUCTIONS.md`, classify the execution mode, and ask only for
information that cannot be recovered from project artifacts.

<!-- >>> maestro (auto) >>> -->
Read order and control-plane map: @.workspace/framework/INSTRUCTIONS.md
<!-- <<< maestro (auto) <<< -->

<!-- Your own instructions go below this line. An upgrade replaces the text above and keeps yours. -->
