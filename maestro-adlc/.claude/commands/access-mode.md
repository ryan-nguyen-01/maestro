---
description: "Switch the tool-permission posture (full / guarded); never changes workflow gates or hooks (R-011-14)"
argument-hint: "[full|guarded|status]"
---

# /access-mode

## Purpose

Switch the **harness tool-execution permission posture** (`access_mode`) — whether ordinary tool
calls (terminal commands, file reads/edits) prompt for permission each time.

`access_mode` is ONLY about per-tool permission prompts. It does **not** change the workflow: every
R-011 approval gate still asks, and the scope/secret/destructive hooks still block (R-011-14).

## Responsible agent

coordinator

## Usage

```text
/access-mode status    Report current access_mode + the fullaccess allowlist state
/access-mode full      fullaccess — run terminal + read/edit files without a per-call permission prompt
/access-mode guarded   guarded (default) — remove the fullaccess allowlist; tools prompt as normal
```

fullaccess uses a permission **allowlist** (`permissions.allow`), NOT `bypassPermissions` /
`--dangerously-skip-permissions`: it names each tool and keeps the hooks active. It is the user's own
choice, so it goes to `.claude/settings.local.json`, which stays out of Git.

In Codex this command changes nothing: the user picks the same posture there with `/permissions`.

## Behavior

```text
1. Run: python3 .workspace/framework/scripts/access-mode.py --status | --set full | --set guarded
2. The script writes:
   - .claude/settings.local.json  permissions.allow  (Bash + file tools for full, removed for guarded)
   - .workspace/local/workflow-state.yaml  access_mode  (for /progress visibility)
   It also takes an allowlist that an earlier version left in the shared .claude/settings.json out of there.
3. Claude Code reads the change in the running session; if it still asks, start a new session.
4. Tell the user what changed and how to switch back (/access-mode guarded).
```

## What fullaccess does NOT change

```text
- Workflow approval gates (R-011): create coders, Task Analysis -> Coder Leader, skip QC,
  downgrade blocker, expand scope, workflow policy/state-machine changes — the agent still ASKS for each.
- scope-guard / secret-guard / destructive-guard hooks — still block (R-006, R-013, R-011-07).
- Production deployment and irreversible data actions — still require explicit user approval.
```

## Must not

```text
Do not treat fullaccess as permission to bypass workflow gates, hooks, or destructive/production approval.
Do not switch access_mode without explicit user intent (R-011-14).
```

## Required rules

```text
00-core-rules.md
11-approval-gates.md
13-security-secret-rules.md
```
