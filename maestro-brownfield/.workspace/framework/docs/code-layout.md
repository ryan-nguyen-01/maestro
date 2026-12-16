# Code Layout Standard (Feature-based + Layered)

**The existing project wins.** A component keeps the folder layout, naming, and layering it already has:
onboarding records them in `.workspace/knowledge/conventions.md`, and that record overrides this page
(R-006-19). Never move or re-layer working code to match it. Use this page only for a new component that
has no precedent in the project, adapting names to its stack idiom.

Principle: **organize by feature (vertical slice), layer inside each feature, share cross-cutting code
in core/shared.** A feature owns its API, business logic, data access, types, and unit tests together.

## Workspace roots

```text
source/      the project's code: one folder per service, app, or shared package
intake/      raw material to triage (specs, bug reports, logs) — never code
```

A new component goes in its own folder under `source/`, self-contained, with the same internal layout as its
siblings; contracts and types it shares go wherever the project already keeps shared code.

## New backend service — `source/<service>/`

```text
source/<service>/
├── src/
│   ├── modules/<feature>/          one folder per feature (vertical slice)
│   │   ├── <feature>.controller.*  API/route layer (HTTP in/out, validation)
│   │   ├── <feature>.service.*     business logic / use-cases
│   │   ├── <feature>.repository.*  data access (DB/ORM/queries)
│   │   ├── <feature>.dto.*         request/response shapes
│   │   ├── <feature>.types.*       domain types/entities for the feature
│   │   └── <feature>.spec.*        unit tests next to the code
│   ├── core/                       config, db connection, logger, error handling, bootstrap
│   ├── shared/                     cross-feature utils, guards, middleware, interceptors
│   └── main.*                      entrypoint / app wiring
├── tests/                          integration + e2e for this service
├── <package manifest>              package.json / pyproject.toml / go.mod ...
├── .env.example                    documented env vars (never commit real .env)
└── README.md                       what it is + local run commands
```

## New frontend app — `source/<app>/`

```text
source/<app>/
├── src/
│   ├── features/<feature>/         vertical slice per feature
│   │   ├── components/             feature-scoped UI components
│   │   ├── hooks/                  feature hooks
│   │   ├── api/                    data fetching/mutations for the feature
│   │   ├── <feature>.types.*
│   │   └── <feature>.test.*
│   ├── shared/                     design-system usage, ui primitives, lib, hooks, utils
│   ├── app/  (or pages/)           routes/screens (framework router)
│   ├── styles/                     tokens/theme/global styles
│   └── main.* / entry              app bootstrap
├── public/ (or assets/)
├── tests/                          component/e2e tests
├── .env.example
└── README.md
```

## New shared package — `source/<package>/`

```text
source/<package>/
├── src/
│   ├── <area>/                     grouped by capability
│   └── index.*                     public API (export surface)
├── tests/
├── <package manifest>
└── README.md
```

## Infra & cross-component tests

Extend the Dockerfiles, pipelines, manifests, and test suites the project already has, where they are. When
it has none and the task needs one, propose the location in the plan. Deployment stays a separate step the
user asks for.

## Naming & conventions

```text
- kebab-case folders; file names follow the stack idiom (PascalCase components, etc.).
- One feature = one module folder; do not scatter a feature across unrelated layers.
- Dependencies point inward: controller → service → repository; core/shared never import a feature.
- Co-locate unit tests with the code; integration/e2e live in the component or root tests/.
- Public contracts (API DTOs, shared types) are explicit; shared code goes to shared/ or the project's shared package.
```

## Right-sizing (MVP vs production)

```text
MVP:        fewer modules, repository may wrap the ORM directly, light shared/, skip premature splits.
Production: stricter layer boundaries, explicit interfaces/ports where it pays off, observability and
            error handling in core/, contract tests in tests/.
Pick the depth from the task's stated scope; do not over-engineer an MVP.
```

## Stack mapping (keep the shape, use the idiom)

```text
NestJS    : modules/<feature> with *.module/controller/service/repository — native fit.
FastAPI   : modules/<feature> with routers/services/repositories; core/ for settings/db.
Express/Koa: same module shape, explicit layers.
Go        : internal/<feature> packages with handler/service/repo; cmd/ for main.
Next.js   : src/features/<feature> + app/ router; shared/ for ui/lib.
React/Vue : src/features/<feature> + shared/ design system.
```
