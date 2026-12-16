# Playtest-Driven Game Development (GDLC)

The default methodology of Maestro GDLC. A game is a product whose quality is *felt*: it can compile,
pass unit tests, and still be boring, stiff, confusing, or a copy of something else. This playbook
makes "fun", "feel", and "originality" checkable by putting a **playable build in front of players at
every milestone** and refusing to advance on taste or demos alone.

Abbreviation: `GDLC`. Standard: [standards/game.md](../standards/game.md) (GS ids).
Studio guide (tools, idea playbook, checklists): [docs/game-studio-guide.md](../docs/game-studio-guide.md).

## Use when

- The product is a game, toy, interactive experience, or gamified feature.
- Success depends on player experience (fun, feel, clarity, challenge) rather than only correctness.
- Visual identity, animation, and audio are part of the product's value.

## Principles

```text
1. Find the fun first      Prototype the core verb in greybox before art, menus, meta, or content.
2. Kill early, cheaply     Kill criteria are written BEFORE the prototype; a failed loop pivots or dies.
3. Feel is engineered      Juice parameters live in the motion bible as numbers, tuned in playtests.
4. Original everywhere     Genres and mechanics are shared language; names, characters, art, music,
                           levels, and look are ours. No clones, even renamed (GS-01).
5. Playable always         From the first prototype, main is always bootable and playable to an end
                           state; broken builds are fixed before new features.
6. Evidence over opinion   "It's fun" = playtest data against a plan written before the session.
7. Scope is a weapon       One verb done brilliantly. Every cut is recorded with what it buys.
```

## Lifecycle and gates

```text
IDEATE ──► CONCEPT GATE ──► PROTOTYPE ──► FUN GATE ──► VERTICAL SLICE ──► SLICE GATE
                                                                              │
             SHIP GATE ◄── BETA (polish, balance) ◄── ALPHA (content complete) ◄┘
```

Each milestone runs the normal Maestro pipeline (task-analysis → coder-leader → dev-verification → QC)
for its tasks. A gate is an **approval-required review** owned by the user, prepared by the
`game-director` advisor with the specialists below, and recorded in
`.workspace/work/initiatives/<game>/gates/<gate>.yaml` (approval-record template).

### 0 · IDEATE (`/ideate`)

Output: 5–10 concept cards in `docs/game-design/concepts/` (verb · twist · theme · feeling · hook ·
reference *distance* · risk). Inputs: user seed, `.workspace/framework/scripts/ideate.py` decks, quick market/trend research
(`discovery-analyst`, `tech-researcher`). The user picks 1–2 cards (or merges them).

### 1 · CONCEPT GATE (= the Direction gate, R-019-0a)

Artifact: `docs/game-design/pitch.md` (`game-pitch.template.md`). Must contain:

```text
□ Hook in one sentence a stranger repeats correctly
□ 3 design pillars (each one rules features OUT, not just in)
□ Core loop at three scales: 30 seconds · 5 minutes · a session
□ Player fantasy + target audience + platforms + session length
□ Scope tier: jam (≤ 1 week) | prototype | vertical slice | full game — with a cut list
□ Engine + stack choice with reason (engine-architect advisory)
□ ORIGINALITY CHECK (GS-01): nearest 3 existing games, what we share (genre/mechanic: fine),
  what is ours (verb twist, setting, characters, look, sound); name search done
□ Art direction sample: palette (.workspace/framework/scripts/palette.py), 3 shape-language thumbnails or mood swatches
□ Motion direction sample: 2–3 signature moves described with timing + easing
□ Kill criteria for the FUN GATE (written now, judged later)
```

### 2 · PROTOTYPE → FUN GATE

Build only the core loop in greybox (shapes, placeholder sfx from the synth, no menus). One question:
*is the core verb satisfying and does the loop pull the player back?*

```text
Evidence (playtests/plans/prototype.yaml → reports/prototype.yaml):
□ ≥ 5 first-time players (or the user + bot runs for solo projects; state the limitation)
□ Unprompted "one more go" rate; time-to-first-fun; where they got confused
□ Kill criteria result: PASS → continue | PIVOT (change twist, keep verb) | KILL (back to IDEATE)
□ Determinism: the prototype replays from a seed (bug reports carry the seed)
```

