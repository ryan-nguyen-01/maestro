<<<<<<< core
update them. They reflect the current architecture: Direction gate, prerequisites, decomposition,
real-user QC, Git-flow.
=======
update them. They reflect the current architecture: prerequisites, decomposition, real-user QC,
Git-flow. This variant has no Direction/Blueprint gate — the product already exists.
>>>>>>> pack
<<<<<<< core
  CL -->|idea or greenfield| DG["Direction gate: Blueprint approval"]
  CL -->|approved spec| TA["Task Analysis"]
  DG -->|approved| TA
=======
  CL -->|product-component task| TA["Task Analysis"]
>>>>>>> pack
<<<<<<< core
  I["Idea or task"] --> DG{"Idea or greenfield?"}
  DG -->|yes| BP["Blueprint gate: scope, architecture, stack, UI-UX. User approves. R-019-0a"]
  DG -->|approved spec| TA
  BP -->|approved| TA["Task Analysis: AC plus decompose. R-022"]
=======
  I["Task: HLD, LLD, ticket, bug, or direct text"] --> TA["Task Analysis: AC plus decompose. R-022"]
>>>>>>> pack
