# Anti-Patterns

Mistakes that feedback has shown to repeat and that must be avoided.

## Template

```yaml
- id: AP-0001
  title: "Anti-pattern title"
  recurrence_key: "service|stack|symptom|root-cause"
  applies_to: [analysis, implementation, verification, qc, memory]
  avoid: "What not to do"
  replacement: "What to do instead"
  prevention_rule: "One short rule agents must apply"
  regression_check: "The check, test, or manual step that shows it did not come back"
  source_feedback: [FB-0001]
  source_bug: ".workspace/work/bugs/<severity>/<bug-id>.yaml"
  source_artifact: ".workspace/work/tasks/<task-id>/..."
  confidence: high|medium
  updated_at: YYYY-MM-DD
```

## Entries
