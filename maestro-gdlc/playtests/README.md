# playtests/

The **PLAYTEST GATE** — how "it is fun and it works" is proven before DONE. A game is not done because
it compiles; it is done when people (and bots) can play it start to finish, the core loop holds them,
and every interaction feels responsive.

```text
playtests/
  plans/<milestone>.yaml     playtest plan: question, build, participants, tasks, metrics, thresholds
  bots/                      scripted / random-input bots: boot → play → win/lose → results, soak runs
  smoke/                     headless smoke scenarios (Playwright for web builds, engine CLI otherwise)
  telemetry/                 event schema (opt-in) + analysis scripts
  sessions/<date>-<id>/      raw notes, recordings index, survey answers (no PII)
  reports/<milestone>.yaml   playtest report: findings, metrics vs thresholds, decisions
```

What the gate measures (thresholds come from the plan, never invented after the fact):

- **Playability** — boots, no crash/softlock across N bot runs, every level completable, save/load works.
- **Feel** — input-to-feedback latency, juice checklist (GS-04), 60 fps on the target device class.
- **Fun / clarity** — first-time players understand the goal without help within the FTUE window;
  "would play again" and fun ratings; drop-off points.
- **Accessibility** — remapping, readable text, colour-blind safe cues, reduced-motion option.

Plans and reports follow `playtest-plan.template.yaml` / `playtest-report.template.yaml`
(`playtest-analyst` advises; `qc-runner` executes via `/playtest`). Results are recorded, never
summarized from memory. Lowering a threshold to pass is fabrication (R-019-QC4).
