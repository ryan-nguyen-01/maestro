---
name: skill-agent-factory
description: Generate component-specific coder agents from project brain and approved component scopes.
category: workflow
---

# Skill: Agent Factory

Use after onboarding and user approval to create generated coder agents.

## Required inputs

```text
Project brain
Service catalog
Test policy
Approved service list
Agent coder template
```

## Generated coder contract

```text
service identity
allowed read paths
allowed write paths
forbidden paths
required escalation cases
test policy
critical checks
handoff obligations
```

## Rules

```text
Create narrow agents, not generic repo-wide coders.
Use service evidence from onboarding.
Keep agent registry in sync.
Ask before expanding write scope.
```

---

## Stack skill injection contract

When creating or updating a service coder agent, Agent Factory attaches skills in layers. The names come from
`.maestro/registry/skills.yaml`, never from memory.

```text
Layer 1  every coder: core_workflow_skills.required_for_every_generated_coder
Layer 2  a service that takes part in multi-service tasks: core_workflow_skills.coordination_when_needed
Layer 3  stack: the skill_groups whose selection_rule matches the component's evidence
```

- Prefer the minimum useful set, not all installed skills; weak stack evidence means asking the user first.
- Attach only skills that the generated `catalog:` lists, and none marked `requires_user_approval: true` without
  Coordinator approval.
- Record the selected skills in the generated coder agent file and the agent registry; record the relevant ones you
  skipped as recommendations, not as active skills.

Coder generation is not complete until the generated agent states its service scope, allowed paths, forbidden paths,
memory sources, verification policy, handoff contract, and selected skill list.

---

## Workspace service write path rule

**Deployment model:** component paths come from `.maestro/registry/components.yaml`; they may live under
apps, services, packages, infra, or tests and may be monorepo folders or independent repositories.

```text
1. Read component.path (e.g. services/service-a) from .maestro/knowledge/components/<component-id>.yaml.
2. Prefix all allowed_write_paths with component.path.
   Good: services/service-a/src, services/service-a/tests
   Bad:  src  (ambiguous — resolves inside maestro, not the service)
3. If component.path is empty or missing → stop, raise to Coordinator.
4. Record the resolved paths in agents.yaml alongside the coder entry.
5. Never default to unrecorded directories for services.
```

The path recorded in the component knowledge during onboarding is the single source of truth.
