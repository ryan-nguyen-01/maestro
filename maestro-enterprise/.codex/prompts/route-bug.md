---
description: "maestro /route-bug — Create or route blocker/non-blocker defects."
argument-hint: "[request or args]"
---

You are running the maestro `/route-bug` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/route-bug.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/route-bug.md)

# /route-bug

## Purpose

Create or route blocker/non-blocker defects.

## Responsible agent

bug-router

## Required rules

```text
00-core-rules.md
09-bug-routing-rules.md
11-approval-gates.md
12-artifact-contracts.md
13-security-secret-rules.md
```

## Workflow

```text
1. Classify defect as blocker or non-blocker.
2. Write the canonical bug artifact:
   - blocker: .workspace/work/bugs/blockers/<bug-id>.yaml
   - non-blocker: .workspace/work/bugs/non-blockers/<bug-id>.yaml
3. Update .workspace/work/tasks/<task-id>/bugs.yaml as the task-local bug index.
   The task index must reference bug_id, severity, status, canonical_path, and retest_scope.
   Do not store the only bug detail copy in the task folder.
4. For blocker, stop QC and route to Coder Leader.
5. For non-blocker, allow QC to continue and create parallel fix task if needed.
```

## Stop conditions

```text
Severity ambiguous and may block main flow
Missing reproduction steps
Missing expected or actual result
Sensitive evidence needs redaction
```
