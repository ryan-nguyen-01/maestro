# maestro

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)
[![Agents](https://img.shields.io/badge/Agents-35-blue)](#current-counts)
[![Skills](https://img.shields.io/badge/Skills-233-green)](#current-counts)
[![Stars](https://img.shields.io/github/stars/ryan-nguyen-01/maestro?style=social)](https://github.com/ryan-nguyen-01/maestro)

Maestro turns an AI coding tool into a product team that follows a process: it learns your product before it changes
it, sizes the process to the risk, writes only where it may, proves what it finished, and remembers what it learned.
It is a set of Markdown, YAML, and Python files that Claude Code and Codex read. There is no server and no package.

This folder is the **source of the framework**. To use Maestro, copy a [template](#templates). To change it, see
[Change Maestro](#change-maestro).

> **Language policy** ([language-policy.md](.workspace/framework/docs/language-policy.md)): the framework's files are in
> English, so that agents read them with little ambiguity. The conversation follows the user's language.

## Documents

| You want to | Read |
| --- | --- |
| start in five minutes | [QUICKSTART.md](QUICKSTART.md) |
| install it, set up Claude Code or Codex, upgrade, fix a problem | [SETUP.md](SETUP.md) |
| work with it every day | [GUIDELINES.md](GUIDELINES.md) |
| see every command | [COMMAND.md](COMMAND.md) |
| understand the process | [workflow.md](.workspace/framework/workflow.md), [rules](.workspace/framework/rules/README.md), [diagrams](.workspace/framework/docs/visual-flow.md), [states](.workspace/framework/docs/workflow-reference.md) |
| know why it is built this way | [architecture-guide.md](.workspace/framework/docs/architecture-guide.md) |
| know what each agent does, and what each folder holds | [agent-catalog.md](.workspace/framework/docs/agent-catalog.md), [folder-guide.md](.workspace/framework/docs/folder-guide.md) |
| add your own agent, skill, rule, or command | [customization-guide.md](.workspace/framework/docs/customization-guide.md) |
| use only the agents and skills, as a Claude Code plugin | [PLUGIN.md](PLUGIN.md) |
| know how the templates are made | [packs/README.md](packs/README.md) |
| see what changed | [CHANGELOG.md](CHANGELOG.md) |

## Templates

The `maestro-*` folders beside this one are the products: each is a complete workspace that you copy and use.

| Folder | Purpose | Skills |
| --- | --- | --- |
| [`maestro-sdlc/`](../maestro-sdlc/) | Software delivery end-to-end: BA → design → UI/UX → code → QC | 233 |
| [`maestro-adlc/`](../maestro-adlc/) | AI products/agents with an eval gate | 160 |
| [`maestro-gdlc/`](../maestro-gdlc/) | Original games with a playtest gate | 192 |
| [`maestro-enterprise/`](../maestro-enterprise/) | Governed/production agents: compliance, audit | 179 |
| [`maestro-lite/`](../maestro-lite/) | Small tools/prototypes, minimal ceremony | 36 |
| [`maestro-direct/`](../maestro-direct/) | You say it, the agent does it and reports afterwards: no approvals, no pushback | 37 |
| [`maestro-brownfield/`](../maestro-brownfield/) | Existing project maintenance — ask-don't-infer | 223 |

Which one fits your situation: [the repository's README](../README.md#pick-a-template).

## What it solves

| Problem | What Maestro does about it |
| --- | --- |
| Every conversation starts from zero | `.workspace/knowledge/` and `.workspace/memory/` keep what was learned; an index says what to open |
| Every task gets the same treatment | `direct`, `assisted`, and `governed` modes size the process to the risk |
| An agent edits what it should not | each coder has a list of paths it may write, and a hook enforces it |
| "Done" without proof | one agent writes the code; others verify it and test it like a user |
| The same mistakes come back | a root cause becomes a pattern, an anti-pattern, or a convention |
| A large request turns into one large change | Initiative → Epic → Task → Subtask, each with its own acceptance criteria |
| Nobody challenges a bad idea | agents push back with evidence and an alternative; then the owner decides |

## Execution modes

| Mode | Use it for | Who verifies |
| --- | --- | --- |
| `direct` | small, fast work that you can check quickly | you, or both |
| `assisted` | bounded work that may span conversations | the agent, or both |
| `governed` | high-risk, cross-component, security, migration, production, or compliance work | the agent, with evidence and gates |

A methodology adds what the kind of work needs: `risk-based-routing`, `spec-driven-development`,
`enterprise-agent-governance`, or `eval-driven-ai`. How they map to known patterns for production agents:
[industry-alignment.md](.workspace/framework/methodologies/industry-alignment.md).

A governed feature travels like this. Direct work skips most of it.

```text
request
  -> coordinator        chooses methodology and mode
  -> task-analysis      acceptance criteria, impact, risks          -> you approve
  -> solution-architect reviews the architecture, when it is risky
  -> coder-leader       plans, assigns, integrates, reviews
  -> coders             write, each inside its own paths
  -> dev-verification   checks the evidence and the test policy
  -> qc-runner          tests it like a user; a bug goes back to coder-leader
  -> memory-update      keeps what is worth keeping
```

## Current Counts

| Area | Count |
| --- | --- |
| Framework agents | 35: 12 workflow agents, 3 built-in coders, 20 specialist advisors |
| Skills | 233: 12 workflow skills plus 221 technical skills |
| Rules | 31 |
| Templates | 65 |
| Commands | 22 |

Checked by `python3 .workspace/framework/scripts/architecture-health-check.py --strict --template`. "Templates" are the formats of the
artifacts in `.workspace/framework/templates/`.

## Change Maestro

1. Edit this folder: the core for a change that every template gets, `packs/<name>/` for one template
   ([how packs work](packs/README.md)). Never edit a `maestro-*` folder.
2. Regenerate what is derived, then build all templates:

   ```bash
   python3 .workspace/framework/scripts/build-skill-catalog.py    # after a change of skills
   python3 .workspace/framework/scripts/build-codex-prompts.py    # after a change of commands
   python3 .workspace/framework/scripts/build-codex-plugin.py     # after a change of skills
   python3 scripts/build-plugin.py                                # after a change of agents, skills, commands, or hooks
   python3 scripts/build-variant.py --all                         # always
   ```

3. Prove it, and write the change down in [CHANGELOG.md](CHANGELOG.md):

   ```bash
   python3 scripts/repo-check.py                                  # versions, counts, standards, every template, install and upgrade, the app's tests
   python3 .workspace/framework/scripts/behavior-eval.py          # after a change of instructions or rules; it uses model tokens
   ```

### Release a version

All templates and plugins have one version, in `.workspace/framework/VERSION`. A project compares it, and the fingerprints in
its `.workspace/install.json`, when somebody runs `maestro-update.py --check`.

1. Choose the number: the first part changes when a project has to do or know something to upgrade, the second for something
   new, the third for a correction.
2. Write it into `VERSION`, and give the changes a section `## [<version>] - <date>` in CHANGELOG.md.
3. Run the two `build-codex-plugin.py` and `build-plugin.py` commands above, `build-variant.py --all`, and `repo-check.py`.

## License

MIT. See [LICENSE](../LICENSE). Use it in commercial projects, fork it for a team, add private skills and agents, and
send improvements as pull requests.
