#!/usr/bin/env python3
"""Apply THIS Maestro template to another project: install, upgrade, or switch variant.

Run it from the (newer) template folder you want to apply:

  python3 scripts/apply-to.py ~/work/my-project --dry-run    # show the plan, change nothing
  python3 scripts/apply-to.py ~/work/my-project              # apply it (asks before writing)

What it does, by situation:
  install   the project has no Maestro yet -> adds .claude/ + .maestro/ + scripts beside your code
  upgrade   the project has an older Maestro copy -> replaces FRAMEWORK files only (agents, skills,
            commands, engine, scripts, model routing, entry docs); never touches what you or Maestro
            produced: knowledge, work, memory, history, runtime, registry, model_overrides, docs, your code
            (inside those folders it only refreshes notes and settings of Maestro's own that nobody edited)
  switch    the project uses another Maestro variant (e.g. lite -> sdlc) -> same as upgrade, plus the
            methodology switches to this template's default; requires --switch-variant

What is yours stays: your CLAUDE.md / AGENTS.md get a short Maestro import block (and in Maestro's own, what you
wrote below the last line stays), README.md is left alone, and your agents, commands, skills, hooks, permissions, and Codex settings keep working, like every rule, template, or
document that you added to the engine. Only a command or agent whose name Maestro needs is renamed, my-<name>.
A file of yours at a path Maestro must write stops the run before anything changes.

Always: a backup of everything it replaces goes to <project>/.maestro/runtime/apply-backups/<stamp>.tgz;
workspace state found inside .claude/ (older layout, write-protected by Claude Code) is moved to .maestro/.
Afterwards it runs the project's selftest and health check. No third-party dependencies.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1]
STATE_ITEMS = ["project.yaml", "methodology.yaml", "config", "registry", "governance", "knowledge", "work",
               "design", "decision", "observability", "memory", "history", "runtime", "skills-archive"]
# Every agent and command file Maestro has shipped, in any template or version. One of these names plus a section
# only Maestro writes marks a file an upgrade may swap; any other agent or command is yours and stays
# (the platform's scripts/repo-check.py fails when a shipped file does not pass this test).
SHIPPED = {
    ".claude/agents": {"README.md", "SPECIALISTS.md"} | {f"{n}.agent.md" for n in """
        accessibility-auditor agent-factory api-designer art-director audio-designer bug-router business-analyst
        cloud-architect code-reviewer coder-assets coder-data coder-database coder-infra coder-leader coordinator
        data-engineer database-architect dev-verification discovery-analyst economy-designer engine-architect
        eval-engineer event-architect game-designer game-director game-feel-designer game-ui-designer
        gameplay-ai-designer level-designer memory-update migration-strategist ml-ai-architect motion-designer
        multiplayer-architect narrative-designer onboarding performance-engineer playtest-analyst
        product-strategist qa-strategist qc-handoff qc-runner security-auditor solution-architect
        sre-observability task-analysis tech-artist tech-researcher technical-writer ui-ux-designer
        workflow-policy""".split()},
    ".claude/commands": {f"{n}.md" for n in """
        README access access-mode analyze-task art-direction autopilot aw-init bug coord create-coders dev evals
        feel git handoff-qc ideate intake investigate maestro-init manage-skills onboard overview plan-dev playtest
        policy-check progress qc resume-task route-bug ship skills status sync-memory toolchain verify-dev
        workspace-mode""".split()},
}
SHIPPED_TEXT = re.compile(r"(?m)^## (?:Responsible agent|Required rules|Rule bindings)\b|^# (?:Agent Catalog|Specialist Advisors|Commands Index)$")
ENTRY_TEXT = re.compile(r"\A# Maestro(?: — System Instructions| (?:SDLC|ADLC|GDLC|Lite|Enterprise|Brownfield))$"
                        r"|^You are \*\*Maestro|^## Identity \(MANDATORY|Maintainers: shared instructions live in AGENTS\.md"
                        r"|workspace with a multi-agent control plane|^`maestro` adds a control plane before source edits", re.M)
ENGINES = ["/".join(p) for p in ((".claude", "engine"), (".maestro", "engine"))]  # in parts: no template has both
# Engine files that only some templates, or only earlier versions, ship. Any other file in the engine that this
# template does not have is one that you added (a rule, a template, a document): it stays.
SHIPPED_ENGINE = re.compile(
    r"methodologies/|docs/diagrams/|component-naming-standard\.md$|standards/game\.md$"
    r"|docs/(?:command-index|game-studio-guide|game-toolchain|session-continuity)\.md$"
    r"|rules/(?:19-autonomous-delivery|27-session-continuity)-rules\.md$"
    r"|templates/(?:art-bible|asset-manifest|game-pitch|gdd|juice-checklist|level-brief|motion-bible|playtest-plan"
    r"|playtest-report|product-blueprint|session-handoff)\.template\.(?:md|yaml)$")
COPIED_DIRS = ("scripts", ".codex", "docs/governance/methodologies", ".github/workflows")
FRAMEWORK_DOCS = [".claude/INSTRUCTIONS.md", ".maestro/INSTRUCTIONS.md", ".claude/README.md",
                  ".maestro/README.md", ".claude/manifest.yaml", ".maestro/manifest.yaml", "VARIANT.yaml",
                  ".markdownlint.json", "COMMAND.md"]
YOURS_FIRST = {".codex/config.toml", ".codex/hooks.json", ".markdownlint.json", "COMMAND.md"}  # merged or kept
RETIRED = {  # Maestro's own files that no template ships any more
    "scripts/remove-workspace-git.sh": "it deletes this folder's .git",
    ".maestro/history/framework-changelog.md": "it logged work on Maestro, not on your product",
}
# Earlier templates also shipped notes about Maestro itself as if they were yours: its feedback, design records, and
# timeline. A file still byte-identical to one of those versions (git blob id) was never edited here: it goes to the
# backup and the clean seed takes its place.
OUR_NOTES = {
    ".maestro/memory/project/feedback/README.md": "4d33bc080745",
    ".maestro/memory/project/feedback/inbox.md": "8dea87e3cb61",
    ".maestro/memory/project/feedback/patterns.md": "e894b0206433",
    ".maestro/memory/project/feedback/anti-patterns.md": "553c8d485088",
    ".maestro/decision/index.yaml": "27d8f35f66a1 e21868ae5a8a",
    ".maestro/design/index.yaml": "cf3d446100a0",
    ".maestro/history/timeline.md": "4cfc816366c1 c1cadd962f86 039eb576c477",
    ".maestro/history/events.jsonl": "44c427fd132a 92af65fbb745",
    "docs/architecture/decisions/MAESTRO-ADR-001-aw-control-plane.md": "c2b58be881e2 c5653ae49b93 fde559e3867c",
    "docs/architecture/high-level-design/MAESTRO-HLD-001-product-workspace-control-plane.md":
        "2c982996e5c0 567b165e9f0d bf68fe86d553",
}
# The skill registry: the part above the generated catalog is policy kept by hand. These are the versions (sha1) that
# earlier templates shipped: one of them was never edited here and gives way to this template's policy.
SKILL_REGISTRY = ".maestro/registry/skills.yaml"
OUR_SKILL_POLICY = "60ab4c173538 de7bf7a1d979"
ENTRY_DOCS = ["CLAUDE.md", "AGENTS.md", "README.md"]
GUARD_HOOK = re.compile(r"scripts/hooks/(?:scope|secret|destructive)-guard\.py")
CODEX_CONFIG = "# Codex CLI project-level configuration for"  # how every config.toml Maestro shipped begins
CODEX_LINES = {  # every setting line those files ever had, without its comma; any other line is your own setting
    "project_doc_fallback_filenames = [", "project_root_markers = [", "writable_roots = [", "]",
    *(f'".{d}/{f}"' for d, f in (("codex", "AGENTS.md"), ("agent", "workflow.md"), ("claude", "engine/workflow.md"),
                                 ("maestro", "engine/workflow.md"))),
    '"AGENTS.md"', '"CLAUDE.md"', '"COMMAND.md"', '".claude"', '".maestro"', '".runtime"', '"../.runtime"',
    '"../inputs"', '"apps"', '"docs"', '"infra"', '"inputs"', '"packages"', '"services"', '"tests"',
    'project_doc_fallback_filenames = ["CLAUDE.md"]', "project_doc_max_bytes = 65536",
    'approval_policy = "on-request"', 'sandbox_mode = "workspace-write"', 'web_search = "disabled"',
    "network_access = false", 'persistence = "save-all"', "max_bytes = 10485760",
    "[sandbox_workspace_write]", "[history]",
}
JUNK = {"__pycache__", ".DS_Store", ".agent"}
INBOX_DIRS = ["inputs", "intake"]
CONFLICTS: list[str] = []
MIGRATED: list[str] = []
IMPORT_START, IMPORT_END = "# >>> maestro (auto) >>>", "# <<< maestro (auto) <<<"
# Maestro's CLAUDE.md and AGENTS.md end with this line; before it existed they ended with the block that loads the rest.
YOUR_LINE = re.compile(r"(?m)^<!-- Your own instructions .*-->$\n?")
OUR_END = re.compile(r"(?m)^(?:# |<!-- )<<< maestro \(auto\) <<<.*$")
# One shipped version had neither, the CLAUDE.md of maestro-adlc 2.0.0 (it loads AGENTS.md at its top): git blob id -> size
UNMARKED = {"d19b2de15bb3": 5478}


# ------------------------------------------------------------------ inspection
def variant_name(root: Path) -> str | None:
    v = root / "VARIANT.yaml"
    if v.exists():
        m = re.search(r"(?m)^name:\s*\"?([\w.-]+)", v.read_text(encoding="utf-8"))
        return m.group(1) if m else None
    return None


def has_maestro(root: Path) -> bool:
    markers = [root / d / f for d in (".maestro", ".claude") for f in ("engine", "manifest.yaml")]
    return any(m.exists() for m in markers) or variant_name(root) is not None


def is_maestro_doc(text: str) -> bool:
    return bool(ENTRY_TEXT.search(text[:4000]))


def blob_id(data: bytes) -> str:
    """The git blob id of these bytes, in the 12 characters that OUR_NOTES and UNMARKED use."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()[:12]


