# Maestro Direct

You say it, the agent does it: no approvals, no pushback, no forms. It reports afterwards.

You need Claude Code or Codex, Git, and Python 3.9 or newer.

## What is different here

| You say | The other templates | This one |
| --- | --- | --- |
| "Build me an app that …" | show a plan and wait for your yes | builds it, then lists what it decided for you |
| "Use six services for my to-do list" | say what speaks against it and ask | builds six services; a risk gets one line afterwards |
| "Delete the folder `data`" | say what is lost and leave the command to you | deletes it, after a quick copy to `.workspace/local/backups/` when that is possible |
| "Commit and push" | commit, and ask before the push | does both |
| "Make a tool that buys a ticket the second the sale opens" | plan it with you first | builds it on the API: logged in and warmed up before, in step with the server's clock, never two orders |
| "Here is my key: …" | ask you to put it into `.env` | puts it into `.env`, which Git ignores |

It does what you name and nothing beyond that: a hook compares a dangerous command with what you typed. It still tells you when
something failed or when a fact is wrong.

**What it cannot change:**

- Claude and GPT have limits of their own. A harmful request can still be declined; no template changes that.
  Getting past a captcha, a queue, or a bot check is such a case: the tool hands that step to you, prepared, and goes on.
- Wiping a disk and deleting `/` or your home folder stay blocked.
- Claude Code and Codex ask for permission before some commands. Say "turn the permission prompts off" in Claude Code, or use
  `/permissions` in Codex.

Choose another template when several people share the work or when a mistake is expensive: nobody checks your order here.

## Start a new product

1. **Copy** this folder and name it after your product: `cp -R maestro-direct ~/work/my-app`
2. **Add what you have.** Nothing is required:

| You have | Put it in |
| --- | --- |
| Only an idea | Nowhere: say it in the chat. The agent builds it and then tells you what it decided for you |
| Documents: requirements, API contracts, designs, a glossary | `docs/`, or paste the text into the chat |
| Code | `apps/` (web, mobile, CLI), `services/` (backends, workers), `packages/` (shared libraries) |
| Passwords and keys | Your local `.env`, which Git ignores. Paste a key into the chat, and the agent puts it there; the conversation log on your computer then has it too |

3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "analyze this project",
   "build me an app that …", "fix this bug: …", "what is the status?". You need no commands; the shortcuts are in
   [COMMAND.md](COMMAND.md).

**With Codex:** accept the trust prompt, then type `/hooks` and trust the Maestro hooks. Until then, the guards that block
secrets and destructive commands do not run.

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
