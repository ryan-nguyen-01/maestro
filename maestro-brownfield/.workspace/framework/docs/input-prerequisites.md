# Input Prerequisites & Refusal

Every phase and every coder type needs specific inputs (documents/artifacts) before it can act. When a
required input is missing or insufficient, the agent **refuses and reports the gap** instead of guessing
(Four Karpathy principle 3). The coordinator surfaces the gap to the user during normal chat so they
know exactly what to produce to advance.

Contract: `.workspace/framework/rules/21-input-prerequisites-rules.md` (R-021).

## Prerequisites by phase

| Phase / agent | Required inputs | Produced by |
|---------------|-----------------|-------------|
| task-analysis | the request; for a product feature: requirements (user stories / acceptance criteria or a clear spec) | business-analyst (BA docs) / blueprint / user |
| solution-architect | task-analysis.yaml; requirements + NFR for architecture decisions | task-analysis, business-analyst |
| coder-leader / coders | task-analysis.yaml with acceptance_criteria; architecture/contracts per coder type (below); test-policy | task-analysis, solution-architect, BA |
| qc-runner | acceptance criteria; qc-handoff.md | task-analysis (AC), qc-handoff |

## Prerequisites by coder type

Legend of standard documents (each has a template under `.workspace/framework/templates/`):
BA = BA docs (user stories/acceptance criteria, business rules) · HLD = High-Level Design (`hld`) ·
LLD = Low-Level Design (`lld`) · API = API contract (endpoints/DTOs; api-designer/HLD-LLD) ·
DATA = data model/schema (LLD + coder-database) · UX = approved UI/UX prototype + tokens
(`docs/experience/wireframes/`) · ERR = Error Code Catalog (`error-catalog`) · NFR = non-functional
requirements (`nfr`) · TP = test policy.

| Coder type | Required documents (must be present + approved) | Missing → produce with |
|------------|--------------------|------------------------|
| **Frontend coder** | BA (stories + acceptance criteria) · **UX** (approved prototype + design tokens) · **API** contract · **ERR** (error code catalog, to render error states/messages) · i18n keys when localized · TP | business-analyst · ui-ux-designer · api-designer · error catalog owner (backend/solution-architect) |
| **Backend / service coder** | **HLD** · **LLD** · **API** contract (endpoints/DTOs) · **DATA** (data model/schema) · BA business rules · **ERR** (codes to return) · **NFR** (perf/security) · TP | solution-architect (HLD/LLD) · api-designer · coder-database · business-analyst · error catalog |
| **coder-data** | **DATA**/LLD (schema) · BA business rules · entity definitions · ERR (so seeded error-path data is valid) | coder-database · business-analyst · `intake/domain/` |
| **coder-database** | **DATA model / entities** (domain glossary, LLD/HLD) · migration policy · NFR (volume) | solution-architect / database-architect · `docs/architecture/`, `intake/domain/` |
| **coder-infra** | **HLD** · **NFR** (availability/scale/security) · deployment target | solution-architect / cloud-architect · nfr doc · `docs/architecture/` |

> HLD = `docs/architecture/high-level-design/` (template `hld`); LLD =
> `docs/architecture/low-level-design/` (template `lld`); ERR = Error Code Catalog (template
> `error-catalog`, shared by FE+BE); UX = `docs/experience/wireframes/`. BA docs follow the BA
> Documentation Standard (`.workspace/framework/docs/ba-documentation-standard.md`). A document that is
> stale, draft, unapproved, or contradictory does NOT satisfy the prerequisite (R-021-02).

## Refusal protocol (structured "blocked: missing_prerequisites")

When a required input is missing, the agent must NOT proceed or invent it. It returns:

```yaml
decision: blocked
reason: missing_prerequisites
missing:
  - doc: "API contract"
    why: "the backend endpoints/DTOs for this feature are not specified"
    produce_with: "api-designer / solution-architect, or provide docs/architecture/low-level-design or intake/api"
  - doc: "data model (LLD)"
    why: "entities/relationships needed to write the repository layer are undefined"
    produce_with: "coder-database / database-architect, or docs/architecture/low-level-design"
present: ["task-analysis.yaml (acceptance_criteria)", "test-policy.yaml"]
next_action: "produce the missing docs (run the listed agents/commands), then resume"
```

"Insufficient" counts as missing: a stale, draft, unapproved, or contradictory document does not satisfy
a prerequisite. Approved/authoritative only (doc precedence, R-018).

## Coordinator readiness (normal chat)

On any request that implies a step, the coordinator computes required-vs-present inputs for that step and,
if anything is missing, replies with: what the user wants → which step, what is present, what is MISSING
(with how to produce each), and the single next action. It does not silently route into a step whose
prerequisites are unmet.

## Exceptions

```text
- direct/trivial work the user explicitly scopes may proceed with the user as the source of missing facts,
  recorded as an assumption (still never invent secrets, contracts, or acceptance criteria).
- autopilot satisfies prerequisites in order via the blueprint gate and the pipeline; if it cannot
  produce a prerequisite without the user (real credential, business decision), it hits a hard-stop (R-019-05).
```
