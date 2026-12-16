# R-007: Dev Verification Rules

## Applies to

Dev Verification, Coder Leader, Coordinator, QC Handoff.

## Rules

```text
R-007-18: CHANGE-INTEGRITY critical check (R-026): reject Code Done when a logic change left dead code (unused imports/vars/branches/helpers), orphan references to removed/renamed symbols, un-updated callers, or an old code path still reachable beside the new one. Require the coder's grep-for-old-refs (zero) + build/lint evidence.
R-007-19: CRAFT-REVIEW critical check (R-029-05): in governed/autonomous work, reject Code Done when the code review record (reviews/code-<seq>.yaml) is missing, was not done in a fresh context, or has an open/unjustified MUST finding. Direct/assisted work checks the self-check note instead.
R-007-01: Code Done requires dev verification score >= 80%.
R-007-02: Code Done requires all critical checks to pass.
R-007-03: Code Done requires zero known blockers.
R-007-04: Code Done requires scope compliance.
R-007-05: Code Done requires test policy compliance.
R-007-06: If unit tests are required, test evidence must be recorded.
R-007-07: If unit tests are not required, manual verification evidence must be recorded.
R-007-08: Critical check failure overrides a score >= 80%.
R-007-09: In the standard product-component pipeline, Dev Verification must write dev-verification.yaml.
R-007-10: Dev Verification must not create missing tests when policy forbids tests.
R-007-11: Dev Verification is the output-readiness gate and must not replace Coder Leader code-quality/architecture review ownership.
R-007-12: Framework-maintenance fast-track may replace dev-verification.yaml with lightweight verification evidence when R-004-12 and workflow.md §6.2 allow it.
R-007-13: In the standard product-component pipeline, only Dev Verification or Coordinator may advance a task/global workflow to DEV_DONE. Coder Leader and generated coders may write coder-results.yaml, but must not claim Code Done by updating workflow-state.yaml or task.yaml to DEV_DONE.
R-007-14: DEV_DONE or any later state is invalid when dev-verification.yaml is missing or its `result`/`verdict` is not DEV_DONE.
R-007-15: Dev Verification must execute or explicitly mark blocked every regression_check listed by relevant feedback patterns, known error anti-patterns, bugs, or coder-results.
R-007-16: When returning NEEDS_FIX or DEV_BLOCKED for implementation behavior, Dev Verification must record `feedback_loop.new_coding_error_feedback` with root_cause, prevention_rule, and regression_check when evidence permits.
R-007-17: Dev Verification must not return DEV_DONE when `feedback_loop.repeated_error_detected` is true.
```

## Required artifact

```text
.workspace/work/tasks/<task-id>/dev-verification.yaml   (standard pipeline)
```

## Violation handling

Return DEV_BLOCKED or NEEDS_FIX and route back to Coder Leader.

## Boundary with Coder Leader

The authoritative ownership matrix and worked examples live in `.workspace/framework/rules/05-coder-leader-rules.md` → "Boundary with Dev Verification". Dev Verification must read that matrix before flagging a Leader-owned concern.

Quick reference (binary gates only):

```text
Dev Verification owns:
  artifact-exists, scope-compliance, test-evidence, manual-verification,
  critical-checks pass/fail, score computation, secret/PII scan

Dev Verification does NOT own:
  architecture review, layer boundaries, naming, duplicate-helper detection,
  contract-drift judgment, refactoring suggestions
```

If Dev Verification observes a Leader-owned issue that escaped review, return NEEDS_FIX with `missed_by_leader_review: true` in dev-verification.yaml so the audit trail records the gap.