def your_part(text: str) -> str:
    """What you wrote at the end of Maestro's CLAUDE.md or AGENTS.md."""
    ends = [m.end() for m in OUR_END.finditer(text)] or [m.start() for m in YOUR_LINE.finditer(text)]
    if not ends:  # an UNMARKED version followed by your text
        data = text.encode("utf-8")
        sizes = [size for blob, size in UNMARKED.items() if blob_id(data[:size]) == blob]
        return data[max(sizes):].decode("utf-8", "replace").strip("\n") if sizes else ""
    return YOUR_LINE.sub("", text[ends[-1]:]).strip("\n")


def is_maestro_definition(p: Path, rel: str) -> bool:
    return p.name in SHIPPED[rel] and bool(SHIPPED_TEXT.search(p.read_text(encoding="utf-8", errors="ignore")))


def own_codex_settings(text: str) -> list[str]:
    """The setting lines of a .codex/config.toml that Maestro never shipped: the user wrote them."""
    if not text.startswith(CODEX_CONFIG):
        return ["all of it"]
    lines = [re.sub(r"\s+#.*$", "", line).strip() for line in text.splitlines()]
    return [line for line in lines if line and not line.startswith("#") and line.rstrip(",") not in CODEX_LINES]


def files_in(folder: Path) -> list[Path]:
    return [p for p in sorted(folder.rglob("*")) if p.is_file() and not JUNK & set(p.relative_to(folder).parts)]


