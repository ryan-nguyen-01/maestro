<<<<<<< core
Product code stays where the project keeps it; register component paths in `.workspace/registry/components.yaml`.
Official product documents belong in `docs/`. Do not store secrets or long logs in `.workspace/`.
=======
Agent definitions belong in `agents/` (mission, tools, prompts, memory, knowledge); the host
application in `app/`; behavior eval suites in `evals/`; cross-cutting tests in `tests/`. Official
product documents belong in `docs/`. Do not store secrets or long logs in `.claude/` or `.workspace/`.
>>>>>>> pack
