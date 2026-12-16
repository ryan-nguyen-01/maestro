# Project Feedback

Lessons from work the AI got wrong, left out, or did against a convention, so the same mistake is not made twice.

## Files

- `inbox.md`: raw feedback from the user or the team, as it arrives
- `patterns.md`: confirmed patterns worth reusing
- `anti-patterns.md`: recurring mistakes to avoid
- `standard-proposals.md`: lessons that would apply to any project (R-030-05)

## Workflow

1. Add new feedback to `inbox.md` with its template.
2. When it comes from a bug or a coding error, `root_cause`, `prevention_rule`, `regression_check`, and
   `recurrence_key` are required.
3. `/sync-memory` triages the inbox:
   - a mistake that repeats or will last is promoted to `anti-patterns.md`;
   - a fix that has proved stable is promoted to `patterns.md`.
4. Record `source_artifact` and `confidence` in every memory update.

## Coding error loop

When the user, a manual test, or Dev Verification finds a coding error:

1. Write the canonical defect in `.workspace/work/bugs/blockers/` or `.workspace/work/bugs/non-blockers/`.
2. Link it from `.workspace/work/tasks/<task-id>/bugs.yaml`.
3. Add the raw feedback to `inbox.md` with `issue_type: coding-error|regression|verification-miss`.
4. After the fix and the retest, promote the lasting prevention to `anti-patterns.md` or `patterns.md`.
5. Task Analysis and Coder Leader put the related entries in the context pack, so coders do not repeat the mistake.

## Notes

- No secrets, tokens, or long logs.
- Keep only feedback that will be useful again.
