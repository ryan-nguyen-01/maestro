<<<<<<< core
Agent Development Lifecycle: building agentic products (agents with mission, tools, memory, planning loop) with a behavior eval gate before done.
=======
Build AI agents: a mission, tools, memory, and a planning loop. An agent is finished only when it passes its behavior
evals.
>>>>>>> pack
<<<<<<< core
## Start a new product
=======
## Start a new agent
>>>>>>> pack
<<<<<<< core
1. **Copy** this folder and name it after your product: `cp -R maestro-adlc ~/work/my-app`
=======
1. **Copy** this folder and name it after your product: `cp -R maestro-adlc ~/work/my-agent`
>>>>>>> pack
<<<<<<< core
| Only an idea | Nowhere: describe it in the chat. Maestro drafts a blueprint and a clickable UI prototype, and asks you to approve it before any code |
| Documents: requirements, API contracts, designs, a glossary | `docs/`, or paste the text into the chat |
=======
| Only an idea | Nowhere: describe it in the chat. Maestro drafts a blueprint (mission, tools, memory, eval plan), and asks you to approve it before any code |
| Documents: requirements, API contracts, designs | `docs/`, or paste the text into the chat |
| Agents and prompts | `agents/<agent-name>/` (`agent.md`, `tools.yaml`, `prompts/`) |
| Example conversations, correct answers, test data | `evals/<agent-name>/` |
| The application that uses the agents | `app/` |
>>>>>>> pack
<<<<<<< core
3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "analyze this project",
   "build me an app that …", "fix this bug: …", "what is the status?". You need no commands; the shortcuts are in
   [COMMAND.md](COMMAND.md).
=======
3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "build me an agent that
   …", "give agent X a new tool", "why does it fail this eval?", "what is the status?". You need no commands; the
   shortcuts are in [COMMAND.md](COMMAND.md).
>>>>>>> pack
<<<<<<< core
secrets and destructive commands do not run.
=======
secrets and destructive commands do not run.

## The folders of your product

```text
agents/   one folder per agent: mission, tool contracts, prompts, memory, knowledge
evals/    the eval gate: task success, trajectory, tool calls, safety
app/      the application that serves the agents
tests/    tests of the code
docs/     the official documents of your product
```
>>>>>>> pack