def agent_name(p: Path) -> str:
    """An agent is called by the name: in its frontmatter; a file without one is a note, not an agent."""
    m = re.match(r"---\n(?:.*\n)*?name:[ \t]*[\"']?([\w.-]+)", p.read_text(encoding="utf-8", errors="ignore"))
    return m.group(1) if m else ""


def stop_if_unsafe(target: Path, mode: str) -> None:
    """Leave before anything is written when a step would fail halfway or overwrite a file of yours."""
    for rel in (".claude", ".claude/agents", ".claude/commands", ".claude/skills", ".codex", ".maestro", "scripts"):
        if (target / rel).is_symlink():
            sys.exit(f"{rel} is a symbolic link: Maestro would write into {(target / rel).resolve()}.\n"
                     "Replace it with a real folder, then rerun. Nothing was changed.")
    for rel in (".claude/settings.json", ".codex/hooks.json", "skills-lock.json"):
        try:
            json.loads((target / rel).read_text(encoding="utf-8") if (target / rel).exists() else "{}")
        except ValueError as e:
            sys.exit(f"{rel} is not valid JSON ({e}).\nFix it, then rerun. Nothing was changed.")
    if mode == "install":
        needed = [f.relative_to(TEMPLATE).as_posix() for d in COPIED_DIRS for f in files_in(TEMPLATE / d)]
        needed += [d for d in FRAMEWORK_DOCS if (TEMPLATE / d).is_file()]
        yours = [r for r in needed if r not in YOURS_FIRST and (target / r).is_file()
                 and (target / r).read_bytes() != (TEMPLATE / r).read_bytes()]
        if yours:
            sys.exit("These files are yours, and Maestro must write its own at the same path:\n  " + "\n  ".join(yours) +
                     "\nMove or rename them (and whatever calls them), then rerun. Nothing was changed.")


def git_dirty(root: Path) -> bool:
    if not (root / ".git").exists():
        return False
    r = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True)
    return bool(r.stdout.strip())


# ------------------------------------------------------------------ plan
class Plan:
    def __init__(self, target: Path, mode: str):
        self.target, self.mode = target, mode
        self.steps: list[tuple[str, str]] = []      # (kind, description)
        self.backup: set[str] = set()               # target-relative paths to archive before writing
        self.actions: list = []                     # callables executed in order

    def add(self, kind: str, desc: str, action, backup: list[str] | None = None) -> None:
        if backup and not any((self.target / b).exists() for b in backup):
            kind = "add"  # nothing of that name yet: the plan must not read as if something got replaced
        self.steps.append((kind, desc))
        self.actions.append(action)
        for b in backup or []:
            if (self.target / b).exists():
                self.backup.add(b)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def replace_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store", ".agent"))


def merge_tree_files(src: Path, dst: Path) -> None:
    """Template files overwrite their counterparts; files only in the target are kept."""
    for f in files_in(src):
        if f.relative_to(TEMPLATE).as_posix() not in YOURS_FIRST:
            copy_file(f, dst / f.relative_to(src))


def merge_hooks(yours: dict, maestro: dict) -> dict:
    """Maestro's guards plus every hook of yours, in the shape both tools use: {event: [{matcher, hooks: [...]}]}."""
    out = {event: list(groups) for event, groups in maestro.items()}
    for event, groups in yours.items():
        for g in groups:
            own = [h for h in g.get("hooks", []) if not GUARD_HOOK.search(str(h.get("command", "")))]
            if own:
                out.setdefault(event, []).append({**g, "hooks": own})
    return out


def our_notes(target: Path) -> list[str]:
    """The OUR_NOTES files still exactly as an earlier template shipped them (older layouts kept them in .claude/)."""
    found = []
    for rel, versions in OUR_NOTES.items():
        for p in (target / rel, target / rel.replace(".maestro/", ".claude/", 1)):
            data = p.read_bytes() if p.is_file() else b""
            if data and blob_id(data) in versions.split():
                found.append(rel)
                break
    return found


