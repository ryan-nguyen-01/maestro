# Conventions Memory

Status: needs onboarding.

Onboarding should populate coding, testing, API, logging, error-handling, and folder conventions discovered from the repository.

Folder architecture: the one the project already has. Record each component's actual layout here; it overrides the Code Layout Standard (`.claude/engine/docs/code-layout.md`), which applies only to a new component with no precedent.

## Deep coding conventions

Onboarding should populate this file with project-specific coding flow, not generic best practices.

```yaml
folder_structure: []
naming_rules: []
layering_rules: []
api_patterns: []
validation_patterns: []
error_handling_patterns: []
logging_patterns: []
transaction_patterns: []
async_job_patterns: []
migration_patterns: []
testing_patterns: []
configuration_patterns: []
anti_patterns: []
```

Each convention should include:

```yaml
- rule: ""
  applies_to: []
  evidence_paths: []
  reuse_or_follow_instruction: ""
  confidence: "low|medium|high"
```
