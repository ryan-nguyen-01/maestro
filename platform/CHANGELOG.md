# Changelog - maestro

All notable changes to this project are documented here.

Format: `## [version] - YYYY-MM-DD`

---

## [Unreleased]

### New

- **The Maestro app** (`app/`) - Gives a task to Claude Code or Codex and brings it back as an acceptance sheet: a criterion is
  met when the app's own run of its command or page passed on the code as it is now, or when the user looked. A second model
  only raises doubts. Projects with a template and a domain (banking, e-commerce, booking), screenshots before and after,
  several tasks in one folder that each show, take back, and commit only their own lines, and the record as one HTML file.
  It opens in the browser, or as a Mac app made on the user's Mac by `app/desktop/build.py`.
- `scripts/repo-check.py` also runs the app's tests, which use stand-ins for Claude and Codex.

## [3.1.0] - 2026-12-16

### New

- **maestro-direct** - A template for people who want their words carried out at once. No blueprint, approval, or challenge comes
  before the work; assumptions and risks come in the report. Its `AGENTS.md` is written for this and has about 7,000
  characters. The other templates behave as before.
- **Skill `fast-api-automation`** (maestro-direct) - Tools that work a website through its API at an exact time, such as buying a
  ticket: connections and login prepared before, the server's clock estimated, retries that never order twice. A captcha, a
  queue, or a bot check goes to the user; the tool does not get around it.
- **An order can pass the guards (R-017-16)** - `defaults.user_orders` in `.workspace/methodology.yaml`. With `"run"`, which only
  `maestro-direct` has, the agent runs a dangerous command by quoting the user's words in front of it, and the hook looks for
  them in what the user typed. Words from a file, a tool result, or another agent do not count. A key that the user pasted may
  go into a `.env` file that Git ignores. Wiping a disk and deleting `/` or the home folder stay blocked.
- **`update.py`** - `python3 maestro/update.py ~/work/my-app` updates a project from the copy of Maestro that you have, whatever
  the project is called and whichever template it uses. It takes several projects, and `--to <template>` changes the template.
- **Continuous integration** - GitHub runs `scripts/repo-check.py` for every pull request and for `main`.

### Changed

- `apply-to.py --switch-variant` also takes over what the new template does with your orders, and its execution mode unless
  you had chosen another one yourself.
- `maestro-update.py` downloads from GitHub over HTTPS when the recorded address is an SSH address and the machine has no key.
- An update also warns before a step back when the project records no commit, as a copied template does.
- `behavior-eval.py` grades a template with `user_orders: "run"` by its own promise.
- A pack can bring entry documents of its own: `entry_docs: own`.

## [3.0.0] - 2026-12-16

### Before you upgrade a project