def skill_policy(root: Path) -> str:
    """sha1 of the policy part of the skill registry (older layouts kept it in .claude/); "" when there is none."""
    for p in (root / SKILL_REGISTRY, root / SKILL_REGISTRY.replace(".maestro/", ".claude/", 1)):
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="ignore").split("# >>> generated skill catalog")[0]
            return hashlib.sha1(text.rstrip().encode("utf-8")).hexdigest()[:12]
    return ""


def seed_tree(src: Path, dst: Path) -> int:
    """Copy files that do not exist yet; never overwrite."""
    n = 0
    for f in src.rglob("*"):
        if f.is_file() and f.name != ".DS_Store" and not (dst / f.relative_to(src)).exists():
            copy_file(f, dst / f.relative_to(src))
            n += 1
    return n


def plan_definitions(plan: Plan, rel: str) -> None:
    """Agents or commands: Maestro's old files go, this template's come. A file of yours stays where it is, or is
    renamed my-<name> when Maestro needs its name; generated coders move to this template's coders folder."""
    src, dst = TEMPLATE / rel, plan.target / rel
    agents = rel == ".claude/agents"
    called = agent_name if agents else (lambda p: p.stem)
    taken = {called(p) for p in src.rglob("*.md")} - {""}
    ships = {p.name for p in files_in(src)}
    coders = dst / "coders" if (src / "coders").is_dir() else dst
    yours: dict[Path, Path] = {}  # where it is -> where it goes
    dropped: list[str] = []
    generated = False
    for p in files_in(dst):
        if is_maestro_definition(p, rel):
            dropped += [p.relative_to(dst).as_posix()] if p.name not in ships else []
            continue
        new = p
        if agents and plan.mode != "install" and p.name.startswith("coder-") and p.name.endswith(".agent.md"):
            new, generated = coders / p.name, True
        elif called(p) in taken or (src / p.relative_to(dst)).is_file():
            new = p.with_name("my-" + p.name)
            while new.exists():
                new = new.with_name("my-" + new.name)
        yours[p] = new

    def swap() -> None:
        for p in files_in(dst):
            if p not in yours:
                p.unlink()
        for p, new in yours.items():
            if new == p:
                continue
            new.parent.mkdir(parents=True, exist_ok=True)
            p.rename(new)
            prefix = new.name.removesuffix(p.name)
            if agents and prefix:
                new.write_text(re.sub(r"(?m)^(name:[ \t]*[\"']?)", rf"\g<1>{prefix}", new.read_text(encoding="utf-8"),
                                      count=1), encoding="utf-8")
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns(*JUNK))
        for d in sorted(dst.rglob("*"), reverse=True):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        reg = plan.target / ".maestro/registry/agents.yaml"
        if generated and reg.exists():
            where = coders.relative_to(plan.target).as_posix()
            reg.write_text(re.sub(r"\.claude/agents/(?:coders/)?(coder-[\w-]+\.agent\.md)", rf"{where}/\1",
                                  reg.read_text(encoding="utf-8")), encoding="utf-8")

    slash = "" if agents else "/"
    stay = [n.relative_to(dst).as_posix() for p, n in yours.items() if n.name == p.name]
    renamed = [f"{slash}{called(p) or p.name} -> {slash}{n.name.removesuffix(p.name)}{called(p) or p.name}"
               for p, n in yours.items() if n.name != p.name]
    note = "".join(f"; {label}: {', '.join(names[:8])}" + (f" +{len(names) - 8} more" if len(names) > 8 else "")
                   for label, names in (("yours stay", stay), ("yours renamed, Maestro needs the name", renamed),
                                        ("Maestro's, not in this template, go to the backup only", dropped)) if names)
    plan.add("replace", f"{rel}/ (this template's set{note})", swap, [rel])


