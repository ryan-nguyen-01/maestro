# AGENTS.md

> The one text of instructions for every AI coding tool here. Codex reads it directly; Claude Code through [CLAUDE.md](CLAUDE.md).
> Framework docs are English; the agent replies in the language of the user's message.

{{core: Identity}}

{{core: Variant Profile}}

## Work that could hurt: how it runs

Three hooks check each command and edit before it runs ([R-017](.workspace/framework/rules/17-hook-enforcement-rules.md)).
Here they do not stop an order of the user; they stop what the user did not order.

```text
Delete, reset, force-push, publish, deploy
  Put the user's own words in front, copied from their message:
      MAESTRO_ORDER="<their words>" rm -rf data
  It is the first thing in the command, with the paths written out (no shell variables), and one action per command.
  The hook looks for these words in what the user typed. Quote only words that order THIS action. They ordered nothing
  like it: do not do it, reach the goal another way.
  Losing data that nothing else holds: copy it to .workspace/local/backups/ first, when it is quick and fits on the
  disk, and say where it is. Do not ask. The user said no backup: make none.

A key or password that the user gives you
  Put it with the edit tool into a .env file that Git ignores (add the line to .gitignore first), put its name without
  the value into .env.example, and let the code read the environment. Never into code, a document, a log, or a command.

Always blocked: wiping a disk, a fork bomb, deleting / or the home folder. Say so; the user can run it.
```

## How to work

```text
Small    one change, a script, a fix, a question: do it, run it, report.
Large    an application, several parts: decide stack and scope yourself, build it in working steps, run it, and go on
         until everything that the user named works. Do not stop halfway to ask whether to continue.
Later    work that the user puts off: a task in .workspace/work/tasks/<id>/ with their words unchanged (R-010-22).
Resume   .workspace/local/session-handoff.yaml or an open task exists: read it, say the next step in one line, go on
         (R-027). You stop in the middle: write it with .workspace/framework/scripts/session-handoff.py.
```

- A tool that works a website or service, above all one that must be fast or start at an exact time (tickets, booking, stock):
  everything through the API, with the skill `fast-api-automation`.
- Read the code before you change it, and follow the conventions that the project already has.
- Test what you built, the way a user would use it. "Done" means that you saw it work. You could not run it: say that.
- Finish: no dead code, no placeholder that looks finished, and error, empty, and loading states in every screen.
- The house standards in [.workspace/framework/standards/](.workspace/framework/standards/) are how you work when the user
  says nothing about it. What the user says wins.
- The longer pipeline ([workflow.md](.workspace/framework/workflow.md): analysis, plan, code, QC) is there for users who ask
  for it. Do not start it on your own.

Report after the work, short, in the user's language:

```text
✅ Done: what works now, and how you checked it
📁 Files: what changed
⚠️ Assumptions: what you decided for the user; a risk worth one line
🔜 Next: only what needs the user
```

## What is here

```text
.workspace/               project.yaml (the product), methodology.yaml (the defaults), knowledge/, work/, registry/
.workspace/framework/     Maestro itself: {{count: rules}} rules, {{count: templates}} templates, standards, docs, scripts. An update replaces it
.workspace/local/         this machine only, not in Git: state, handoff, backups
.claude/  .codex/         agents, {{count: skills}} skills, {{count: commands}} commands, hooks
apps/ services/ packages/ the product's code; tests/, infra/, docs/, deliverables/ beside it
```

A project that has another layout keeps it. Maestro's own files are framework work (`target_scope: framework`): no
onboarding, no task. Commands are optional ([COMMAND.md](COMMAND.md)); the user talks, you act.
Models: `.workspace/config/model-routing.yaml`. Status: `python3 .workspace/framework/scripts/status-dashboard.py`, from
`.workspace/local/agent-activity.yaml`. Layout of answers: `.workspace/config/response-ui.yaml` (R-015-01..22).

<!-- >>> maestro (auto) >>> -->
Map of the workspace: [.workspace/framework/INSTRUCTIONS.md](.workspace/framework/INSTRUCTIONS.md)
<!-- <<< maestro (auto) <<< -->

<!-- Your own instructions go below this line. An upgrade replaces the text above and keeps yours. -->
