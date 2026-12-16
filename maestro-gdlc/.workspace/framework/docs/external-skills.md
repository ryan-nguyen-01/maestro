# External Skills

Most technical skills in `.claude/skills/` are third-party instructions from skills.sh and GitHub. This page says where
each fact about them lives, what to check before you add or update one, and how to do it.

## Where each fact lives

| Question | Source |
| --- | --- |
| Which skills are installed, by domain? | [skill-catalog.md](skill-catalog.md) (generated) |
| Which skill for which stack, and at what risk? | [.workspace/registry/skills.yaml](../../registry/skills.yaml) |
| Where did a skill come from, and which version is it? | `skills-lock.json` (`source`, `computedHash`) |
| How does an agent choose and combine skills? | [R-014](../rules/14-skill-composition-rules.md), [skill-composition.md](skill-composition.md) |

A skill with `source: maestro-local`, or with no entry in the lock file, has no upstream: it was written for Maestro or
for this project.

## Before you add or update one

A skill is a set of instructions, sometimes with scripts, and it runs with the permissions of the agent that loads it.

- Read `SKILL.md` and every bundled script first. Refuse one that asks for secrets, hides instructions, or overrides
  workflow rules.
- Read its security audit on skills.sh. `npx skills` runs that check itself before it installs; `DISABLE_TELEMETRY=1` and
  `DO_NOT_TRACK=1` switch off the check together with the telemetry, so when you set one of them, open the audit yourself.
- Prefer the vendor's own skill, and keep one skill per concern: two ORM or two state-management skills give
  conflicting advice (R-014-14).
- Get the user's approval. Adding, updating, and removing skills, and changing a risk entry, are approval-gated; the
  contract is `/manage-skills` ([.claude/commands/manage-skills.md](../../../.claude/commands/manage-skills.md)).

## Add a skill

1. Find it: `npx skills find <topic>`.
2. After the checks above and the user's yes, install it for this project only:
   `npx skills add <owner/repo> --skill <name> -a claude-code --copy`. This creates `.claude/skills/<name>/` and its entry
   in `skills-lock.json`.
3. Run `python3 .workspace/framework/scripts/build-skill-catalog.py`. It gives the skill a `category:` and rebuilds the catalog. That line
   makes `npx skills list` report the skill as `modified`, which is expected.
4. In the policy part of `skills.yaml`, above the generated catalog:
   - add the skill to the `skill_groups` entry whose evidence should select it, or no coder will ever get it;
   - when the audit rates it medium or higher, add a `skills:` entry with `risk` and a one-line `note`; `high` and
     `critical` also get `requires_user_approval: true`.
5. Run `python3 .workspace/framework/scripts/selftest.py` and record the change in the project's changelog.

Existing coders keep their skills. Agent Factory decides again the next time a coder is created or updated (R-014-16).

## Update a skill

`npx skills check` lists available updates without writing anything. Update one skill at a time with
`npx skills update <name>`, read the diff before you keep it, then repeat steps 3 and 5. Each `high` or `critical` skill
needs its own approval.

## Fewer skills

`python3 .workspace/framework/scripts/skills-focus.py` archives the skills that the project's stack does not need, so the agent has fewer
descriptions to read; `--restore <name>` brings one back.

## Related

- [skill-guide.md](skill-guide.md): what a skill is, and how to write one for this project
- [customization-guide.md](customization-guide.md): every other extension point