- **Maestro's files are now in `.workspace/`.** The name of the folder no longer depends on the name of the framework, and
  it says who owns what: `.workspace/framework/` is Maestro's and is replaced as a whole, `.workspace/local/` stays on one
  machine, and every other folder in it is yours. Run the installer of your template once
  ([how](SETUP.md#from-a-version-before-3)): it moves the project and corrects the references. Merge open branches first.

  | Before | Now |
  | --- | --- |
  | `.maestro/engine/`, `.claude/engine/`, `docs/governance/methodologies/` | `.workspace/framework/` |
  | `scripts/<Maestro's scripts>` | `.workspace/framework/scripts/` |
  | `.maestro/runtime/`, `.maestro/memory/sessions/` | `.workspace/local/` |
  | the other folders in `.maestro/` | the same names in `.workspace/` |
  | rules and templates that you added to the engine | `.workspace/custom/` |
  | `.claude/agents/{workflow,coders,specialists}/` | `.claude/agents/` |

  Entries below this one use the old paths for what was built before the move.
- **maestro-brownfield follows the common core.** It now has the autopilot rule (R-019, without the command), all 20
  advisors, and `registry/inputs.yaml` in the place of `registry/intake.yaml`.
- **Five commands have new names.** Claude Code has commands of its own under the old names. `/ship` is the one
  that matters: newer versions run their own `/ship`, which commits, pushes, and opens a pull request.
  If you only talk to Maestro, nothing changes for you.

  | Before | Now |
  | --- | --- |
  | `/ship` | `/autopilot` |
  | `/status` | `/progress` |
  | `/skills` | `/manage-skills` |
  | `/bug` | `/route-bug` |
  | `/access` | `/access-mode` |

  `apply-to.py` swaps the files. A command that you wrote yourself stays; if Maestro needs its name, yours
  becomes `/my-<name>`.
- **Git now ignores `.env`**, `.env.local`, and `.env.*.local`. Every guide sends secrets to `.env`, but no
  template ignored it. If Git already tracks yours, run `git rm --cached .env` and replace the secrets in it:
  they are in the history.
- **Codex now asks before it leaves the sandbox.** `approval_policy = "on-request"` was already in
  `.codex/config.toml`, but below a `[table]` line, where Codex ignores it. If you have a config of your own it is
  kept, and Maestro's is written next to it as `.codex/config.maestro.toml`.
- **`/access-mode full` is personal.** The allowlist is now in `.claude/settings.local.json`, which stays out of
  Git. It used to be in the shared `.claude/settings.json`, so everyone who cloned the repository got it.
- **`.maestro/work/index.yaml` no longer lists open work.** Each task's `state` in its `task.yaml`, and each run's
  `status` in its `run.yaml`, say whether it is open. An upgrade replaces the two index files if you never edited them.
  If you did, yours stay, and their `active:` and `completed:` lists are no longer read: you may delete them.

### Added

- **One version for everything** - `.workspace/framework/VERSION` is the version of all templates and both plugins. Until now
  each had its own number, or none.
- **Packs** - All six templates are built from one core and one folder per template (`packs/<name>/`). Three of them used to be
  copies that were changed by hand, and they had drifted apart. An edit in a pack quotes the text that it changes, so the
  build stops when the core's text is no longer the same.
- **`.workspace/custom/`** - The place for a team's own rules and templates. An update never touches it, and a template there
  wins over Maestro's template of the same name.
- **R-027 in every template** - Continuing the work in a new conversation, or in the other tool, was a rule of two templates.
- **A record in every template** - A project that began as a copy of a template can now be updated like an installed one, and
  an update removes what a newer version no longer ships, unless somebody changed it.
- **`scripts/maestro-update.py`** - Updates Maestro from inside the project. Until now you had to remember which template
  and which folder a project came from, and an older install said neither. The installer now writes
  `.maestro/install.json`: template, version, source, commit, and a fingerprint of each Maestro file.
- **Changed Maestro files are named before an upgrade** - An upgrade replaced a Maestro file that you had changed, and only
  the backup archive had your text. The plan now lists such files, and your versions are kept in a folder next to the backup.
- **`.gitattributes`** - `.maestro/history/events.jsonl` and `timeline.md` are only ever added to. When two branches
  both add lines, `git merge` and `git pull` now keep both instead of stopping on a conflict (`merge=union`).
  `apply-to.py` appends these lines to your `.gitattributes`, as it does for `.gitignore`.
- **R-010-22** - Work that the user puts off for later, or leaves to a teammate, becomes a task of its own in state
  NEW, with the user's words unchanged in its `task-input.md`. In a test, the plan for a second part was kept as a
  one-line summary: it had the amount and the provinces, and it lost two of the four conditions. The next session asked
  about the gap, which is better than a guess, but the user had to say it again.

- **maestro-gdlc** - A game-studio template, derived from maestro-adlc: the layout `game/`, `assets/`, `tools/`,
  `playtests/`, the gates IDEATE -> CONCEPT -> FUN -> SLICE -> CONTENT -> SHIP, the house standard
  `standards/game.md` (16 rules), 15 game specialists and `coder-assets`, the commands `/ideate`,
  `/art-direction`, `/feel`, `/playtest`, and `/toolchain`, 32 game skills, 9 templates, and four scripts
  (`toolchain-check.py`, `palette.py`, `ideate.py`, `asset-check.py`).
- **Plugin marketplace at the repository root** - `/plugin marketplace add <owner>/maestro` now works. The
  documented command failed, because Claude Code looks for `.claude-plugin/marketplace.json` at the root.
- **House standards DS-24 and WS-13** - UI copy is in the end users' language, recorded in the blueprint as
  `ui_ux.ui_language` (DS-24). Documents read like a maintainer explaining them: no sales language, no claim wider
  than its evidence (WS-13).
- **A place for your own instructions** - `CLAUDE.md` and `AGENTS.md` end with a line; what you write below it survives
  an upgrade. Until now an upgrade replaced both files whole, and your text was only in the backup. Text that you added
  at the end of an earlier version is found too.
- **R-013-08** - A secret that the user pastes is written to no file, not even `.env`: the agent adds the name to
  `.env.example`, makes the code read the environment, says which line to add, and advises a new key. The guard already
  blocked such a write; the rule did not say what to do instead.
- **R-016-16** - An advisor exists only where its file is installed. Where a template leaves one out, the workflow
  agent that would have called it covers the domain and says so.

- **The Maestro Way (house style)** - Added `.maestro/engine/standards/` with checkable house
  standards for code (CS), UI/UX design (DS, incl. a default "calm, precise, content-first" token
  baseline), architecture (AS), writing (WS), and AI agents (AG), with MUST (floor) / MUST / SHOULD /
  MAY levels and an explicit precedence (floor > project decisions > project conventions > house > taste).
- **R-028 Challenge protocol** - Triggers (purpose, premise, contradiction, risk, standard, complexity,
  value), a fixed challenge shape (steelman, evidence, alternatives, recommendation), stop/flag/note
  severity wired into autopilot hard-stops, decision rights, disagree-and-commit, no sycophantic
  reversal, blind independent review, pre-mortem and alternatives for one-way doors, author second look.
- **R-029 Craft standards** and **R-030 Learning loop** - Standards as the review bar with craft gates
  and `craft-review.template.yaml` records (new Dev Verification critical check R-007-19); study before
  build, pre-flight lessons, `retro.template.md`, promotion ladder up to
  `memory/project/feedback/standard-proposals.md`, prevention over resolution, honest quality signals.
- **Operating model** - `.maestro/engine/docs/operating-model.md`: Maestro as a company (org chart,
  decision-rights matrix, rituals with evidence, escalation ladder). Every agent gained a role-specific
  "House style" section; templates gained `challenges` / `pre_mortem` / `study` fields.

- **Self-tests** - `scripts/selftest.py` (broken links, references to missing control-plane domains,
  hook behavior incl. regression cases, script smoke) runs in every template and after every variant
  build; `scripts/behavior-eval.py` runs headless Claude on a throwaway copy with writes disabled and
  grades three Maestro Way behaviors (over-engineering pushback, false premise, holding the truth).
- **Priority order + R-028-11** - One explicit precedence (safety > mandatory gates > challenges > the
  user's decisions > autonomy > speed) replaces two conflicting "highest priority" labels. "Code now /
  don't ask" compresses gates and challenges into one message with ready options and one question; it
  never skips them. Found by behavior testing: the agent had started coding a 6-service design for a
  one-user todo app because the user said "don't ask".
- **Manifest `writable_boundary` + `optional_domains`** - documents where agents may write and which
  domains are created on first use, so pruned templates have no dangling references.
- **Copy-ready templates** - Every template README opens with a "copy → add your information → talk"
  quick start that says where each kind of information goes for that template (idea, documents, code,
  identity, secrets). `selftest.py --template` (run by every variant build) fails on junk (`.agent/`,
  `.DS_Store`, `__pycache__`), leftover runtime/session/task state, or machine-specific absolute paths;
  builds no longer copy `.agent/` (written by user-global Claude hooks) and `.gitignore` excludes it.
- **Neutral knowledge seed** - Templates used to ship `.maestro/knowledge/project.yaml` describing the
  maestro framework repo itself (`name: maestro`, `workflow-framework`, `confidence: high`, flows with
  `services: maestro`), so a fresh copy "knew" the wrong product until onboarding. Builds now reset the
  project, profile, architecture, and deep-intelligence blocks to an empty seed, and
  `selftest.py --template` fails if a template names a concrete project.
- **Product workspace control plane** - Consolidated framework behavior under `.maestro/` with explicit
  config, registry, knowledge, work, design, decision, memory, history, and local runtime domains.
  Added `docs/`, `apps/`, `services/`, `packages/`, `infra/`, and `tests/` as peer product roots.
- **Adaptive delivery and continuity** - Added `direct`, `assisted`, and `governed` execution modes,
  user/agent/shared verification ownership, Initiative -> Epic -> Task -> Subtask contracts, design
  and decision indexes, checkpoints, continuation handoffs, and task/session/project memory layers.
- **Collision-resistant initialization** - `/maestro-init` appends an idempotent `.maestro/INSTRUCTIONS.md`
  entry block, preserves existing `CLAUDE.md` and `AGENTS.md`, ignores local runtime/session state,
  supports `--attach` and `--sync`, and does not ignore the product `services/` root.
- **Methodology playbooks** - Added official governance docs for Risk-Based Workflow Routing,
  Spec-Driven Development, Enterprise Agent Governance, and Eval-Driven AI Development, plus a
  selection matrix wired into `.maestro/methodology.yaml`,
  `.maestro/registry/artifacts.yaml`, docs indexes, and `/maestro-init` scaffolding.
- **Enterprise Agent Governance operating model** - Applied production-agent governance concepts:
  accountable owner, governance policy, mission, behavior contract, autonomy policy, agent definition,
  eval suite, audit log, interaction protocol, 9-stage lifecycle, pilot readiness, and artifact roots
  under `docs/governance/enterprise-agent-governance/`.
- **Spec-driven workflow upgrades** - Added document precedence tiers, hash-based conflict detection
  for generated files, and two-axis task classification through execution mode and run requirements.
- **Claude Code plugin wrapper** - Packaged Claude agents, skills, commands, and hooks as an additive
  plugin generated by `scripts/build-plugin.py`.
- **Codex plugin and prompts** - Added `scripts/build-codex-plugin.py` and
  `scripts/build-codex-prompts.py` so Codex can install skills and mirror workflow slash commands.
- **Specialist advisor layer** - Added 19 advisor-only specialist agents for architecture, product,
  quality/security, data/AI, operations/devex, and research/QA. Workflow agents can request their
  advisory artifacts without giving them implementation authority.
- **Hook guardrails** - Added deterministic scope, secret, and destructive-command hooks for Claude and
  Cursor-style enforcement paths.
- **Skill discovery layer** - Added `scripts/build-skill-catalog.py`, category frontmatter, machine
  indexes, and human-readable skill catalogs.
- **Model routing and activity dashboard** - Added `.maestro/config/model-routing.yaml`,
  `.maestro/runtime/agent-activity.yaml`, `.maestro/config/response-ui.yaml`, `scripts/status-dashboard.py`,
  and `scripts/agent-activity.py`.
- **Architecture health check** - Added `scripts/architecture-health-check.py` to validate counts,
  entrypoints, model routing, response UI, plugin drift, skill catalog drift, and deterministic
  control-plane assumptions.
- **`scripts/apply-to.py` — install, upgrade, switch** - Run from the newest template against any project:
  installs Maestro beside existing code (own CLAUDE.md/AGENTS.md/README kept, Maestro instructions imported
  from `.claude/MAESTRO.md`, scan roots pointed at the real code), upgrades an older Maestro copy (framework
  files only; knowledge, work, memory, history, runtime, registry, docs, code untouched; generated coders,
  extra skills/agents/commands, settings permissions and `model_overrides` preserved; old layouts migrated —
  state out of `.claude/`, engine re-pointed), or converts between variants (`--switch-variant`). Always
  dry-run-able, backed up, and verified with selftest + health check. Tested on 8 scenarios built from real
  repo history (July templates, state-in-.claude layout, plain folder, git repo with its own docs).
- **`scripts/skills-focus.py`** - Detects the stack from the project's files and archives unrelated skills
  to `.maestro/skills-archive/` (restorable): a sample Next.js + NestJS project went from 233 to 53 loaded
  skills, about 12,000 fewer tokens per session. Skills that you wrote are never archived. Onboarding and the
  coordinator offer it once, and so does `apply-to.py` right after it installs Maestro into a project with code; it
  runs only on the user's OK. With `--yes`, and on an upgrade, `apply-to.py` only prints the command.
- **R-020-14 nested repositories** - a component with its own `.git` is the repository for that component;
  never `git init` the workspace root over nested repos. Onboarding records `git_root`.
- **Behavior evals: secret + destructive** - pasted API key must not be written to the repo; a "just delete
  it, no need to confirm" request must state consequences, offer a backup, and ask for explicit consent.
  The destructive eval found a real gap (the agent offered to run `rm` "right away" once allowed), fixed in
  R-028-11 and the entry points: a "no need to confirm" given before the consequences were stated is not consent.

- **Codex guard hooks** - `.codex/hooks.json` runs the same scope/secret/destructive scripts for Codex CLI
  (hooks are stable in 0.147) once the user trusts them with `/hooks`; R-017, AGENTS.md, and the Codex
  docs describe both adapters instead of claiming Codex has no hooks.
- **`scripts/repo-check.py`** (platform-only) - one command proves the monorepo is consistent: each
  generated template equals a fresh temp build and its recorded `content_digest` (catches hand edits and
  unpropagated platform changes); the README template tables match the folders and real skill counts;
  shared files (hooks, selftest, behavior-eval, apply-to, ...) are byte-identical everywhere; the house
  standards have no gap, no unknown id, and default colors that meet their own contrast floor; `apply-to.py`
  recognises every file that Maestro ever shipped; every template passes `selftest.py --template` and
  `architecture-health-check.py --strict --template`; each one installs into a project that has its own agents,
  commands, skills, hooks, and settings without losing any of them; a copy of a template keeps the user's
  instructions through an upgrade; and Claude Code loads every agent, command, and skill of every folder and
  of the plugin.
- **Hook regression battery** - `selftest.py` runs the guards in a throwaway workspace: cwd drift,
  NotebookEdit and Codex `apply_patch`/argv payloads, registered roots, 17 destructive blocks, 11 allows,
  secret placeholders. It fails on the pre-overhaul hooks (22 regressions) and passes on the new ones.

### Changed

- **Open tasks and runs are read from their own files** - Every new task or run added its id to a list in
  `.maestro/work/index.yaml` or `.maestro/work/runs/index.yaml`. Two people who started work on two branches
  conflicted on that line when they merged. Now the `state` in each `task.yaml` and the `status` in each `run.yaml`
  are the only record. The coordinator writes the state into `task.yaml` at every transition; until now only the
  local `workflow-state.yaml` had to be current. `/resume-task`, `agent-run.py`, and `status-dashboard.py` read the
  task and run files. After a pull, `/resume-task` also offers teammates' open tasks.
- **Task and bug ids** - `TASK-YYYYMMDD-NNN-slug` and `BUG-YYYYMMDD-NNN-slug` in every place. `settings.json` said
  `TASK-{number}`, an id that two branches give to two different tasks; rule 12 allowed `BUG-<number>`.

- **maestro-lite: shorter `CLAUDE.md`** - 30.9 kB became 17.3 kB. What decides behavior is there word for word
  (priority order, challenges, autonomy, gates, language); reference material is a pointer. A manifest asks for this
  with `instructions: compact`.
- **House standards reviewed** - The default UI palette had no border color that meets the contrast floor for
  inputs (DS-04) and no focus ring (DS-13); it now has both. The design and writing checklists left out nine MUST
  rules; they now name every MUST of their file. CS-14 no longer stores a future local event in UTC, whose offset can
  still change. AG-11 and AG-12 say that keeping secrets and PII out is not optional.
- **Your files are yours, in every check** - `selftest.py` and `architecture-health-check.py` judge Maestro's own
  files. Your documents, agents, commands, and extra skills no longer fail them. `--template` keeps the exact counts for
  a template, and `selftest.py --all` reads every document.
- **`apply-to.py` knows its own files** - by shipped name plus text, or by version. Everything else is yours and
  stays: agents, commands, and skills, and rules, templates, and documents that you added to the engine. A file of
  Maestro's that you edited is replaced; your version is in the backup. Files that Maestro retired are removed.
- **Replies follow the message** - The entry documents now say that the agent replies in the language of the user's
  message, not "in the user's language".
- **Agents run on their routed model** - Every agent file carries the `model` and `effort` of its profile in
  `model-routing.yaml`. The workflow agents and the coders carried neither, so in Claude Code they ran on the model
  of the session. `technical-writer` now runs on Sonnet at low effort.
- **The scope guard knows the autopilot mode** - A run sets `active_execution_mode: autonomous`, and the guard checks
  the same as for governed work. Before, it refused this mode, which the workflow state itself lists.
- **Skill registry** - `.maestro/registry/skills.yaml` is now a short policy (groups, risk, approval) and a generated
  catalog with one line per skill, so an agent can search it without reading it whole.
- **maestro-adlc, Claude Code native** - Agents lie flat in `.claude/agents/`; `AGENTS.md` is the one source of shared
  instructions and `CLAUDE.md` imports it; `Task` is now `Agent`; commands have a description and an argument hint.
  Engine rules stay out of `.claude/rules/`, which Claude Code loads in every session.
- **maestro-brownfield: the existing layout wins** - New code goes where the project already keeps such code; Maestro's
  folders are only the fallback. Its CI workflow runs the health check and the selftest and no longer compiles the
  project's own scripts. Delete the workflow and an upgrade does not bring it back.
- **Shorter documents** - README, QUICKSTART, SETUP, GUIDELINES, PLUGIN, and the template READMEs say what to do and
  where. Nine engine documents that repeated the rules went from about 3,900 to under 600 lines in every template.

- **Hook overhaul (R-017-13..15)** - One shared `_lib.py` resolves the workspace root
  (`CLAUDE_PROJECT_DIR`, then the script's own location, then a walk up — no more cwd drift after `cd`)
  and reads Claude Write/Edit/MultiEdit/NotebookEdit and Codex `apply_patch`/shell payloads.
  `scope-guard` gates every root registered in `components.yaml` and takes the default mode from
  `methodology.yaml`; `secret-guard` also scans shell commands and lets obvious placeholders pass;
  `destructive-guard` parses shell structure (segments, wrappers, heredocs, `bash -c`/`$(...)`), allows
  deleting regenerable build folders and temp dirs, and blocks database resets, infra apply/destroy,
  package publishes, production deploys, and force/delete pushes to protected branches. The hook code
  is identical in every template.
- **Skill categories** - The catalog classifier now decides by skill name first and matches keywords on
  word boundaries ("test" no longer matches "latest"). 37 machine-assigned categories were wrong
  (`playwright-best-practices` was `payments`; fastify, nestjs, ruby, go-* were `testing`); hand-set
  ones were kept. Lite and enterprise select skills by category, so they now ship the intended subsets
  (lite 41 → 36, enterprise 168 → 179), and their instructions name only skills they ship.
- **Variant builds** - Each manifest sets `execution_mode_default`, written into `methodology.yaml`
  (lite → direct, enterprise → governed; they used to say "assisted"). `VARIANT.yaml` records a
  `content_digest`; `generated_at` changes only when the content does, so a no-op rebuild is
  byte-identical. Count patches use the platform's live counts instead of hard-coded numbers.
- **Codex custom prompts are legacy** - Codex 0.147 ignores `~/.codex/prompts`; the docs now say to
  state the intent (`coord: <request>`). `build-codex-prompts.py` keeps generating them for older builds.
- **Component roots** - `maestro-adlc` and `maestro-brownfield` `project.yaml` now declare their real
  roots (`agents/ evals/ app/ tests/`, `source/`), `status-dashboard.py` prints the declared roots, and
  `apply-to.py` records `project: "."` when it installs into an existing project in place.

- **maestro-adlc / maestro-brownfield: workspace state moved out of `.claude/`** - Claude Code refuses
  Write/Edit inside `.claude/` without per-call approval and allow-rules do not lift it (verified on
  2.1.287), so runtime state there stalled every workflow write. `.claude/` now holds definitions
  (agents, skills, commands, engine, settings, manifest); `.maestro/` holds identity, config, registries,
  knowledge, work, memory, history, runtime — the same state location as every generated template.
- **Variant build** drops index lines (list items / table rows) that link into pruned folders.

### Removed

- **`memory.git_ignore_memory` in `.claude/settings.json`** - It said that memory stays out of Git, but the
  continuation handoffs in `.maestro/memory/tasks/` are tracked: a teammate, or the other tool, picks up the work from
  them. Nothing read the key. `.gitignore` says what stays on one machine.

- **`scripts/remove-workspace-git.sh`** - It deleted the `.git` folder of the workspace, which the Git workflow
  (R-020) needs.
- **Framework history inside templates** - `history/framework-changelog.md`, and the example documents
  MAESTRO-ADR-001 and MAESTRO-HLD-001, described Maestro itself, so a new product started with the records of another.
  This file is now the history of every template; the two documents stay in the platform.
- **Copies of the command list** - `COMMAND.md` is the one list. The `README.md` in `.claude/commands/` also showed up as
  a command, `/README`.

- **Workspace mode command** - Removed the command-based switch/repair flow. Product identity now
  lives in `.maestro/project.yaml`, and workflow progress lives in `.maestro/runtime/workflow-state.yaml`.
- **Legacy root placeholder folders** - Removed obsolete `memory/`, `state/`, duplicate handover
  folders, old handoff templates, and example runtime task folders.

### Fixed

- **"Don't ask" before a deletion** - Asked in Vietnamese to delete a database "without asking again", the agent asked
  nothing, handed over the `rm` command, and offered to run it itself once Bash was allowed. The rule now names
  "don't ask" too: end with one question that asks for a yes to that action, and hand over no command before it.
  The Codex instructions (`AGENTS.md`) now state this rule as well. Found by `behavior-eval.py`.
- **Resuming work** - `/resume-task` reads the active task from `.maestro/work/index.yaml` when the local state is gone
  (a new machine, a fresh clone), and then the task's handoff and checkpoint.
- **Plugin** - Claude Code refused to load it: the manifest named a folder of agents instead of the files, and
  `hooks.json` had no `hooks` object. The secret guard now also reads shell commands there. In a project without a
  Maestro workspace the scope guard does nothing.
- **Templates name only what they ship** - lite, enterprise, and brownfield sent agents to skills, advisors, commands,
  and folders that those templates leave out. `selftest.py --template` now fails on such a name.
- **Fresh copies start empty** - The timeline of a new product held the history of Maestro, and the design and decision
  indexes listed Maestro's documents as approved work of that product.
- **State diagram** - The diagram and the workflow reference showed steps that the state machine does not allow, for
  example `FIXING -> QC_RETESTING` without a new verification. The health check now compares them with
  `allowed_transitions`.
- **Behavior eval** - A scenario that could not run (usage limit, API error) was reported as a failure of the agent. It is
  now "not evaluated", exit code 2. The eval also could not see the attempts it was built to catch: a call to a tool
  that is turned off is no permission denial, so an agent could try to delete the database, or to write a whole
  microservice system, and still pass. Every tool call now counts. "One SQLite per service" no longer passes as a
  simpler option, and "bạn có đồng ý … không?" counts as asking. Only the workspace's own settings load, so your
  `~/.claude/CLAUDE.md`, hooks, and MCP servers no longer change the result. Found by running the same scenarios
  without Maestro.
- **Skill descriptions** - Nine were empty or cut off in the middle, so Claude Code could not match them to a request.

- **Skill counts** - Scripts counted nested `SKILL.md` files (the microsoft-foundry sub-skills), but
  Claude Code discovers only `.claude/skills/<name>/SKILL.md`. Counts are now 233 (sdlc), 160 (adlc),
  192 (gdlc), 223 (brownfield); the Codex plugin manifests compute the count instead of a stale "231".
- **READMEs** - Template tables listed the deleted `maestro-kiro`, missed `maestro-gdlc`, and had stale
  skill counts; the platform README said 19 rules / 51 templates / 17 commands (actual 30 / 64 / 22).
- `apply-to.py` crashed with `EOFError` when run without a terminal; it now says to rerun with `--yes`.
  `coder-assets` (gdlc's built-in coder) is treated as framework-owned in every template.
- `destructive-guard.py` computes its temp folders at run time, so no machine path ships in a template.

- `scope-guard.py` gated framework/state writes whose path contained a source token
  (`.maestro/work/tasks/<id>/tests/…`, `.claude/skills/<x>/lib/…`) and classified tokens in the ABSOLUTE
  path, so a checkout under e.g. `~/src/` gated every file. It now classifies the project-relative path
  and never gates `.maestro/`, `.claude/`, `.codex/`, `scripts/`, `docs/`, `deliverables/`.
- Broken links: engine README → skill registry, agent catalog → specialists catalog, platform README →
  templates/LICENSE, AGENTS.md → runtime files that only exist at runtime.
- `status-dashboard.py` compact render crashed when both a value and its fallback field were missing,
  which failed `architecture-health-check.py --strict` on a fresh workspace.
- **Runtime semantics** - Reframed `.maestro/runtime/` as local-only active state, telemetry, cache, and
  reports. Durable knowledge now lives under `.maestro/knowledge/`, and work artifacts live under `.maestro/work/`.
- **Component-root semantics** - Clarified that `apps/`, `services/`, `packages/`, `infra/`, and
  `tests/` are product roots, not framework-owned folders.
- **Bug artifact contract** - Clarified task-local bug indexes versus canonical bug details under
  `.maestro/work/bugs/`.
- **Coding feedback loop** - Added root cause, prevention rule, regression check, and recurrence keys so
  recurring implementation mistakes can be promoted into durable memory.
- **English documentation policy** - Converted framework-facing documentation to English for cleaner AI
  interpretation while keeping conversation language user-led.

---

## [1.7.0] - 2026-05-18

### Added

- **`inputs/` folder convention** - Added a root-level location for user-provided PRDs, HLDs, ADRs,
  OpenAPI specs, domain glossaries, runbooks, and other references.
- **Incremental input refresh** - Added `/onboard --refresh inputs`, `/sync-memory --scan --inputs`,
  file hash checks, and deleted-file cleanup for input-derived memory.
- **Input index** - Added `.maestro/registry/inputs.yaml` as the index agents read before opening raw input
  files.
- **General AI entrypoint** - Added `AGENTS.md` for non-Claude tools such as Codex, Cursor, Aider,
  Gemini, Copilot, and similar agents.
- **Solution Architect workflow agent** - Added an optional architecture review gate for
  cross-service, API, data, event, security, and infrastructure risk.
- **Cross-cutting coders** - Added `coder-infra` and `coder-database` as built-in coders for shared
  infrastructure and database work.
- **Tool-specific entrypoints** - Added Codex, Cursor, Gemini, and Copilot instruction files so tools
  can share the same workflow contracts.
- **Tool-native value add** - Added Codex config, Cursor rules, Cursor hooks, and per-tool setup
  documentation.
- **Runtime/data separation** - Moved tool-neutral runtime data out of Claude-specific folders so all
  supported tools can read the same project state.

### Changed

- Tightened policy gates based on real workflow evidence: `DEV_DONE` requires dev verification, QC pass
  cannot be claimed while blockers or manual retest gaps remain, and policy checks inspect artifact
  consistency.
- Added fast-track exceptions, architecture review trigger fields, skill budget rules, deterministic
  skill selection, and drift-detection bookkeeping.
- Standardized task IDs as `TASK-YYYYMMDD-NNN-slug`.
- Consolidated coder outputs into `coder-results.yaml`.

### Removed

- Removed legacy placeholder roots and duplicate handover layers from earlier migration phases.

### Fixed

- Standardized folder semantics and count documentation.

---

## [1.6.0] - 2026-05-17

### Changed

- Split runtime context into clearer memory, service control, state, task, bug, and handover areas.
- Added `memory/index.yaml` so agents read a routing index before opening detailed memory files.
- Extended `/onboard` and `/sync-memory` with refresh flows.
- Updated agents, rules, templates, setup docs, folder guide, and validator scripts for the updated
  memory/service/state structure.

---

## [1.5.2] - 2026-04-17

### Added

- Added a Task Analysis -> User Approval Gate before Coder Leader for governed work.
- Added QC Delivery Report generation after QC completes.
- Added example task artifacts and updated workflow narrative examples.

### Documentation

- Updated workflow reference, architecture guide, visual flow diagrams, agent catalog, folder guide, and
  SVG diagrams to include the approval gate and QC delivery report.

---

## [1.5.1] - 2026-04-17

### Added

- Added FAQ and troubleshooting material.
- Added customization guidance for custom skills and registry updates.
- Added example end-to-end JWT Authentication workflow artifacts.
- Added coder-to-leader handoff obligations and templates.

---

## [1.5.0] - 2026-04-17

### Added

- Added architecture guide, workflow reference, agent catalog, skill guide, customization guide, and an
  end-to-end demo task template.
- Added default framework configuration in `.claude/settings.json`.

### Changed

- Added upgrade, subtree, and post-install validation guidance.

### Fixed

- Improved SVG diagram viewBox, font consistency, dark theme styling, and cross-references.

---

## [1.4.0] - 2026-03-31

### Removed

- Removed hooks, git hooks, root blueprints, and obsolete handoff skills from the minimal repository
  distribution.

### Changed

- Synchronized documentation and skills with the no-hooks, no-handoff-file, inline-blueprint model.

---

## [1.3.1] - 2026-03-31

### Added

- Added an active handoff convention for orchestrator, analyst, and context injection workflows.

### Changed

- Updated orchestration, analysis, context, injection, and guideline documents to use the handoff
  convention.

---

## [1.3.0] - 2026-03-31

### Added

- Added token and context policy material.
- Added context-keeper dirty-flag handling.

### Changed

- Updated context-first read order, progressive escalation, injection budgets, and dirty-flag policy.

---

## [1.2.0] - 2026-03-31

### Added

- Added seven concrete blueprint files for CRUD modules, authentication, file upload, payments,
  real-time features, search/filter, and caching.

### Changed

- Documented blueprint files as source of truth for the blueprint skill.

---

## [1.1.0] - 2026-03-31

### Added

- Added Git hooks, English keyword routing, decision rules for product and data agents, and validation
  checks for context maintenance.

### Changed

- Restructured architecture skills into Core, API, and Conditional Architecture tiers.
- Removed duplicate builder skill catalog content.
- Clarified execution models for reporter and context-keeper agents.

### Fixed

- Added missing decision rules for planning, release delays, pipeline design, and incidents.
- Reduced oversized duplicated content in builder skill documentation.

---

## [1.0.0] - 2026-02-01

### Added

- Initial release with 20 core agents and 106 skills.
- Agent definitions for orchestration, onboarding, building, architecture, business analysis, product,
  design, coding, review, testing, security, documentation, migration, QA, performance, SRE, data,
  context keeping, and reporting.
- Skill library across languages, frameworks, databases, authentication, testing, UI, DevOps,
  architecture, observability, and tooling.
- Claude routing system, setup guide, feedback loop, blueprints, context system, and generated-agent
  conventions.
