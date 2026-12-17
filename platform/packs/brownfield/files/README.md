# Maestro Brownfield

Maintain a project that already exists. Maestro learns it first, does exactly what you ask, and asks when something is
unclear.

You need Claude Code or Codex, Git, and Python 3.9 or newer.

## Start

**One repository:** leave the code where it is, and install Maestro beside it. Commit your work first.

```bash
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app             # do it
```

Only Maestro's own files are replaced. Your code, documents, `CLAUDE.md`,
`README.md`, agents, commands, skills, hooks, and settings stay, and so does everything that Maestro has learned about
your project. A backup is in `.workspace/local/apply-backups/`.

### Update it later

With a copy of the Maestro repository on your machine: `git pull` there, then `python3 maestro/update.py <your project>`. Or in
your project, on any machine:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update
```

`.workspace/install.json` records the template, the version, and the source. Keep it in Git.

**Several repositories that belong together:** copy this folder, and put each repository in `source/<name>/`. Each one
keeps its own Git history.

```bash
cp -R maestro-brownfield ~/work/my-app-workspace
```

Then add what helps, and talk:

| You have | Put it in |
| --- | --- |
| Specifications, bug reports, logs, screenshots, data dumps | `intake/`. Maestro sorts them first, and never quotes a secret that it finds |
| An idea for a new product, and no code | This is the wrong template: take `maestro-sdlc` or `maestro-lite` |
| Passwords and keys | Your local `.env`, which Git ignores. Never a document, never the chat |

Run `claude` or `codex` in the folder and say what you want, in your own language: "analyze this project" first, then
"fix the bug in intake/login-error.log", "add …", "what is the status?". You need no commands; the shortcuts are in
[COMMAND.md](COMMAND.md).

**With Codex:** accept the trust prompt, then type `/hooks` and trust the Maestro hooks. Until then, the guards that block
secrets and destructive commands do not run.

## GitHub

`.github/workflows/architecture-health-check.yml` checks Maestro's own files on every push and pull request. Delete it if
you do not want it.

## Keep it fast

Every conversation loads the description of every installed skill. After onboarding, keep only what your stack needs:

```bash
python3 .workspace/framework/scripts/skills-focus.py --suggest       # show which skills would stay
python3 .workspace/framework/scripts/skills-focus.py --apply         # set the others aside
python3 .workspace/framework/scripts/skills-focus.py --restore all   # bring them back
```

## Find your way

| You want to know | Look at |
| --- | --- |
| what each folder holds | [folder-guide.md](.workspace/framework/docs/folder-guide.md) |
| how a request becomes a finished result | [visual-flow.md](.workspace/framework/docs/visual-flow.md) |
| how to add your own agent, skill, rule, or command | [customization-guide.md](.workspace/framework/docs/customization-guide.md) |
| whether the workspace is in order | `python3 .workspace/framework/scripts/selftest.py` |

An upgrade replaces Maestro's own files, so add files of your own instead of changing those. Your own instructions go at
the end of `CLAUDE.md` and `AGENTS.md`, below the last line: they stay.
