# Quickstart

From nothing to the first result. You need Git, Python 3.9 or newer, and Claude Code or Codex.

## 1. Get a workspace

```bash
git clone <repo-url> maestro
```

**A new project:** copy the template that fits ([how to choose](../README.md#pick-a-template)) and name it after your
product.

```bash
cp -R maestro/maestro-sdlc ~/work/my-app
```

**A project that already exists:** leave your code where it is and install Maestro beside it. Commit your work first, so
that the change is easy to review.

```bash
python3 maestro/maestro-brownfield/.workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run   # the plan; nothing changes
python3 maestro/maestro-brownfield/.workspace/framework/scripts/apply-to.py ~/work/my-app             # do it
```

Your code, documents, `CLAUDE.md`, agents, commands, skills, hooks, and settings stay. A backup of every replaced file is
in `.workspace/local/apply-backups/`.

## 2. Add what you have

Nothing is required: an idea that you describe in the chat is enough. The `README.md` of each template says where documents,
code, and data go. Keep passwords and keys in your local `.env`, which Git ignores: never in the chat, never in a document.

## 3. Talk

```bash
cd ~/work/my-app
claude            # or: codex
```

| You say | What happens |
| --- | --- |
| "Who are you?" | the template's name, your product, and the state of the work |
| "Analyze this project" | Maestro reads the code and the documents, writes down what it learned, and proposes coders for your components |
| "Build me an app that …" | it proposes what to build and how, and starts after you approve |
| "Fix this bug: …" | it finds the cause, fixes it, and shows the proof |
| "What is the status?" | the current task, what is waiting, and for whom |

Commands such as `/onboard` or `/autopilot` are shortcuts for the same requests: [COMMAND.md](COMMAND.md).

**Codex only:** accept the trust prompt on the first run, then type `/hooks` and trust the Maestro hooks. Until then the
guards that block secrets, destructive commands, and writes outside the scope do not run
([details](SETUP.md#codex)).

## 4. Check it

```bash
python3 .workspace/framework/scripts/selftest.py                               # links, paths, guards, scripts
python3 .workspace/framework/scripts/architecture-health-check.py --strict     # required files and configuration
```

Both must pass. If one does not: [troubleshooting](SETUP.md#troubleshooting).

## Next

- [GUIDELINES.md](GUIDELINES.md): how to get good results every day
- [folder-guide.md](.workspace/framework/docs/folder-guide.md): where everything is
- [customization-guide.md](.workspace/framework/docs/customization-guide.md): add your own agent, skill, rule, or command
