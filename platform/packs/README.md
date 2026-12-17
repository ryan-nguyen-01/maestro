# How the Templates Are Made

For people who change Maestro. To use a template, read [the repository's README](../../README.md).

This platform is the core. A template is the core plus one **pack**: a folder here that says what to leave out, what to add,
and which sentences to change. All templates are built this way, so a change in the core reaches every one of them.
Never edit a `maestro-*` folder: the next build replaces it, and `scripts/repo-check.py` fails until then.

## Templates

| Template | Purpose | Methodology | Skills | Structure |
| --- | --- | --- | --- | --- |
| `maestro-sdlc/` | Software delivery: requirements → design → UI/UX → code → QC | spec-driven-development | 233 | everything except the enterprise governance folders |
| `maestro-adlc/` | AI agents, released only when they pass their behavior evals | eval-driven-ai | 160 | `agents/` (agent definitions), `evals/` (eval suites), `app/` (host application), `tests/` |
| `maestro-gdlc/` | Original games, released only when people enjoy playing them | playtest-driven-game-dev | 192 | `game/` (the playable product), `assets/` (art and audio with a manifest), `tools/`, `playtests/`, `tests/` |
| `maestro-enterprise/` | Governed delivery and production agents, with an audit trail | enterprise-agent-governance | 179 | everything |
| `maestro-lite/` | Small tools and prototypes | risk-based-routing | 36 | the core, the code folders, and `deliverables/` |
| `maestro-direct/` | Carries out what the user says: no approvals, no pushback | risk-based-routing | 37 | the core, the code folders, and `deliverables/` |
| `maestro-brownfield/` | Maintenance of an existing project: ask, do not guess | risk-based-routing | 223 | `source/` (existing code) and `intake/` (your material); it never changes the layout of a repository |

## What a pack holds

| In `packs/<name>/` | What it does |
| --- | --- |
| `pack.yaml` | the choices: see the next table. Every pack has one; the rest is optional |
| `files/` | files that only this template has, at the path where they belong. They are copied as they are and may replace a core file. `files/README.md` replaces the generated README |
| `edits/<path>` | changes of single passages in the core file at `<path>` |
| `entry/` | a complete `AGENTS.md` and `CLAUDE.md` of its own, for packs with `entry_docs: own` (direct) |
| `entry.md` | the template's own parts of `AGENTS.md` and `CLAUDE.md`, for packs with `entry_docs: shared` |

Prefer a key in `pack.yaml` to an edit, and an edit to a whole file: a whole file no longer follows the core.

An edit file holds one or more blocks. Each quotes whole lines of the core file, exactly once:

```text
<<<<<<< core
the lines as they are in the core
=======
the lines that this template has instead
>>>>>>> pack
```

When the core changes such a passage, the build stops and names the blocks that no longer match. So a template never
keeps an outdated passage without anybody noticing.

`packs/_shared/` belongs to the packs with `entry_docs: shared` (adlc and gdlc); `entry_docs: own` uses its `edits/` too. Its `AGENTS.md` is the one text for both, and
its `CLAUDE.md` imports it. `{{core: X}}` inserts section X of the core's `AGENTS.md`, `{{core CLAUDE.md: X}}` one of its
`CLAUDE.md`, and `{{own: X}}` part X of the pack's `entry.md`. The first two also work in `entry/`.

### `pack.yaml`

| Key | Meaning |
| --- | --- |
| `name`, `display_name`, `output`, `purpose`, `role` | the name, the identity that the agent answers with, the folder, the purpose in one line, and the role in the first sentence |
| `profile` | how this template behaves. The build puts it into `CLAUDE.md` and `AGENTS.md` |
| `methodology_default`, `execution_mode_default` | the defaults in `.workspace/methodology.yaml`. The scope guard reads the mode |
| `skills` | `categories` (`all` or a list), plus single skills to `include` or `exclude`. The 12 workflow skills always stay |
| `structure` | `full`, or the list of folder groups to keep (`STRUCTURE_GROUPS` in `scripts/build-variant.py`) |
| `agents.specialists: none`, `commands_exclude`, `remove` | leaves out the specialist advisors, single commands, or any other path |
| `instructions: compact` | a short `CLAUDE.md` and `AGENTS.md`: behavior word for word, reference material as links |
| `entry_docs` | `AGENTS.md` and `CLAUDE.md` come from `packs/_shared/` (`shared`) or from the pack's `entry/` (`own`) |
| `user_orders: run` | the guards let a dangerous command pass that the user ordered in the chat (R-017-16). Without the key it stays blocked |
| `references` | the folder for the user's material, when it is not `docs/` |
| `quickstart_idea` | the README's answer to "I only have an idea" |

The build refuses a key that it does not know.

## What a build does

```bash
python3 scripts/build-variant.py lite    # one template
python3 scripts/build-variant.py --all   # all of them
```

1. Copy the core, then remove the skills, agents, commands, and folders that the pack does not select. Everything that names
   them goes too: registries, agent files, and documents.
2. Add the pack's files and apply its edits.
3. Write the identity, the profile, the defaults, and a neutral starting state: a new workspace knows nothing about a product.
4. Regenerate the skill catalog, the Codex prompts, and the Codex plugin.
5. Write two records. `.workspace/framework/VARIANT.yaml` has the version and a digest of the content: the same source gives the
   same files, so a rebuild without a change leaves the template as it is. `.workspace/install.json` has a fingerprint of each
   file, so that a project that began as a copy can be updated.
6. Run the template's own health check and self-test with `--template`.

## A new template

Make `packs/<name>/pack.yaml` (start from `packs/lite/`), build it, and add a row to the tables here, in
[the platform's README](../README.md#templates), and in [the repository's README](../../README.md#pick-a-template).
`scripts/repo-check.py` names what is missing.

## Checks

| Command | Finds | Time |
| --- | --- | --- |
| `python3 .workspace/framework/scripts/selftest.py` | broken links, missing paths, guards that do not block, scripts that do not run | seconds |
| `python3 .workspace/framework/scripts/architecture-health-check.py --strict` | missing files, wrong configuration | seconds |
| `python3 scripts/repo-check.py --fast` | manual edits, versions that differ, wrong numbers in the README tables, errors in the house standards, files that the installer would not recognize | seconds |
| `python3 scripts/repo-check.py` | all of that, plus a fresh build, every template's own checks, an install and an upgrade with each template, the move of an old project, the plugin, and the tests of the app in `app/` | a few minutes |
| `python3 .workspace/framework/scripts/behavior-eval.py` | instructions that no longer produce the expected behavior. Run it in a template; it uses model tokens | minutes |

`selftest.py` and `architecture-health-check.py` have two modes. Without an option they check a workspace in use, where a
user's own files are never an error. With `--template` they also compare every number, seed file, and list with what Maestro
ships. Use `--template` for a change of Maestro.

The order of work for a change is in [the platform's README](../README.md#change-maestro).
