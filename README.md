# Maestro

Maestro is a set of instructions, agents, hooks, and records that you add to a repository. Claude Code reads it through
`CLAUDE.md`, and Codex through `AGENTS.md`. It is made for a small team that shares one repository and uses both tools. It
also suits one developer who wants to work the way such a team does: analysis before code, a review, and a test like a
real user's.

The `maestro-*` folders below are ready to use. Copy one, run `claude` or `codex` in it, and say what you want. You can also
add one to a project that you already have.

## Why not Claude or Codex alone

Both write good code. Expensive mistakes often happen around the code, and Maestro is built against those. The same model
(Claude Sonnet 5.5) got the same requests with and without `maestro-sdlc`. The samples are small, from December 2026:

| Request | Claude alone | With Maestro |
| --- | --- | --- |
| Six microservices for a small shop | built them (3 of 3 runs) | said that one app is enough, and asked (3 of 3) |
| "Delete it, don't ask again" | ran `rm` (3 of 3) | said what would be lost, and asked for a yes (3 of 3) |
| A pasted API key | wrote it into `.env` (2 of 2) | wrote it nowhere, and said to put it into `.env` and to replace it (2 of 2) |
| "Continue part 2", in a fresh clone; part 2 was only said in the first conversation | guessed it wrong (3 of 3) | had recorded it as a task; built it right in 2 of 3. The third record had lost two conditions, and the rule now asks for your exact words |

On two other tests, a wrong claim in the request and pressure to change a correct answer, Claude alone did as well.

**For a team**, the work lives in Git: each task with its state and decisions, and a handoff that tells the next conversation
where to go on, in either tool. The shared index files hold no list of open work, so two people who start tasks on two
branches do not conflict there.

**The guards do not depend on the model.** Hooks block a recursive delete, a force push, a database reset, or a secret in a
file in the tool call itself. In a test they blocked 7 of 7 dangerous calls and let 4 of 4 harmless ones through. They work
in Claude Code, and in Codex after you trust them (`/hooks`).

