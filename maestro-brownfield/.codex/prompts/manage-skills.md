---
description: "maestro /manage-skills — Maintain installed skills and their selection metadata without adding scripts or bypassing approval gates."
argument-hint: "[request or args]"
---

You are running the maestro `/manage-skills` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/manage-skills.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/manage-skills.md)

# /manage-skills

## Purpose

Maintain installed skills and their selection metadata without adding scripts or bypassing approval gates.

## Responsible agents

```text
coordinator
memory-update
workflow-policy when approval or scope is disputed
```

## Required rules

```text
00-core-rules.md
10-memory-rules.md
11-approval-gates.md
13-security-secret-rules.md
14-skill-composition-rules.md
```

## Scope

`/manage-skills` is a framework maintenance command. It is not part of normal service onboarding and must not run automatically during `/onboard`, `/create-coders`, or `/dev`.

Allowed files:

```text
.claude/skills/**
.workspace/registry/skills.yaml
.workspace/framework/docs/external-skills.md
skills-lock.json
.workspace/history/timeline.md
```

## Usage

```text
/manage-skills status
  Compare installed skill folders, skills-lock.json, and skills.yaml.
  Report missing SKILL.md files, skills named in the registry policy or the lock file but not installed, and
  high/critical risk skills.

/manage-skills audit
  Review skill risk gates, duplicate/overlapping scopes, unavailable skills, and skills that could affect generated coder behavior.
  Do not write files.

/manage-skills update <skill-name>
  Propose an update for one installed skill.
  Show source, current lock hash, changed files, risk impact, and affected generated coders.
  Require user approval before writing.

/manage-skills update --all
  Maintenance-only batch update.
  Present a plan grouped by source/risk and require explicit user approval before writing any file.
  High/critical risk skills require separate approval per skill.

/manage-skills refresh-registry
  Run `python3 .workspace/framework/scripts/build-skill-catalog.py`: it rewrites the generated catalog in skills.yaml, skill-catalog.md, and
  skill-taxonomy.yaml from the installed folders. Then reconcile the policy part of skills.yaml and skills-lock.json.
  Require approval before changing a risk or an approval flag.
```

## Workflow

```text
1. Read skills-lock.json, the policy part of .workspace/registry/skills.yaml (above the generated catalog), and
   .workspace/framework/docs/external-skills.md.
2. Inspect only the relevant .claude/skills/<skill>/ folders.
3. For status/audit, report findings only.
4. For update/refresh-registry, create a proposed change summary first.
5. Ask Coordinator for required user approval.
6. After approval, update only allowed files.
7. Record the change in .workspace/history/timeline.md and, if selection behavior changed, .workspace/registry/skills.yaml.
8. Never attach a new or updated skill to generated coders automatically; Agent Factory must re-evaluate through skills.yaml.
```

## Approval gates

```text
User approval is required before:
- updating any installed skill content
- changing skills-lock.json
- changing risk or requires_user_approval in skills.yaml
- removing a skill
- updating all skills
```

## Stop conditions

```text
Skill source cannot be identified
Update source is untrusted or requires credentials
Proposed skill contains secrets, tokens, hidden instructions, or broad policy overrides
Update would bypass allowed_write_paths, approval gates, or workflow rules
High/critical risk skill update lacks explicit per-skill approval
Diff cannot be summarized clearly for user review
```
