# Confirmed Patterns

Patterns that feedback has confirmed and that are worth reusing.

## Template

```yaml
- id: P-0001
  title: "Pattern title"
  applies_to: [analysis, implementation, verification, qc, memory]
  rule: "What to do, in one line"
  guardrail_check: "The check, test, or manual step that shows the pattern was applied"
  source_feedback: [FB-0001]
  source_bug: ".workspace/work/bugs/<severity>/<bug-id>.yaml"
  source_artifact: ".workspace/work/tasks/<task-id>/..."
  confidence: high|medium
  updated_at: YYYY-MM-DD
```

## Entries
