# Specialist Advisors

35 domain experts (20 core + 15 game studio) operating as **in-pipeline advisors**: invoked by a workflow agent,
producing an evidence-backed advisory artifact at `.workspace/work/tasks/<task-id>/advisories/<id>.yaml`, they do **not**
write application code, do **not** assign coders, and do **not** mark Code Done/QC Done.

Contract & limits: [`.workspace/framework/rules/16-specialist-advisory-rules.md`](../../.workspace/framework/rules/16-specialist-advisory-rules.md).
Template: [`.workspace/framework/templates/agent-specialist.template.md`](../../.workspace/framework/templates/agent-specialist.template.md).


Specialists are the company's senior experts ([operating-model.md](../../.workspace/framework/docs/operating-model.md)):
their findings cite the house standards ([`.workspace/framework/standards/`](../../.workspace/framework/standards/README.md),
R-029-03) and their recommendations use the challenge shape (R-028-02) — steelman, evidence,
alternative, recommendation — and are held under pushback unless new evidence appears (R-028-05).

## Quick-selection

| When you need advice on… | Specialist | Category | Model | Invoked by |
|--------------------|-----------|----------|-------|---------------|
| REST/GraphQL API design, versioning, contract | `api-designer` | architecture | sonnet | task-analysis, solution-architect |
| Schema, migration, SQL/NoSQL choice, indexing | `database-architect` | architecture | opus | task-analysis, solution-architect |
| Eval suites: datasets, graders, thresholds, eval-gate readiness | `eval-engineer` | data-ai | opus | task-analysis, qc-handoff, solution-architect |
| Cloud topology, IAM, networking, DR, WAF | `cloud-architect` | architecture | opus | solution-architect |
| Event contract, messaging, saga, ordering | `event-architect` | architecture | opus | solution-architect |
| Wireframe, component, design tokens, layout | `ui-ux-designer` | architecture | sonnet | task-analysis, coder-leader |
| OWASP, authn/authz, secrets, injection, threat model | `security-auditor` | quality-security | opus | dev-verification, coder-leader |
| Latency, N+1, caching, bundle size, load test | `performance-engineer` | quality-security | opus | dev-verification, coder-leader |
| WCAG, ARIA, keyboard nav, contrast | `accessibility-auditor` | quality-security | sonnet | dev-verification, coder-leader |
| Deep code review (augments coder-leader) | `code-reviewer` | quality-security | opus | coder-leader, dev-verification |
| Problem analysis, market, MVP, idea validation | `discovery-analyst` | product | opus | coordinator (pre-pipeline) |
| User stories, acceptance criteria (augments task-analysis) | `business-analyst` | product | sonnet | coordinator, task-analysis |
| Roadmap, prioritization, release scoping | `product-strategist` | product | opus | coordinator |
| Data pipeline, ETL, streaming, analytics schema | `data-engineer` | data-ai | sonnet | task-analysis, solution-architect |
| AI/LLM architecture, RAG, eval, model selection | `ml-ai-architect` | data-ai | opus | solution-architect, task-analysis |
| Monitoring, SLO, tracing, incident runbook | `sre-observability` | ops-devex | sonnet | dev-verification, coder-leader |
| Docs, API docs, README, changelog, ADR | `technical-writer` | ops-devex | sonnet | memory-update, coder-leader |
| Migration/upgrade/refactor planning, tech-debt | `migration-strategist` | ops-devex | opus | task-analysis, coder-leader |
| Technology evaluation, library comparison, spike | `tech-researcher` | research-qa | opus | task-analysis, solution-architect |
| Test strategy, test-case design, coverage (advises qc) | `qa-strategist` | research-qa | sonnet | task-analysis, qc-handoff |

## Game studio (15)

| When you need advice on… | Specialist | Category | Model | Invoked by |
|--------------------|-----------|----------|-------|---------------|
| Vision, pillars, scope, originality, gate readiness (pass / pivot / kill) | `game-director` | game-design | opus | coordinator (concept + every milestone gate), task-analysis, qc-handoff |
| Core verb, loops, rules, systems, MDA, GDD mechanics | `game-designer` | game-design | opus | coordinator (concept), task-analysis, solution-architect |
| Level briefs, pacing, teach-test-twist, metrics, procedural level rules | `level-designer` | game-design | sonnet | task-analysis, coder-leader |
| World, characters, tone, dialogue systems, naming (original IP) | `narrative-designer` | game-design | sonnet | coordinator (concept), task-analysis |
| Progression/difficulty curves, balance tables, economy, monetization ethics | `economy-designer` | game-design | opus | task-analysis, solution-architect, qc-handoff |
| Controls, juice stacks, hit-stop, shake, camera, coyote/buffer, haptics | `game-feel-designer` | game-design | sonnet | coder-leader, dev-verification, qc-handoff |
| Art bible, palette, shape language, silhouettes, visual originality | `art-director` | game-art | opus | coordinator (concept, /art-direction), coder-leader, dev-verification |
| Motion bible, motion tokens, signature moves, UI/character/FX timing | `motion-designer` | game-art | sonnet | coordinator (/art-direction), coder-leader, dev-verification |
| Shaders, particles, post-fx, procedural art, asset pipeline, atlases | `tech-artist` | game-art | sonnet | coder-leader, solution-architect, dev-verification |
| SFX design, adaptive music, mix buses, ducking, variation | `audio-designer` | game-art | sonnet | coder-leader, dev-verification |
| HUD, menus, diegetic UI, controller focus navigation | `game-ui-designer` | game-art | sonnet | task-analysis, coder-leader, dev-verification |
| Engine choice, game loop, ECS/scenes, determinism, save, build targets | `engine-architect` | game-tech | opus | coordinator (concept), solution-architect, task-analysis |
| Enemy/NPC behaviour: FSM, behaviour trees, utility AI, pathfinding | `gameplay-ai-designer` | game-tech | sonnet | task-analysis, coder-leader |
| Netcode: rollback, prediction, authoritative server, matchmaking, anti-cheat | `multiplayer-architect` | game-tech | opus | solution-architect, task-analysis, dev-verification |
| Playtest plans, metrics + thresholds, bots, telemetry, report synthesis | `playtest-analyst` | research-qa | sonnet | task-analysis, qc-handoff, solution-architect |

In-game UI goes to `game-ui-designer`; `ui-ux-designer` keeps out-of-game web surfaces (store page,
launcher, account portal). LLM-driven NPCs use `ml-ai-architect` + `eval-engineer`; classic game AI uses
`gameplay-ai-designer`.

## How activation works

1. `task-analysis` flags it in `task-analysis.yaml`:
   ```yaml
   advisory_required: [security-auditor, api-designer]
   ```
2. Or a workflow agent (coordinator/solution-architect/coder-leader/dev-verification/qc-handoff) detects a domain risk and invokes it.
3. The specialist writes the advisory → the downstream workflow agent reads it and resolves `handoff.must_address`.

Advisories **create no new state machine** — they run as a sub-step inside existing states (ANALYZED, ARCHITECTURE_REVIEWING, DEV_VERIFYING, QC). See [`.workspace/framework/workflow.md`](../../.workspace/framework/workflow.md).
