# Skill Composition Standard

> Diagram: [Skill composition](visual-flow.md#7-skill-composition). Rule:
> [R-014](../rules/14-skill-composition-rules.md).

How an agent declares its skills and where the names come from. [skill-guide.md](skill-guide.md) explains what a skill is.

## What a generated coder declares

```yaml
skills:
  required_skills: []            # loaded every time
  optional_skills: []            # loaded when the task's risk or output needs them
  contextual_skills:             # chosen from the component's stack
    language: []
    framework: []
    database: []
    api: []
    testing: []
    security: []
    observability: []
  skill_selection_policy:
    load_required_for_primary_command: true
    load_contextual_when_task_touches_stack: true
    load_optional_when_risk_or_artifact_requires: true
    never_override_rules_or_permissions: true
```

| List | Where the names come from |
| --- | --- |
| `required_skills` | `core_workflow_skills.required_for_every_generated_coder` in `.workspace/registry/skills.yaml` |
| `contextual_skills` | the `skill_groups` in the same file whose `selection_rule` matches the component's evidence |
| `optional_skills` | `core_workflow_skills.coordination_when_needed`, and a skill for a critical check such as security or accessibility |

Template: [agent-coder.template.md](../templates/agent-coder.template.md).

## Example

Onboarding finds a Python service: `pyproject.toml` with FastAPI, managed by uv, with a pytest suite, and a test policy
that allows new tests. The evidence matches the Python group, so Agent Factory writes:

```yaml
skills:
  required_skills: [skill-project-brain, skill-service-coder, skill-dev-verification, skill-memory-update, skill-workflow-policy]
  contextual_skills:
    language: [python-uv]           # uv.lock
    framework: [fastapi-python]     # fastapi in pyproject.toml
    testing: [python-testing]       # tests/ with pytest, allowed by the test policy
```

The coder file also lists what was left out and why, for example a framework skill of the same group that has no
evidence in this component.

## Loading at run time

Do not scan or read all of `.claude/skills/**`. Start from the agent's declared lists, then open only the `SKILL.md` of
the skills this task needs, and the files it links to. When the budget forces a choice, keep them in this order:

1. the workflow skill of the current command
2. the stack skill of the code being changed
3. the skill for a critical check of this task
4. the skill for the output being written

Leave out skills for a framework the component does not use, testing skills when its policy forbids new tests (unless
existing tests must be read), and large reference skills that the task does not need. Record what was used in
`task-analysis.yaml` or `coder-results.yaml` (R-014-07).

## What wins over a skill

| Question | Wins |
| --- | --- |
| State machine | `workflow.md` |
| Policy | `rules/` |
| Facts about the component | `.workspace/knowledge/components/<component-id>.yaml` |
| Permissions and write scope | `.workspace/registry/agents.yaml` |
| Acceptance criteria of the task | `task-analysis.yaml` |
| A gated exception | the user's approval |

A skill can guide the implementation. It never changes write paths, approval gates, the test policy, the QC blocker
rule, or the rules for secrets.

## Maintenance

`/manage-skills` maintains the installed skills and the registry. Onboarding, coder generation, and implementation never change
skill folders, `skills-lock.json`, or risk entries (R-014-15).
