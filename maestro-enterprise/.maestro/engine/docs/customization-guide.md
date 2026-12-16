# Customization Guide

How to extend this workspace. An upgrade replaces Maestro's own files and keeps yours, so add a file rather than edit a
shipped one wherever you can.

## What to change for what

| You want | Do this |
| --- | --- |
| a component of your product | put its code in a folder under `apps/`, `services/`, `packages/`, or `infra/`, then run `/onboard`; it writes `.maestro/registry/components.yaml` |
| a coder for a component | approve the one that onboarding proposes, or run `/create-coders`; Agent Factory writes the file and the registry entry |
| a coder that works across components | see [below](#a-coder-across-components) |
| an instruction for every conversation | write it at the end of `CLAUDE.md` (Claude Code) or `AGENTS.md` (Codex), below the last line. An upgrade keeps it |
| a team convention | say it. Memory Update records it as a convention (`PC-n`) in `.maestro/knowledge/conventions.md`, and it wins over every [house standard](../standards/README.md) that is not marked MUST (floor) |
| a lighter or stricter default process | `defaults.execution_mode` in `.maestro/methodology.yaml`: `direct`, `assisted`, or `governed` |
| every task approved, no fast-track | `fast_track_enabled: false` in `.maestro/knowledge/test-policy.yaml` (R-011-11) |
| another model or effort for an agent | `model_overrides` in `.maestro/config/model-routing.yaml`, not the agent file |
| another reply format | `.maestro/config/response-ui.yaml` |
| a skill | your own: [skill-guide.md](skill-guide.md). A third-party one: [external-skills.md](external-skills.md) |
| a mandatory rule | see [below](#a-rule) |
| a command | see [below](#a-command) |
| another artifact format | the template in `.maestro/engine/templates/`; a new artifact also needs a line in [R-012](../rules/12-artifact-contracts.md) |
| settings for you alone | `.claude/settings.local.json`; it stays out of Git |

Keep these as they are: the coordinator is the only entry point, and there is one `.maestro/` per workspace. Do not copy
`.claude/` or `.maestro/` into a component.

## A coder across components

1. Copy `.claude/agents/coders/coder-infra.agent.md` to `.claude/agents/coders/coder-<scope>.agent.md` and describe the new scope.
2. Add its entry to `.maestro/registry/agents.yaml` with `allowed_write_paths` and `forbidden_paths`. The scope guard reads
   this entry, so without it the coder cannot write.
3. Approve the scope: it is a gate (R-011-01, R-011-02).

Shipped already: `coder-infra`, `coder-database`, `coder-data`.

## A rule

1. Create `.maestro/engine/rules/40-<name>.md` with the sections "Applies to", "Rules", and "Violation handling". Numbers below 40
   belong to Maestro.
2. Name the rule in the agent or command that must follow it: agents read the rules that their command needs, not all of them.

A preference for one task belongs in that task. A convention of your code belongs in `conventions.md`.

## A command

1. Create `.claude/commands/<name>.md` with `description` (and `argument-hint`) in the frontmatter.
2. Say which agent is responsible, which rules it reads, what it writes, and when it stops.
3. Type `/`: the command is in the menu with its description. Leave [COMMAND.md](../../../COMMAND.md) as it is: it lists
   Maestro's own commands, and an upgrade replaces it.

## A workflow agent or a state

Rarely needed: it changes the process for every task, and it is a gate (R-011-08). Add one only for a new phase.

1. Create `.claude/agents/workflow/<name>.agent.md`, and add its model profile to `.maestro/config/model-routing.yaml`.
2. Change [workflow.md](../workflow.md), the transitions in
   [workflow-state.template.yaml](../templates/workflow-state.template.yaml), the table in
   [workflow-reference.md](workflow-reference.md), and the [diagram](visual-flow.md#5-state-machine).
3. Update the rules that the new phase touches.

## Upgrade Maestro

Run this from the new template's folder:

```bash
python3 scripts/apply-to.py ~/work/my-app --dry-run   # the plan, nothing changed
python3 scripts/apply-to.py ~/work/my-app             # apply it
```

Your code, documents, knowledge, tasks, memory, settings, and your own agents, skills, and commands stay. Replaced files are
kept in `.maestro/runtime/apply-backups/`.

## Check your change

```bash
python3 scripts/selftest.py
python3 scripts/architecture-health-check.py --strict
```
