# Maestro ADLC

Build AI agents: a mission, tools, memory, and a planning loop. An agent is finished only when it passes its behavior
evals.

You need Claude Code or Codex, Git, and Python 3.9 or newer.

## Start a new agent

1. **Copy** this folder and name it after your product: `cp -R maestro-adlc ~/work/my-agent`
2. **Add what you have.** Nothing is required:

| You have | Put it in |
| --- | --- |
| Only an idea | Nowhere: describe it in the chat. Maestro drafts a blueprint (mission, tools, memory, eval plan), and asks you to approve it before any code |
| Documents: requirements, API contracts, designs | `docs/`, or paste the text into the chat |
| Agents and prompts | `agents/<agent-name>/` (`agent.md`, `tools.yaml`, `prompts/`) |
| Example conversations, correct answers, test data | `evals/<agent-name>/` |
| The application that uses the agents | `app/` |
| Passwords and keys | Your local `.env`, which Git ignores. Never a document, never the chat |

3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "build me an agent that
   …", "give agent X a new tool", "why does it fail this eval?", "what is the status?". You need no commands; the
   shortcuts are in [COMMAND.md](COMMAND.md).

**With Codex:** accept the trust prompt, then type `/hooks` and trust the Maestro hooks. Until then, the guards that block
secrets and destructive commands do not run.

## The folders of your product

```text
agents/   one folder per agent: mission, tool contracts, prompts, memory, knowledge
evals/    the eval gate: task success, trajectory, tool calls, safety
app/      the application that serves the agents
tests/    tests of the code
docs/     the official documents of your product
```

## Add it to a project that already exists

Your code stays where it is:

```bash
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app             # do it
```

Only Maestro's own files are replaced. Your code, documents, `CLAUDE.md`, `README.md`, agents, commands, skills, hooks, and
settings stay, and so does everything that Maestro has learned about your product. A backup is in
`.workspace/local/apply-backups/`. To change to another template, run that template's `apply-to.py` with
`--switch-variant`.

### Update it later

With a copy of the Maestro repository on your machine: `git pull` there, then `python3 maestro/update.py <your project>`. Or in
your project, on any machine:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update
```

`.workspace/install.json` records the template, the version, and the source. Keep it in Git.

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
the end of `AGENTS.md`, below the last line: they stay.
