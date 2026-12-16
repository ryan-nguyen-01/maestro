---
description: "maestro /playtest — Prove "it works, it is clear, and it is fun" with evidence. The playtest gate is the GDLC equivalent of an eval gate:..."
argument-hint: "[request or args]"
---

You are running the maestro `/playtest` workflow command inside Codex.

Follow `.codex/AGENTS.md` (or `AGENTS.md`) routing and the framework rules. Route every
request through the coordinator model; do not bypass approval gates, security/secret rules,
or the task-analysis source-edit gate. If the maestro framework files
(`.workspace/framework/`, `.workspace/registry/`, `.workspace/knowledge/`, `.workspace/work/`, `.workspace/local/`, `.claude/commands/playtest.md`) are present, defer to them as the
authoritative contract — this prompt is a portable mirror.

User input for this command: $ARGUMENTS

---
## Command contract (mirrored from .claude/commands/playtest.md)

# /playtest

## Purpose

Prove "it works, it is clear, and it is fun" with evidence. The playtest gate is the GDLC equivalent of
an eval gate: a milestone is not done because it compiles; it is done when its playtest plan's
thresholds are met (methodology: playtest-driven-game-dev, standard GS-12).

## Responsible agent

qc-runner (executes); playtest-analyst designs plans and analyses; game-director recommends the gate
decision; the user decides.

## Subcommands

```text
/playtest plan <milestone>   Write playtests/plans/<milestone>.yaml (playtest-plan.template.yaml): the
                             question, build, participants/bots, tasks, metrics, thresholds — BEFORE playing.
/playtest run [milestone]    Execute: headless smoke (boot → play → end state), seeded bot soak (N runs),
                             perf capture in the heaviest scene, python3 .workspace/framework/scripts/asset-check.py, human
                             session protocol if planned. Evidence → .workspace/observability/playtests/<run-id>/.
/playtest report             playtests/reports/<milestone>.yaml (playtest-report.template.yaml): metrics vs
                             thresholds, findings ranked severity x frequency, pass/pivot/kill input.
/playtest status             Latest run per milestone, thresholds, open blockers.
```

## Behavior

```text
1. Thresholds are set in the plan and never changed after seeing results (R-019-QC4).
2. Crash, softlock, progress blocker, save corruption = BLOCKER → bug-router.
3. Solo projects: the user's own sessions + bots are valid but labelled as such; never invent players.
4. Telemetry is opt-in and contains no PII (R-013).
5. Gate milestones (fun / slice / ship): after the report, game-director writes the gate review and the
   user records the decision (R-011 approval).
```

## Required rules

```text
00-core-rules.md
08-qc-rules.md
19-autonomous-delivery-rules.md
24-purpose-chain-rules.md
```

## Output format

```text
🎮 Playtest: <milestone> build <id> — smoke ✓/✗ | bots <passed>/<n> | fps p95 <v> (target <t>)
📊 Metrics: <metric>=<value> (threshold <t>) …
🐞 Findings: blockers <n> | feel/balance/clarity <n>
🧭 Gate input: pass | pivot | kill (game-director) — awaiting your decision
```