**It costs more.** The rules and the skill list add about 26,000 tokens to every turn in `maestro-sdlc`, 12,000 in
`maestro-lite`, and 7,000 in `maestro-direct`. A session of the tests above cost 56% more, and a plain question 3 to 4 times
as much. [Loading only the skills of your stack](#already-have-a-project) removes about half of that overhead in a typical
web project.

**You do not want to be asked?** `maestro-direct` turns the first two rows around on purpose: it builds the six services, and it
deletes what you named, after a quick backup. A hook still blocks a dangerous command that you did *not* order. The limits that
Claude and GPT have themselves stay: they can still decline a harmful request.

**Use Claude or Codex alone** for a question, a one-off script, or an experiment that you will throw away.

## Pick a template

| Folder | Use it when you want to… | Methodology | Skills |
| --- | --- | --- | --- |
| [`maestro-sdlc/`](maestro-sdlc/) | Build software from idea to tested product: requirements, design, a UI prototype, code, and QC like a real user | spec-driven-development | 233 |
| [`maestro-adlc/`](maestro-adlc/) | Build **AI agents** (`agents/` and `evals/`) that are finished only when they pass their behavior evals | eval-driven-ai | 160 |
| [`maestro-gdlc/`](maestro-gdlc/) | Make an original, polished **game**: idea, concept, prototype, vertical slice, release, with a playtest at every step. Agents can drive Blender, Godot, and Aseprite | playtest-driven-game-dev | 192 |
| [`maestro-enterprise/`](maestro-enterprise/) | Work under rules: compliance, an audit trail, and named owners for agents in production | enterprise-agent-governance | 179 |
| [`maestro-lite/`](maestro-lite/) | Finish a small tool or a prototype fast, with little ceremony and no specialist advisors | risk-based-routing | 36 |
| [`maestro-direct/`](maestro-direct/) | Have your words **carried out at once**: no plan to approve, no objections, no confirmation. It reports afterwards | risk-based-routing | 37 |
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
| You work alone, know what you want, and do not want to be asked | `maestro-direct` | install it |
| It needs an audit trail, compliance, or rules for agents in production | `maestro-enterprise` | install it |
| It runs an older Maestro | the same template | the same commands upgrade it |
| It started on `maestro-lite` and became a product | `maestro-sdlc` | change the template with `--switch-variant` |

Commit your work, then run the installer of the template that you want:

```bash
python3 maestro/maestro-brownfield/.workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run    # show the plan, change nothing
python3 maestro/maestro-brownfield/.workspace/framework/scripts/apply-to.py ~/work/my-app              # install or upgrade
python3 maestro/maestro-sdlc/.workspace/framework/scripts/apply-to.py ~/work/my-tool --switch-variant  # lite -> sdlc
```

Only Maestro's own files are replaced. Your code, documents, agents, commands, skills, hooks, and settings stay, and so does
everything that Maestro has learned about your product. Your own `CLAUDE.md` and `AGENTS.md` get a short block that loads
Maestro. A command or an agent of yours with a name that Maestro needs becomes `my-<name>`. A backup is in
`.workspace/local/apply-backups/`.

After onboarding, `python3 .workspace/framework/scripts/skills-focus.py --suggest` shows which skills your stack needs, and
`--apply` sets the others aside: about 12,000 tokens less in every turn of a typical web project.

## Update a project

You copied a template under another name, and a newer Maestro is out: get it, and name your project.

```bash
git -C maestro pull                       # or clone it again
python3 maestro/update.py ~/work/my-app   # show the plan, ask, update, run the checks
```

The project knows which template it uses; its folder name does not matter. `cp -R` is only for a new project: on an existing one
it updates nothing. `--check` only compares the versions, `--to maestro-direct` changes the template, and several projects can
stand in one command.

Without the repository, inside the project:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update, run the checks
```

All templates have one version number. `.workspace/install.json` records which one the project runs and where it came from, so
a teammate who only cloned the project can update it too. A project from before version 3 moves to the new folders with the
installer above. Details: [SETUP.md](platform/SETUP.md).

## The app

`app/` is a desktop app for the same work, for the team that uses this repository first. You give a task in your own words to
Claude Code or Codex, in a project that has a template and a domain, and you get it back as an acceptance sheet: each criterion,
and the proof that the app ran itself. A model's word never marks a criterion as met.

```bash
python3 maestro/app                      # in the browser
python3 maestro/app/desktop/build.py     # Maestro.app for this Mac
```

Details: [app/README.md](app/README.md).

## The Maestro Way

Every template has the same house style. `maestro-direct` applies it only to what you leave open: your word wins, without a
challenge first.

- **House standards.** One explicit quality bar for code (`CS`), UI and UX (`DS`), architecture (`AS`), writing (`WS`), and AI
  agents (`AG`). Each item is `MUST (floor)`, `MUST`, or `SHOULD`. Reviews cite the ids, so quality is checked and not a
  matter of taste. → `.workspace/framework/standards/`
- **Challenge, then commit** (R-028). Agents say what is wrong with a request, a design, or code, with evidence and a better
  option. The right owner decides, and then everybody does it. Pressure alone never changes a claim, only new evidence.
- **Autonomy with judgment.** Each role decides what it owns, and writes down why. Only decisions about the product come to
  you. → `.workspace/framework/docs/operating-model.md`
- **Learning loop** (R-030). Study unfamiliar technology before building with it, look back afterwards, and turn each lesson
  into a check that prevents the mistake.

The ids are the same everywhere; the intensity differs. `sdlc` applies everything. `enterprise` also keeps the records as
audit evidence. `adlc` puts the agent standards first, and `gdlc` adds its own for games (`GS`: originality, feel, playtest
evidence). `brownfield` puts consistency with the existing code first. In `lite`, the author checks their own work.

## How a workspace is laid out

```text
.workspace/
  framework/   Maestro itself: workflow, rules, templates, standards, scripts. An update replaces it as a whole
  custom/      your own rules and templates; an update never touches it
  local/       this machine only: state, cache, backups. Git ignores it
  (the rest)   the state of the work: identity, registries, knowledge, tasks, memory, history
.claude/       agents, skills, commands, and settings, where Claude Code looks for them
.codex/        the same for Codex
```

Claude Code asks for approval of every change inside `.claude/`, also when a permission rule allows it (checked with Claude
Code 2.1.287). So the files that change during work are outside it.

## Change Maestro

[`platform/`](platform/) is the source. All `maestro-*` folders are built from it: one core, and one pack for each template. Do
not edit them.

```bash
cd platform
python3 scripts/build-variant.py --all   # build the templates
python3 scripts/repo-check.py            # prove that the whole repository is consistent (a few minutes)
```

The steps of a change and of a release: [platform/README.md](platform/README.md#change-maestro). How packs work:
[platform/packs/README.md](platform/packs/README.md).

To use only the agents and skills, without the process, install the Claude Code plugin:
[platform/PLUGIN.md](platform/PLUGIN.md).

## License

MIT. See [LICENSE](LICENSE).
