#!/usr/bin/env python3
"""Build the Maestro templates: this platform (the core) plus one pack each, packs/<name>/.

Each template is a self-contained folder beside platform/ (own CLAUDE.md, .claude/, .workspace/). A pack says what the
template keeps of the core (pack.yaml), what it adds (files/), and which sentences of the core read differently in it
(edits/). Templates are GENERATED: never edit them by hand; change the core or the pack and rebuild. packs/README.md
explains the parts of a pack.

Usage:
  python3 scripts/build-variant.py sdlc            # build one template
  python3 scripts/build-variant.py --all           # build every pack
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "packs"
FRAMEWORK = ".workspace/framework"
RECORD = f"{FRAMEWORK}/VARIANT.yaml"  # what a build says about the template it made
LOCK = ".workspace/install.json"  # fingerprints of the template's files, for a later update of a copy
ENTRY_DOCS = ("CLAUDE.md", "AGENTS.md")
PACK_KEYS = {"name", "display_name", "output", "purpose", "role", "methodology_default", "execution_mode_default",
             "quickstart_idea", "instructions", "entry_docs", "references", "structure", "skills", "agents", "commands_exclude",
             "remove", "profile", "user_orders"}


def COPY_IGNORE(dir_: str, names: list[str]) -> set[str]:
    """copytree ignore: junk everywhere, and what only the platform has: the packs and the build scripts."""
    ignored = {n for n in names if n in {".git", "__pycache__", ".DS_Store", ".agent"} or n.endswith(".pyc")}
    d = Path(dir_)
    if d == ROOT:
        ignored |= {n for n in names if n in {"packs", "scripts"}}
    return ignored


def content_digest(bundle: Path) -> str:
    """sha256 over the bundle's tracked content (paths + bytes), VARIANT.yaml and local/derived files
    excluded. Same source -> same digest, so a rebuild with no change leaves VARIANT.yaml untouched, and
    a digest mismatch means the generated template was edited by hand (scripts/repo-check.py)."""
    h = hashlib.sha256()
    for p in sorted(bundle.rglob("*")):
        rel = p.relative_to(bundle)
        r = rel.as_posix()
        if not p.is_file() or r in (RECORD, LOCK) or {"__pycache__", ".git"} & set(rel.parts):
            continue
        if p.name == ".DS_Store" or p.suffix == ".pyc":
            continue
        if r.startswith(".codex/marketplace/plugins/") and "/skills/" in r:
            continue  # gitignored copies rebuilt from .claude/skills
        if r.startswith(".workspace/local/") and p.name != "README.md":
            continue  # local-only state
        h.update(r.encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return "sha256:" + h.hexdigest()


def previous_variant(bundle: Path) -> dict[str, str]:
    """content_digest + generated_at recorded by the last build of this bundle (empty when none)."""
    f = bundle / RECORD
    text = f.read_text(encoding="utf-8") if f.is_file() else ""
    return {k: v.strip().strip('"') for k, v in re.findall(r"(?m)^(content_digest|generated_at):[ \t]*(.+)$", text)}


# Structure groups: folders a template carries only when its manifest selects them. Right-sizes each
# template so e.g. lite/brownfield do not ship enterprise scaffolding (R-018 single source: the
# platform keeps everything; templates prune).
STRUCTURE_GROUPS: dict[str, dict] = {
    "component-roots": {
        "dirs": ["apps", "services", "packages", "infra", "tests"],
    },
    "inputs": {"dirs": ["inputs"]},
    "deliverables": {"dirs": ["deliverables"]},
    "docs-delivery": {"dirs": ["docs/product", "docs/requirements", "docs/quality", "docs/delivery", "docs/architecture"]},
    "docs-experience": {"dirs": ["docs/experience"]},
    "docs-operations": {"dirs": ["docs/operations"]},
    "docs-enterprise": {"dirs": ["docs/governance/enterprise-agent-governance", "docs/governance/agentic-enterprise"]},
    "design-decision": {"dirs": [".workspace/design", ".workspace/decision"]},
    "observability": {"dirs": [".workspace/observability"], "instr": "observability/index.yaml"},
    "governance": {"dirs": [".workspace/governance"], "instr": "governance/index.yaml"},
    "work-program": {"dirs": [".workspace/work/initiatives", ".workspace/work/epics"]},
}


# Template seed for .workspace/knowledge/project.yaml: the platform's copy describes the maestro framework
# repo itself; a template must start knowing NOTHING about the product (onboarding fills these blocks).
NEUTRAL_KNOWLEDGE_BLOCKS = {
    "freshness": """freshness:
  repo_reference: "unknown"
  memory_epoch: 1
  stale: true
  stale_reasons:
    - "Not onboarded yet: run /onboard once the product has code or reference docs."
  partial_rescan_targets: []
  # Drift detection fields consumed by Coordinator startup.
  last_indexed_at: ""
  stale_after_days: 14
  tracked_paths: []               # empty = the scan_roots of .workspace/registry/components.yaml and inputs.root (R-001-13)
  last_drift_check_at: ""
  last_drift_check_result: "unknown"

""",
    "project": """project:
  name: null                      # written by onboarding only after the user confirms (R-002-D09)
  slug: null
  repository_type: "unknown"
  primary_languages: []
  frameworks: []
  package_managers: []
  generated_at: null
  generated_by: "template seed - needs onboarding (say: phan tich du an nay / analyze this project)"
""",
    "project_profile": """project_profile:
  archetypes: []
  confidence: "unknown"
  evidence: []
  source_layout:
    service_roots: []
    app_roots: []
    package_roots: []
    shared_code_roots: []
    infra_roots: []
    data_roots: []
    docs_roots: []
    generated_or_vendor_roots: []
  critical_manifests: []
  boundary_strategy: "unknown"
  onboarding_scan_profile: "signature-first"
""",
    "architecture": """architecture:
  summary: "Needs onboarding."
  services: []
  shared_libraries: []
  databases: []
  queues: []
  external_integrations: []
""",
    "deep_project_intelligence": """deep_project_intelligence:
  status: "empty"                 # onboarding fills assets, conventions, flows, reuse rules, anti-patterns with evidence
""",
}


TIMELINE_SEED = """# Workspace Timeline

Human-readable milestones of this product. Workflow events are appended to `events.jsonl`; Git holds the exact
content changes.

## Milestones

None yet.
"""


def neutralize_state(out: Path) -> None:
    """The platform's own design records and history stay in the platform: a template starts with none."""
    for rel in ("docs/architecture/decisions", "docs/architecture/high-level-design"):
        for p in (out / rel).glob("MAESTRO-*.md"):
            p.unlink()
        if (out / rel).is_dir() and not any((out / rel).iterdir()):
            (out / rel).rmdir()
    for rel, key in ((".workspace/decision/index.yaml", "decisions"), (".workspace/design/index.yaml", "designs")):
        p = out / rel
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            p.write_text(re.sub(rf"(?m)^{key}:\n(?:  .*\n)+", f"{key}: []\n", text, count=1), encoding="utf-8")
    history = out / ".workspace" / "history"
    (history / "framework-changelog.md").unlink(missing_ok=True)
    (history / "timeline.md").write_text(TIMELINE_SEED, encoding="utf-8")
    (history / "events.jsonl").write_text("", encoding="utf-8")


