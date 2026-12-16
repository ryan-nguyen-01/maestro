<<<<<<< core
Product code stays where the project keeps it; register component paths in `.workspace/registry/components.yaml`.
Official product documents belong in `docs/`. Do not store secrets or long logs in `.workspace/`.
=======
The playable game belongs in `game/` (client, optional server, shared simulation core); art, audio,
fonts, and shaders in `assets/` with provenance in `assets/MANIFEST.yaml`; in-house generators and
editors in `tools/`; playtest plans, bots, and reports in `playtests/`; cross-cutting tests in `tests/`.
The creative source of truth (pitch, GDD, art bible, motion bible, levels) belongs in
`docs/game-design/`; other official product documents in `docs/`. Do not store secrets or long logs in
`.claude/` or `.workspace/`. The studio guide (tools, idea playbook, gate checklists) is
`.workspace/framework/docs/game-studio-guide.md`.
>>>>>>> pack
<<<<<<< core
`governed` for high-risk or cross-component delivery. Apply Spec-Driven Development, Eval-Driven AI
=======
`governed` for high-risk or cross-component delivery. Playtest-Driven Game Development is the default
methodology (concept → fun → slice → ship gates). Apply Spec-Driven Development, Eval-Driven AI
>>>>>>> pack
<<<<<<< core
code, design, architecture, writing, and AI agents (R-029); challenge material problems with evidence and
=======
games (GS), code, design, architecture, writing, and AI agents (R-029); challenge material problems with evidence and
>>>>>>> pack
