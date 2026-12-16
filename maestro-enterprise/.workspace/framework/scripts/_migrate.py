"""Move a project from an earlier Maestro layout to `.workspace/`. apply-to.py calls it; it is not a command.

Everything that Maestro knows about its earlier folders is in this file:

  .maestro/engine/, .claude/engine/                    -> .workspace/framework/   (replaced by the new version)
  a rule, template, or document you added to it        -> .workspace/custom/
  .maestro/runtime/, .maestro/memory/sessions/         -> .workspace/local/, .workspace/local/sessions/
  .maestro/<state>/, .claude/<state>/                  -> .workspace/<state>/
  scripts/<Maestro's scripts>                          -> .workspace/framework/scripts/
  .claude/agents/{workflow,coders,specialists}/        -> .claude/agents/
  docs/governance/methodologies/                       -> .workspace/framework/methodologies/

Files that Maestro never shipped stay where they are: your scripts/, and for example the flows that mobile.dev's
Maestro keeps in .maestro/. References to the old places are corrected in the files that name them.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

NEW, FRAMEWORK, LOCAL, CUSTOM = ".workspace", ".workspace/framework", ".workspace/local", ".workspace/custom"
ENGINES = (".maestro/engine", ".claude/engine")
STATE = ("project.yaml", "methodology.yaml", "config", "registry", "governance", "knowledge", "work", "design",
         "decision", "observability", "memory", "history", "runtime", "skills-archive", "install.json")
OWN_NOTES = ("INSTRUCTIONS.md", "README.md", "manifest.yaml")  # Maestro's own documents beside the state
SCRIPTS = ("_genlib.py", "access-mode.py", "agent-activity.py", "agent-run.py", "apply-to.py",
           "architecture-health-check.py", "asset-check.py", "aw-init.py", "behavior-eval.py", "build-codex-plugin.py",
           "build-codex-prompts.py", "build-skill-catalog.py", "ideate.py", "maestro-init.py", "maestro-update.py",
           "palette.py", "remove-workspace-git.sh", "selftest.py", "session-handoff.py", "skills-focus.py",
           "status-dashboard.py", "toolchain-check.py", "validate-install.sh", "hooks/_lib.py",
           "hooks/destructive-guard.py", "hooks/scope-guard.py", "hooks/secret-guard.py")
# Engine files that only some templates, or only earlier versions, shipped. Any other file that the new template does not
# have is one that somebody added to the engine.
SHIPPED_ENGINE = re.compile(
    r"methodologies/|docs/diagrams/|component-naming-standard\.md$|standards/game\.md$"
    r"|docs/(?:command-index|game-studio-guide|game-toolchain|session-continuity)\.md$"
    r"|rules/(?:19-autonomous-delivery|27-session-continuity)-rules\.md$"
    r"|templates/(?:art-bible|asset-manifest|game-pitch|gdd|juice-checklist|level-brief|motion-bible|playtest-plan"
    r"|playtest-report|product-blueprint|session-handoff)\.template\.(?:md|yaml)$")
METHODOLOGIES = "docs/governance/methodologies"
OUR_METHODOLOGIES = {f"{n}.md" for n in """README adaptive adlc agentic-enterprise ai-native enterprise-agent-governance
    eval-driven-ai industry-alignment playtest-driven-game-dev risk-based-routing selection-matrix
    spec-driven-development""".split()}
# Earlier templates also shipped notes about Maestro itself as if they were yours: its feedback, design records, and
# timeline, and work indexes with lists of open ids that two branches conflict on. A file still byte-identical to one
# of those versions (git blob id) was never edited here: it goes to the backup and the clean seed takes its place.
OUR_NOTES = {
    "work/index.yaml": "15d8a0a300e8",
    "work/runs/index.yaml": "72301aba053a",
    "memory/project/feedback/README.md": "4d33bc080745",
    "memory/project/feedback/inbox.md": "8dea87e3cb61",
    "memory/project/feedback/patterns.md": "e894b0206433",
    "memory/project/feedback/anti-patterns.md": "553c8d485088",
    "decision/index.yaml": "27d8f35f66a1 e21868ae5a8a",
    "design/index.yaml": "cf3d446100a0",
    "history/timeline.md": "4cfc816366c1 c1cadd962f86 039eb576c477",
    "history/events.jsonl": "44c427fd132a 92af65fbb745",
    "docs/architecture/decisions/MAESTRO-ADR-001-aw-control-plane.md": "c2b58be881e2 c5653ae49b93 fde559e3867c",
    "docs/architecture/high-level-design/MAESTRO-HLD-001-product-workspace-control-plane.md":
        "2c982996e5c0 567b165e9f0d bf68fe86d553",
}
# The skill registry: the part above the generated catalog is policy kept by hand. These are the versions (sha1) that
# earlier templates shipped: one of them was never edited here and gives way to the new template's policy.
OUR_SKILL_POLICY = "60ab4c173538 de7bf7a1d979"
# Maestro's CLAUDE.md and AGENTS.md say where your own text begins, except one shipped version: the CLAUDE.md of
# maestro-adlc 2.0.0 (git blob id -> size). What follows those bytes is yours.
UNMARKED = {"d19b2de15bb3": 5478}
YOURS_BELOW = "<!-- Your own instructions below this line -->"
SKIP = {".git", "node_modules", ".venv", "venv", "vendor", "dist", "build", "target", ".next", "__pycache__",
        "apply-backups", "worktrees"}
JUNK = {"__pycache__", ".DS_Store"}
TEXT = {".md", ".yaml", ".yml", ".json", ".jsonl"}


def names(items) -> str:
    """A pattern for these names, and not for a longer one: config is no part of mobile.dev's .maestro/config.yaml."""
    return "(?:" + "|".join(re.escape(i) + (r"(?![\w-])" if "." in i else r"(?![\w-]|\.\w)") for i in items) + ")"