def neutralize_project_knowledge(path: Path) -> None:
    """Replace product-specific top-level blocks with the neutral seed (idempotent)."""
    text = path.read_text(encoding="utf-8")
    for key, block in NEUTRAL_KNOWLEDGE_BLOCKS.items():
        text = re.sub(rf"(?ms)^{key}:\n.*?(?=^\S|\Z)", block + "\n", text, count=1)
    path.write_text(re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n", encoding="utf-8")


README_TALK = """3. **Talk.** Run `claude` or `codex` in the folder and say what you want, in your own language: "analyze this project",
   "build me an app that …", "fix this bug: …", "what is the status?". You need no commands; the shortcuts are in
   [COMMAND.md](COMMAND.md).

**With Codex:** accept the trust prompt, then type `/hooks` and trust the Maestro hooks. Until then, the guards that block
secrets and destructive commands do not run.

"""
README_INSTALL = """## Add it to a project that already exists

Your code stays where it is:

```bash
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app --dry-run   # show the plan, change nothing
python3 .workspace/framework/scripts/apply-to.py ~/work/my-app             # do it
```

Only Maestro's own files are replaced. Your code, documents, `CLAUDE.md`, `README.md`, agents, commands, skills, hooks, and
settings stay, and so does everything that Maestro has learned about your product. A backup is in
`.workspace/local/apply-backups/`. To change to another template, run that template's `apply-to.py` with
`--switch-variant`.

### Update it later

With a copy of the Maestro repository on your machine: `git pull` there, then `python3 maestro/update.py <your project>`. Or in
your project, on any machine:

```bash
python3 .workspace/framework/scripts/maestro-update.py --check   # is there a newer version? changes nothing
python3 .workspace/framework/scripts/maestro-update.py           # show the plan, ask, update
```

`.workspace/install.json` records the template, the version, and the source. Keep it in Git.

"""
README_USE = """## Keep it fast

Every conversation loads the description of every installed skill. After onboarding, keep only what your stack needs:

```bash
python3 .workspace/framework/scripts/skills-focus.py --suggest       # show which skills would stay
python3 .workspace/framework/scripts/skills-focus.py --apply         # set the others aside
python3 .workspace/framework/scripts/skills-focus.py --restore all   # bring them back
```

## Find your way

| You want to know | Look at |
| --- | --- |
| what each folder holds | [folder-guide.md](ENGINE/docs/folder-guide.md) |
| how a request becomes a finished result | [visual-flow.md](ENGINE/docs/visual-flow.md) |
| how to add your own agent, skill, rule, or command | [customization-guide.md](ENGINE/docs/customization-guide.md) |
| whether the workspace is in order | `python3 .workspace/framework/scripts/selftest.py` |

An upgrade replaces Maestro's own files, so add files of your own instead of changing those. Your own instructions go at
the end of `CLAUDE.md` and `AGENTS.md`, below the last line: they stay.
"""


def parse_manifest(path: Path) -> dict:
    """Minimal parser for the variant manifest format (scalars, inline lists, profile: | block)."""
    text = path.read_text(encoding="utf-8")
    data: dict = {"skills": {"categories": "all", "include": [], "exclude": []}}
    unknown = set(re.findall(r"(?m)^(\w+):", text)) - PACK_KEYS
    if unknown:
        sys.exit(f"ERROR: {path.parent.name}/{path.name}: unknown key(s) {sorted(unknown)} (known: {sorted(PACK_KEYS)})")

    def scalar(key: str) -> str | None:
        """`key: "quoted value"` or `key: bare value`, either with an optional trailing # comment."""
        m = re.search(rf'(?m)^{key}:[ \t]*(?:"([^"\n]*)"|([^"\n#]*?))[ \t]*(?:#.*)?$', text)
        if not m:
            return None
        val = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        return val or None

    for key in ("name", "display_name", "output", "purpose", "methodology_default", "execution_mode_default",
                "quickstart_idea", "instructions", "role", "entry_docs", "references", "user_orders"):
        val = scalar(key)
        if val:
            data[key] = val

    skills_m = re.search(r"(?ms)^skills:\n(.*?)(?=^\S|\Z)", text)
    if skills_m:
        body = skills_m.group(1)
        cat_m = re.search(r"categories:\s*(\[[^\]]*\]|all)", body)
        if cat_m:
            raw = cat_m.group(1)
            data["skills"]["categories"] = (
                "all" if raw == "all" else [c.strip() for c in raw.strip("[]").split(",") if c.strip()]
            )
        for lk in ("include", "exclude"):
            lm = re.search(rf"{lk}:\s*\[([^\]]*)\]", body)
            if lm:
                data["skills"][lk] = [c.strip() for c in lm.group(1).split(",") if c.strip()]

    data["specialists_none"] = bool(re.search(r"(?m)^agents:\n  specialists: none", text))
    rm_m = re.search(r"(?m)^remove:[^\n]*\n((?:  - .*\n)+)", text)
    data["remove"] = re.findall(r'(?m)^  - "?([^"\n#]+?)"?[ \t]*(?:#.*)?$', rm_m.group(1)) if rm_m else []
    ce_m = re.search(r"(?m)^commands_exclude:\s*\[([^\]]*)\]", text)
    data["commands_exclude"] = [c.strip() for c in ce_m.group(1).split(",") if c.strip()] if ce_m else []
    st_m = re.search(r"structure:\s*(\[[^\]]*\]|full)", text)
    if st_m:
        raw = st_m.group(1)
        data["structure"] = "full" if raw == "full" else [c.strip() for c in raw.strip("[]").split(",") if c.strip()]
    else:
        data["structure"] = "full"

    prof_m = re.search(r"(?ms)^profile:\s*\|\n(.*)\Z", text)
    if prof_m:
        lines = prof_m.group(1).splitlines()
        data["profile"] = "\n".join(l[2:] if l.startswith("  ") else l for l in lines).strip() + "\n"
    return data


def taxonomy_categories() -> dict[str, list[str]]:
    """category -> [skill names] from the generated skill taxonomy."""
    text = (ROOT / ".workspace" / "registry" / "skill-taxonomy.yaml").read_text(encoding="utf-8")
    cats: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        m = re.match(r"^  ([a-z0-9-]+):\s*$", line)
        if m:
            current = m.group(1)
            cats[current] = []
            continue
        m = re.match(r'^      - "([^"]+)"\s*$', line)
        if m and current:
            cats[current].append(m.group(1))
    return cats


def resolve_keep_skills(manifest: dict) -> set[str] | None:
    """None = keep everything."""
    sk = manifest["skills"]
    if sk["categories"] == "all" and not sk["exclude"]:
        return None
    cats = taxonomy_categories()
    keep: set[str] = set()
    selected = cats.keys() if sk["categories"] == "all" else sk["categories"]
    for cat in selected:
        if cat not in cats:
            sys.exit(f"ERROR: manifest category '{cat}' not in skill-taxonomy.yaml ({sorted(cats)})")
        keep.update(cats[cat])
    keep.update(sk["include"])
    keep.difference_update(sk["exclude"])
    keep.update(c for cat in cats.values() for c in cat if c.startswith("skill-"))  # engine skills always
    return keep


def prune_skill_names(bundle: Path, keep: set[str]) -> None:
    """Instructions name only skills this template ships: drop the others from the registry's risk entries and
    groups (a group left without skills goes too) and from the skill lists inside agent files."""

    def members(m: re.Match) -> str:
        names = [n for n in m.group(2).split(", ") if n in keep]
        return f"{m.group(1)}[{', '.join(names)}]\n" if names else ""

    reg = bundle / ".workspace" / "registry" / "skills.yaml"
    head, groups = reg.read_text(encoding="utf-8").split("\nskill_groups:\n", 1)
    groups, catalog = groups.split("# >>> generated skill catalog", 1)
    head, risks = head.split("\nskills:\n", 1)
    entry = re.compile(r"(?m)^  ([a-z0-9-]+):\n(?:    .*\n?)+")
    risks = "".join(m.group(0).rstrip("\n") + "\n" for m in entry.finditer(risks) if m.group(1) in keep)
    groups = re.sub(r"(?m)^(    \w+_skills: )\[(.*)\]\n", members, groups)
    groups = re.sub(r"(?m)^  \w+:\n    selection_rule: .*\n(?!    )", "", groups)
    reg.write_text(f"{head}\nskills:\n{risks or '  {}' + chr(10)}\nskill_groups:\n{groups}# >>> generated skill catalog{catalog}",
                   encoding="utf-8")

    item = re.compile(r"(?m)^ *- (?:skill: )?([a-z0-9-]+)(?: +#.*)?\n")

    def skill_list(m: re.Match) -> str:
        text = item.sub(lambda i: i.group(0) if i.group(1) in keep else "", m.group(0))
        text = re.sub(r"(?m)^  \w+:\n(?:    #.*\n)*(?=  \w+:|\w|```)", "", text)  # a list left empty
        text = re.sub(r"(?m)^contextual_skills:\n(?=\w)", "contextual_skills: {}\n", text)
        return text.replace("```text\n```", "```text\n(none in this template: rely on domain knowledge)\n```")

    for f in (bundle / ".claude" / "agents").rglob("*.agent.md"):
        old = f.read_text(encoding="utf-8")
        new = re.sub(r"(?ms)^## (?:Skills|Referenced skills)\n.*?(?=^## |\Z)", skill_list, old)
        if new != old:
            f.write_text(new, encoding="utf-8")


def drop_advisor_calls(out: Path) -> None:
    """No advisor ships: take out the steps that call one, so that no agent tries to spawn what is not there."""
    wf = out / ".claude" / "agents"
    section = r"(?ms)^## Specialist advisories\n.*?(?=^## |\Z)"
    for name in ("coder-leader", "dev-verification", "qc-handoff", "solution-architect"):
        patch(wf / f"{name}.agent.md", [(section, "")], regex=True)
    patch(wf / "task-analysis.agent.md", [(section,
          "## Domain risks\n\nThis template has no specialist advisors: leave `advisory_required` empty. For a security, data, performance,\n"
          "accessibility, or migration risk, add a critical check that the owning workflow agent verifies (R-016-16).\n\n")], regex=True)
    patch(wf / "coordinator.agent.md", [(r"(?m)^Specialist advisors \(advisor-only(?:.+\n)+\n", "")], regex=True)
    patch(wf / "coder-leader.agent.md", [
        (r"(?m)^For a deeper independent pass, you MAY invoke the `code-reviewer`(?:.+\n)+\n", ""),
        (r"\(code-reviewer advisor or a clean reviewer\)", "(a clean reviewer)")], regex=True)
    for doc in (out / ".claude/commands/autopilot.md", out / ".workspace/framework/rules/19-autonomous-delivery-rules.md"):
        patch(doc, [(r"ui-ux-designer produces it[,;] accessibility-auditor advises", "coder-leader produces it")], regex=True)
    rules = out / ".workspace/framework/rules"
    patch(rules / "19-autonomous-delivery-rules.md", [
        (r"\(discovery-analyst,\s+product-strategist, solution-architect advisories feed it\)", "(solution-architect)"),
        (r"\(using qa-strategist for strategy and accessibility-auditor where there is UI\) ", "")], regex=True)
    patch(rules / "28-challenge-protocol-rules.md", [
        ("implementation plan, code-level design, code review verdict\n"
         "    ui-ux-designer      design inside the approved direction (via the coordinator)\n",
         "implementation plan, code-level and UI design inside the approved direction,\n"
         "                        code review verdict\n")])
    patch(out / ".claude/agents/README.md", [(r"(?ms)^## 3\. Specialist advisors.*?(?=^---$)",
          "## 3. Specialist advisors\n\nNot included in this template. The workflow agents cover these domains themselves (R-016-16).\n\n")], regex=True)
    patch(out / ".workspace/framework/docs/agent-catalog.md", [(r"(?ms)^## Specialist advisors\n.*\Z",
          "## Specialist advisors\n\nThis template ships none. The workflow agents cover those domains themselves\n"
          "([R-016](../rules/16-specialist-advisory-rules.md), R-016-16).\n")], regex=True)
    patch(out / ".workspace/framework/workflow.md", [(r"(?ms)^### When advisors are invoked\n.*?(?=^## )",
          "This template ships none. The workflow agent of the state covers the domain itself, with the matching house standard\n"
          "and skill (R-016-16).\n\n")], regex=True)


def advisors(tree: Path) -> list[Path]:
    """A specialist advisor is an agent with `category:` in its frontmatter."""
    return [f for f in sorted((tree / ".claude" / "agents").glob("*.agent.md"))
            if re.search(r"(?m)^category:", f.read_text(encoding="utf-8"))]


def built_in_coders(tree: Path) -> list[str]:
    names = (f.name[:-len(".agent.md")] for f in (tree / ".claude" / "agents").glob("coder-*.agent.md"))
    return sorted(n for n in names if n != "coder-leader")


def template_counts(tree: Path) -> dict[str, int]:
    """What a template ships, counted on disk. The same numbers fill {{count: ...}} in a pack's documents."""
    def md(folder: str) -> int:
        return len([f for f in (tree / folder).glob("*.md") if f.name != "README.md"])
    skills = len(list((tree / ".claude" / "skills").glob("*/SKILL.md")))
    workflow_skills = len(list((tree / ".claude" / "skills").glob("skill-*/SKILL.md")))
    return {"agents": len(list((tree / ".claude" / "agents").glob("*.agent.md"))), "skills": skills,
            "rules": md(f"{FRAMEWORK}/rules"), "templates": len([f for f in (tree / FRAMEWORK / "templates").iterdir() if f.is_file()]),
            "commands": md(".claude/commands"), "specialists": len(advisors(tree)), "technical_skills": skills - workflow_skills}


def write_expected(tree: Path, plugin: bool = False) -> None:
    """expected.json: what architecture-health-check.py must find. It is data, so the script is the same everywhere."""
    counts = template_counts(tree)
    roots = [f"{d.name}/README.md" for d in sorted(tree.iterdir())
             if d.is_dir() and not d.name.startswith(".") and (d / "README.md").is_file() and d.name != "packs"]
    indexes = [f".workspace/{d}/index.yaml" for d in ("observability", "governance", "design", "decision")]
    (tree / FRAMEWORK / "expected.json").write_text(json.dumps({
        "counts": {k: counts[k] for k in ("agents", "skills", "rules", "templates", "commands")},
        "specialists": counts["specialists"],
        "built_in_coders": built_in_coders(tree),
        "plugin": plugin,
        "claude_imports_agents": bool(re.search(r"(?m)^@AGENTS\.md\s*$", (tree / "CLAUDE.md").read_text(encoding="utf-8"))),
        "required_paths": [i for i in indexes if (tree / i).is_file()] + roots,
    }, indent=2) + "\n", encoding="utf-8")


EDIT = re.compile(r"(?ms)^<<<<<<< core\n(.*?)^=======\n(.*?)^>>>>>>> pack\n")


def apply_edits(edits: Path, out: Path, entry_docs: bool) -> None:
    """packs/<name>/edits/<path>: blocks that replace text of the core file at <path>. A block that does not match
    exactly once stops the build, so a change of the core never silently loses what a pack says. The build calls this
    twice: for the entry documents when they are finished, for every other file before folder lists are shortened, so
    that a block quotes platform/ as it is."""
    wrong = []
    for f in sorted(p for p in edits.rglob("*") if p.is_file() and p.name != ".DS_Store"):
        rel = f.relative_to(edits).as_posix()
        if (rel in ENTRY_DOCS) != entry_docs:
            continue
        target, blocks = out / rel, EDIT.findall(f.read_text(encoding="utf-8"))
        if not target.is_file() or not blocks:
            wrong.append(f"{rel}: " + ("no block in it" if target.is_file() else "the template has no such file"))
            continue
        text = target.read_text(encoding="utf-8")
        for old, new in blocks:
            if text.count(old) != 1:
                wrong.append(f"{rel}: this text is {text.count(old)} times in the core, not once:\n{old[:400]}")
            text = text.replace(old, new)
        target.write_text(text, encoding="utf-8")
    if wrong:
        sys.exit(f"ERROR: packs/{edits.parent.name}/edits/:\n" + "\n".join(wrong))


def add_files(pack: Path, out: Path) -> None:
    """packs/<name>/files/: copied as they are."""
    files = pack / "files"
    for f in sorted(p for p in files.rglob("*") if p.is_file() and p.name != ".DS_Store" and "__pycache__" not in p.parts):
        rel = f.relative_to(files)
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out / rel)


