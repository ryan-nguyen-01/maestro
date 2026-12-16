<<<<<<< core
Do not copy `.claude/` into each component. Product code lives in registered roots (`apps/`,
`services/`, `packages/`, `infra/`, `tests/`), official product docs live in `docs/`, and external
references awaiting curation live in `intake/`.
=======
Do not copy `.claude/` into each component. The existing project's code lives under `source/` (one
folder per service/app/package, keeping the repo's own internal layout), and raw user material
(specs, bug reports, logs, dumps) awaiting triage lives under `intake/`.
>>>>>>> pack
<<<<<<< core
docs/             Official product and engineering documentation
apps|services|packages|infra|tests/  Product implementation
deliverables/     Non-code outputs: research, written content, data exports
=======
source/           The existing project's code, its own layout kept
>>>>>>> pack
<<<<<<< core
intake/           External/user-provided references awaiting curation
=======
intake/           Raw material from the user: specs, bug reports, logs, data dumps
>>>>>>> pack
<<<<<<< core
- Not a sandbox. Product code lives in registered roots such as `apps/`, `services/`, `packages/`,
  `infra/`, and `tests/`; each component follows the repository strategy declared by the project.
=======
- Not a sandbox. The project's code lives in `source/<component>/`; each component keeps its own repository strategy.
>>>>>>> pack
