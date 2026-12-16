# Customization Guide

How to extend this workspace. An update replaces `.workspace/framework/` as a whole and Maestro's agents, commands, and skills,
and keeps what you added. So add a file rather than edit a shipped one.

## What to change for what

| You want | Do this |
| --- | --- |
| a component of your product | put its code in one of the code folders (see [folder-guide.md](folder-guide.md)), then run `/onboard`; it writes `.workspace/registry/components.yaml` |
| a coder for a component | approve the one that onboarding proposes, or run `/create-coders`; Agent Factory writes the file and the registry entry |
| a coder that works across components | see [below](#a-coder-across-components) |
| an instruction for every conversation | write it at the end of `AGENTS.md`, below the last line. Claude Code and Codex both read it, and an update keeps it |
| a team convention | say it. Memory Update records it as a convention (`PC-n`) in `.workspace/knowledge/conventions.md`, and it wins over every [house standard](../standards/README.md) that is not marked MUST (floor) |
| a lighter or stricter default process | `defaults.execution_mode` in `.workspace/methodology.yaml`: `direct`, `assisted`, or `governed` |
| dangerous commands that you order run without a second step | `defaults.user_orders: "run"` in `.workspace/methodology.yaml` (R-017-16). The agents still ask first: the template `maestro-direct` is the one that does not |
| every task approved, no fast-track | `fast_track_enabled: false` in `.workspace/knowledge/test-policy.yaml` (R-011-11) |
| another model or effort for an agent | `model_overrides` in `.workspace/config/model-routing.yaml`, not the agent file |
| another reply format | `.workspace/config/response-ui.yaml` |
| a skill | your own: [skill-guide.md](skill-guide.md). A third-party one: [external-skills.md](external-skills.md) |
| a mandatory rule | see [below](#a-rule) |
| a command | see [below](#a-command) |
| another artifact format | copy the template from `.workspace/framework/templates/` to `.workspace/custom/templates/`, keep its name, and change the copy: it wins |
| settings for you alone | `.claude/settings.local.json`; it stays out of Git |

Keep these as they are: the coordinator is the only entry point, and there is one `.workspace/` per workspace. Do not copy
`.claude/` or `.workspace/` into a component.

## A coder across components

1. Copy `.claude/agents/coder-infra.agent.md` to `.claude/agents/coder-<scope>.agent.md` and describe the new scope.
2. Add its entry to `.workspace/registry/agents.yaml` with `allowed_write_paths` and `forbidden_paths`. The scope guard reads
   this entry, so without it the coder cannot write.
3. Approve the scope: it is a gate (R-011-01, R-011-02).

Shipped already: `coder-infra`, `coder-database`, `coder-data`.

## A rule

1. Create `.workspace/custom/rules/40-<name>.md` with the sections "Applies to", "Rules", and "Violation handling". Numbers below 40
   belong to Maestro.
2. Name the rule in the agent or command that must follow it: agents read the rules that their command needs, not all of them.

A preference for one task belongs in that task. A convention of your code belongs in `conventions.md`.

## A command

1. Create `.claude/commands/<name>.md` with `description` (and `argument-hint`) in the frontmatter.
2. Say which agent is responsible, which rules it reads, what it writes, and when it stops.
3. Type `/`: the command is in the menu with its description. Leave [COMMAND.md](../../../COMMAND.md) as it is: it lists
   Maestro's own commands, and an update replaces it.

## A workflow agent or a state

Rarely needed: it changes the process for every task, and it is a gate (R-011-08). Add one only for a new phase.

An update replaces `workflow.md` and the rules, so keep the change as a patch that you can apply again, or propose it to Maestro.

1. Create `.claude/agents/<name>.agent.md`, and add its model profile to `.workspace/config/model-routing.yaml`.
2. Change [workflow.md](../workflow.md), the transitions in
   [workflow-state.template.yaml](../templates/workflow-state.template.yaml), the table in
   [workflow-reference.md](workflow-reference.md), and the [diagram](visual-flow.md#5-state-machine).
3. Update the rules that the new phase touches.

## Update Maestro

Run this in your project:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update
```

Your code, documents, knowledge, tasks, memory, settings, and your own agents, skills, commands, rules, and templates stay.
Replaced files are kept in `.workspace/local/apply-backups/`. If you changed a file of Maestro's, the plan names it, and your
version is kept there too.

## Check your change

```bash
python3 .workspace/framework/scripts/selftest.py
python3 .workspace/framework/scripts/architecture-health-check.py --strict
```