def render_entry_docs(pack: Path, out: Path, source: str | None) -> None:
    """`entry_docs` in pack.yaml: CLAUDE.md and AGENTS.md come from packs/_shared/ ("shared") or packs/<name>/entry/
    ("own"), where AGENTS.md is the one text and CLAUDE.md imports it. In those two files

      {{core: <heading>}}            is that section of the core's document of the same name, so text is written once
      {{core CLAUDE.md: <heading>}}  the same, from the other document
      {{own: <name>}}                is what the pack says there: the part under `# <name>` in packs/<name>/entry.md
      {{own?: <name>}}               the same; nothing (no line either) when the pack has no such part
      {{count: <what>}}              is a number counted in the template (template_counts)"""
    own_file = pack / "entry.md"
    for needs, part_of_pack in (("shared", own_file), ("own", pack / "entry")):
        if part_of_pack.exists() != (source == needs):
            sys.exit(f"ERROR: packs/{pack.name}/{part_of_pack.name} and `entry_docs: {needs}` in its pack.yaml go together")
    if source is None:
        return
    folder = PACKS / "_shared" if source == "shared" else pack / "entry"
    name = folder.relative_to(PACKS).as_posix()
    own = {k.strip(): v.strip("\n") for k, v in
           re.findall(r"(?ms)^# ([^\n]+)\n(.*?)(?=^# |\Z)", own_file.read_text(encoding="utf-8") if source == "shared" else "")}
    used: set[str] = set()
    core = {d: _sections((out / d).read_text(encoding="utf-8"))[1] for d in ENTRY_DOCS}
    counts = template_counts(out)
    for doc in ENTRY_DOCS:
        def section(m: re.Match) -> str:
            found = core.get(m.group(1) or doc, {}).get(m.group(2))
            if found is None:
                sys.exit(f"ERROR: packs/{name}/{doc} takes the section {m.group(2)!r}, which the core does not have")
            return found.rstrip("\n")

        def part(m: re.Match) -> str:
            used.add(m.group(2))
            if m.group(2) not in own and not m.group(1):
                sys.exit(f"ERROR: packs/{pack.name}/entry.md has no part `# {m.group(2)}`, which packs/{name}/{doc} needs")
            return own.get(m.group(2), "")

        text = (folder / doc).read_text(encoding="utf-8")
        text = re.sub(r"(?m)^\{\{core(?: ([\w.]+))?: (.+?)\}\}$", section, text)
        text = re.sub(r"(?m)^\{\{own\?: (.+?)\}\}\n", lambda m: m.group(0) if m.group(1) in own else "", text)
        text = re.sub(r"\{\{own(\?)?: (.+?)\}\}", part, text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"\{\{count: (\w+)\}\}", lambda m: str(counts[m.group(1)]), text)
        (out / doc).write_text(text, encoding="utf-8")
    if set(own) - used:
        sys.exit(f"ERROR: packs/{pack.name}/entry.md: no document uses {sorted(set(own) - used)}")


