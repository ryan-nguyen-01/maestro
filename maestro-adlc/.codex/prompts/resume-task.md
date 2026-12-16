---
description: "maestro /resume-task — Resume a task from its current state without rediscovering context from scratch. Works across adapters: the previous ..."
argument-hint: "[request or args]"
---

You are running the maestro `/resume-task` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/resume-task.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/resume-task.md)

# /resume-task

## Purpose

Resume a task from its current state without rediscovering context from scratch. Works across
adapters: the previous session may have run in a different tool (R-027).

## Responsible agent

coordinator

## Required rules

```text
00-core-rules.md
01-project-brain-rules.md
10-memory-rules.md
11-approval-gates.md
12-artifact-contracts.md
27-session-continuity-rules.md
```

## Workflow

```text
0. Read .workspace/local/session-handoff.yaml (skip if absent) and resolve task_id from it when the
   user did not name one. Reconcile against .workspace/local/workflow-state.yaml — the state file is
   authoritative; correct the handoff and report the correction.
1. Resolve task_id: the one the user named, else active_task_id in workflow-state.yaml, else the open
   tasks: each .workspace/work/tasks/*/task.yaml whose state is not DONE (ask when several are open;
   after a pull they include teammates' tasks). Its folder is .workspace/work/tasks/<task_id>/.
2. Read task.yaml first; if missing, reconstruct only from artifacts in that same folder. Then read
   .workspace/memory/tasks/<task_id>/handoff.md and the checkpoint it names, when they exist (R-010-19):
   keep its decisions, do not reopen what it lists as settled, and start from its next action.
3. Read task-updates.yaml when present for state/artifact history.
4. Determine current state.
5. Check required artifact for the next transition.
6. Route to the next command.
7. If artifacts are missing, route to the responsible command to recreate them.
8. Rewrite .workspace/local/session-handoff.yaml with the current adapter, resolved state,
   next_command, next_owner_agent, and a minimal ordered read_next.
```

## Output format

```yaml
task_id: "<task-id>"
current_state: "<state>"
next_command: "<command>"
missing_artifacts: []
blocked: false
reason: null
previous_adapter: "<claude|codex|other|none>"
read_next: []
```
