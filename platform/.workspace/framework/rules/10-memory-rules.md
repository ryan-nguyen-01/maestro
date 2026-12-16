# R-010: Memory Rules

## Applies to

Memory Update, Coordinator, Onboarding, Coder Leader, QC Runner, Bug Router.

## Rules

```text
R-010-01: Update memory after DONE or meaningful workflow changes.
R-010-02: Update service memory after API, event, schema, dependency, or service responsibility changes.
R-010-03: Update bug pattern memory after reusable bug root causes.
R-010-04: Update test policy memory after user decisions or onboarding evidence changes.
R-010-05: Update agent registry memory after coder scope changes.
R-010-06: Memory entries must cite source artifact when possible.
R-010-07: Memory entries must include confidence when inferred.
R-010-08: Do not store secrets, passwords, raw tokens, long logs, or temporary noise.
R-010-09: Actionable user feedback must be recorded in .workspace/memory/project/feedback/inbox.md.
R-010-10: Durable or recurring feedback must be promoted to .workspace/memory/project/feedback/patterns.md or .workspace/memory/project/feedback/anti-patterns.md.
R-010-11: Every memory update must refresh .workspace/knowledge/index.yaml or explicitly record why the index did not change.
R-010-12: Agents must read .workspace/knowledge/index.yaml before opening multiple memory files.
R-010-13: Coding-error feedback must include `root_cause`, `prevention_rule`, `regression_check`, and `recurrence_key` before promotion.
R-010-14: Bugs with `prevention.promote_to_feedback: true` must create or update feedback inbox/pattern/anti-pattern entries during `/sync-memory`.
R-010-15: Memory Update must avoid storing raw logs; summarize evidence and cite source artifacts or canonical bug files.
R-010-16: Conversation transcripts are not durable memory. Before a long conversation is split, write a task checkpoint and continuation handoff.
R-010-17: Every resolved question must keep a stable id, answer, source, status, and promotion target when it becomes a durable decision.
R-010-18: A continuation handoff must record completed work, decisions, pending work, constraints, next action, references, and do_not_reopen items.
R-010-19: A new conversation resumes from task.yaml, handoff.md, the referenced checkpoint, and bounded references. It must not require replaying the full previous chat.
R-010-20: Accepted decisions and resolved questions must not be asked again unless new contradictory evidence appears or the user requests reconsideration.
R-010-21: Retros, the promotion ladder (inbox -> pattern -> PC-n convention -> standard proposal), prevention-over-resolution, and quality signals follow R-030 (learning loop).
R-010-22: Work that the user puts off for later, or leaves to a teammate, gets a task of its own at once: state NEW, with the user's words copied unchanged into its task-input.md. Do not summarize them: a summary drops conditions. Whoever goes on, in either tool, finds it among the open tasks.
```

## Required artifact

```text
.workspace/work/tasks/<task-id>/memory-updates.yaml
```

## Violation handling

Reject memory update and redact sensitive/noisy content before writing.