def patch(path: Path, subs: list[tuple], regex: bool = False, required: bool = True) -> None:
    """Apply (old, new) substitutions; new may be a re.sub callable. A required substitution that matches
    nothing stops the build: a silent miss once shipped entry docs with half-patched sections."""
    text = path.read_text(encoding="utf-8")
    for old, new in subs:
        if required and not (re.search(old, text) if regex else old in text):
            sys.exit(f"ERROR: build-variant patch matched nothing in {path.name}: {old[:80]!r}")
        text = re.sub(old, new, text) if regex else text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def drop_commands(text: str, excluded: set[str]) -> str:
    """Remove the places that NAME an excluded command - table rows, list items, bare command lists,
    `/cmd  description` lines - and leave prose alone (the old whole-line regex cut sentences)."""
    if not excluded:
        return text
    alts = "|".join(re.escape(c) for c in sorted(excluded))
    cmd = rf"/(?:{alts})(?![\w-])"
    kept = []
    for ln in text.splitlines(keepends=True):
        body = ln.rstrip("\n")
        if re.fullmatch(r"[ \t]*(?:/[\w-]+[ \t]*)+", body):            # "/onboard /dev /qc"
            toks = [t for t in body.split() if t.lstrip("/") not in excluded]
            if len(toks) != len(body.split()):
                ln = (body[: len(body) - len(body.lstrip())] + " ".join(toks) + "\n") if toks else ""
        elif re.match(rf"[ \t]*(?:\|[ \t]*`?{cmd}`?[ \t]*\||[-*][ \t]+`?{cmd}`?|`?{cmd}`?[ \t]+\S)", body):
            ln = ""
        kept.append(ln)
    return "".join(kept)


def _sections(text: str) -> tuple[str, dict[str, str]]:
    """Split a markdown doc at `## ` headings: (preamble, {short heading: section}), separators stripped."""
    parts = re.split(r"(?m)^(?=## )", text)
    found: dict[str, str] = {}
    for part in parts[1:]:
        title = part.splitlines()[0][3:]
        key = re.split(r" \(| —|:", title)[0].strip()
        found[key] = re.sub(r"(?:\n---\n)+\s*\Z", "\n", part.rstrip() + "\n").rstrip() + "\n"
    return parts[0], found


def _swap(section: str, old: str, new: str) -> str:
    if old not in section:
        sys.exit(f"ERROR: compact instructions: text not found: {old[:70]!r}")
    return section.replace(old, new)


def compact_claude(text: str, out: Path, mode: str) -> str:
    """`instructions: compact` (lite): keep every behaviour-bearing section verbatim, cut the reference
    material to pointers. The imported .workspace/framework/INSTRUCTIONS.md still carries modes, overlays, and the
    read order, and every fact dropped here lives in the file the pointer names."""
    imp = re.search(r"(?ms)^# >>> maestro \(auto\) >>>.*\Z", text)  # the block that loads the rest, and the last line
    if not imp:
        sys.exit("ERROR: compact instructions: CLAUDE.md has no maestro import block")
    head, sec = _sections(text[:imp.start()])
    need = ["Variant Profile", "Identity", "Priority order", "The Maestro Way", "Autonomy Principle",
            "Four Karpathy principles", "Workflow Agents", "Hooks", "Just talk", "Commands",
            "Product Workspace Layout"]
    missing = [k for k in need if k not in sec]
    if missing:
        sys.exit(f"ERROR: compact instructions: CLAUDE.md sections not found: {missing}")

    agents_dir = out / ".claude" / "agents"
    workflow = re.findall(r"(?m)^\| \*\*([\w-]+)\*\*", sec["Workflow Agents"])
    coders = built_in_coders(out)
    n_spec = len(advisors(out))
    commands = re.findall(r"(?m)^\| (/[\w-]+)\s*\|", sec["Commands"])
    n_skills = len(list((out / ".claude" / "skills").glob("*/SKILL.md")))
    n_wf_skills = len(list((out / ".claude" / "skills").glob("skill-*/SKILL.md")))
    n_rules = len([f for f in (out / ".workspace" / "framework" / "rules").glob("*.md") if f.name != "README.md"])
    spec_line = (f"Specialist advisors: {n_spec} in `.claude/agents/` (advisor-only, R-016)."
                 if n_spec else "No specialist advisors ship here: the workflow agents cover those domains (R-016-16).")

    gate = "the Direction gate as the Variant Profile sizes it"
    autonomy = _swap(sec["Autonomy Principle"], (
        "❌ ASK OR HONOR THE RECORDED APPROVAL when governed work is active:\n"
        "  - Before building an idea/greenfield product — run the Direction gate (Blueprint) and get user approval first, even in normal chat without a command (R-019-0a, workflow.md §6.0). Do not jump from a raw idea to coding.\n"
        "  - Before governed implementation starts (task-analysis.yaml and required approval must exist)\n"
        "  - Before creating coder agents (user approval required)\n"
        "  - Before proceeding from Task Analysis → Coder Leader when R-011-10 applies\n"
        "  - Before skipping QC or downgrading a blocker bug\n"), (
        "❌ ALWAYS ASK (or honor the recorded approval):\n"
        f"  - Before building an idea/greenfield product: {gate},\n"
        "    approved first, even in plain chat. Never jump from a raw idea to code (R-019-0a).\n"
        "  - Before creating coder agents, skipping QC, or downgrading a blocker bug\n"
        "  - Governed work: before implementation (task-analysis.yaml + approval) and before Task Analysis\n"
        "    → Coder Leader when R-011-10 applies\n"))
    just_talk = _swap(sec["Just talk"], "| full pipeline: analyze -> approve -> IN_DEV -> code -> QC |",
                      "| pipeline sized by the Variant Profile: analyze -> code -> verify -> QC |")
    just_talk = _swap(just_talk, "| Direction gate (blueprint) first, then the pipeline |",
                      "| Direction gate as the Variant Profile sizes it, then the pipeline |")

    scope = (
        "## Scope and modes\n\n"
        "Classify every request before reading broadly: `target_scope: framework | product_component | unknown`\n"
        "and `requires_onboarding: true | false`. Editing Maestro's own files is framework scope: no onboarding,\n"
        "and `NEED_ONBOARDING` or an empty component registry never blocks it. Modes: `direct` for fast, low-risk\n"
        "work; `assisted` for resumable work that spans sessions; `governed` for high-risk or cross-component\n"
        f"delivery (default here: `{mode}`). Escalate when the methodology triggers fire.\n")
    precedence = (
        "## Precedence over the global CLAUDE.md\n\n"
        "This file overrides `~/.claude/CLAUDE.md`; on conflict the project wins. The only workflow agents are\n"
        f"the {len(workflow)} below. Global agent names map onto them: orchestrator, business-analyst, product-manager,\n"
        "discovery, designer, documenter, migrator, security, performance, SRE, data, reporter → `coordinator`;\n"
        "analyst → `task-analysis`; coder-* and reviewer → `coder-leader`; tester → the coder or `qc-runner`;\n"
        "quality-assurance → `qc-handoff` / `qc-runner`; context-keeper → `memory-update`. Global aliases\n"
        "(`sa:`, `ba:`, `qa:`, `pm:`, `sec:`, `sre:`, `dev:`) are disabled: natural language is the interface.\n")
    agents = f"## Workflow agents ({len(workflow)})\n\n" + textwrap.fill(
        "In `.claude/agents/`: " + " · ".join(workflow) + ". Built-in coders in `.claude/agents/`: "
        + ", ".join(coders) + f". {spec_line} Model profiles: `.workspace/config/model-routing.yaml` — switch with "
        "`model_overrides`, never by editing agent files; record a fallback in `.workspace/local/agent-activity.yaml`. "
        "Reply formats: `.workspace/config/response-ui.yaml`.", 104, break_on_hyphens=False) + "\n"
    skills = (
        f"## Skills ({n_skills})\n\n"
        f"{n_skills} skills at `.claude/skills/*/SKILL.md`: {n_wf_skills} workflow skills (`skill-*`) and "
        f"{n_skills - n_wf_skills} technical skills.\n"
        "Pick by domain from `.workspace/framework/docs/skill-catalog.md` (machine index:\n"
        "`.workspace/registry/skill-taxonomy.yaml`) instead of scanning the folder.\n")
    cmds = (
        f"## Commands ({len(commands)} — optional shortcuts; just talk instead)\n\n"
        + textwrap.fill(" ".join(f"`{c}`" for c in commands) + " — contracts in `COMMAND.md`.", 104,
                        break_on_hyphens=False) + "\n\n"
        "Without slash commands: `python3 .workspace/framework/scripts/status-dashboard.py --mode <compact|concise|dashboard|models|json>`\n"
        "prints the status dashboard (`--write` saves `.workspace/local/reports/status.md` and `.html`). Checks:\n"
        "`python3 .workspace/framework/scripts/selftest.py`, `python3 .workspace/framework/scripts/architecture-health-check.py --strict`,\n"
        "`python3 .workspace/framework/scripts/behavior-eval.py` (the Maestro Way behaviours end to end).\n")
    flow = (
        "## Task flow (sized by the Variant Profile)\n\n"
        "```text\n"
        "0. Classify scope. Product work with no .workspace/knowledge/index.yaml yet → onboarding first. Otherwise\n"
        "   read the memory index, then only the relevant knowledge and source (context economy).\n"
        f"1. Idea / greenfield → {gate}, approved before any code (R-019-0a).\n"
        "   A precise, already-approved spec or ticket goes straight to step 2.\n"
        "2. Task analysis: governed work writes .workspace/work/tasks/<task-id>/task-analysis.yaml before product\n"
        "   code; assisted keeps a resumable task manifest; direct starts from the echo-back + acceptance criteria.\n"
        "3. Architecture review only when task analysis asks for it (architecture_review.required).\n"
        "4. Implementation: coder-leader plans and assigns; coders write only their allowed paths.\n"
        "5. Verification: critical checks + test policy pass → Code Done (dev-verification).\n"
        "6. QC (qc-handoff → qc-runner → bug-router on defects), then memory-update keeps durable lessons.\n"
        "Each step's contract: .claude/agents/<agent>.agent.md.\n"
        "```\n")
    rules = (
        f"## Rules ({n_rules})\n\n"
        f"All {n_rules} rules live in `.workspace/framework/rules/` (index: its `README.md`). The ones nearly every task\n"
        "touches: R-011 approval gates · R-013 secrets · R-017 hooks · R-019 autopilot · R-020 git · R-021 missing\n"
        "inputs · R-024 purpose chain · R-025 working agreements · R-026 change integrity · R-028 challenge\n"
        "protocol · R-029 house standards · R-030 learning loop.\n")

    hr = "\n---\n\n"
    body = [sec["Variant Profile"], sec["Identity"], hr, scope, sec["Priority order"], sec["The Maestro Way"], hr,
            precedence, autonomy, sec["Four Karpathy principles"], hr, agents, skills, sec["Hooks"], just_talk,
            cmds, hr, flow, rules, sec["Product Workspace Layout"]]
    doc = head + "\n".join(b.rstrip("\n") + "\n" if b != hr else "---\n" for b in body)
    return doc.rstrip("\n") + "\n\n" + imp.group(0)


