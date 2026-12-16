# Maestro Engine

How Maestro works: the process, the rules, and the formats that every tool follows, Claude Code and Codex alike. Nothing here
describes your product; what Maestro knows about it is in the other [`.workspace/`](../README.md) folders.

An update replaces this folder as a whole, so keep nothing of your own in it. To adapt the workspace, start with
[customization-guide.md](docs/customization-guide.md).

| Part | Holds | Read it when |
| --- | --- | --- |
| [workflow.md](workflow.md) | the states, the execution modes, the gates | routing, planning, or checking a task |
| [rules/](rules/README.md) | the binding rules, one file per subject | before work that a rule applies to |
| [standards/](standards/README.md) | the house standards: code, design, architecture, writing, agents, game | creating or reviewing that kind of work |
| [templates/](templates/) | the format of every artifact | writing one |
| [contracts/](contracts/README.md) | the envelope of every handoff between agents | handing work over, or accepting it |
| [methodologies/](methodologies/README.md) | the playbooks, and how to choose one | the work needs more than the default process |
| [component-naming-standard.md](component-naming-standard.md) | names of applications, services, and packages | naming a component |
| [scripts/](scripts/) | checks, status, generators, the guards, the installer, the updater | running one |
| [docs/](docs/) | explanations and catalogs | see below |

## Documents by question

| Question | Document |
| --- | --- |
| How does the whole flow look? | [visual-flow.md](docs/visual-flow.md) |
| Which state is next, and what does it need? | [workflow-reference.md](docs/workflow-reference.md) |
| Who does what? | [agent-catalog.md](docs/agent-catalog.md), [agent-taxonomy.md](docs/agent-taxonomy.md) |
| Where does a file go? | [folder-guide.md](docs/folder-guide.md), [code-layout.md](docs/code-layout.md) |
| How does a task continue in a new conversation or another tool? | [session-continuity.md](docs/session-continuity.md) |
| What must exist before an agent may start? | [input-prerequisites.md](docs/input-prerequisites.md) |
| How are requirements written? | [ba-documentation-standard.md](docs/ba-documentation-standard.md) |
| What does onboarding look for? | [deep-onboarding.md](docs/deep-onboarding.md) |
| Which skill, and how are skills chosen? | [skill-catalog.md](docs/skill-catalog.md), [skill-guide.md](docs/skill-guide.md), [skill-composition.md](docs/skill-composition.md), [external-skills.md](docs/external-skills.md) |
| Two documents disagree: which one wins? | [doc-precedence.md](docs/doc-precedence.md) |
| Which language for replies, files, and products? | [language-policy.md](docs/language-policy.md) |
| How does the studio make a game? | [game-studio-guide.md](docs/game-studio-guide.md) |
| Which tools does it use? | [game-toolchain.md](docs/game-toolchain.md) |
| How do I extend or upgrade it? | [customization-guide.md](docs/customization-guide.md) |
| Why is it built this way? | [architecture-guide.md](docs/architecture-guide.md), [operating-model.md](docs/operating-model.md) |
