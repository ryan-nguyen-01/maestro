<<<<<<< core
Use `model_profile=coding_planner` from `.workspace/config/model-routing.yaml`. Assign generated service coders, `coder-infra`, `coder-database`, and `coder-data` with `model_profile=coding`. Escalate the planning step to `deep_reasoning` only for architecture conflict, security risk, destructive operations, or unclear cross-service/public contract ownership; record the escalation in `.workspace/local/agent-activity.yaml`.
=======
Use `model_profile=coding_planner` from `.workspace/config/model-routing.yaml`. Assign generated service coders, `coder-infra`, `coder-database`, `coder-data`, and `coder-assets` with `model_profile=coding`. Escalate the planning step to `deep_reasoning` only for architecture conflict, security risk, destructive operations, or unclear cross-service/public contract ownership; record the escalation in `.workspace/local/agent-activity.yaml`.
>>>>>>> pack
<<<<<<< core
(migration/upgrade/refactor), and `code-reviewer` (deep review). Each writes
=======
(migration/upgrade/refactor), and `code-reviewer` (deep review); for game work also `game-feel-designer`, `motion-designer`,
`art-director`, `tech-artist`, `audio-designer`, `game-ui-designer`, `level-designer`, and
`gameplay-ai-designer` as listed. Assign `coder-assets` for code-generated original assets (procedural
sprites, palettes, synth sfx, atlases) and require a manifest entry per asset (GS-09). Each writes
>>>>>>> pack