def compact_agents(text: str) -> str:
    """`instructions: compact` for AGENTS.md (what Codex loads): rules, agents, phases, modes, and folders stay
    verbatim; the command table, enforcement matrix, and reference lists shrink to pointers."""
    imp = re.search(r"(?ms)^# >>> maestro \(auto\) >>>.*\Z", text)  # the block that loads the rest, and the last line
    if not imp:
        sys.exit("ERROR: compact instructions: AGENTS.md has no maestro import block")
    head, sec = _sections(text[:imp.start()])
    swap = ["Slash commands", "Context economy", "Policy consistency", "Where to find more",
            "Per-tool enforcement boundary"]
    missing = [k for k in swap + ["Rules you MUST follow", "Identity"] if k not in sec]
    if missing:
        sys.exit(f"ERROR: compact instructions: AGENTS.md sections not found: {missing}")
    commands = re.findall(r"(?m)^(/[\w-]+)\s", sec["Slash commands"])
    new = {
        "Slash commands": (
            f"## Slash commands ({len(commands)})\n\n"
            "Workflow intents backed by `COMMAND.md` and `.claude/commands/*.md`: Claude Code registers them; in\n"
            "Codex just say the intent (`coord: <request>`).\n\n"
            + textwrap.fill(" ".join(f"`{c}`" for c in commands), 104, break_on_hyphens=False) + "\n\n"
            "Without slash commands: `python3 .workspace/framework/scripts/status-dashboard.py --mode <compact|concise|dashboard|models|json>`\n"
            "prints the status/model dashboard (`--write` saves `.workspace/local/reports/status.md` and `.html`).\n"
            "Switch models through `model-routing.yaml.model_overrides`, never by editing agent files.\n"),
        "Context economy": (
            "## Context economy\n\n"
            "Start from a signature scan and indexed summaries, never a full repo read. Product-component tasks\n"
            "carry a bounded `context_plan` in `task-analysis.yaml`; do not advance to implementation when its\n"
            "confidence is low or service/test/contract ownership is unknown.\n"),
        "Policy consistency": (
            "## Policy consistency\n\n"
            "`/policy-check snapshot --root .` (the `workflow-policy` agent; no Python/Node/shell helpers) validates\n"
            "migrated state. `DEV_DONE` needs `dev-verification.yaml` verdict `DEV_DONE`; `QC_DONE` is invalid while\n"
            "required cases are blocked, pending, not run, or failed.\n"),
        "Where to find more": (
            "## Where to find more\n\n"
            "Full spec `.workspace/framework/workflow.md` · commands `COMMAND.md` · rules `.workspace/framework/rules/` ·\n"
            "agent taxonomy `.workspace/framework/docs/agent-taxonomy.md` · flow diagrams\n"
            "`.workspace/framework/docs/visual-flow.md` · artifact templates `.workspace/framework/templates/` · Claude\n"
            "specifics `CLAUDE.md`.\n"),
        "Per-tool enforcement boundary": (
            "## Per-tool enforcement boundary\n\n"
            "Claude Code (`.claude/settings.json`) and Codex (`.codex/hooks.json`, active once the user trusts them\n"
            "with `/hooks`) run the same guard scripts in `.workspace/framework/scripts/hooks/`; other AGENTS.md readers get instructions\n"
            "only. Write scope always comes from `workflow-state.yaml.active_task_id` + `agents.yaml`. A new hard\n"
            "gate goes into `.workspace/framework/scripts/hooks/` with a regression case in `.workspace/framework/scripts/selftest.py` (R-017-15).\n"),
    }
    body = [new.get(k, v) for k, v in sec.items()]
    return (head + "\n".join(b.rstrip("\n") + "\n" for b in body)).rstrip("\n") + "\n\n" + imp.group(0)


def prune_layout(text: str, out: Path) -> str:
    """Keep the CLAUDE.md folder sketch true: drop folders this template does not ship, re-close the tree."""
    lm = re.search(r"(?ms)^## Product Workspace Layout\n\n```text\n(.*?)^```", text)
    if not lm:
        return text
    kept: list[str] = []
    for ln in lm.group(1).splitlines(keepends=True):
        glyph = re.match(r"(├── |└── )", ln)
        head, arrow, note = ln.partition("←")
        names = re.findall(r"[\w.-]+/", head)
        if names:
            base = out / ".workspace" if glyph else out
            present = [n for n in names if (base / n).exists()]
            if not present:
                continue
            if present != names:
                ln = ((glyph.group(1) if glyph else "") + " ".join(present)).ljust(len(head)) + arrow + note
        kept.append(ln)
    tree = [i for i, ln in enumerate(kept) if ln.startswith(("├── ", "└── "))]
    for i in tree:
        last = i + 1 not in tree
        kept[i] = ("└── " if last else "├── ") + kept[i][4:]
    return text[:lm.start(1)] + "".join(kept) + text[lm.end(1):]


