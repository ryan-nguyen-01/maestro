---
description: "maestro /policy-check — Validate workflow transitions, approval gates, exception requests, and recorded artifact snapshots without requiring ..."
argument-hint: "[request or args]"
---

You are running the maestro `/policy-check` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/policy-check.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/policy-check.md)

# /policy-check

## Purpose

Validate workflow transitions, approval gates, exception requests, and recorded artifact snapshots without requiring external scripts or runtimes.

## Responsible agent

workflow-policy

## Required rules

```text
00-core-rules.md
11-approval-gates.md
12-artifact-contracts.md
13-security-secret-rules.md
```

## Workflow

```text
1. Read current state.
2. Read requested transition or exception.
3. Check required artifacts.
4. Check responsible agent permissions.
5. Check approval gates.
6. For whole-workspace consistency or migration checks, run the Workflow Policy invariant checklist below.
7. For shared artifact-only snapshots, set services_available=false when the component folders are absent and validate recorded artifacts only.
8. Return allow, deny, or needs_user_approval.
```

## Snapshot consistency check

Use this when validating a workspace migrated from an older framework version or a shared `.workspace/local/` evidence snapshot without the component folders.

```text
/policy-check snapshot --root .
/policy-check snapshot --root DATA
/policy-check snapshot --root DATA --write-report
```

The checker is the `workflow-policy` agent itself. It must not require Python, Node, jq, shell scripts, or any other local runtime. It must not treat missing or empty component folders as a project defect. It reports `services_available: false` and validates recorded workflow/artifact evidence only.

Optional deterministic CI/local helper:

```text
python3 .workspace/framework/scripts/architecture-health-check.py --strict
python3 .workspace/framework/scripts/architecture-health-check.py --strict --write-report
```

This helper catches mechanical drift in counts, model routing, response UI, status artifacts, and cross-tool entrypoints. It is a safety net only; it does not replace this command's agent-native policy decision.

It fails when it finds any of these invariants broken:

```text
workflow-state current_state or active_task_id disagrees with recorded task artifacts
Project Knowledge boundary_strategy or component roots disagree with `.workspace/project.yaml` or the component registry when those facts are required
DEV_DONE or later exists without dev-verification.yaml verdict/result DEV_DONE
QC_DONE/PASS exists while required cases are blocked/pending/not_run/failed
QC_DONE/PASS exists while notes still require manual/retest evidence
task.yaml artifact manifest disagrees with files in the task folder
agent-registry top-level status conflicts with active/approved coder entries
product-component task advances to PLANNED/IN_DEV without usable task-analysis.yaml.context_plan
model-routing.yaml is missing when an agent claims a specific model profile
agent-activity.yaml claims exact ETA values without evidence or marks estimates as actual
response-ui.yaml is missing when a tool entrypoint claims configurable response layout
```

## Required reads by check type

```text
transition:
  - .workspace/local/workflow-state.yaml
  - requested transition/actor
  - relevant rule files only

workspace:
  - .workspace/local/workflow-state.yaml
  - .workspace/knowledge/project.yaml
  - .workspace/registry/components.yaml
  - .workspace/registry/agents.yaml
  - .workspace/config/model-routing.yaml
  - .workspace/local/agent-activity.yaml
  - .workspace/config/response-ui.yaml

snapshot:
  - <root>/.workspace/local/workflow-state.yaml
  - <root>/.workspace/knowledge/project.yaml
  - <root>/.workspace/registry/components.yaml
  - <root>/.workspace/registry/agents.yaml
  - <root>/.workspace/config/model-routing.yaml
  - <root>/.workspace/local/agent-activity.yaml
  - <root>/.workspace/config/response-ui.yaml
  - active task folder and workflow-state.parallel_tasks folders

task:
  - .workspace/work/tasks/<task-id>/task.yaml
  - task-updates.yaml
  - task-analysis.yaml
  - artifact files named by task.yaml or required by current state
```

## Report artifact

When the user asks for a saved report, write YAML using:

```text
.workspace/framework/templates/policy-check-report.template.yaml
```

Default report paths:

```text
.workspace/local/reports/policy-check-report.yaml
.workspace/work/tasks/<task-id>/policy-check-report.yaml
```

## Output format

```yaml
policy_decision: "allow|deny|needs_user_approval"
reason: "<reason>"
missing_artifacts: []
required_next_action: "<action>"
policy_check_report: "optional path or inline summary"
```
