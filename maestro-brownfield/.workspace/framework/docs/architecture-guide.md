# Architecture Guide

Why Maestro is built the way it is. The binding text is [workflow.md](../workflow.md) and the
[rules](../rules/README.md); the diagrams are in [visual-flow.md](visual-flow.md).

## Design decisions

| Decision | Reason |
| --- | --- |
| One entry point, the coordinator; agents do not call each other freely | every request gets the same classification, gates, and record |
| The process is sized by risk: direct, assisted, governed | a typo needs no plan, a migration does |
| Product knowledge is stored, not rediscovered | a new conversation starts from an index instead of a scan of the repository |
| One coder per component, with a list of paths it may write | a change in one component cannot leak into another; a hook enforces the list |
| A state changes only when its artifact exists | a task can be resumed, reviewed, and audited from files alone |
| Verification and QC are separate agents | whoever writes the code does not declare it done |
| Approval gates | the user decides what cannot be undone and what widens the scope |
| Maestro's definitions and your product's state are separate files | an upgrade replaces the first and leaves the second alone |

## Layers

| Layer | Who | Where |
| --- | --- | --- |
| Request | you, in your own words or with a command | `.claude/commands/` |
| Routing | `coordinator`, `workflow-policy` | `.workspace/local/workflow-state.yaml` |
| Knowledge | `onboarding`, `agent-factory`, `memory-update` | `.workspace/knowledge/`, `.workspace/registry/`, `.workspace/memory/` |
| Delivery | `task-analysis`, `solution-architect`, `coder-leader`, the coders | the product folders, `.workspace/work/tasks/` |
| Proof | `dev-verification`, `qc-handoff`, `qc-runner`, `bug-router` | `.workspace/work/tasks/`, `.workspace/work/bugs/` |

What each agent owns and writes: [agent-catalog.md](agent-catalog.md).

## How knowledge moves

1. Onboarding scans the registered product folders and the reference documents in `intake/`. It writes facts with their
   source and their confidence.
2. Task Analysis opens `.workspace/knowledge/index.yaml` first, then only the files that the task needs.
3. Coder Leader picks the coders from `.workspace/registry/agents.yaml`. Each coder reads the knowledge file of its component.
4. Memory Update writes back what the task changed. Feedback goes from `inbox.md` to a pattern, an anti-pattern, or a
   project convention ([R-030](../rules/30-learning-loop-rules.md)).
5. At the start of a session the coordinator checks whether the knowledge is older than the code, and says so
   ([R-001](../rules/01-project-brain-rules.md)).

## Two gates between code and done

- **Code Done** ([R-007](../rules/07-dev-verification-rules.md)): a score of at least 80%, every critical check passed, no
  known blocker, scope respected, test policy followed.
- **QC Done** ([R-008](../rules/08-qc-rules.md)): every planned test case has a recorded result, and no blocker is open. An autopilot run goes further: no open bug at all ([R-019](../rules/19-autonomous-delivery-rules.md)).

A blocker stops QC at once and goes back to the coders. Any other bug is recorded, and QC goes on
([R-009](../rules/09-bug-routing-rules.md)).

## Safety

- Secrets never enter an artifact, a prompt, or a log ([R-013](../rules/13-security-secret-rules.md)).
- Three hooks enforce the limits whatever an agent decides ([R-017](../rules/17-hook-enforcement-rules.md)): `scope-guard`
  blocks writes outside the approved scope, `secret-guard` blocks keys and passwords, `destructive-guard` blocks commands
  that cannot be undone.
- Security-sensitive tasks get critical checks, and a coder does not change authentication without its leader's approval.
- `python3 .workspace/framework/scripts/selftest.py` shows at any time that the guards work.
