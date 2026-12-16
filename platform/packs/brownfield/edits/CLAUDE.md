<<<<<<< core
2. Mandatory gates       Direction gate for ideas & greenfield (R-019-0a); approval gates (R-011)
=======
2. Mandatory gates       approval gates (R-011); every step confirms with the user (no autopilot here)
>>>>>>> pack
<<<<<<< core
  - Before building an idea/greenfield product — run the Direction gate (Blueprint) and get user approval first, even in normal chat without a command (R-019-0a, workflow.md §6.0). Do not jump from a raw idea to coding.
=======
  - Before starting anything the task text does not cover: this product already exists, so ask instead of inferring. For a new product idea, ask whether it belongs here at all
>>>>>>> pack
<<<<<<< core
| "build cho tôi app ..." (new idea) | Direction gate (blueprint) first, then the pipeline |
=======
| "build cho tôi app ..." (a brand-new idea) | ask first: a new component for source/, or a separate greenfield product? Brownfield has no Direction gate |
>>>>>>> pack
<<<<<<< core
### Step 0.5: Direction gate (Blueprint) — idea/greenfield, normal chat included

```text
If the user describes an idea / greenfield product to build (in natural language, with no approved
spec/blueprint) — even without typing a command — run the Direction gate BEFORE coding (workflow.md
§6.0, R-019-0a): propose scope (MVP vs production), architecture (monolith vs microservices), tech
stack, features → acceptance criteria, and a UI/UX prototype for UI products; get the user's approval.
Build only when the blueprint is approved. A precise, already-approved spec/ticket skips this and goes
straight to task-analysis; a raw idea may NOT jump straight to coding.
```

=======
>>>>>>> pack
<<<<<<< core
intake/                        ← External references awaiting curation
=======
source/                        ← The existing project's code: one folder per service, app, or package, its own layout kept
intake/                        ← Raw material from the user: specs, bug reports, logs, data dumps; never the project's code
>>>>>>> pack
<<<<<<< core
| "tôi vừa thả tài liệu/bug log vào docs" | intake triage |
=======
| "tôi vừa thả tài liệu/bug log vào intake" | intake triage |
>>>>>>> pack