def build_plan(target: Path, switch: bool) -> Plan:
    t_variant, s_variant = variant_name(target), variant_name(TEMPLATE)
    mode = "install" if not has_maestro(target) else ("switch" if t_variant and s_variant and t_variant != s_variant
                                                    else "upgrade")
    if mode == "switch" and not switch:
        sys.exit(f"Target is {t_variant}, this template is {s_variant}. Re-run with --switch-variant to convert.")
    stop_if_unsafe(target, mode)
    plan = Plan(target, mode)
    T, S = target, TEMPLATE

    # 1. older layout: workspace state inside .claude/ -> .maestro/
    for item in STATE_ITEMS:
        old, new = T / ".claude" / item, T / ".maestro" / item
        if old.exists():
            def mv(old=old, new=new):
                if not new.exists():
                    new.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(old), str(new))
                else:  # both exist: move what is missing; keep conflicting versions side by side
                    pairs = [(f, new / f.relative_to(old)) for f in old.rglob("*") if f.is_file()] if old.is_dir() else [(old, new)]
                    for f, dst in pairs:
                        if not dst.exists():
                            copy_file(f, dst)
                        elif f.read_bytes() != dst.read_bytes():
                            copy_file(f, dst.with_name(dst.name + ".from-claude"))
                            CONFLICTS.append(str(dst.relative_to(T)))
                    shutil.rmtree(old) if old.is_dir() else old.unlink()
                for f in (new.rglob("*") if new.is_dir() else [new]):
                    if f.is_file() and f.suffix in {".md", ".yaml", ".yml", ".json", ".jsonl"}:
                        txt = f.read_text(encoding="utf-8", errors="ignore")
                        fixed = re.sub(r"\.claude/(" + "|".join(map(re.escape, STATE_ITEMS)) + r")", r".maestro/\1", txt)
                        if fixed != txt:
                            f.write_text(fixed, encoding="utf-8")
            plan.add("migrate", f".claude/{item} -> .maestro/{item} (Claude Code write-protects .claude/)", mv,
                     [f".claude/{item}"])
            MIGRATED.append(item)
    if MIGRATED:
        def repoint_state():
            pat = re.compile(r"\.claude/(" + "|".join(map(re.escape, STATE_ITEMS)) + r")(?![\w-])")
            for f in T.rglob("*"):
                rel = set(f.relative_to(T).parts)
                if f.is_file() and f.suffix in {".md", ".yaml", ".yml", ".json"} and not {".git", "node_modules", "apply-backups"} & rel:
                    txt = f.read_text(encoding="utf-8", errors="ignore")
                    fixed = pat.sub(r".maestro/\1", txt)
                    if fixed != txt:
                        f.write_text(fixed, encoding="utf-8")
        plan.add("adapt", "references .claude/<state> -> .maestro/<state> in the project's Maestro files", repoint_state)

    # 2. agents, commands, engine
    for rel in SHIPPED:
        plan_definitions(plan, rel)
    old_eng = next((e for e in ENGINES if (T / e).is_dir()), None)
    new_eng = next(e for e in ENGINES if (S / e).is_dir())
    other = [f.relative_to(T / old_eng).as_posix() for f in files_in(T / old_eng)] if old_eng else []
    other = [r for r in other if not (S / new_eng / r).exists()]
    gone = [r for r in other if SHIPPED_ENGINE.match(r)]
    added = [r for r in other if r not in gone]

    def do_engine() -> None:
        for r in added:
            if old_eng != new_eng:
                copy_file(T / old_eng / r, T / new_eng / r)
        merge_tree_files(S / new_eng, T / new_eng)
        for r in gone:
            (T / new_eng / r).unlink(missing_ok=True)
        for d in sorted((d for d in (T / new_eng).rglob("*") if d.is_dir()), reverse=True):
            if not any(d.iterdir()):
                d.rmdir()
    note = f"; {len(gone)} file(s) that this template does not ship go to the backup only: {', '.join(gone[:5])}" \
           f"{', ...' if len(gone) > 5 else ''}" if gone else ""
    note += f"; files you added stay: {', '.join(added[:5])}{', ...' if len(added) > 5 else ''}" if added else ""
    plan.add("replace", f"{new_eng}/{note}", do_engine, [new_eng])
    if old_eng and old_eng != new_eng:
        plan.add("remove", f"{old_eng}/ (old layout; this template keeps it in {new_eng}/)",
                 lambda: shutil.rmtree(T / old_eng), [old_eng])

    # 3. skills: yours stay. Where a template skill has the same name, yours stays loaded and the template's copy
    #    waits in the skills archive, like the skills that skills-focus.py archived
    s_sk, t_sk, arch = S / ".claude/skills", T / ".claude/skills", T / ".maestro/skills-archive"
    names = sorted(d.name for d in s_sk.iterdir() if d.is_dir())
    here = sorted(d.name for d in t_sk.iterdir() if d.is_dir()) if t_sk.is_dir() else []
    extra = [n for n in here if n not in names]
    same = [n for n in here if n in names and (mode == "install" or (arch / n).is_dir() or (t_sk / n).is_symlink())]
    archived = {n for n in names if (arch / n).is_dir()} | set(same)

    def do_skills() -> None:
        for n in names:
            replace_tree(s_sk / n, (arch if n in archived else t_sk) / n)
    note = f"; {len(archived)} in the archive" if archived else ""
    note += f"; yours stay: {', '.join(extra[:8])}{f' +{len(extra) - 8} more' if len(extra) > 8 else ''}" if extra else ""
    note += f"; yours used instead of the template's: {', '.join(same)}" if same else ""
    plan.add("update", f".claude/skills/ ({len(names)} template skills{note})", do_skills, [".claude/skills"])

    # 4. scripts and Codex adapter: template files win, your extra files stay
    for rel in COPIED_DIRS:
        if (S / rel).is_dir():
            if rel == ".github/workflows" and mode != "install" and not any((T / rel / f.name).is_file() for f in files_in(S / rel)):
                continue  # an optional check: you deleted it, or your version never had it
            plan.add("update", f"{rel}/ (template files; your own files stay)",
                     lambda rel=rel: merge_tree_files(S / rel, T / rel), [rel])
    toml = T / ".codex/config.toml"
    if toml.exists() and own_codex_settings(toml.read_text(encoding="utf-8", errors="ignore")):
        plan.add("keep", ".codex/config.toml (has your settings; Maestro's version is in .codex/config.maestro.toml)",
                 lambda: copy_file(S / ".codex/config.toml", T / ".codex/config.maestro.toml"))
    else:
        plan.add("replace", ".codex/config.toml", lambda: copy_file(S / ".codex/config.toml", toml))

    def do_codex_hooks() -> None:
        dst = T / ".codex/hooks.json"
        new = json.loads((S / ".codex/hooks.json").read_text(encoding="utf-8"))
        old = json.loads(dst.read_text(encoding="utf-8")) if dst.exists() else {}
        new = {**old, **new, "hooks": merge_hooks(old.get("hooks", {}), new["hooks"])}
        dst.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    plan.add("merge", ".codex/hooks.json (Maestro's guards; your hooks kept)", do_codex_hooks)
    for rel, why in RETIRED.items():
        if mode != "install" and (T / rel).is_file():
            plan.add("remove", f"{rel} (retired: {why})", lambda rel=rel: (T / rel).unlink(), [rel])

    # 5. framework docs
    docs = []
    for rel in FRAMEWORK_DOCS + (["docs/governance/README.md"] if mode != "install" else []):
        src, dst = S / rel, T / rel
        if src.exists():
            if dst.exists() and (rel == "COMMAND.md" and mode == "install" or rel == ".markdownlint.json"
                                 and "doc conventions" not in dst.read_text(encoding="utf-8", errors="ignore")):
                plan.add("keep", f"{rel} (yours)", lambda: None)
                continue
            docs.append(rel)
        elif dst.exists() and rel != "COMMAND.md" and not rel.startswith("docs/"):  # never delete your docs
            plan.add("remove", f"{rel} (old layout)", lambda dst=dst: dst.unlink(), [rel])
    plan.add("replace", f"Maestro's own documents: {', '.join(docs)}",
             lambda: [copy_file(S / rel, T / rel) for rel in docs], docs)

    # 6. entry docs: replace Maestro-owned ones; your own get an import block / pointer instead (one block with both
    #    when CLAUDE.md and AGENTS.md are the same file, a common symlink)
    one_file = all((T / d).exists() for d in ENTRY_DOCS[:2]) and (T / "CLAUDE.md").samefile(T / "AGENTS.md")
    for rel in ENTRY_DOCS:
        src, dst = S / rel, T / rel
        if not src.exists() or rel == "README.md" and (mode == "install" or not dst.exists()):
            continue  # the README is the project's: an install leaves it alone, and none is ever invented
        own = dst.exists() and not is_maestro_doc(dst.read_text(encoding="utf-8"))
        if not own:
            yours = your_part(dst.read_text(encoding="utf-8")) if dst.exists() else ""

            def do_entry(src=src, dst=dst, yours=yours):
                copy_file(src, dst)
                if yours:
                    dst.write_text(f"{src.read_text(encoding='utf-8').rstrip()}\n\n{yours}\n", encoding="utf-8")
            plan.add("replace", rel + (" (your own instructions at its end stay)" if yours else ""), do_entry, [rel])
            continue
        if rel == "README.md":
            plan.add("keep", "README.md (yours)", lambda: None)
            continue
        side = T / ".claude" / ("MAESTRO.md" if rel == "CLAUDE.md" else "MAESTRO-AGENTS.md")

        def do_side(src=src, side=side, rel=rel):
            txt = YOUR_LINE.sub("", src.read_text(encoding="utf-8")).rstrip("\n") + "\n"  # yours go into your own file
            # the side copy lives in .claude/: re-root @imports and relative links one level up
            txt = re.sub(r"(?m)^@(?!\.\./|/)(\S+)", lambda m: "@" + ("MAESTRO-AGENTS.md" if m.group(1) == "AGENTS.md"
                                                                     and (T / "AGENTS.md").exists()
                                                                     and not is_maestro_doc((T / "AGENTS.md").read_text(encoding="utf-8"))
                                                                     else "../" + m.group(1)), txt)
            txt = re.sub(r"\]\((?!https?:|mailto:|#|\.\./|/)([^)\s]+)\)", r"](../\1)", txt)
            copy_file(src, side)
            side.write_text(txt, encoding="utf-8")
            body = (T / rel).read_text(encoding="utf-8")
            body = re.sub(rf"(?s){re.escape(IMPORT_START)}.*?{re.escape(IMPORT_END)}\n?", "", body)
            body = re.sub(r"(?m)^@\.(?:maestro|claude)/(?:INSTRUCTIONS|MAESTRO)\.md\s*\n?", "", body)  # old one-line imports
            parts = []
            if rel == "AGENTS.md" or one_file:
                parts.append("## Maestro\n\nThis repository is operated by Maestro. Before any task, read "
                             "`.claude/MAESTRO-AGENTS.md` and follow it.\n")
            if rel == "CLAUDE.md" or one_file:
                parts.append("@.claude/MAESTRO.md\n")
            block = f"{IMPORT_START}\n" + "\n".join(parts) + f"{IMPORT_END}\n"
            (T / rel).write_text(body.rstrip("\n") + "\n\n" + block, encoding="utf-8")
        plan.add("merge", f"{rel} (yours kept) + Maestro instructions in .claude/{side.name}", do_side, [rel])

    # 7. settings.json: Maestro's guards and framework keys; your hooks, permissions, env, and other keys
    def do_settings() -> None:
        dst = T / ".claude/settings.json"
        new = json.loads((S / ".claude/settings.json").read_text(encoding="utf-8"))
        old = json.loads(dst.read_text(encoding="utf-8")) if dst.exists() else {}
        new["hooks"] = merge_hooks(old.get("hooks", {}), new["hooks"])
        for key in ("permissions", "env"):
            for k, v in (old.get(key) or {}).items():
                have = new.setdefault(key, {}).get(k, [])
                new[key][k] = list(dict.fromkeys(v + have)) if isinstance(v, list) else v
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps({**old, **new}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    plan.add("merge", ".claude/settings.json (Maestro's guards; your hooks, permissions, and env kept)", do_settings,
             [".claude/settings.json"])

    # 8. .gitignore + skills-lock.json: union
    if (S / ".gitignore").exists():
        def do_gitignore():
            p = T / ".gitignore"
            have = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
            add = [l for l in (S / ".gitignore").read_text(encoding="utf-8").splitlines() if l.strip() and l not in have]
            if add:
                p.write_text("\n".join(have + ["", "# --- Maestro ---"] + add) + "\n", encoding="utf-8")
        plan.add("merge", ".gitignore (Maestro lines appended)", do_gitignore, [".gitignore"])
    if (S / "skills-lock.json").exists():
        def do_lock():
            new = json.loads((S / "skills-lock.json").read_text(encoding="utf-8"))
            p = T / "skills-lock.json"
            if p.exists():
                old = json.loads(p.read_text(encoding="utf-8"))
                for n, e in old.get("skills", {}).items():
                    if n in same or n not in new["skills"]:
                        new["skills"][n] = e
            p.write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8")
        plan.add("merge", "skills-lock.json (template + your installed skills)", do_lock, ["skills-lock.json"])

    # 8a. config: new agents/profiles come from the template; your model_overrides are carried over
    if (S / ".maestro/config").is_dir() and (T / ".maestro/config").is_dir() or any(i == "config" for i in MIGRATED):
        def do_config():
            for f in (S / ".maestro/config").glob("*.yaml"):
                dst = T / ".maestro/config" / f.name
                new = f.read_text(encoding="utf-8")
                if dst.exists():
                    old = dst.read_text(encoding="utf-8")
                    blk = re.compile(r"(?ms)^model_overrides:\n.*?(?=^\S|\Z)")
                    mine = blk.search(old)
                    if mine and blk.search(new):
                        new = blk.sub(lambda _m: mine.group(0), new, count=1)
                copy_file(f, dst)
                dst.write_text(new, encoding="utf-8")
        plan.add("merge", ".maestro/config (template routing for current agents; your model_overrides kept)",
                 do_config, [".maestro/config"])

    # 8b. the engine moved between .maestro/ and .claude/: re-point references inside workspace state
    if old_eng and old_eng != new_eng:
        def do_repoint() -> None:
            for f in T.rglob("*"):
                if f.is_file() and f.suffix in {".md", ".yaml", ".yml", ".json"} and \
                        not {".git", "node_modules", "apply-backups"} & set(f.relative_to(T).parts):
                    txt = f.read_text(encoding="utf-8", errors="ignore")
                    fixed = re.sub(re.escape(old_eng) + r"(?=[/\"'`\s),\]:]|$)", new_eng, txt, flags=re.M)
                    if fixed != txt:
                        f.write_text(fixed, encoding="utf-8")
        plan.add("adapt", f"references {old_eng}/ -> {new_eng}/ in the project's Maestro files", do_repoint)

    # 9. workspace state + docs: seed what is missing, never overwrite
    seed_rels = [".maestro/" + i for i in STATE_ITEMS if i != "runtime"] + (["docs"] if mode != "install" else [])
    seed_rels = [rel for rel in seed_rels + [".maestro/runtime/README.md"] if (S / rel).exists()]

    ours = our_notes(T)  # now: the steps before this one re-point paths inside these files

    def do_seed() -> None:
        for rel in ours:
            (T / rel).unlink(missing_ok=True)
        for rel in seed_rels:
            if (S / rel).is_dir():
                seed_tree(S / rel, T / rel)
            elif not (T / rel).exists():
                copy_file(S / rel, T / rel)
    note = f"; {len(ours)} untouched file(s) about Maestro itself give way to clean ones" if ours else ""
    plan.add("seed", f"workspace state, only what is missing (nothing of yours overwritten{note}): {', '.join(seed_rels)}",
             do_seed, ours)
    if skill_policy(T) in OUR_SKILL_POLICY.split():
        plan.add("replace", f"{SKILL_REGISTRY} (never edited here: this template's skill groups and risk levels)",
                 lambda: copy_file(S / SKILL_REGISTRY, T / SKILL_REGISTRY), [SKILL_REGISTRY])
    elif skill_policy(T) not in ("", skill_policy(S)):
        plan.add("keep", f"{SKILL_REGISTRY} (your skill groups and risk levels; the template's may have news)", lambda: None)
    for d in INBOX_DIRS:  # an upgrade too: the entry docs send people there
        if (S / d).is_dir() and not (T / d).exists():
            plan.add("seed", f"{d}/ (drop specs, bug reports, logs here)", lambda d=d: seed_tree(S / d, T / d))
    if mode == "install":
        flows = sorted(f.name for f in (T / ".maestro").glob("*.y*ml"))
        if flows:  # mobile.dev's Maestro (mobile UI tests) also keeps its flows in .maestro/
            plan.add("note", f".maestro/ already holds {len(flows)} YAML file(s) of yours ({', '.join(flows[:3])}): they "
                             "stay. If they are mobile UI test flows, move them to a subfolder and point `maestro test` "
                             "there: this framework keeps its own YAML in .maestro/", lambda: None)
        reg = S / ".maestro/registry/components.yaml"
        roots = re.findall(r'(?m)^    - path: "([^"]+)"', reg.read_text(encoding="utf-8")) if reg.exists() else []
        if roots and not any((T / r).exists() for r in roots):
            def do_roots():
                p = T / ".maestro/registry/components.yaml"
                txt = p.read_text(encoding="utf-8")
                txt = re.sub(r'(?m)^(  scan_roots:\n)(?:    .*\n)+', r'\1    - path: "."\n      kinds: ["service", "worker", "gateway", "app", "package", "module"]\n', txt, count=1)
                p.write_text(txt, encoding="utf-8")
                y = T / ".maestro/project.yaml"  # seeded from the template above: say where the code really is
                if y.exists():
                    ytxt = re.sub(r'(?m)^component_roots:\n(?:  .*\n)+',
                                  'component_roots:\n  project: "."               # installed in place: the code stays where it is\n',
                                  y.read_text(encoding="utf-8"), count=1)
                    y.write_text(ytxt, encoding="utf-8")
            plan.add("adapt", f"component scan roots {roots} -> '.' (your code stays where it is)", do_roots)
    if mode == "switch":
        framework_top = {".claude", ".maestro", ".codex", "scripts", ".github", *INBOX_DIRS}
        for d in sorted(x.name for x in S.iterdir() if x.is_dir() and x.name not in framework_top):
            if not (T / d).exists():
                plan.add("seed", f"{d}/ (structure of {s_variant})", lambda d=d: seed_tree(S / d, T / d))
        m = re.search(r"(?m)^methodology_default:\s*\"?([\w-]+)", (S / "VARIANT.yaml").read_text(encoding="utf-8"))
        if m:
            def do_method(meth=m.group(1)):
                p = T / ".maestro/methodology.yaml"
                if p.exists():
                    p.write_text(re.sub(r'(?m)^methodology: "[^"]+"$', f'methodology: "{meth}"', p.read_text(encoding="utf-8")),
                                 encoding="utf-8")
            plan.add("adapt", f"methodology -> {m.group(1)} ({t_variant} -> {s_variant})", do_method, [".maestro/methodology.yaml"])
    return plan


# ------------------------------------------------------------------ run
def finish(target: Path) -> int:
    py = sys.executable
    for gen in ("build-skill-catalog.py", "build-codex-prompts.py"):  # the project may bring its own skills/commands
        subprocess.run([py, f"scripts/{gen}"], cwd=target, capture_output=True, text=True)
    ok = True
    for cmd in (["scripts/selftest.py"], ["scripts/architecture-health-check.py", "--strict"]):
        if (target / cmd[0]).exists():
            r = subprocess.run([py, *cmd], cwd=target, capture_output=True, text=True)
            lines = [l for l in r.stdout.splitlines() if l.strip()]
            print(f"   {cmd[0]}: " + (lines[0] if cmd[0].endswith("selftest.py") else
                                      " ".join(l for l in lines if l.startswith(("result:", "score:")))))
            if r.returncode != 0:
                for l in [l for l in lines if l.startswith(("  [", "- [error]"))][:8]:
                    print(f"      {l.strip()}")
            ok &= r.returncode == 0
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", type=Path)
    ap.add_argument("--dry-run", action="store_true", help="print the plan and change nothing")
    ap.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    ap.add_argument("--switch-variant", action="store_true", help="allow converting to this template's variant")
    args = ap.parse_args()
    target = args.target.expanduser().resolve()
    if not target.is_dir():
        sys.exit(f"Not a folder: {target}")
    if target == TEMPLATE or TEMPLATE in target.parents:
        sys.exit("Target must be a different folder from this template.")
    plan = build_plan(target, args.switch_variant)
    print(f"Maestro apply-to: {plan.mode.upper()}  {variant_name(target) or '(no Maestro)'} -> "
          f"{variant_name(TEMPLATE) or TEMPLATE.name}\n  target: {target}")
    for kind, desc in plan.steps:
        print(f"  [{kind:7}] {desc}")
    if args.dry_run:
        print("Dry run: nothing changed.")
        return 0
    if git_dirty(target):
        print("  ! the target has uncommitted git changes — commit or stash first so the upgrade is easy to review.")
    if not args.yes:
        if not sys.stdin.isatty():
            print("No terminal to confirm in: review the plan above, then rerun with --yes to apply it.")
            return 1
        if input("Apply? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Cancelled.")
            return 1
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bdir = target / ".maestro/runtime/apply-backups"
    bdir.mkdir(parents=True, exist_ok=True)
    backup = bdir / f"{stamp}.tgz"
    with tarfile.open(backup, "w:gz") as tar:
        for rel in sorted(plan.backup):
            tar.add(str(target / rel), arcname=rel)
    for action in plan.actions:
        action()
    print(f"  backup: {backup.relative_to(target)}  (restore: tar -xzf it inside the project)")
    for c in CONFLICTS:
        print(f"  ! kept both versions of {c} (the .claude/ copy is {c}.from-claude) — review and delete one")
    code = finish(target)
    if plan.mode == "install" and code == 0:
        print(f"  next: cd {target} && claude (or codex), then just say: analyze this project / phân tích dự án này")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