def blob_id(data: bytes) -> str:
    """The git blob id of these bytes, shortened to 12 characters."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()[:12]


def skill_policy(registry: Path) -> str:
    """sha1 of the policy part of a skill registry; "" when there is none."""
    if not registry.is_file():
        return ""
    text = registry.read_text(encoding="utf-8", errors="ignore").split("# >>> generated skill catalog")[0]
    return hashlib.sha1(text.rstrip().encode("utf-8")).hexdigest()[:12]


def to_custom(root: Path, old: str, new: str, framework: str, stays: set[str]) -> None:
    """Move a file that somebody added to the framework folder to your own folder, and keep its relative links working:
    `stays` are the paths in `framework` that do not move along."""
    src, dst = root / old, root / new
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix == ".md":
        def link(m: re.Match) -> str:
            path, _, anchor = m.group(1).partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(old), path))
            if not path or "://" in path or path.startswith(("/", "mailto:")) or not (root / target).exists():
                return m.group(0)
            inside = target[len(framework) + 1:] if target.startswith(framework + "/") else None
            if inside is not None:
                target = f"{FRAMEWORK if inside in stays or (root / target).is_dir() else CUSTOM}/{inside}"
            return f"]({os.path.relpath(target, os.path.dirname(new))}{'#' + anchor if anchor else ''})"
        text = src.read_text(encoding="utf-8", errors="surrogateescape")
        dst.write_text(re.sub(r"\]\(([^)\s]+)\)", link, text), encoding="utf-8", errors="surrogateescape")
    else:
        shutil.copy2(src, dst)


def is_old(root: Path) -> bool:
    """Does this project use a layout from before .workspace/? A .maestro/ folder alone says nothing: mobile.dev's
    Maestro has one too."""
    return (any((root / e).is_dir() for e in ENGINES) or any((root / d / "manifest.yaml").is_file() for d in (".maestro", ".claude"))
            or (root / ".maestro/registry").is_dir())


def our_scripts(root: Path) -> list[str]:
    """Maestro's scripts in scripts/: one of its names, and a text that only Maestro's has. Yours may share the name."""
    return [f"scripts/{n}" for n in SCRIPTS if (root / "scripts" / n).is_file()
            and re.search(r"maestro|\.claude/|Asset provenance gate|original game concept seeds|role-based game palette", (root / "scripts" / n).read_text(encoding="utf-8", errors="ignore"), re.I)]


def old_parts(root: Path) -> list[str]:
    """What the move takes away or rewrites, relative to the project: the backup holds all of it."""
    state = [f"{d}/{i}" for d in (".maestro", ".claude") for i in (*STATE, *OWN_NOTES, "engine")]
    parts = [p for p in (*state, ".claude/agents", "VARIANT.yaml", METHODOLOGIES,
                         "docs/governance/component-naming-standard.md", ".gitignore", ".gitattributes", *our_scripts(root))
             if (root / p).exists()]
    parts += [n for n in OUR_NOTES if n.startswith("docs/") and (root / n).is_file()]
    known = tuple(p + "/" for p in parts) + tuple(parts)
    return parts + [r for r in (f.relative_to(root).as_posix() for f in _naming_old_places(root)) if not r.startswith(known)]


def planning_copy(root: Path, copy: Path) -> None:
    """The parts of the project that the installer looks at, in `copy`: the plan is made there after a trial move, so a
    dry run shows the real plan and changes nothing. Other folders at the top are there, but empty."""
    copy.mkdir(parents=True, exist_ok=True)
    whole = {".claude", ".codex", ".github", ".agents", ".maestro", NEW}  # skills may be links into .agents/
    for p in root.iterdir():
        if p.name in SKIP or p.name == ".git":
            continue
        if p.is_symlink() or p.is_file():
            if p.suffix in TEXT or p.name.startswith(".git") or p.is_symlink():
                shutil.copy2(p, copy / p.name, follow_symlinks=False)
        elif p.name in whole:
            shutil.copytree(p, copy / p.name, symlinks=True, ignore=shutil.ignore_patterns(*SKIP))
        else:
            (copy / p.name).mkdir()
    # every file of scripts/ and docs/governance/ counts (an emptied folder goes); elsewhere, what the move rewrites
    some = [f for d in ("scripts", "docs/governance") if (root / d).is_dir() for f in _files(root / d)]
    for f in (*some, *_naming_old_places(root), *(root / n for n in OUR_NOTES if n.startswith("docs/"))):
        dst = copy / f.relative_to(root)
        if f.is_file() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)


def _files(folder: Path) -> list[Path]:
    """Every file in it, whatever its folder is called; a link counts as a file and is never followed."""
    return [p for p in sorted(folder.rglob("*")) if (p.is_symlink() or p.is_file())
            and not JUNK & set(p.relative_to(folder).parts)]


def _walk(root: Path):
    for here, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            yield Path(here) / n


def _naming_old_places(root: Path) -> list[Path]:
    """Text files that name a folder of the old layout."""
    pat = re.compile(r"\.(?:maestro|claude)/" + names((*STATE, "engine", "INSTRUCTIONS.md", "manifest.yaml")))
    return [f for f in _walk(root) if f.suffix in TEXT and not f.is_symlink()
            and pat.search(f.read_text(encoding="utf-8", errors="ignore"))]


def _move(old: Path, new: Path, root: Path, conflicts: list[str]) -> None:
    """Move a file or folder. When both places have it, move what is missing and keep a differing version beside the other."""
    if not new.exists():
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old), str(new))
        return
    for f in _files(old) if old.is_dir() else [old]:
        dst = new / f.relative_to(old) if old.is_dir() else new
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() and not dst.is_symlink():
            shutil.move(str(f), str(dst))
        elif not f.is_symlink() and f.read_bytes() != dst.read_bytes():
            side = dst.with_name(dst.name + ".from-old-layout")
            shutil.move(str(f), str(side))
            conflicts.append(side.relative_to(root).as_posix())
    shutil.rmtree(old) if old.is_dir() else old.unlink(missing_ok=True)


def migrate(root: Path, template: Path, agent_names: set[str]) -> tuple[list[str], list[str]]:
    """Move the project `root`. Returns what was done, one line each, and the files that now exist in two versions."""
    done: list[str] = []
    conflicts: list[str] = []
    scripts = our_scripts(root)

    # 1. Maestro's own notes and skill policy that nobody edited: before anything rewrites them
    notes = 0
    for rel, versions in OUR_NOTES.items():
        for p in [root / rel] if rel.startswith("docs/") else [root / ".maestro" / rel, root / ".claude" / rel]:
            if p.is_file() and blob_id(p.read_bytes()) in versions.split():
                p.unlink()
                notes += 1
    for d in (".maestro", ".claude"):
        if skill_policy(root / d / "registry/skills.yaml") in OUR_SKILL_POLICY.split():
            (root / d / "registry/skills.yaml").unlink()
        (root / d / "history/framework-changelog.md").unlink(missing_ok=True)  # work on Maestro, not on your product
    for doc in (root / "CLAUDE.md", root / "AGENTS.md"):
        data = doc.read_bytes() if doc.is_file() else b""
        for blob, size in UNMARKED.items():
            if len(data) > size and blob_id(data[:size]) == blob:
                doc.write_bytes(data[:size].rstrip(b"\n") + f"\n\n{YOURS_BELOW}\n".encode() + data[size:])
    if notes:
        done.append(f"{notes} untouched file(s) about Maestro itself give way to clean ones")

    # 2. the engine: the new version brings it; what somebody added to it becomes yours in .workspace/custom/
    added: dict[str, str] = {}  # old path -> new path
    for engine in ENGINES:
        if not (root / engine).is_dir():
            continue
        found = [f.relative_to(root / engine).as_posix() for f in _files(root / engine)]
        yours = [r for r in found if not (template / FRAMEWORK / r).exists() and not SHIPPED_ENGINE.match(r)]
        for rel in yours:
            added[f"{engine}/{rel}"] = f"{CUSTOM}/{rel}"
            to_custom(root, f"{engine}/{rel}", f"{CUSTOM}/{rel}", engine, set(found) - set(yours))
        shutil.rmtree(root / engine)
        done.append(f"{engine}/ -> {FRAMEWORK}/ (the new version)")
    if added:
        done.append(f"added to the engine, now in {CUSTOM}/: " + ", ".join(sorted(v[len(CUSTOM) + 1:] for v in added.values())))

    # 3. state, and Maestro's documents beside it
    moved = {".maestro": [], ".claude": []}
    for d in moved:
        for n in OWN_NOTES:
            if n != "README.md" or (root / d / n).is_file() and d == ".maestro" or (root / ".claude/manifest.yaml").exists():
                (root / d / n).unlink(missing_ok=True)
        sessions = root / d / "memory/sessions"
        for readme in (sessions / "README.md", root / d / "runtime/README.md"):
            readme.unlink(missing_ok=True)
        if sessions.is_dir():
            _move(sessions, root / LOCAL / "sessions", root, conflicts)
        if (root / d / "registry/intake.yaml").is_file():  # one template's name for the same index
            _move(root / d / "registry/intake.yaml", root / NEW / "registry/inputs.yaml", root, conflicts)
        for item in STATE:
            if (root / d / item).exists():
                _move(root / d / item, root / (LOCAL if item == "runtime" else f"{NEW}/{item}"), root, conflicts)
                moved[d].append(item)
        if moved[d]:
            done.append(f"{d}/ -> {NEW}/: " + ", ".join("runtime (now local/)" if i == "runtime" else i for i in moved[d]))
    lock = root / NEW / "install.json"
    if lock.is_file():  # its fingerprints name files that are gone
        try:
            lock.write_text(json.dumps({**json.loads(lock.read_text(encoding="utf-8")), "files": {}}) + "\n", encoding="utf-8")
        except (ValueError, TypeError):
            lock.unlink()
    rest = _files(root / ".maestro") if (root / ".maestro").is_dir() else []
    if rest:
        done.append(f".maestro/ keeps {len(rest)} file(s) that are not from this framework: "
                    + ", ".join(f.relative_to(root / ".maestro").as_posix() for f in rest[:3]))
    elif (root / ".maestro").is_dir():
        shutil.rmtree(root / ".maestro")

    # 4. scripts, methodology playbooks, the template's name card
    for rel in scripts:
        (root / rel).unlink()
    for d in ("scripts/hooks", "scripts"):
        if (root / d).is_dir() and not [p for p in (root / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"]:
            shutil.rmtree(root / d)
    if scripts:
        done.append(f"{len(scripts)} of Maestro's scripts leave scripts/ for {FRAMEWORK}/scripts/"
                    + ("; yours stay" if (root / "scripts").is_dir() else ""))
    for p in [root / METHODOLOGIES / n for n in sorted(OUR_METHODOLOGIES)] + [root / "docs/governance/component-naming-standard.md"]:
        p.unlink(missing_ok=True)
    if (root / METHODOLOGIES).is_dir() and not any((root / METHODOLOGIES).iterdir()):
        (root / METHODOLOGIES).rmdir()
    for doc in (root / "docs/governance").glob("*.md"):  # links to the documents that just left this folder
        text = doc.read_text(encoding="utf-8", errors="surrogateescape")
        new = re.sub(r"\]\((?:\./)?(methodologies/|component-naming-standard\.md)", rf"](../../{FRAMEWORK}/\1", text)
        if new != text:
            doc.write_text(new, encoding="utf-8", errors="surrogateescape")
    card = root / "VARIANT.yaml"
    if card.is_file():
        (root / FRAMEWORK).mkdir(parents=True, exist_ok=True)
        shutil.move(str(card), str(root / FRAMEWORK / "VARIANT.yaml"))

    # 5. what Git ignores and merges: drop the old block, the installer adds the new one
    for name, marker in ((".gitignore", "maestro local runtime"), (".gitattributes", "maestro shared logs")):
        p = root / name
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            new = re.sub(rf"(?ms)^# >>> {marker} >>>\n.*?^# <<< {marker} <<<\n?", "", text)
            new = re.sub(r"(?m)^!?\.maestro/(?:runtime|memory/sessions|history)/.*\n?", "", new)
            if new != text:
                p.write_text(new, encoding="utf-8")

    n = _repoint(root, added, [s[len("scripts/"):] for s in scripts], moved[".claude"], bool(rest), agent_names)
    if n:
        done.append(f"references to the old places corrected in {n} file(s)")
    for p in sorted((root / ".claude").glob("settings*.json")):
        try:
            rules = json.dumps(json.loads(p.read_text(encoding="utf-8")).get("permissions") or {})
        except (ValueError, AttributeError):
            continue
        if re.search(r"\.maestro/|\.claude/engine|(?<![\w./-])scripts/(?:" + "|".join(map(re.escape, SCRIPTS)) + ")", rules):
            done.append(f".claude/{p.name}: your permission rules name old places and are left as they are; update them yourself")
    return done, conflicts


def _repoint(root: Path, added: dict[str, str], scripts: list[str], claude_state: list[str], flows: bool,
             agent_names: set[str]) -> int:
    """Correct references in the project's text files. Permission rules are never touched: only you widen them."""
    subs = [(re.escape(old) + r"(?![\w-])", new) for old, new in sorted(added.items(), reverse=True)]
    subs += [(r"\.(?:maestro|claude)/engine(?![\w-])", FRAMEWORK),
             (r"\.maestro/\*\*", f"{NEW}/**"), (r"\.maestro/runtime(?![\w-])", LOCAL), (r"\.maestro/memory/sessions(?![\w-])", f"{LOCAL}/sessions"),
             (r"\.maestro/registry/intake\.yaml", f"{NEW}/registry/inputs.yaml"),
             (r"\.maestro/(INSTRUCTIONS\.md|manifest\.yaml)", rf"{FRAMEWORK}/\1"),
             (rf"\.maestro/({names(STATE)})", rf"{NEW}/\1")]
    if not flows:
        subs += [(r"(?<![\w/.-])\.maestro/(?![\w{<])", f"{NEW}/"), (r'"\.maestro"', f'"{NEW}"')]
    if claude_state:
        subs += [(r"\.claude/runtime(?![\w-])", LOCAL), (r"\.claude/memory/sessions(?![\w-])", f"{LOCAL}/sessions"),
                 (rf"\.claude/({names(claude_state)})", rf"{NEW}/\1")]
    ours = [(r"\.claude/agents/specialists/README\.md", ".claude/agents/SPECIALISTS.md"),
            (r"\.claude/agents/(?:workflow|coders|specialists(?:/[\w-]+)?)/(coder-[\w-]+|"
             + "|".join(sorted(map(re.escape, agent_names))) + r")\.agent\.md", r".claude/agents/\1.agent.md"),
            (rf"(?<![\w./-]){METHODOLOGIES}/", f"{FRAMEWORK}/methodologies/")]
    if scripts:
        ours.append((r"(?<![\w./-])(?:\./)?scripts/(" + "|".join(sorted(map(re.escape, scripts), reverse=True)) + r")(?![\w-])",
                     rf"{FRAMEWORK}/scripts/\1"))
    inside = [(r"(?<=\.\./)engine/", "framework/"), (r"(?<=\.\./)runtime/", "local/")]  # relative links between moved files

    def fix(text: str, rules: list[tuple[str, str]]) -> str:
        for old, new in rules:
            text = re.sub(old, new, text)
        return text

    count = 0
    for f in _walk(root):
        rel = f.relative_to(root)
        top = rel.parts[0]
        near = top in (".claude", ".codex", ".github", NEW) or len(rel.parts) == 1
        if f.is_symlink() or rel.as_posix().startswith(FRAMEWORK + "/"):
            continue
        if f.suffix not in TEXT and not (f.suffix == ".toml" and top == ".codex") and f.name != "Makefile":
            continue
        text = f.read_text(encoding="utf-8", errors="surrogateescape")
        rules = subs + (ours if near else []) + (inside if top == NEW else [])
        if top == ".claude" and f.name.startswith("settings") and f.suffix == ".json":
            try:
                data = json.loads(text)
            except ValueError:
                continue
            kept = data.pop("permissions", None) if isinstance(data, dict) else None
            new = json.loads(fix(json.dumps(data, ensure_ascii=False), rules))
            if new == data:
                continue
            if kept is not None:
                new["permissions"] = kept
            fixed = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
        else:
            fixed = fix(text, rules)
        if fixed != text:
            f.write_text(fixed, encoding="utf-8", errors="surrogateescape")
            count += 1
    return count
