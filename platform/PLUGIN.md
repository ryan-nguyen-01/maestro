# Maestro as a Claude Code Plugin

The plugin adds Maestro's agents, skills, commands, and guards to Claude Code, in every project or in one. It adds no files to
a project. Use it when you want the specialists and the skills without the process. For the whole process, use a
[template](../README.md#pick-a-template).

For Codex there is a separate plugin, with the skills only: [SETUP.md](SETUP.md#codex).

## Install

In Claude Code:

```text
/plugin marketplace add <owner>/maestro      (or the path of your local copy of the repository)
/plugin install maestro@maestro
```

Update it later with `/plugin marketplace update maestro`.

## What you get

| Part | How to use it |
| --- | --- |
| 35 agents: 12 workflow agents, 3 built-in coders, 20 specialist advisors | name one: "ask `maestro:security-auditor` to look at the login" |
| 233 skills | Claude loads one when the work needs it |
| 22 commands | `/maestro:investigate`, `/maestro:git`, … |
| the guards | they block secrets and destructive commands everywhere. The guard for write scopes works only in a Maestro workspace |

Commands such as `/maestro:autopilot` or `/maestro:qc` expect the rules, templates, and records of a Maestro workspace. They do not
work well without one.

Claude Code loads the description of every skill and command into every conversation. For this plugin that is about 16,000
tokens (`claude plugin details maestro` shows the number), so turn it on only in the projects that need it.

Do not turn the plugin on inside a workspace made from a template: the workspace has the same parts already.

## Change the plugin

`.claude-plugin/` is generated from `.claude/` and never edited by hand. It only points at the existing files, so nothing is
stored twice.

```bash
python3 scripts/build-plugin.py            # after a change of agents, skills, commands, or hooks
python3 scripts/build-plugin.py --check    # does it still match?
```

The marketplace entry at the root of the repository leads to this folder; `scripts/repo-check.py` checks both.