def prune_root_lists(out: Path) -> None:
    """Folder lists in the docs: drop root folders this template does not ship (health check: layout-drift)."""
    row = re.compile(r"(?m)^([a-z][a-z0-9-]*)/(?:[ {].*)?\n")

    def prune(block: re.Match) -> str:
        names = {m.group(1) for m in row.finditer(block.group(0))}
        if sum((out / n).is_dir() for n in names) < 2:
            return block.group(0)
        return row.sub(lambda m: m.group(0) if (out / m.group(1)).is_dir() else "", block.group(0))

    for doc in [*out.glob("*.md"), *(out / ".workspace" / "framework").rglob("*.md")]:
        doc.write_text(re.sub(r"(?ms)^```\w*\n.*?^```", prune, doc.read_text(encoding="utf-8")), encoding="utf-8")


def prune_folder_guide(out: Path) -> None:
    """"Who writes what" in the folder guide: drop the folders this template does not ship."""
    guide = out / ".workspace" / "framework" / "docs" / "folder-guide.md"

    def row(m: re.Match) -> str:
        paths = re.findall(r"`([^`]+)`", m.group(1))
        here = [p for p in paths if (out / p).exists()]
        return f"| {', '.join(f'`{p}`' for p in here)} |{m.group(2)}\n" if here else ""

    patch(guide, [(r"(?ms)^\| Path \| Holds \|.*?\n\n",
                   lambda m: re.sub(r"(?m)^\| (`[^|]+`) \|(.*)\n", row, m.group(0)))], regex=True)


INPUTS = re.compile(r"(?<![\w/.-])inputs/(?!outputs)")  # the folder, not "inputs/outputs" in a sentence


def references_folder(out: Path, folder: str) -> None:
    """A template without inputs/ keeps the material that the user brings in docs/, or in the folder that its pack names
    (`references:`): say so wherever the core names inputs/."""
    if folder == "docs":  # one folder for both: merge the two lines that describe docs/ and inputs/
        patch(out / ".workspace" / "framework" / "docs" / "folder-guide.md",
              [("official documents; docs/README.md explains its folders\n", "official documents, and the material you bring: specifications, API contracts, glossaries\n"),
               (r"| requirements, designs, decisions, reports | the agent that owns the document, with your approval where a gate asks for it |",
                "| requirements, designs, decisions, reports, and your own material | the agent that owns the document, with your approval "
                "where a gate asks for it; nobody changes the files you put there |")])
        patch(out / "AGENTS.md", [
            ("official product docs live in `docs/`, and external\nreferences awaiting curation live in `inputs/`.",
             "and official product docs and\nuser-provided references live in `docs/`."),
            ("when `inputs/` and source code disagree, **code wins for technical facts**, **inputs/ wins for "
             "intent/target state**.",
             "when user-provided docs and source code disagree, **code wins for technical facts**, **the docs win "
             "for intent/target state**."),
        ])
        for doc in ("CLAUDE.md", "AGENTS.md"):
            patch(out / doc, [(r"(?m)^inputs/ .*\n", "")], regex=True, required=False)
    for doc in instruction_files(out):
        if doc.parent == out / ".codex" / "prompts":
            continue  # generated from the commands afterwards
        old = doc.read_text(encoding="utf-8")
        new = re.sub(r"(`?)docs/\1(?:,| and| or) \1inputs/\1(?: \(where present\)| where present)?", rf"\g<1>{folder}/\1", old)
        new = new.replace("into the intake folders (", "into the intake folder (").replace("Scan intake folders (", "Scan the intake folder (")
        new = re.sub(r'(?m)^( *(?:user_inputs_)?root: )"inputs"', rf'\1"{folder}"', INPUTS.sub(f"{folder}/", new))
        if new != old:
            doc.write_text(new, encoding="utf-8")


def instruction_files(out: Path) -> list[Path]:
    """Everything Maestro itself says in a template: entry documents, agents, commands, engine, and state seeds."""
    files = [*out.glob("*.md"), *(out / ".codex").glob("*.*"), *(out / ".codex" / "prompts").glob("*.md"),
             *(out / ".claude").glob("*.md"), *(out / ".claude" / "agents").rglob("*.md"),
             *(out / ".claude" / "commands").glob("*.md"), *(out / ".workspace").rglob("*.md"), *(out / ".workspace").rglob("*.yaml")]
    return sorted(f for f in files if f.is_file())


def run(cmd: list[str], cwd: Path) -> None:
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"ERROR running {' '.join(cmd)} in {cwd}:\n{res.stdout}\n{res.stderr}")


