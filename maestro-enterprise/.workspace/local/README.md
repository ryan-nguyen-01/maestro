# Local State

What belongs to this machine and this conversation only. Git ignores everything here except this file, so teammates do not
overwrite each other.

- `workflow-state.yaml`: active task, mode, state, and local approvals. **Authoritative** for the position in the workflow.
- `session-handoff.yaml`: where the last conversation stopped, for the next one in Claude Code or Codex (R-027). A pointer:
  when it disagrees with `workflow-state.yaml`, the state wins. `.workspace/framework/scripts/session-handoff.py` writes it.
- `agent-activity.yaml`: what the agents are doing now.
- `active-context.yaml`: current session, subtask, checkpoint, and verification owner.
- `sessions/`: notes of one conversation. Before a long conversation ends, its facts, answers, progress, and next action
  go into the task's memory; never leave a decision or finished work only here.
- `cache/generated.json`: SHA-256 of what the generators wrote last, so that a file you edited by hand is reported, not
  overwritten.
- `cache/`, `locks/`, `reports/`, `apply-backups/`: generated data, and the backups that an update makes.

Facts that the team shares belong in `.workspace/knowledge/`, and evidence of work in `.workspace/work/`.
