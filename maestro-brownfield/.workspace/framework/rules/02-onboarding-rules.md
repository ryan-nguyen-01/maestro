# R-002: Onboarding Rules

## Applies to

Onboarding, Coordinator, Memory Update.

## Rules

```text
R-002-01: Onboarding scans and writes memory only.
R-002-02: Onboarding must not modify application source code.
R-002-03: Onboarding must not create active coder agents.
R-002-04: Onboarding must detect repository type, services/modules, stack, dependencies, APIs, DB, CI, environment hints, and test policy.
R-002-05: Onboarding must write Project Brain, Component Registry, Test Policy, and Component Knowledge files.
R-002-06: Onboarding must produce agent candidates that require user approval.
R-002-07: Onboarding must not store secrets from env or config files.
R-002-08: If test policy evidence is unclear, mark unknown and require approval before creating tests.
R-002-09: Onboarding must scan intake/ (user-provided reference docs) in addition to source code. Every fact extracted from intake/ must cite source: "intake/<relative-path>".
R-002-10: Onboarding must write .workspace/registry/inputs.yaml listing every file under intake/ with path, category, summary, mtime, and confidence.
R-002-11: When intake/ and source code conflict on a fact, code wins for technical/current state; intake/ wins for intent/target state. Conflict must be recorded in project.yaml.conflicts[] with both sources.
R-002-12: A file that the user put under intake/ is read-only for Onboarding: never commit, modify, move, or delete it. The only file it keeps beside the user's documents is the index, docs/INDEX.md (/intake).
R-002-13: Onboarding must support three refresh granularities: full (/onboard), partial-service (--refresh <service>), partial-inputs (--refresh inputs or --scan --inputs). Prefer the smallest granularity that covers the change.
R-002-14: Partial inputs refresh must skip files whose mtime <= indexed_mtime and content hash matches, to avoid token waste. When a tracked inputs file is deleted, onboarding must remove its inputs-index row and any memory entries citing its path.
R-002-15: Partial inputs refresh must not touch components.yaml, test-policy.yaml, agents.yaml, or .workspace/knowledge/components/<component-id>.yaml sections that are not contracts-related.
R-002-16: Onboarding must classify universal project archetypes without forcing a single category: backend-api, frontend-web, mobile-app, desktop-app, cli-tool, library-sdk, data-pipeline, ml-model, infra-iac, embedded-firmware, docs-site, docs-and-templates, plugin-extension, monorepo-platform, workflow-framework, or unknown.
R-002-17: Onboarding must run a signature scan before deep reads: file tree shape, manifests, lockfiles, component roots, app/package roots, route/API/schema files, test config, CI/deploy config, and inputs-index.
R-002-18: Onboarding must record source_layout and generated_or_vendor_roots so future agents can skip heavy directories safely.
R-002-19: Onboarding must write context_economy defaults and context hints in Project Brain, Memory Index, and component knowledge files.
R-002-20: Onboarding must prefer structured parsers or manifest semantics over ad hoc string scans when the format is known.
R-002-21: Onboarding must mark unknown rather than infer service boundaries, test requirements, or deployment surfaces from weak evidence.
R-002-22: Onboarding must record enough evidence paths for each archetype and boundary decision so future agents do not rescan unrelated files.
R-002-23: For project types without application source (docs-only, infra-only, workspace-control-plane), onboarding must still create a coherent profile and mark coding surfaces as none or scoped to the relevant artifact type.
```

## Required artifacts

```text
.workspace/knowledge/project.yaml
.workspace/registry/components.yaml
.workspace/knowledge/test-policy.yaml
.workspace/knowledge/components/<component-id>.yaml
```

## Violation handling

Reject generated coder creation until onboarding artifacts exist and are coherent.

## Deep project intelligence rules

R-002-D01: Onboarding must scan reusable assets before proposing coder agents.
R-002-D02: Onboarding must identify project-specific coding conventions from repeated evidence, not generic assumptions.
R-002-D03: Onboarding must record business and technical flows when entrypoints and service interactions provide enough evidence.
R-002-D04: Every reusable asset, convention, flow, and anti-pattern must include evidence paths and confidence.
R-002-D05: Onboarding must write deep intelligence to project.yaml, component knowledge files, common/generics.md, conventions.md, and architecture.md where relevant.
R-002-D09: PRODUCT IDENTITY CLOSES THE LOOP. Onboarding must end with product identity configured or
  an explicit user deferral: infer candidates from evidence (repo/package/README/service names),
  PROPOSE with evidence, and ask ONE short question. Only the user's confirmation writes
  project.yaml.product (official designation — never self-assigned silently, never left null without
  asking). The coordinator re-asks once per session while unconfigured.
R-002-D07: INTAKE TRIAGE precedes learning: classify every dropped file; secret-risk files are flagged
  and their contents never quoted into artifacts (R-013); source code found in docs/ requires user
  confirmation before being treated as a component; docs conflicting with code are stale-candidates
  (code is runtime truth, R-018) until the user confirms. Triage is non-destructive.
R-002-D08: BASELINES: record a git baseline (clean commit) before the first code task and a test
  baseline (existing suite pass/fail) during onboarding, so every later diff and regression is
  attributable.
R-002-D06: Onboarding must not paste large source files, secrets, env values, tokens, or noisy logs into memory.
R-002-D09: PRODUCT IDENTITY CLOSES THE LOOP. Onboarding must end with product identity configured or
  an explicit user deferral: infer candidates from evidence (repo/package/README/service names),
  PROPOSE with evidence, and ask ONE short question. Only the user's confirmation writes
  project.yaml.product (official designation — never self-assigned silently, never left null without
  asking). The coordinator re-asks once per session while unconfigured.
R-002-D07: If deep scan is incomplete, project.yaml must mark deep_project_intelligence.status as partial, not complete.
