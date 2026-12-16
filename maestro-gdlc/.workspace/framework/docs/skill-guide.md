# Skill Guide

> Diagram: [Skill composition](visual-flow.md#7-skill-composition).

What a skill is, which ones the workflow itself uses, and how to write one for your project. To add a third-party skill,
read [external-skills.md](external-skills.md).

## What a skill is

A skill is a folder, `.claude/skills/<name>/`, with a `SKILL.md`: knowledge and procedures for one domain, plus any
references or scripts it needs. It has no state, permissions, or place in the workflow of its own. Those belong to the
agent that loads it, so one agent uses several skills and one skill serves several agents (R-014).

There are three kinds:

| Kind | How to recognize it | What it holds |
| --- | --- | --- |
| Workflow | name starts with `skill-` | one duty of the control plane (table below) |
| Technical | every other skill the template ships | a language, framework, database, cloud service, or practice |
| Your project's own | `category: project` | what your team knows and a model cannot guess |

[skill-catalog.md](skill-catalog.md) lists everything that is installed, by domain. It is generated, so it is also the
only place with a count that stays right.

### The 12 workflow skills

| Skill | Used by | Purpose |
| --- | --- | --- |
| skill-project-brain | coordinator, onboarding, memory-update | Read and maintain project knowledge |
| skill-project-onboarding | onboarding | Build the first project knowledge by scanning |
| skill-agent-factory | agent-factory | Generate component-specific coders |
| skill-task-analysis | task-analysis | Turn a request into a normalized spec |
| skill-coder-leader | coder-leader | Plan and coordinate the coders |
| skill-service-coder | generated coders | Implement inside the allowed paths |
| skill-dev-verification | dev-verification | Decide Code Done |
| skill-qc-handoff | qc-handoff | Write the Dev-to-QC handoff |
| skill-qc-runner | qc-runner | Run QC and record the results |
| skill-bug-routing | bug-router, qc-runner | Classify and route defects |
| skill-memory-update | memory-update | Persist durable learnings |
| skill-workflow-policy | workflow-policy | Validate transitions and gates |

## How an agent gets its skills

An agent loads its required skills every time and adds contextual and optional ones when the component's stack or the
task calls for them. R-014 has the selection order and the budget, `.workspace/registry/skills.yaml` has the names, and
[skill-composition.md](skill-composition.md) shows how a generated coder declares the result.

Claude Code also offers every installed skill to the main session by its `description`, so each one costs a little
context in every session. When a project uses only a few stacks, `python3 .workspace/framework/scripts/skills-focus.py` archives the rest, and
`--restore <name>` brings one back. `.workspace/framework/scripts/apply-to.py` offers this right after it installs Maestro into a project
with code.

## Write a skill for your project

Write one when the agent keeps needing the same project knowledge: house conventions, a release procedure, the traps of
an internal library. Leave out what a capable engineer already knows.

1. Create `.claude/skills/<name>/SKILL.md`:

   ```markdown
   ---
   name: release-notes
   description: Writes our release notes from merged pull requests. Use when the user prepares a release.
   category: project
   ---

   # Release notes

   The steps, the commands, one good example, and the mistakes to avoid.
   ```

   `name` equals the folder name. `description` says what the skill does and when to use it, because the agent decides
   from that line alone.
2. Keep `SKILL.md` short, about 500 lines at most, and move long references into files beside it that it links to.
3. Run `python3 .workspace/framework/scripts/build-skill-catalog.py` to list it in the catalog and the registry.
4. When coders should get it, add its name to the matching `skill_groups` entry in `.workspace/registry/skills.yaml`. Agent
   Factory decides again the next time it creates or updates a coder (R-014-16).

Do not start the name with `skill-`: that prefix marks the workflow skills. An upgrade of the template
(`.workspace/framework/scripts/apply-to.py`) keeps your own skills.

## Knowledge patches

A skill whose name ends in `-knowledge-patch` holds the changes of a framework or library after the model's training
cutoff. Load it together with the base skill, before writing code against that framework.

## When two skills disagree

1. Workflow rules, approval gates, and the component's knowledge file win over any skill.
2. The project's conventions win over generic best practice.
3. For version-specific APIs, the knowledge patch wins over the base skill.
4. If it is still unclear, follow the code that exists and say so in the result.
