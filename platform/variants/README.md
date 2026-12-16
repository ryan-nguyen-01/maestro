# How the Templates Are Made

For people who change Maestro. To use a template, read [the repository's README](../../README.md).

## Templates

| Template | Purpose | Methodology | Skills | Structure |
| --- | --- | --- | --- | --- |
| `maestro-sdlc/` | Software delivery: requirements → design → UI/UX → code → QC | spec-driven-development | 233 | everything except the enterprise governance folders |
| `maestro-adlc/` † | AI agents, released only when they pass their behavior evals | eval-driven-ai | 160 | `agents/` (agent definitions), `evals/` (eval suites), `app/` (host application), `tests/` |
| `maestro-gdlc/` † | Original games, released only when people enjoy playing them | playtest-driven-game-dev | 192 | `game/` (the playable product), `assets/` (art and audio with a manifest), `tools/`, `playtests/`, `tests/` |
| `maestro-enterprise/` | Governed delivery and production agents, with an audit trail | enterprise-agent-governance | 179 | everything |
| `maestro-lite/` | Small tools and prototypes | risk-based-routing | 36 | the core, the code folders, and `deliverables/` |
| `maestro-brownfield/` † | Maintenance of an existing project: ask, do not guess | risk-based-routing | 223 | `source/` (existing code) and `intake/` (your material); it never changes the layout of a repository |

† Maintained by hand: no manifest, and no build touches it. Its folders differ from the platform on purpose. The other three
are built from this platform. Never edit those: `scripts/repo-check.py` finds a manual edit and fails.

## What a manifest says

`variants/<name>.yaml` describes one generated template.

| Key | Meaning |
| --- | --- |
| `name`, `display_name`, `output`, `purpose` | the name, the identity that the agent answers with, the folder, and the purpose in one line |
| `profile` | how this template behaves. The build puts it into `CLAUDE.md` and `AGENTS.md` |
| `methodology_default`, `execution_mode_default` | the defaults in `.maestro/methodology.yaml`. The scope guard reads the mode |
| `skills` | `categories` (`all` or a list), plus single skills to `include` or `exclude`. The 12 workflow skills always stay |
| `structure` | `full`, or the list of folder groups to keep (`STRUCTURE_GROUPS` in `scripts/build-variant.py`) |
| `agents.specialists: none`, `commands_exclude` | leaves out the specialist advisors, or single commands |
| `instructions: compact` | a short `CLAUDE.md` and `AGENTS.md`: behavior word for word, reference material as links |
| `quickstart_idea` | the README's answer to "I only have an idea" |

## What a build does

```bash
python3 scripts/build-variant.py lite    # one template
python3 scripts/build-variant.py --all   # the three generated ones
```

1. Copy the platform, then remove the skills, agents, commands, and folders that the manifest does not select. Everything
   that names them goes too: registries, agent files, and documents.
2. Write the identity, the profile, the defaults, and a neutral starting state: a new workspace knows nothing about a product.
3. Regenerate the skill catalog, the Codex prompts, and the Codex plugin.
4. Run the template's own health check and self-test with `--template`.

`VARIANT.yaml` records a digest of the content. The same source gives the same files, so a rebuild without a change leaves the
template as it is.

## What is shared with the templates maintained by hand

Some files must be identical in every template, for example the hooks, the self-test, and the installer. The `PARITY` list in
`scripts/repo-check.py` names them. Change them here, then copy them to `maestro-adlc`, `maestro-gdlc`, and
`maestro-brownfield` before you test there. Other changes to rules, agents, or documents: make the same change in those three
when it applies to them. Their `engine/` folder is inside `.claude/`, not inside `.maestro/`.

## Checks

| Command | Finds | Time |
| --- | --- | --- |
| `python3 scripts/selftest.py` | broken links, missing paths, guards that do not block, scripts that do not run | seconds |
| `python3 scripts/architecture-health-check.py --strict` | missing files, wrong configuration | seconds |
| `python3 scripts/repo-check.py --fast` | manual edits, wrong numbers in the README tables, shared files that differ, errors in the house standards, files that the installer would not recognize | seconds |
| `python3 scripts/repo-check.py` | all of that, plus a fresh build, every template's own checks, an install and an upgrade with each template, and the plugin | under 2 minutes |
| `python3 scripts/behavior-eval.py` | instructions that no longer produce the expected behavior. Run it in a template; it uses model tokens | minutes |

`selftest.py` and `architecture-health-check.py` have two modes. Without an option they check a workspace in use, where a
user's own files are never an error. With `--template` they also compare every number, seed file, and list with what Maestro
ships. Use `--template` for a change of Maestro.

The order of work for a change is in [the platform's README](../README.md#change-maestro).
