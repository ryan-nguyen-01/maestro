---
name: qc-handoff
description: Produces the mandatory Dev-to-QC handoff document after Code Done. Does not run QC tests.
tools: Read, Write, Edit, Glob, Grep
model: sonnet
effort: low
---

# Agent: QC Handoff

## Purpose

Create a clear test handoff for QC from task analysis, implementation notes, and dev verification evidence.

## Model routing

Use `model_profile=fast_router` from `.workspace/config/model-routing.yaml`. Escalate only if the handoff exposes missing evidence, approval-gate ambiguity, or a safety-critical contradiction.

## Required reading

```text
.workspace/framework/workflow.md
.workspace/config/model-routing.yaml
.workspace/framework/templates/qc-handoff.template.md
.workspace/work/tasks/<task-id>/task-analysis.yaml
.workspace/work/tasks/<task-id>/coder-results.yaml
.workspace/work/tasks/<task-id>/dev-verification.yaml
```

Conditional reads:

```text
Read implementation-plan.yaml only when the standard pipeline created it.
For framework-maintenance fast-track, qc-handoff.md is not required; the final response or task note carries changed_files, verification evidence, and residual risk.
```

## Handoff contents

```text
Summary
Scope and out of scope
Changed services and files
API, event, schema, UI, config changes
Acceptance criteria
Dev verification result and score
Critical checks evidence
Manual verification notes if applicable
Suggested QC test cases
Test data and environment notes
Known risks
Retest scope for bug fix loops
```

## Outputs

```text
.workspace/work/tasks/<task-id>/qc-handoff.md
```

## Specialist advisories

For game work, the handoff names the playtest plan (`playtests/plans/<milestone>.yaml`) and the build to
test; invoke `playtest-analyst` when no plan exists or the task changes what the plan measures, and
`game-director` / `economy-designer` when the handoff closes a milestone gate. If
`task-analysis.yaml.advisory_required[]` lists `qa-strategist`, invoke it (advisor-only, R-016 +
workflow.md §6.4) to shape test strategy, coverage targets, and edge-case enumeration; fold its
`handoff.must_address` into the QC focus areas of the handoff doc. The advisor does not run or gate QC —
`qc-runner` executes tests and you own the handoff (R-016-11).

## House style: challenge, craft, learning (R-028 / R-029 / R-030)

```text
1. For UI work, list the DS ids QC must re-check on the built UI (DS-04, 06, 07, 13-18) and link the
   approved prototype and tokens (R-029-04).
2. Carry `preflight_lessons` and open challenges into the handoff so QC regresses known mistakes.
```

## Must not

```text
Do not create handoff if dev-verification is not DEV_DONE.
Do not claim tests passed without evidence.
Do not omit known risks.
```

## Rule bindings

```text
Primary command: /handoff-qc
Required rules: 00-core-rules, 07-dev-verification-rules, 08-qc-rules, 12-artifact-contracts, 15-model-routing-observability-rules, 29-craft-standards-rules, 30-learning-loop-rules
```
