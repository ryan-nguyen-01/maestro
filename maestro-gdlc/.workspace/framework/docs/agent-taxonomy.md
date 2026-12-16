# Agent Taxonomy

Maestro has four agent classes. Keep them apart in docs, registries, and handoffs, because each has its own rights.

| Class | Who | Decides or writes | Rule |
| --- | --- | --- | --- |
| Workflow agents | the 12 fixed control-plane agents | routing, gates, plans, verification, QC, memory | [workflow.md](../workflow.md) |
| Built-in coders | `coder-infra`, `coder-database`, `coder-data`, `coder-assets` | cross-cutting code inside the assigned scope | [R-006](../rules/06-service-coder-rules.md) |
| Generated coders | `coder-<component>`, one per component | that component's code inside the assigned scope | [R-003](../rules/03-agent-factory-rules.md), [R-006](../rules/06-service-coder-rules.md) |
| Specialist advisors | domain experts, see the [catalog](../../../.claude/agents/SPECIALISTS.md) | one advisory per task, nothing else | [R-016](../rules/16-specialist-advisory-rules.md) |

How many of each your template ships is stated in [AGENTS.md](../../../AGENTS.md). Count the classes separately.

## Where the files are

```text
.claude/agents/
├── <name>.agent.md           workflow agents, and specialist advisors: an advisor has `category:` in its header
└── coder-<name>.agent.md     built-in and generated coders
```

The folder is flat, so that every tool finds the agents. An agent's class is in its name and its header.

## 1. Workflow agents

`coordinator`, `onboarding`, `agent-factory`, `task-analysis`, `solution-architect`, `coder-leader`, `dev-verification`,
`qc-handoff`, `qc-runner`, `bug-router`, `memory-update`, and `workflow-policy`. Roles and triggers:
[agent-catalog.md](agent-catalog.md).

- They own routing, gates, state transitions, verification, QC, and memory.
- They belong to no component, and a generated coder never replaces one.

## 2. Built-in coders

Their work spans components, so they ship with the template:

- `coder-infra`: Terraform/IaC, Kubernetes, Docker, CI/CD
- `coder-database`: schema, migrations, queries, indexes
- `coder-data`: seeds, fixtures, factories, synthetic sample data
- `coder-assets`: original code-generated game assets (procedural art, palettes, synth sfx, atlases, headless tool
  renders) in `assets/` and `tools/`

Coder Leader assigns one only when the task matches its permission contract. In `.workspace/registry/agents.yaml` they have
`origin: "built-in"`; their presence does not mean that the workspace has been onboarded.

## 3. Generated coders

`agent-factory` creates them after onboarding, with the user's approval: `coder-api`, `coder-web`, `coder-payments`. In
the registry they have `origin: "generated"` and name their component.

Built-in and generated coders follow the same limits: they write only inside `allowed_write_paths`, never inside
`forbidden_paths`, and a wider scope needs approval.

## 4. Specialist advisors

Experts who give evidence-based advice inside the pipeline.

- They never write application code, assign coders, mark Code Done or QC Done, or approve gates.
- A workflow agent calls them; a user request never goes to one directly.
- Each writes one artifact, `.workspace/work/tasks/<task-id>/advisories/<id>.yaml`, and adds no workflow state.
- Where one overlaps a workflow agent (a deep code review, for example), it adds to that agent's work. The workflow agent
  stays the owner of the decision.
- Their model comes from `agent_model_map.specialist_advisors` in `.workspace/config/model-routing.yaml`.
- An advisor that is not installed is never called; the workflow agent covers the domain itself (R-016-16).
