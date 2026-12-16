# Maestro

Maestro turns an AI coding tool into a product team that follows a process. The `maestro-*` folders below are ready to use:
copy one, run `claude` or `codex` in it, and say what you want. You can also add one to a project that you already have.

## Pick a template

| Folder | Use it when you want to… | Methodology | Skills |
| --- | --- | --- | --- |
| [`maestro-sdlc/`](maestro-sdlc/) | Build software from idea to tested product: requirements, design, a UI prototype, code, and QC like a real user | spec-driven-development | 233 |
| [`maestro-adlc/`](maestro-adlc/) | Build **AI agents** (`agents/` and `evals/`) that are finished only when they pass their behavior evals | eval-driven-ai | 160 |
| [`maestro-gdlc/`](maestro-gdlc/) | Make an original, polished **game**: idea, concept, prototype, vertical slice, release, with a playtest at every step. Agents can drive Blender, Godot, and Aseprite | playtest-driven-game-dev | 192 |
| [`maestro-enterprise/`](maestro-enterprise/) | Work under rules: compliance, an audit trail, and named owners for agents in production | enterprise-agent-governance | 179 |
| [`maestro-lite/`](maestro-lite/) | Finish a small tool or a prototype fast, with little ceremony and no specialist advisors | risk-based-routing | 36 |
| [`maestro-brownfield/`](maestro-brownfield/) | Maintain an **existing** project: learn it first, change it precisely, and **ask instead of guessing** | risk-based-routing | 223 |

## Start

```bash
git clone <this-repository> maestro
cp -R maestro/maestro-sdlc ~/work/my-app     # copy a template, and name it after your product
cd ~/work/my-app && claude                   # or: codex
```

Then say what you want, in your own language: "build me an app that …", "analyze this project", "fix this bug: …". You need
no commands.

- First steps in five minutes: [QUICKSTART.md](platform/QUICKSTART.md)
- Codex, upgrades, and problems: [SETUP.md](platform/SETUP.md)
- Good results every day: [GUIDELINES.md](platform/GUIDELINES.md)

## Already have a project?

| Your situation | Template | How |
| --- | --- | --- |
| A running project: fix bugs, add features, maintain | `maestro-brownfield` | install it beside your code (below). Several repositories: copy the template, and put each one in `source/<name>/` |
| A conversion: new framework or version, JavaScript to TypeScript, another database, split modules | `maestro-brownfield` | install it beside your code. It records how the code behaves today before it changes anything |
| A rewrite, with the old project only as a reference | `maestro-sdlc`, or `maestro-lite` for something small | a new copy. Old documents go into `inputs/` (`docs/` in lite) |
| The project is an AI agent, a chatbot, or a RAG application | `maestro-adlc` | install it. New agents go into `agents/`, evals into `evals/` |
| The project is a game (Godot, Unity, Phaser, three.js, …) | `maestro-gdlc` | install it. The game goes into `game/`, art and audio into `assets/` |
| A small tool or script | `maestro-lite` | install it |
| It needs an audit trail, compliance, or rules for agents in production | `maestro-enterprise` | install it |
| It runs an older Maestro | the same template | the same commands upgrade it |
| It started on `maestro-lite` and became a product | `maestro-sdlc` | change the template with `--switch-variant` |

Commit your work, then run the installer of the template that you want:

```bash
python3 maestro/maestro-brownfield/scripts/apply-to.py ~/work/my-app --dry-run    # show the plan, change nothing
python3 maestro/maestro-brownfield/scripts/apply-to.py ~/work/my-app              # install or upgrade
python3 maestro/maestro-sdlc/scripts/apply-to.py ~/work/my-tool --switch-variant  # lite -> sdlc
```

Only Maestro's own files are replaced. Your code, documents, agents, commands, skills, hooks, and settings stay, and so does
everything that Maestro has learned about your product. Your own `CLAUDE.md` and `AGENTS.md` get a short block that loads
Maestro. A command or an agent of yours with a name that Maestro needs becomes `my-<name>`. A backup is in
`.maestro/runtime/apply-backups/`.

After onboarding, `python3 scripts/skills-focus.py --suggest` shows which skills your stack needs, and `--apply` sets the
others aside: about 12,000 tokens less in every conversation of a typical web project.

## The Maestro Way

Every template has the same house style:

- **House standards.** One explicit quality bar for code (`CS`), UI and UX (`DS`), architecture (`AS`), writing (`WS`), and AI
  agents (`AG`). Each item is `MUST (floor)`, `MUST`, or `SHOULD`. Reviews cite the ids, so quality is checked and not a
  matter of taste. → `engine/standards/`
- **Challenge, then commit** (R-028). Agents say what is wrong with a request, a design, or code, with evidence and a better
  option. The right owner decides, and then everybody does it. Pressure alone never changes a claim, only new evidence.
- **Autonomy with judgment.** Each role decides what it owns, and writes down why. Only decisions about the product come to
  you. → `engine/docs/operating-model.md`
- **Learning loop** (R-030). Study unfamiliar technology before building with it, look back afterwards, and turn each lesson
  into a check that prevents the mistake.

The ids are the same everywhere; the intensity differs. `sdlc` applies everything. `enterprise` also keeps the records as
audit evidence. `adlc` puts the agent standards first, and `gdlc` adds its own for games (`GS`: originality, feel, playtest
evidence). `brownfield` puts consistency with the existing code first. In `lite`, the author checks their own work.

## How a workspace is laid out

```text
.claude/    definitions: agents, skills, commands, settings (and the engine in adlc, gdlc, brownfield)
.maestro/   the state of the work: identity, registries, knowledge, tasks, memory (and the engine in sdlc, enterprise, lite)
```

Claude Code asks for approval of every change inside `.claude/`, also when a permission rule allows it (checked with Claude
Code 2.1.287). So the files that change during work are outside it, and the definitions are protected for free.

## Change Maestro

[`platform/`](platform/) is the source. `maestro-sdlc`, `maestro-enterprise`, and `maestro-lite` are built from it: do not edit
them. `maestro-adlc`, `maestro-gdlc`, and `maestro-brownfield` have their own folder layouts and are maintained by hand.

```bash
cd platform
python3 scripts/build-variant.py --all   # build the three templates
python3 scripts/repo-check.py            # prove that the whole repository is consistent (under 2 minutes)
```

The steps of a change: [platform/README.md](platform/README.md#change-maestro). How templates are made:
[platform/variants/README.md](platform/variants/README.md).

To use only the agents and skills, without the process, install the Claude Code plugin:
[platform/PLUGIN.md](platform/PLUGIN.md).

## License

MIT. See [LICENSE](LICENSE).
