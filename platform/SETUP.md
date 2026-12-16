# Setup

Install, per-tool setup, upgrade, and troubleshooting. In a hurry: [QUICKSTART.md](QUICKSTART.md).

## Requirements

- Claude Code or Codex. Another tool that reads `AGENTS.md` gets the instructions, but not the guards.
- Git.
- Python 3.9 or newer for the guards, the checks, and the installer. No package has to be installed.

## Install

| You have | Do this |
| --- | --- |
| a new product | copy a template: `cp -R maestro/maestro-sdlc ~/work/my-app` |
| a project with code | install beside it: `python3 maestro/maestro-brownfield/scripts/apply-to.py ~/work/my-app` |
| several repositories that belong together | copy `maestro-brownfield` and put each repository in `source/<name>/`, with its own Git history |
| only a wish for the agents and skills | the Claude Code plugin: [PLUGIN.md](PLUGIN.md) |

Any template can be installed into an existing project; [the repository's README](../README.md#already-have-a-project)
says which one fits. `apply-to.py` always shows its plan and asks before it writes. With `--dry-run` it only shows the
plan.

What it does with your files:

| Yours | What happens |
| --- | --- |
| code, documents, `README.md` | untouched |
| `CLAUDE.md`, `AGENTS.md` | kept; a short block at the end loads Maestro |
| agents, commands, skills | kept and usable. Only a command or an agent with a name that Maestro needs is renamed `my-<name>` |
| `.claude/settings.json`, `.codex/hooks.json` | merged: your hooks and permissions stay, the guards are added |
| `.codex/config.toml` | kept when you wrote or changed it; Maestro's version is then in `.codex/config.maestro.toml` |
| a file at a path that Maestro must write | the run stops before anything changes and names it |

Product name and identity need no setup. Onboarding proposes them and writes `.maestro/project.yaml` after you confirm.

## Claude Code

Nothing to set up. Claude Code reads `CLAUDE.md`, `.claude/agents/`, `.claude/skills/`, `.claude/commands/`, and the hooks
in `.claude/settings.json`. Accept the trust prompt on the first run.

By default every command and every edit asks for permission. `/access-mode full` removes these questions for you alone, and
`/access-mode guarded` brings them back. The guards and the approval gates work in both cases.

## Codex

Codex reads `AGENTS.md`. Its settings (`.codex/config.toml`) and the guards (`.codex/hooks.json`) start working only after you
trust them:

1. Run `codex` in the workspace folder and accept the trust prompt. Trust in a parent folder does not count.
2. Type `/hooks` and trust the Maestro hooks. Do it again after an upgrade that changes them.

Instead of the prompt you can add the project to `~/.codex/config.toml`:

```toml
[projects."/absolute/path/to/my-app"]
trust_level = "trusted"
```

Codex has no project commands. Say the intent instead: `coord: add a login page`.

Optional: the skills as a Codex plugin.

```bash
python3 scripts/build-codex-plugin.py
codex plugin marketplace add "$(pwd)/.codex/marketplace"
codex plugin add maestro@maestro
```

Run the first command again after a clone, a pull, or a change of skills: the copied skills are not in Git. More about the
adapter: [.codex/AGENTS.md](.codex/AGENTS.md).

## Upgrade

Get the new version of Maestro, then run its installer on your project again:

```bash
git -C maestro pull
python3 maestro/maestro-sdlc/scripts/apply-to.py ~/work/my-app --dry-run
python3 maestro/maestro-sdlc/scripts/apply-to.py ~/work/my-app
```

It replaces Maestro's files and keeps yours: code, documents, knowledge, tasks, bugs, memory, generated coders, your own
agents, commands, skills, and the rules that you added. In a project that began as a copy of a template, `CLAUDE.md` and
`AGENTS.md` are Maestro's: what you wrote at their end, below the last line, stays; a change above it is only in the backup.

To change the template as well, for example from lite to SDLC, run the new template's installer with `--switch-variant`.

To go back, unpack the backup inside the project: `tar -xzf .maestro/runtime/apply-backups/<stamp>.tgz`.

## Troubleshooting

Run the two checks first. They name the file and the problem.

```bash
python3 scripts/selftest.py --verbose
python3 scripts/architecture-health-check.py --strict
```

| Problem | Try |
| --- | --- |
| The tool does not know Maestro | Start it in the folder that holds `CLAUDE.md` and `AGENTS.md`, not in a subfolder or with a single file open |
| An edit is blocked: "no task is active" | The guard wants a task before product code changes. The agent opens it and goes on. For a small change that you check yourself, say "do it directly" |
| An edit is blocked: "No active coder … allows writes" | No coder owns that path. Run `/create-coders`, or correct the scope in `.maestro/registry/agents.yaml` |
| Nothing is ever blocked in Codex | The hooks are not trusted yet: `/hooks` |
| There is no coder for a component | Run `/create-coders` after onboarding and approve the ones you need |
| Maestro wants to onboard again and again | `.maestro/knowledge/project.yaml` or `index.yaml` is missing or empty: run `/sync-memory --refresh-index`, or `/onboard` |
| Knowledge is older than the code | `/onboard --refresh <component>` |
| The health check reports a missing file | A pull, merge, or copy was incomplete: run `apply-to.py` from the template again |
| Every file shows as changed on Windows | `git config --global core.autocrlf input`, and `*.md text eol=lf` in `.gitattributes` |
