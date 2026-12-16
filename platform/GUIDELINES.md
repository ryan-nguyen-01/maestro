# Guidelines

How to get good results from Maestro every day. First steps: [QUICKSTART.md](QUICKSTART.md).

## Ask for a result

| Tell Maestro | Because |
| --- | --- |
| what people can do afterwards: "customers can pay by card" | it finds the cases that you did not mention, and a simpler way when there is one |
| for a bug: what you did, what happened, what you expected | it repeats the problem before it changes anything |
| what must stay as it is | the result is checked against that limit |
| what you are not sure about | it becomes a question, not a requirement |

Put specifications, API contracts, and examples in `inputs/` and name the file in your request. Start a new conversation
for a new subject: a long conversation costs more and gives weaker answers.

Expect disagreement. When Maestro sees a real problem in a request, it says so once, with evidence and another option. You
decide, and then it does what you decided.

## Choose how much process

Maestro chooses the mode by the risk. Small work that is easy to undo is `direct`. Work that may take several conversations is
`assisted`. Security, data, production, public contracts, and work across components are `governed`.

| You want | Say |
| --- | --- |
| speed, and you check the result yourself | "do it directly" |
| to see the plan before any code | "plan it first" |
| every step with evidence | "treat this as governed" |
| a finished product without questions on the way | "build it to the end" or `/autopilot`: you approve one proposal at the start |

Maestro may choose a stricter mode than you asked for when the work is risky. It tells you why. It never chooses a lighter one
without asking. The default of a project is `defaults.execution_mode` in `.workspace/methodology.yaml`.

## Know who decides

You decide what the product is: scope, priorities, acceptance, the look, and the choices that are hard to undo. Maestro
decides the details inside those limits and writes down why
([decision rights](.workspace/framework/docs/operating-model.md#decision-rights)).

It always asks before it creates a coder or lets one write in more places, skips QC, lowers the severity of a blocking bug,
destroys data, deploys, or sends anything to a remote repository
([all gates](.workspace/framework/rules/11-approval-gates.md)).

## Split large work

```text
Initiative -> Epic -> Task -> Subtask
```

Maestro splits a large request before anybody writes code. Each task has its own acceptance criteria, so you can review and
accept it alone. Read the list first and change it: that is cheaper than changing code. A subtask that needs its own
subtasks becomes a task.

## Stop today, continue later

Before you leave a long conversation, say "save the state, I will continue later". Maestro writes a hand-over note with what
is done, what you decided, and the next step. In the next conversation say "continue". It reads the note instead of the old
conversation and does not ask again what you have decided.

A colleague can continue in the same way: tasks, knowledge, and hand-over notes are in Git. Only `.workspace/local/` and the session notes
stay on your machine.

## Check the result

"Done" comes with proof: a command with its output, a screenshot, or a test report. When Maestro cannot reach something, such
as a production system, a device, or private data, it does not claim success. It gives you a short list of checks. Say what
you found: a failed check becomes a bug with a cause, not just another attempt.

## Keep its knowledge correct

- Correct a wrong statement as soon as you see it. The correction is kept for the next conversations.
- Say a convention once, for example "amounts are whole numbers, in cents". It is recorded as a project convention and wins over
  Maestro's own standards, except those that protect safety and correctness.
- After a large change that was made without Maestro, say "update your knowledge of <component>".

## Put things in the right place

- [folder-guide.md](.workspace/framework/docs/folder-guide.md) lists every folder, who writes it, and where a new thing goes.
- Official documents are in `docs/` only. `.workspace/` holds facts and indexes, not a second copy.
- Name a component after what it does for the business: `shop-checkout-service`, `shop-web-app`, `shop-design-system`. Names
  such as `backend`, `common`, `utils`, or `service-1` say nothing.
- Passwords and keys go in your local `.env`, never in the chat and never in a document.

## Keep it fast

- Claude Code loads the description of every installed skill into every conversation. After onboarding, run
  `python3 .workspace/framework/scripts/skills-focus.py --suggest` to see which ones your stack needs, and `--apply` to set the others aside.
  `--restore all` brings them back.
- `/access-mode full` stops the question before every command and edit. The guards and the approval gates stay.
- `/progress` shows the current task and what waits for you. `/overview` gives the whole picture.
