# Feedback Inbox

Raw feedback about work the AI got wrong or left out. Memory Update triages it (see `README.md`).

## Entry Template

```yaml
- id: FB-0001
  created_at: YYYY-MM-DD
  task_id: TASK-unknown
  phase: analysis|implementation|verification|qc|memory
  area: backend|frontend|infra|docs|workflow
  issue_type: wrong-solution|missing-case|scope-violation|hallucination|quality-gap|coding-error|regression|verification-miss|other
  summary: "The feedback in one line"
  expected: "What should have happened"
  actual: "What the AI did"
  impact: low|medium|high
  source_artifact: ".workspace/work/tasks/<task-id>/..."
  canonical_bug: ".workspace/work/bugs/<severity>/<bug-id>.yaml"
  evidence: "file/line/command output"
  root_cause: "Why it happened"
  suggested_fix: "How to avoid it next time"
  prevention_rule: "One short rule agents apply from now on"
  regression_check: "The check, test, or manual step that shows it did not come back"
  recurrence_key: "service|stack|symptom|root-cause"
  status: queued|promoted|closed
```

## Entries
