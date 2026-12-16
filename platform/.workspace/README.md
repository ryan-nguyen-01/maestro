# The Workspace Folder

Everything that the agents need to know and record about this product. Product code stays outside it.

| Part | Holds | Whose it is | In Git |
| --- | --- | --- | --- |
| `framework/` | Maestro itself: workflow, rules, standards, templates, scripts | Maestro's: an update replaces the folder as a whole | yes |
| everything else here | what the agents know about your product, and the record of their work | yours: an update leaves it alone | yes |
| `local/` | state, cache, and reports of this machine | nobody's: safe to lose | no |

## Yours

```text
project.yaml        product identity, naming, and component roots
methodology.yaml    the default process and execution mode
config/             models and reply formats
registry/           addresses of components, coders, skills, inputs, and documents
knowledge/          facts about the product and its components, conventions
work/               one folder per task, and the runs and bugs; initiatives and epics when used
memory/             lessons to reuse, and summaries for the next conversation
history/            event log and timeline
custom/             your own rules and templates, when you add some
install.json        which template and version this is, and where updates come from
```

Created when a methodology needs them: `design/` and `decision/` (indexes; the documents are in `docs/`),
`observability/` (traces, evaluations, audit views), and `governance/` (approvals, risks, ownership of agents in
production).

## How agents read it

They start with [framework/INSTRUCTIONS.md](framework/INSTRUCTIONS.md), then use the registries and the knowledge index to
open only what the task needs. A task describes work, a run records one attempt, and traces and evaluations support what
is claimed about quality.

Never write shared knowledge to `local/`: Git ignores it, and your teammates will not see it. Never store passwords, keys,
private data, or long logs anywhere in this folder.
