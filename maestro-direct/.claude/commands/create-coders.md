---
description: "Generate scoped component coder agents after user approval"
argument-hint: "[component ids]"
---

# /create-coders

## Purpose

Generate scoped component coder agents after user approval.

## Responsible agent

agent-factory

## Required rules

```text
00-core-rules.md
03-agent-factory-rules.md
11-approval-gates.md
12-artifact-contracts.md
14-skill-composition-rules.md
```

## Preconditions

```text
Project Knowledge exists
Component Registry exists
Test Policy exists
User approved coder creation
```

## Workflow

```text
1. Read approved component list.
2. Read component knowledge for each component.
3. Create coder-<component>.agent.md from template.
4. Set allowed_read_paths, allowed_write_paths, forbidden_paths, test policy, and escalation rules.
5. Update .workspace/registry/agents.yaml.
6. Return AGENTS_READY to Coordinator.
```

## Stop conditions

```text
No user approval
Missing component knowledge
Unknown test policy with no approved default
Overbroad write scope
```

---

## Skills of a generated coder

Agent Factory picks them from `.workspace/registry/skills.yaml` by the component's evidence (agent-factory, "Skill
selection"). No generic coder with every skill attached: each coder file lists its selected skills with a reason and the
nearby skills it left out. A skill marked `requires_user_approval: true` waits for the user's OK.