### 3 · VERTICAL SLICE → SLICE GATE

One level/run at **final quality**: art bible applied, motion bible applied, audio, HUD/menus in the
house style, first-time-user experience, accessibility basics, performance budget met.

```text
□ /art-direction done: art-bible.md + motion-bible.md + tokens in game/client/src/theme/
□ /feel pass: juice checklist (juice-checklist.template.yaml) all MUST items green
□ Craft review against standards/game.md by art-director + motion-designer + game-feel-designer
  (blind, fresh context, R-028) — findings cite GS ids
□ Playtest plan thresholds met (FTUE comprehension, fun rating, no blocker)
□ 60 fps (or target) on min_device for 5 minutes; no frame > 2× budget during combat/peaks
□ .workspace/framework/scripts/asset-check.py passes (every asset has provenance + allowed license)
```

### 4 · ALPHA → BETA (content)

Content complete (alpha), then balance and polish (beta). Level briefs per level
(`level-brief.template.md`), economy tables (`economy-designer`), save/load with versioned migrations,
options menu (remap, volume buses, reduced motion, text size), localisation-ready strings.

### 5 · SHIP GATE (`/playtest` full)

```text
□ Bot soak: N full runs (plan) with zero crash/softlock; every level completable by the solver bot
□ Human playtest report vs thresholds (completion, difficulty spikes, fun, comprehension)
□ Performance budget, memory ceiling, load time on min_device
□ Accessibility checklist (GS-08) + reduced-motion verified
□ asset-check passes; AI-generated content disclosed where the store requires it
□ Build artefacts + store page assets (capsule, screenshots, trailer plan) — game-launch-publishing
□ No dark patterns; monetization (if any) reviewed by economy-designer against GS-10
```

## Mapping onto the Maestro state machine

Milestones are **initiatives/epics**; their tasks flow through `READY_FOR_ANALYSIS → … → QC_DONE`.
The playtest gate runs inside QC (like the ADLC eval gate): `qc-handoff` names the playtest plan,
`qc-runner` executes `/playtest`, `bug-router` routes softlocks/crashes as **blockers** and feel or
balance issues as **non-blockers with a target milestone**. Gate decisions are R-011 approvals.

## Required artifacts

| Concern | Artifact |
| --- | --- |
| Concept | `docs/game-design/pitch.md`, concept cards |
| Design | `docs/game-design/gdd.md` (living), level briefs, economy tables |
| Look & motion | `art-bible.md`, `motion-bible.md`, theme tokens in code |
| Evidence | `playtests/plans/*.yaml`, `playtests/reports/*.yaml`, `.workspace/observability/playtests/` |
| Provenance | `assets/MANIFEST.yaml` + `.workspace/framework/scripts/asset-check.py` result |
| Learning | retro per milestone → memory (what was fun, what was cut, feel numbers that worked) |

## Agent rules

- Never claim "fun", "feels good", "balanced", or "polished" without a playtest or review artifact.
- Never recreate a specific existing game, character, level, logo, soundtrack, or art style signature.
- Never leave engine-default UI, fonts, or linear tweens in a shipped screen (GS-02/03).
- Every player action produces feedback within one frame of the input being processed (GS-04).
- Tunables are data. Changing feel numbers updates the motion bible in the same change (R-026).
- A failing FUN GATE is a success of the process, not a failure of the team: record and pivot.

## Specialists by milestone

| Milestone | Lead advisors |
| --- | --- |
| Ideate / Concept | game-director, game-designer, discovery-analyst, art-director, motion-designer, engine-architect |
| Prototype | game-designer, game-feel-designer, engine-architect, playtest-analyst |
| Vertical slice | art-director, motion-designer, tech-artist, audio-designer, game-ui-designer, game-feel-designer |
| Alpha / Beta | level-designer, economy-designer, narrative-designer, gameplay-ai-designer, accessibility-auditor, performance-engineer |
| Ship | playtest-analyst, qa-strategist, performance-engineer, security-auditor (online), product-strategist |
