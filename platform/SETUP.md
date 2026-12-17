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
| a project with code | install beside it: `python3 maestro/maestro-brownfield/.workspace/framework/scripts/apply-to.py ~/work/my-app` |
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

Product name and identity need no setup. Onboarding proposes them and writes `.workspace/project.yaml` after you confirm.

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
python3 .workspace/framework/scripts/build-codex-plugin.py
codex plugin marketplace add "$(pwd)/.codex/marketplace"
codex plugin add maestro@maestro
```

Run the first command again after a clone, a pull, or a change of skills: the copied skills are not in Git. More about the
adapter: [.codex/AGENTS.md](.codex/AGENTS.md).

## Upgrade

With the Maestro repository on your machine, one command updates any project that uses a template. The project may have any
name: it says itself which template it has.

```bash
git -C maestro pull                                       # or clone it again
python3 maestro/update.py ~/work/my-app                   # show the plan, ask, update, run the checks
python3 maestro/update.py ~/work/my-app ~/work/shop --yes # several projects, without a question
python3 maestro/update.py ~/work/my-app --to direct       # change to another template
```

Do not use `cp -R` for this. On a folder that exists it puts the template inside, as `my-app/maestro-sdlc/`, and updates
nothing; copying over the files would replace your tasks and knowledge with empty ones.

Or in your project, without the repository:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # which version runs here, and is there a newer one? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update, run the checks
```

It knows the template, the version, and the source from `.workspace/install.json`, which the installer writes. Keep that file in
Git: then every teammate runs the same version and can update it, also without a copy of Maestro. It uses the Maestro folder of
the last install when that is still there (run `git pull` in it first). Otherwise it downloads Maestro from the recorded address
and asks before the first time. `--source <folder or Git address>` names another place.

A project that began as a copy of a template has the file too, but nobody told it where Maestro is: name the place once with
`--source`.

### From a version before 3

Those versions kept Maestro's files in `.maestro/`, `scripts/`, and (some templates) `.claude/engine/`, and had no update
command. Run the installer of the project's template once:

```bash
git -C maestro pull
python3 maestro/maestro-sdlc/.workspace/framework/scripts/apply-to.py ~/work/my-app
```

It moves the project to `.workspace/` and corrects the references to the old places; the plan (`--dry-run`) lists every step.
Files in `.maestro/` and `scripts/` that are not Maestro's stay where they are. Permission rules are never changed: when one
in `.claude/settings.json` or `.claude/settings.local.json` names an old place, the plan says so. Merge open branches first.

### What an update keeps

An update replaces Maestro's files and keeps yours: code, documents, knowledge, tasks, bugs, memory, generated coders, your own
agents, commands, skills, and the rules that you added. In a project that began as a copy of a template, `CLAUDE.md` and
`AGENTS.md` are Maestro's: what you wrote at their end, below the last line, stays.

If you changed one of Maestro's own files, the plan names it before anything is written, and your version is kept in
`.workspace/local/apply-backups/<stamp>-your-changes/`. Put your own rules and templates into `.workspace/custom/`, and your own
agents and skills into files of their own: those survive every update. `.workspace/framework/` is replaced as a whole; a file
that you added there moves to `.workspace/custom/`.

To change the template as well, for example from lite to SDLC, run the new template's installer with `--switch-variant`.

To go back, unpack the backup inside the project: `tar -xzf .workspace/local/apply-backups/<stamp>.tgz`.

## Troubleshooting

Run the two checks first. They name the file and the problem.

```bash
python3 .workspace/framework/scripts/selftest.py --verbose
python3 .workspace/framework/scripts/architecture-health-check.py --strict
```

| Problem | Try |
| --- | --- |
| The tool does not know Maestro | Start it in the folder that holds `CLAUDE.md` and `AGENTS.md`, not in a subfolder or with a single file open |
| An edit is blocked: "no task is active" | The guard wants a task before product code changes. The agent opens it and goes on. For a small change that you check yourself, say "do it directly" |
| An edit is blocked: "No active coder … allows writes" | No coder owns that path. Run `/create-coders`, or correct the scope in `.workspace/registry/agents.yaml` |
| Nothing is ever blocked in Codex | The hooks are not trusted yet: `/hooks` |
| There is no coder for a component | Run `/create-coders` after onboarding and approve the ones you need |
| Maestro wants to onboard again and again | `.workspace/knowledge/project.yaml` or `index.yaml` is missing or empty: run `/sync-memory --refresh-index`, or `/onboard` |
| Knowledge is older than the code | `/onboard --refresh <component>` |
| The health check reports a missing file | A pull, merge, or copy was incomplete: run `apply-to.py` from the template again |
| Every file shows as changed on Windows | `git config --global core.autocrlf input`, and `*.md text eol=lf` in `.gitattributes` |
