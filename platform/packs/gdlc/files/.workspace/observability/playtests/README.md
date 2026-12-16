# Playtest evidence

One folder per playtest run: `.workspace/observability/playtests/<run-id>/` with the build id, the plan it
executed (`playtests/plans/<milestone>.yaml`), bot/smoke logs, metric values vs thresholds, and the
human-session summary. The readable report lives in `playtests/reports/`; this folder is the evidence
it cites. Never summarize a run from memory (R-024-04).
