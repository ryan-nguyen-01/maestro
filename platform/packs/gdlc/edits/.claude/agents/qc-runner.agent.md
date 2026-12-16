<<<<<<< core
9. Write qc-delivery-report.md with link to the collection file, or note that collection generation was skipped.
=======
9. Write qc-delivery-report.md with link to the collection file, or note that collection generation was skipped.
```

## Playtest gate (GDLC, `/playtest`)

```text
Game tasks run the PLAYTEST GATE inside QC, from the plan named in qc-handoff.md:
1. Smoke: boot headless → first playable frame → seeded bot plays to an end state (win/lose/results);
   web builds via Playwright (webapp-testing), engines via their CLI (godot --headless, Unity -batchmode).
2. Soak: N seeded bot runs (plan); any crash, softlock, NaN, or stuck state = BLOCKER (bug-router).
3. Performance: fps/frame-time capture in the heaviest scene on the plan's device profile (GS-11).
4. Provenance: python3 .workspace/framework/scripts/asset-check.py — a failure blocks the ship gate (GS-09).
5. Human sessions (when the plan has them): follow the protocol; record observations, not opinions.
6. Write playtests/reports/<milestone>.yaml + evidence in .workspace/observability/playtests/<run-id>/.
Classify: crash/softlock/progress-blocker/data loss = blocker; feel/balance/clarity findings =
non-blocker with target milestone + owning advisor. Thresholds come from the plan and never move after
results (R-019-QC4). You execute; game-director recommends the gate; the user decides.
>>>>>>> pack