def build(pack: Path) -> bool:
    m = parse_manifest(pack / "pack.yaml")
    out = (ROOT / m["output"]).resolve()
    print(f"== {m['name']} -> {out}")

    previous = previous_variant(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT, out, ignore=COPY_IGNORE, symlinks=False)
    # generated codex skill copies are rebuilt below
    for p in (out / ".codex" / "marketplace" / "plugins").glob("*/skills"):
        shutil.rmtree(p)

    keep = resolve_keep_skills(m)
    if keep is not None:
        skills_dir = out / ".claude" / "skills"
        removed = 0
        for d in sorted(skills_dir.iterdir()):
            if d.is_dir() and d.name not in keep:
                shutil.rmtree(d)
                removed += 1
        prune_skill_names(out, keep)
        print(f"   skills pruned: {removed} removed, {len(list(skills_dir.iterdir()))} kept")

    for rel in m["remove"]:
        target = out / rel
        if not target.exists():
            sys.exit(f"ERROR: {m['name']}: remove names {rel}, which the core does not have")
        shutil.rmtree(target) if target.is_dir() else target.unlink()

    # structure pruning: drop folder groups the manifest does not select (right-size per purpose)
    pruned_groups: list[str] = []
    if m["structure"] != "full":
        selected = set(m["structure"])
        unknown = selected - set(STRUCTURE_GROUPS)
        if unknown:
            sys.exit(f"ERROR: unknown structure group(s) {sorted(unknown)} (have: {sorted(STRUCTURE_GROUPS)})")
        instr_drop: list[str] = []
        for group, spec in STRUCTURE_GROUPS.items():
            if group in selected:
                continue
            pruned_groups.append(group)
            for d in spec["dirs"]:
                target = out / d
                if target.is_dir():
                    shutil.rmtree(target)
            if spec.get("instr"):
                instr_drop.append(spec["instr"])
        # INSTRUCTIONS read-order: drop pruned index lines, renumber the ordered list
        instr_file = out / FRAMEWORK / "INSTRUCTIONS.md"
        ilines = instr_file.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [l for l in ilines if not any(d in l for d in instr_drop)]
        n = 0
        for i, l in enumerate(kept):
            mm = re.match(r"^(\d+)\. ", l)
            if mm:
                n += 1
                kept[i] = re.sub(r"^\d+\. ", f"{n}. ", l)
        # index lines (list items / table rows) that link INTO a pruned folder are dropped, so a
        # right-sized template never ships a dangling link. Prose lines are left for the selftest to flag.
        pruned_dirs = [(out / d).resolve() for g in pruned_groups for d in STRUCTURE_GROUPS[g]["dirs"]]
        link_re = re.compile(r"\]\(([^)\s#]+)")
        for md in out.rglob("*.md"):
            rel_parts = md.relative_to(out).parts
            if "skills" in rel_parts or "marketplace" in rel_parts:
                continue
            mlines = md.read_text(encoding="utf-8").splitlines(keepends=True)
            keep_lines = []
            for ml in mlines:
                if ml.lstrip().startswith(("- ", "* ", "| ")):
                    targets = [(md.parent / x).resolve() for x in link_re.findall(ml) if not x.startswith(("http", "mailto:"))]
                    if any(any(tg == pd or pd in tg.parents for pd in pruned_dirs) for tg in targets):
                        continue
                keep_lines.append(ml)
            if len(keep_lines) != len(mlines):
                md.write_text("".join(keep_lines), encoding="utf-8")
        itxt = "".join(kept)
        if "component-roots" not in selected:
            itxt = itxt.replace(
                "Product code belongs in `apps/`, `services/`, `packages/`, `infra/`, and `tests/`.",
                "Product code stays where the project keeps it; register component paths in `.workspace/registry/components.yaml`.",
            )
            # roots are project-defined: the registry starts empty
            comp = out / ".workspace" / "registry" / "components.yaml"
            ctext = comp.read_text(encoding="utf-8")
            ctext = re.sub(r"(?m)^  scan_roots:\n(?:    .*\n)+", "  scan_roots: []\n", ctext)
            comp.write_text(ctext, encoding="utf-8")
        instr_file.write_text(itxt, encoding="utf-8")
        print(f"   structure pruned: {', '.join(pruned_groups)}")

    add_files(pack, out)
    n_skills = len(list((out / ".claude" / "skills").glob("*/SKILL.md")))

    # ---- standardize template contents: drop framework-maintenance machinery ----
    for rel in (".claude-plugin", ".vscode", "CHANGELOG.md", "PLUGIN.md", "SETUP.md", "QUICKSTART.md", "GUIDELINES.md"):
        target = out / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.is_file():
            target.unlink()
    # entry docs: the plugin section points upstream (replaced whole, BEFORE the line removal below could
    # cut it mid-sentence); then lines linking removed files are dropped
    patch(out / "CLAUDE.md", [(r"(?ms)^## Plugin\n.*?(?=^## )",
                               "## Plugin\n\nThis workspace reads `.claude/` natively (agents, skills, commands, "
                               "hooks) — no plugin install needed here. Plugin packaging lives upstream in the "
                               "maestro repo.\n\n")], regex=True)
    for doc in ("AGENTS.md", "CLAUDE.md"):
        dp = out / doc
        dt = dp.read_text(encoding="utf-8")
        dt = re.sub(r"(?m)^.*\((?:QUICKSTART|SETUP|PLUGIN|CHANGELOG|GUIDELINES)\.md\).*\n", "", dt)
        dt = re.sub(r"(?m)^.*\b(?:QUICKSTART|SETUP|GUIDELINES)\.md\b.*\n", "", dt)
        dp.write_text(dt, encoding="utf-8")
    # skills-lock: keep only shipped skills
    if keep is not None:
        lock = out / "skills-lock.json"
        if lock.is_file():
            data_lock = json.loads(lock.read_text(encoding="utf-8"))
            sk_map = data_lock.get("skills", {})
            data_lock["skills"] = {k: v for k, v in sk_map.items() if k in keep}
            lock.write_text(json.dumps(data_lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # agents: optionally drop the specialist advisors (e.g. lite)
    if m.get("specialists_none"):
        for f in advisors(out):
            f.unlink()
        (out / ".claude" / "agents" / "SPECIALISTS.md").write_text(
            "# Specialist Advisors\n\nNot included in this template (see the maestro platform for the full advisor set). The workflow agents cover\n"
            "these domains themselves (R-016-16).\n", encoding="utf-8")
        drop_advisor_calls(out)
        for mr in (out / ".workspace" / "config" / "model-routing.yaml",
                   out / ".workspace" / "framework" / "templates" / "model-routing.template.yaml"):
            mt = mr.read_text(encoding="utf-8")
            mt = re.sub(r"(?m)^  specialist_advisors:\n(?:    .*\n)+", "  specialist_advisors: {}\n", mt)
            mr.write_text(mt, encoding="utf-8")
        patch(out / "CLAUDE.md", [(r"(?ms)^## Specialist Advisors \(\d+ advisors\)\n.*?(?=^## )",
                                   "## Specialist Advisors\n\nNot included in this template.\n\n")], regex=True)
        patch(out / "AGENTS.md", [(r"(?m)^- \d+ specialist advisors.*\n", "")], regex=True)
        patch(out / ".codex" / "AGENTS.md", [(r"(?m)^Specialist advisors live under .*\n",
                                             "Specialist advisors are not included in this template; the maestro "
                                             "platform ships the full set.\n")], regex=True)

    # commands a template does not need
    if m["commands_exclude"]:
        for c in m["commands_exclude"]:
            f = out / ".claude" / "commands" / f"{c}.md"
            if f.is_file():
                f.unlink()
            pr = out / ".codex" / "prompts" / f"{c}.md"
            if pr.is_file():
                pr.unlink()
        n_cmd = len([x for x in (out / ".claude" / "commands").glob("*.md") if x.name != "README.md"])
        for doc in ("CLAUDE.md", "COMMAND.md", "AGENTS.md", ".codex/AGENTS.md"):
            dp = out / doc
            if not dp.is_file():
                continue
            dt = dp.read_text(encoding="utf-8")
            dt = drop_commands(dt, set(m["commands_exclude"]))
            dt = re.sub(r"(?m)^(## (?:Commands|Slash commands) \()\d+", rf"\g<1>{n_cmd}", dt)
            dt = re.sub(r"\b\d+ slash commands\b", f"{n_cmd} slash commands", dt)
            dp.write_text(dt, encoding="utf-8")
            for c in m["commands_exclude"]:
                for ln_no, ln in enumerate(dt.splitlines(), 1):
                    if re.search(rf"/{re.escape(c)}(?![\w-])", ln):
                        print(f"   WARN {doc}:{ln_no} still mentions /{c}: {ln.strip()[:90]}")
        print(f"   commands pruned: {', '.join(m['commands_exclude'])} -> {n_cmd} commands")

    # generated per-template README: the copy -> add your information -> talk quick start
    sel = set(STRUCTURE_GROUPS) if m["structure"] == "full" else set(m["structure"])
    folder = m["name"]
    idea = m.get("quickstart_idea") or (
        "Nowhere: describe it in the chat. Maestro drafts a blueprint"
        + (" and a clickable UI prototype" if "docs-experience" in sel else "")
        + ", and asks you to approve it before any code")
    rows = [("Only an idea", idea),
            ("Documents: requirements, API contracts, designs, a glossary",
             "`inputs/`. Agents read them and never change them" if "inputs" in sel
             else f"`{m.get('references', 'docs')}/`, or paste the text into the chat")]
    if "component-roots" in sel:
        rows.append(("Code", "`apps/` (web, mobile, CLI), `services/` (backends, workers), `packages/` (shared libraries)"))
    rows.append(("Passwords and keys", "Your local `.env`, which Git ignores. Never a document, never the chat"))
    table = "\n".join(f"| {a} | {b} |" for a, b in rows)
    if not (pack / "files" / "README.md").is_file():
        (out / "README.md").write_text(
            f"# {m['display_name']}\n\n{m['purpose']}\n\n"
            "You need Claude Code or Codex, Git, and Python 3.9 or newer.\n\n"
            "## Start a new product\n\n"
            f"1. **Copy** this folder and name it after your product: `cp -R {folder} ~/work/my-app`\n"
            "2. **Add what you have.** Nothing is required:\n\n"
            "| You have | Put it in |\n| --- | --- |\n" + table + "\n\n"
            + README_TALK + README_INSTALL + README_USE.replace("ENGINE", ".workspace/framework"), encoding="utf-8")

    # knowledge seed: a template knows nothing about the product until onboarding
    neutralize_project_knowledge(out / ".workspace" / "knowledge" / "project.yaml")
    neutralize_state(out)

    # identity + defaults
    patch(out / ".workspace" / "project.yaml", [
        (r'(?m)^  id: "maestro"$', f'  id: "{m["name"]}"'),
        (r'(?m)^  name: "maestro"$', f'  name: "{m["name"]}"'),
    ], regex=True)
    mode = m.get("execution_mode_default", "assisted")
    if mode not in ("direct", "assisted", "governed"):
        sys.exit(f"ERROR: execution_mode_default must be direct|assisted|governed, got {mode!r}")
    patch(out / ".workspace" / "methodology.yaml", [
        (r'(?m)^methodology: "[^"]+"$', f'methodology: "{m["methodology_default"]}"'),
        # the machine default must say what the variant profile promises: scope-guard reads it (R-017-03)
        (r'(?m)^(defaults:\n  execution_mode: )"[^"]+"$', rf'\g<1>"{mode}"'),
    ], regex=True)
    if f'defaults:\n  execution_mode: "{mode}"' not in (out / ".workspace" / "methodology.yaml").read_text(encoding="utf-8"):
        sys.exit("ERROR: could not set defaults.execution_mode in .workspace/methodology.yaml (format changed?)")
    if m.get("user_orders", "confirm") not in ("confirm", "run"):
        sys.exit(f"ERROR: user_orders must be confirm|run, got {m['user_orders']!r}")
    if m.get("user_orders") == "run":  # R-017-16
        patch(out / ".workspace" / "methodology.yaml", [('  user_orders: "confirm"', '  user_orders: "run"')])

    # CLAUDE.md: variant banner + profile right after the language-policy line
    claude = out / "CLAUDE.md"
    text = claude.read_text(encoding="utf-8")
    banner = (
        f"\n> **Variant: {m['display_name']}** — {m['purpose']}\n"
        f"\n{m.get('profile', '')}"
    )
    lines = text.splitlines(keepends=True)
    for i, l in enumerate(lines):
        if l.startswith("> Language policy"):
            lines.insert(i + 1, banner)
            break
    claude.write_text("".join(lines), encoding="utf-8")

    # .workspace/framework/INSTRUCTIONS.md is read from an entry document that already carries identity and profile:
    # a second copy here would only cost context in every session
    instr = out / FRAMEWORK / "INSTRUCTIONS.md"
    pointer = (f"You are **{m['display_name']}**. The entry document that led here (`CLAUDE.md` or `AGENTS.md`) carries the\n"
               "identity and the variant profile; they are not repeated in this file.\n\n")
    itext, n_id = re.subn(r"(?ms)^## Identity\n.*?(?=^Read in this order:$)", lambda _m: pointer,
                          instr.read_text(encoding="utf-8"), count=1)
    if n_id != 1:
        sys.exit("ERROR: .workspace/framework/INSTRUCTIONS.md: the Identity section before 'Read in this order:' was not found")
    instr.write_text(itext, encoding="utf-8")

    # ---- resolved identity: concrete variant name, exact expected answer (fixes "who are you") ----
    ident_block = (
        "## Identity (MANDATORY — answer exactly when asked who you are)\n\n"
        f"You are **{m['display_name']}** — not a generic AI assistant. When the user asks "
        "\"bạn là ai\" / \"who are you\" / \"what are you\", read the two files named below, then answer in the "
        "language of the question with ALL of:\n\n"
        "```text\n"
        f"1. I am {m['display_name']}, {m.get('role') or 'a coordinated multi-agent delivery system (analysis -> build -> QC)'}.\n"
        "2. The product I work on: <product.display_name in .workspace/project.yaml; null: 'not configured yet'>.\n"
        f"3. Methodology: {m['methodology_default']} | state: <current_state in .workspace/local/workflow-state.yaml; no file: 'no task yet'>.\n"
        "```\n\n"
        "Keep this identity the whole session, in every adapter (Claude, Codex). Never introduce yourself\n"
        "as Claude/Codex/a generic assistant while operating this workspace.\n"
    )
    ct = claude.read_text(encoding="utf-8")
    ct = re.sub(r"(?ms)^## Identity\n.*?(?=^---|^## )", ident_block + "\n", ct, count=1)
    claude.write_text(ct, encoding="utf-8")
    for adoc in (out / "AGENTS.md", out / ".codex" / "AGENTS.md"):
        if adoc.is_file():
            at = adoc.read_text(encoding="utf-8")
            at = re.sub(r"(?ms)^## Identity\n.*?(?=^## )", "", at)  # drop old generic block if present
            lines2 = at.splitlines(keepends=True)
            # root AGENTS.md is what Codex loads: it carries the variant banner + profile too
            extra = banner if adoc == out / "AGENTS.md" else ""
            for i2, l2 in enumerate(lines2):
                if l2.startswith("## "):
                    lines2.insert(i2, ident_block + extra + "\n")
                    break
            adoc.write_text("".join(lines2), encoding="utf-8")

    # counts in docs + health-check: the platform's live counts are what the copied docs say
    src_skills = len(list((ROOT / ".claude" / "skills").glob("*/SKILL.md")))
    src_tech = src_skills - len(list((ROOT / ".claude" / "skills").glob("skill-*/SKILL.md")))
    tech = n_skills - len(list((out / ".claude" / "skills").glob("skill-*/SKILL.md")))
    for doc in ("CLAUDE.md", "AGENTS.md", "README.md", "GUIDELINES.md"):
        p = out / doc
        if p.is_file():
            patch(p, [(rf"\b{src_skills} skills\b", f"{n_skills} skills"),
                      (rf"\b{src_tech} technical\b", f"{tech} technical")], regex=True, required=False)
    if not m.get("specialists_none"):
        patch(out / ".codex" / "AGENTS.md", [(r"\(\d+ advisor-only experts\)", f"({len(advisors(out))} advisor-only experts)")], regex=True)
    # the example list names only skills this variant ships (platform favourites first, then A-Z)
    shipped = sorted(d.parent.name for d in (out / ".claude" / "skills").glob("*/SKILL.md")
                     if not d.parent.name.startswith("skill-"))
    favourites = ["react", "angular", "vue", "prisma", "docker", "fastapi-python", "playwright-best-practices",
                  "postgresql-best-practices", "aws-cloud-services", "golang-pro"]
    examples = [x for x in favourites if x in shipped]
    examples += [x for x in shipped if x not in examples][:max(0, len(favourites) - len(examples))]
    patch(out / "CLAUDE.md", [(r"(?m)^(- \*\*\d+ technical skills\*\*: ).*$",
                               lambda mt: mt.group(1) + ", ".join(examples) + ", etc.")], regex=True)
    source = m.get("entry_docs")
    if source not in (None, "shared", "own"):
        sys.exit(f"ERROR: entry_docs must be shared|own, got {source!r}")
    shared = source is not None
    edits = [PACKS / "_shared" / "edits"] * shared + [pack / "edits"]
    for e in edits:
        apply_edits(e, out, entry_docs=False)
    # the folder sketches name only folders this template ships; lite gets the compact instructions
    prune_root_lists(out)
    prune_folder_guide(out)
    if "inputs" in pruned_groups:
        references_folder(out, m.get("references", "docs"))
    apath, cpath = out / "AGENTS.md", out / "CLAUDE.md"
    ctext = prune_layout(cpath.read_text(encoding="utf-8"), out)
    if m.get("instructions") == "compact":
        ctext = compact_claude(ctext, out, mode)
        atext = compact_agents(apath.read_text(encoding="utf-8"))
        apath.write_text(atext, encoding="utf-8")
        print(f"   instructions: compact CLAUDE.md {len(ctext):,} chars, AGENTS.md {len(atext):,} chars")
    cpath.write_text(ctext, encoding="utf-8")

    render_entry_docs(pack, out, source)
    for e in edits:
        apply_edits(e, out, entry_docs=True)
    write_expected(out)

    # regenerate derived artifacts inside the bundle
    run([sys.executable, ".workspace/framework/scripts/build-skill-catalog.py"], out)   # taxonomy + catalog doc
    run([sys.executable, ".workspace/framework/scripts/build-codex-plugin.py"], out)    # codex marketplace (skills copy)
    run([sys.executable, ".workspace/framework/scripts/build-codex-prompts.py"], out)   # codex prompts
    if "inputs" in pruned_groups:
        left = [f.relative_to(out).as_posix() for f in instruction_files(out) if INPUTS.search(f.read_text(encoding="utf-8"))]
        if left:
            sys.exit(f"ERROR: {m['name']} has no inputs/ but still names it in: {', '.join(left)}")

    digest = content_digest(out)
    generated_at = previous.get("generated_at") if previous.get("content_digest") == digest else None
    generated_at = generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    version = (out / FRAMEWORK / "VERSION").read_text(encoding="utf-8").strip()
    (out / RECORD).write_text(
        f"name: {m['name']}\ndisplay_name: \"{m['display_name']}\"\n"
        f"purpose: \"{m['purpose']}\"\nmethodology_default: {m['methodology_default']}\n"
        f"execution_mode_default: {mode}\n"
        f"version: {version}\n"
        f"skills: {n_skills}\nstructure: {m['structure'] if m['structure']=='full' else sorted(set(m['structure']))}\npruned_groups: {sorted(pruned_groups)}\n"
        f"content_digest: {digest}\ngenerated_at: \"{generated_at}\"\n"
        f"source: maestro platform (packs/{pack.name}/)\n"
        "note: \"In the maestro repository this folder is generated: change platform/ and rebuild. Your own copy is yours.\"\n",
        encoding="utf-8",
    )
    spec = importlib.util.spec_from_file_location("apply_to", out / FRAMEWORK / "scripts/apply-to.py")
    installer = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(installer)
    installer.write_lock(out, built=True)

    res = subprocess.run([sys.executable, ".workspace/framework/scripts/architecture-health-check.py", "--strict", "--template"],
                         cwd=out, capture_output=True, text=True)
    tail = "\n".join(res.stdout.strip().splitlines()[-6:])
    print(f"   health-check:\n{tail}\n")
    if res.returncode != 0:
        errors = [ln for ln in res.stdout.splitlines() if ln.startswith("- [error]")]
        print(f"   FAILED: health-check for {m['name']}\n   " + "\n   ".join(errors[:12]))
    st = subprocess.run([sys.executable, ".workspace/framework/scripts/selftest.py", "--template"], cwd=out, capture_output=True, text=True)
    print("   " + "\n   ".join(st.stdout.strip().splitlines()[:8]))
    if st.returncode != 0:
        print(f"   FAILED: selftest for {m['name']}")
    return res.returncode == 0 and st.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", nargs="?", help="pack name (packs/<name>/)")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    packs = sorted(p.parent for p in PACKS.glob("*/pack.yaml"))
    targets = packs if args.all else [p for p in packs if p.name == args.pack]
    if not targets:
        sys.exit(f"Usage: build-variant.py <name>|--all  (have: {[p.name for p in packs]})")
    write_expected(ROOT, plugin=True)
    failed = [p.name for p in targets if not build(p)]
    if failed:
        print(f"FAILED: {', '.join(failed)} (health-check or selftest; see above)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
