# R-012: Artifact Contracts

## Applies to

All workflow agents and commands.

## Required task folder

Governed implementation tasks use the full folder below. Assisted tasks require only task.yaml,
progress.yaml, verification.yaml, and continuation memory when needed. Direct tasks may omit it.

```text
.workspace/work/tasks/<task_id>/
  task-input.md
  task.yaml
  task-updates.yaml
  task-analysis.yaml
  architecture-review.yaml       (when architecture_review.required is true)
  implementation-plan.yaml
  service-assignments.yaml
  coder-results.yaml
  dev-verification.yaml
  qc-handoff.md
  qc-test-results.yaml
  qc-delivery-report.md
  bugs.yaml
  memory-updates.yaml
  reviews/<gate>-<seq>.yaml      (craft review per gate: architecture, design, code — R-029-05)
  retro.md                       (on DONE / cancel / hard-stop / rework — R-030-03)
```

Framework maintenance may use lightweight evidence instead of the full task folder when all of these are true:

```text
target_scope: framework
task_size: trivial
no approval-gate, security, state-machine, generated-coder scope, service contract, or destructive-command impact
no governed product-component source is modified
```

Lightweight evidence must still include:

```text
changed files
verification command or reason no command applies
cross-tool entrypoint updates when the user-facing contract changed
```

## Required state artifacts

```text
Model routing/response UI: `.workspace/config/model-routing.yaml` and `.workspace/config/response-ui.yaml`
Local status/activity: `.workspace/local/workflow-state.yaml` and `.workspace/local/agent-activity.yaml`
On task creation: task.yaml manifest and task folder, id per Naming rules below. Its state field is the only
  record of whether the task is open: keep no list of open or finished ids in a shared file, where two
  people's branches would conflict
On every state/artifact change: append task-updates.yaml
Before governed product coding: task-analysis.yaml plus context_plan and any configured approval
Before assisted product coding: task.yaml with bounded scope and verification owner
Before direct product coding: execution-mode classification and explicit verification ownership
Before planning high-impact changes: architecture-review.yaml with decision approved
Before assigning coders in standard pipeline: implementation-plan.yaml and service-assignments.yaml
Before assigning coders in product-component fast-track: lightweight service-assignments.yaml with assignment_note, allowed_write_paths, critical_checks, and context_pack
Before Dev Verification in standard pipeline: coder-results.yaml with coder_outputs[] consolidated by Coder Leader
Before Code Done in standard pipeline: dev-verification.yaml with DEV_DONE result
Before QC in standard pipeline: qc-handoff.md
Before QC_DONE in standard pipeline: qc-test-results.yaml with zero open blockers
Before user delivery in standard pipeline: qc-delivery-report.md
Before routing a defect: canonical .workspace/work/bugs/<severity>/<bug-id>.yaml plus .workspace/work/tasks/<task-id>/bugs.yaml index entry
Before DONE: memory-updates.yaml when durable facts changed
Before splitting a long conversation: .workspace/memory/tasks/<task-id>/handoff.md plus a checkpoint artifact
When verification is user-owned or shared: verification.yaml must list pending user checks and inaccessible evidence
```

## Consistency validator

Run Workflow Policy before trusting a migrated workspace, resuming a task after manual edits, or validating a shared artifact-only snapshot:

```text
/policy-check snapshot --root .
/policy-check snapshot --root <snapshot-root>
```

The validator is agent-native and must not require Python, Node, jq, shell scripts, or any local runtime. It is allowed to pass with `services_available: false`; this means that the component folders are absent or empty and the check used recorded artifacts only. Missing `services/` is not itself a defect for shared evidence snapshots.

The validator must fail on:

```text
workflow-state current_state or active_task_id drift from recorded task artifacts
DEV_DONE or later without dev-verification.yaml result/verdict DEV_DONE
QC_DONE/PASS with blocked, pending, not_run, or failed required checks
QC_DONE/PASS while notes still require manual or retest evidence
task.yaml artifact manifest entries that disagree with files in the task folder
agent-registry status that conflicts with active/approved coder entries
```

## Naming rules

```text
Task id: TASK-YYYYMMDD-NNN-slug
Task folder: .workspace/work/tasks/<task_id>/
Epic id: EPIC-YYYYMMDD-NNN-slug
Subtask id: ST-NNN-slug
Design id: <PROJECT>-DESIGN-NNN
Decision id: <PROJECT>-ADR-NNN
Bug id: BUG-YYYYMMDD-NNN-slug
Generated coder: coder-<service-slug>.agent.md
Component knowledge: .workspace/knowledge/components/<component-id>.yaml
```

Task IDs must be assigned by Coordinator before Task Analysis writes task-analysis.yaml.
The `NNN` sequence is per day and should use the next unused number under `.workspace/work/tasks/`. Two people on
two branches may pick the same number: the slug keeps their tasks apart.
Do not create task artifacts outside the task folder.
Do not mirror QC handoff outside the task folder; the canonical Dev-to-QC artifact is `.workspace/work/tasks/<task_id>/qc-handoff.md`.
Do not store the only copy of a defect inside `.workspace/work/tasks/<task_id>/bugs.yaml`; it is an index that must point to the canonical `.workspace/work/bugs/.../<bug-id>.yaml` artifact.

## Violation handling

Stop transition and create or repair the missing artifact through the responsible agent.
