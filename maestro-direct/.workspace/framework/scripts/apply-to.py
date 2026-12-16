#!/usr/bin/env python3
"""Put THIS Maestro template into another project: install, upgrade, or switch to another template.

Run it from the (newer) template folder you want to apply:

  python3 .workspace/framework/scripts/apply-to.py ~/work/my-project --dry-run    # show the plan, change nothing
  python3 .workspace/framework/scripts/apply-to.py ~/work/my-project              # apply it (asks before writing)

What it does, by situation:
  install   the project has no Maestro yet -> adds .workspace/, .claude/, and .codex/ beside your code
  upgrade   the project has an older version -> replaces Maestro's own files: .workspace/framework/ as a whole, its
            agents, commands, and skills, the Codex adapter, the entry docs, model routing. It leaves alone what you or
            Maestro produced: every other folder in .workspace/ (it only adds what is missing), docs, your code
  switch    the project uses another Maestro template (e.g. lite -> sdlc) -> same as upgrade, plus the methodology
            becomes this template's default; requires --switch-variant
  A project from before version 3 keeps Maestro's files in other folders: the same run moves them to .workspace/ first
  (_migrate.py).

What is yours stays: your CLAUDE.md / AGENTS.md get a short Maestro import block (and in Maestro's own, what you
wrote below the last line stays), README.md is left alone, and your agents, commands, skills, hooks, permissions, and
Codex settings keep working. A file that you added inside .workspace/framework/ moves to .workspace/custom/, the place
for your own rules and templates. Only a command or agent whose name Maestro needs is renamed, my-<name>.
A file of yours at a path Maestro must write stops the run before anything changes.

It writes .workspace/install.json (keep it in Git): which template, version, and source this project runs, and a
fingerprint of every Maestro file. maestro-update.py reads it to update from inside the project, and the next upgrade
names the Maestro files that were changed here and puts your versions in a folder next to the backup.

Always: a backup of everything it replaces or moves goes to <project>/.workspace/local/apply-backups/<stamp>.tgz.
Afterwards it offers to load only the skills that match the project's stack (an install asks; with --yes or on an
upgrade it prints the command), then runs the project's selftest and health check. No third-party dependencies.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path


def _beside(name: str):
    """A module from this script's own folder, also when another script loads this file by its path."""
    spec = importlib.util.spec_from_file_location(f"maestro{name}", Path(__file__).resolve().parent / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


old_layout = _beside("_migrate")
blob_id, skill_policy = old_layout.blob_id, old_layout.skill_policy
WORKSPACE, FRAMEWORK, LOCAL, CUSTOM = old_layout.NEW, old_layout.FRAMEWORK, old_layout.LOCAL, old_layout.CUSTOM
TEMPLATE = Path(__file__).resolve().parents[3]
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
RECORD = f"{FRAMEWORK}/VARIANT.yaml"         # which template this is
LOCK = f"{WORKSPACE}/install.json"           # tracked: what this project runs, the same for the whole team
SOURCE_NOTE = f"{LOCAL}/maestro-source"      # ignored by Git: where Maestro is on this machine
BACKUPS, ARCHIVE = f"{LOCAL}/apply-backups", f"{WORKSPACE}/skills-archive"
SKILL_REGISTRY = f"{WORKSPACE}/registry/skills.yaml"
CONFIG = f"{WORKSPACE}/config"               # Maestro's settings; model_overrides inside them is yours
COPIED_DIRS = (".codex", ".github/workflows")
FRAMEWORK_DOCS = [f"{WORKSPACE}/README.md", ".markdownlint.json", "COMMAND.md"]
YOURS_FIRST = {".codex/config.toml", ".codex/hooks.json", ".markdownlint.json", "COMMAND.md"}  # merged or kept
ENTRY_DOCS = ["CLAUDE.md", "AGENTS.md", "README.md"]
GUARD_HOOK = re.compile(r"scripts/hooks/(?:scope|secret|destructive)-guard\.py")
CODEX_CONFIG = "# Codex CLI project-level configuration for"  # how every config.toml Maestro shipped begins
CODEX_LINES = {  # every setting line those files ever had, without its comma; any other line is your own setting
    "project_doc_fallback_filenames = [", "project_root_markers = [", "writable_roots = [", "]",
    *(f'".{d}/{f}"' for d, f in (("codex", "AGENTS.md"), ("agent", "workflow.md"), ("claude", "engine/workflow.md"),
                                 ("maestro", "engine/workflow.md"), ("workspace", "framework/workflow.md"))),
    '"AGENTS.md"', '"CLAUDE.md"', '"COMMAND.md"', '".claude"', '".maestro"', '".workspace"', '".runtime"', '"../.runtime"',
    '"../inputs"', '"apps"', '"docs"', '"infra"', '"inputs"', '"packages"', '"services"', '"tests"',
    'project_doc_fallback_filenames = ["CLAUDE.md"]', "project_doc_max_bytes = 65536",
    'approval_policy = "on-request"', 'sandbox_mode = "workspace-write"', 'web_search = "disabled"',
    "network_access = false", 'persistence = "save-all"', "max_bytes = 10485760",
    "[sandbox_workspace_write]", "[history]",
}
GENERATED = re.compile(r"docs/skill-catalog\.md$|^\.codex/(?:prompts|marketplace)/")  # rebuilt here: no edit of yours
JUNK = {"__pycache__", ".DS_Store", ".agent"}
INBOX_DIRS = ["inputs", "intake"]
IMPORT_START, IMPORT_END = "# >>> maestro (auto) >>>", "# <<< maestro (auto) <<<"
# Maestro's CLAUDE.md and AGENTS.md end with this line; before it existed they ended with the block that loads the rest.
YOUR_LINE = re.compile(r"(?m)^<!-- Your own instructions .*-->$\n?")
OUR_END = re.compile(r"(?m)^(?:# |<!-- )<<< maestro \(auto\) <<<.*$")
MODEL_OVERRIDES = re.compile(r"(?ms)^model_overrides:\n.*?(?=^\S|\Z)")


# ------------------------------------------------------------------ inspection
def variant_name(root: Path) -> str | None:
    for card in (root / RECORD, root / "VARIANT.yaml"):  # the second: before version 3
        m = re.search(r"(?m)^name:\s*\"?([\w.-]+)", card.read_text(encoding="utf-8")) if card.is_file() else None
        if m:
            return m.group(1)
    return None


def has_maestro(root: Path) -> bool:
    return (root / FRAMEWORK / "manifest.yaml").is_file() or old_layout.is_old(root)


def is_maestro_doc(text: str) -> bool:
    return bool(ENTRY_TEXT.search(text[:4000]))


def your_part(text: str) -> str:
    """What you wrote at the end of Maestro's CLAUDE.md or AGENTS.md."""
    ends = [m.end() for m in OUR_END.finditer(text)] or [m.start() for m in YOUR_LINE.finditer(text)]
    return YOUR_LINE.sub("", text[ends[-1]:]).strip("\n") if ends else ""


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


def stop_if_unsafe(target: Path) -> None:
    """Leave before anything is written when a step would fail halfway."""
    for rel in (".claude", ".claude/agents", ".claude/commands", ".claude/skills", ".codex", WORKSPACE, FRAMEWORK, LOCAL,
                ".maestro"):
        if (target / rel).is_symlink():
            sys.exit(f"{rel} is a symbolic link: Maestro would write into {(target / rel).resolve()}.\n"
                     "Replace it with a real folder, then rerun. Nothing was changed.")
    for rel in (".claude/settings.json", ".codex/hooks.json", "skills-lock.json"):
        try:
            json.loads((target / rel).read_text(encoding="utf-8") if (target / rel).exists() else "{}")
        except ValueError as e:
            sys.exit(f"{rel} is not valid JSON ({e}).\nFix it, then rerun. Nothing was changed.")


def stop_if_taken(target: Path) -> None:
    """An install must not write over a file of yours."""
    needed = [f.relative_to(TEMPLATE).as_posix() for d in (*COPIED_DIRS, WORKSPACE) for f in files_in(TEMPLATE / d)]
    needed += [d for d in FRAMEWORK_DOCS if (TEMPLATE / d).is_file()]
    yours = [r for r in dict.fromkeys(needed) if r not in (*YOURS_FIRST, LOCK) and not r.startswith(LOCAL + "/")
             and (target / r).is_file() and (target / r).read_bytes() != (TEMPLATE / r).read_bytes()]
    if yours:
        sys.exit("These files are yours, and Maestro must write its own at the same path:\n  " + "\n  ".join(yours) +
                 "\nMove or rename them (and whatever calls them), then rerun. Nothing was changed.")


# ------------------------------------------------------------------ what this project runs (LOCK)
def shipped_units(template: Path) -> list[str]:
    """What an upgrade replaces: files, and each skill as one folder. Merged files (settings, hooks) are not in it."""
    rels = [f.relative_to(template).as_posix() for d in (*SHIPPED, FRAMEWORK, CONFIG, *COPIED_DIRS)
            if (template / d).is_dir() for f in files_in(template / d)]
    rels += [d for d in (*FRAMEWORK_DOCS, *ENTRY_DOCS) if (template / d).is_file()]
    rels = [r for r in rels if r not in YOURS_FIRST and not GENERATED.search(r)]
    return sorted(rels) + sorted(f".claude/skills/{d.name}" for d in (template / ".claude/skills").iterdir() if d.is_dir())


def unit_path(root: Path, rel: str) -> Path:
    """Where Maestro's copy is: a skill that was set aside, or that yours replaces, waits in the archive."""
    archived = root / ARCHIVE / rel.rpartition("/")[2]
    return archived if rel.startswith(".claude/skills/") and archived.is_dir() else root / rel


def unit_id(root: Path, rel: str) -> str:
    """A fingerprint of Maestro's part; "" when it is not here, or the document is yours."""
    p = unit_path(root, rel)
    if p.is_dir():
        return blob_id("".join(f"{f.relative_to(p).as_posix()} {blob_id(f.read_bytes())}\n" for f in files_in(p)).encode())
    if not p.is_file():
        return ""
    if rel in ENTRY_DOCS:
        text = p.read_text(encoding="utf-8", errors="replace")
        if not is_maestro_doc(text):
            return ""
        yours = your_part(text)
        return blob_id((text.rstrip("\n").removesuffix(yours) if yours else text).strip("\n").encode("utf-8"))
    if rel.startswith(CONFIG + "/"):  # your model_overrides are carried over: they are no change to Maestro's part
        return blob_id(MODEL_OVERRIDES.sub("", p.read_text(encoding="utf-8")).encode("utf-8"))
    return blob_id(p.read_bytes())


def read_lock(root: Path) -> dict:
    try:
        lock = json.loads((root / LOCK).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(lock, dict) or not isinstance(lock.get("files"), dict):
        return {}
    lock["files"] = {r: i for r, i in lock["files"].items() if not r.startswith("/") and ".." not in r.split("/")}
    return lock


def edited_here(target: Path) -> list[str]:
    """Maestro's files that somebody changed in this project since the last install or upgrade, where the new version
    does not say the same. Empty without a LOCK: an older install recorded nothing to compare with."""
    return [rel for rel, was in read_lock(target).get("files", {}).items()
            if (now := unit_id(target, rel)) and now not in (was, unit_id(TEMPLATE, rel))]


def retired_here(target: Path) -> list[str]:
    """What an earlier version installed, this one no longer ships, and nobody changed here. Agents, commands, and the
    framework folder are not in it: their own steps see to them."""
    ships = set(shipped_units(TEMPLATE))
    return [rel for rel, was in read_lock(target).get("files", {}).items()
            if rel not in ships and rel not in ENTRY_DOCS and not rel.startswith((*SHIPPED, FRAMEWORK + "/"))
            and unit_id(target, rel) == was]


def git_out(folder: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def template_version(template: Path) -> dict:
    """Version, source, and commit of a template. The source is an address that teammates can use too, never a path
    of this machine, and never with a password in it."""
    # only a checkout of Maestro itself counts: a copy of a template has the Git history of a product
    top = git_out(template, "rev-parse", "--show-toplevel")
    maestro = bool(top) and (Path(top) / "platform/scripts/build-variant.py").is_file()
    url = git_out(template, "remote", "get-url", "origin") if maestro else ""
    commit = git_out(template, "rev-parse", "--short=12", "HEAD") if maestro else ""
    if commit and git_out(template, "status", "--porcelain", "--", "."):
        commit += "+changes"
    return {"template": variant_name(template) or template.name,
            "version": (template / FRAMEWORK / "VERSION").read_text(encoding="utf-8").strip(),
            "source": re.sub(r"^(https?://)[^/@]*@", r"\1", url) if re.match(r"https?://|ssh://|[\w.-]+@", url) else "",
            "commit": commit}


def write_lock(target: Path, built: bool = False) -> None:
    """`built`: scripts/build-variant.py puts the record into a template, for a project that begins as a copy of it.
    Only an install knows the source and the commit."""
    now, old = template_version(TEMPLATE), read_lock(target)
    now["source"] = "" if built else now["source"] or old.get("source", "")
    if built:
        now["commit"] = ""
    files = {rel: i for rel in shipped_units(TEMPLATE) if (i := unit_id(target, rel))}
    (target / LOCK).write_text(json.dumps({
        "note": "Written by Maestro's installer; keep it in Git. To update: python3 .workspace/framework/scripts/maestro-update.py",
        **now, "skill_policy": skill_policy(TEMPLATE / SKILL_REGISTRY),
        "installed_at": "" if built else datetime.now().strftime("%Y-%m-%d"),
        "files": files}, indent=1) + "\n", encoding="utf-8")
    if built:
        return
    note = target / SOURCE_NOTE
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(f"{TEMPLATE.parent}\n", encoding="utf-8")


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


def merge_lines(old: str, new: str) -> str:
    """.gitignore and .gitattributes: a block between Maestro's markers is replaced; of the other lines, the missing ones
    are added at the end."""
    block = re.compile(r"(?ms)^# >>> (maestro [^\n]*?) >>>\n.*?^# <<< \1 <<<\n?")
    for m in block.finditer(new):
        have = next((h for h in block.finditer(old) if h.group(1) == m.group(1)), None)
        old = (old[:have.start()] + m.group(0) + old[have.end():]) if have else \
            (old.rstrip("\n") + "\n\n" if old.strip() else "") + m.group(0)
    add = [line for line in block.sub("", new).splitlines() if line.strip() and line not in old.splitlines()]
    return old.rstrip("\n") + "\n" + ("\n" + "\n".join(add) + "\n" if add else "")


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
    renamed my-<name> when Maestro needs its name; generated coders belong beside the agents, not in a subfolder."""
    src, dst = TEMPLATE / rel, plan.target / rel
    agents = rel == ".claude/agents"
    called = agent_name if agents else (lambda p: p.stem)
    taken = {called(p) for p in src.rglob("*.md")} - {""}
    ships = {p.name for p in files_in(src)}
    yours: dict[Path, Path] = {}  # where it is -> where it goes
    dropped: list[str] = []
    for p in files_in(dst):
        if is_maestro_definition(p, rel):
            dropped += [p.relative_to(dst).as_posix()] if p.name not in ships else []
            continue
        new = p
        if agents and plan.mode != "install" and p.name.startswith("coder-") and p.name.endswith(".agent.md"):
            new = dst / p.name
        if called(p) in taken or (src / new.relative_to(dst)).is_file():
            new = new.with_name("my-" + p.name)
        while new != p and (new.exists() or new in yours.values()):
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

    slash = "" if agents else "/"
    stay = [n.relative_to(dst).as_posix() for p, n in yours.items() if n.name == p.name]
    renamed = [f"{slash}{called(p) or p.name} -> {slash}{n.name.removesuffix(p.name)}{called(p) or p.name}"
               for p, n in yours.items() if n.name != p.name]
    note = "".join(f"; {label}: {', '.join(names[:8])}" + (f" +{len(names) - 8} more" if len(names) > 8 else "")
                   for label, names in (("yours stay", stay), ("yours renamed, Maestro needs the name", renamed),
                                        ("Maestro's, not in this template, go to the backup only", dropped)) if names)
    plan.add("replace", f"{rel}/ (this template's set{note})", swap, [rel])


def build_plan(target: Path, switch: bool, moved: bool = False) -> Plan:
    """`moved`: the project had Maestro in an earlier layout and has just been moved to this one."""
    t_variant, s_variant = variant_name(target), variant_name(TEMPLATE)
    mode = "install" if not (moved or has_maestro(target)) else ("switch" if t_variant and s_variant and t_variant != s_variant
                                                    else "upgrade")
    if mode == "switch" and not switch:
        sys.exit(f"Target is {t_variant}, this template is {s_variant}. Re-run with --switch-variant to convert.")
    if mode == "install":
        stop_if_taken(target)
    plan = Plan(target, mode)
    T, S = target, TEMPLATE
    retired = retired_here(T)

    # 1. agents and commands
    for rel in SHIPPED:
        plan_definitions(plan, rel)

    # 2. the framework folder, as a whole. What somebody added to it moves to the folder for your own rules and templates
    shipped_before = read_lock(T).get("files", {})
    added = [r for f in files_in(T / FRAMEWORK) if not (S / (r := f.relative_to(T).as_posix())).exists()
             and r not in shipped_before and r != RECORD] if (T / FRAMEWORK).is_dir() else []

    def do_framework() -> None:
        stays = {f.relative_to(T / FRAMEWORK).as_posix() for f in files_in(T / FRAMEWORK)} if added else set()
        for r in added:
            dst = T / CUSTOM / Path(r).relative_to(FRAMEWORK)
            while dst.exists():
                dst = dst.with_name("my-" + dst.name)
            old_layout.to_custom(T, r, dst.relative_to(T).as_posix(), FRAMEWORK,
                                 stays - {a[len(FRAMEWORK) + 1:] for a in added})
        replace_tree(S / FRAMEWORK, T / FRAMEWORK)
    note = f"; added by you, now in {CUSTOM}/: {', '.join(r[len(FRAMEWORK) + 1:] for r in added[:5])}" \
           f"{', ...' if len(added) > 5 else ''}" if added else ""
    plan.add("replace", f"{FRAMEWORK}/ (version {template_version(S)['version']}{note})", do_framework, [FRAMEWORK])

    # 3. skills: yours stay. Where a template skill has the same name, yours stays loaded and the template's copy
    #    waits in the skills archive, like the skills that skills-focus.py archived
    s_sk, t_sk, arch = S / ".claude/skills", T / ".claude/skills", T / ARCHIVE
    names = sorted(d.name for d in s_sk.iterdir() if d.is_dir())
    here = sorted(d.name for d in t_sk.iterdir() if d.is_dir()) if t_sk.is_dir() else []
    extra = [n for n in here if n not in names and f".claude/skills/{n}" not in retired]
    same = [n for n in here if n in names and (mode == "install" or (arch / n).is_dir() or (t_sk / n).is_symlink())]
    archived = {n for n in names if (arch / n).is_dir()} | set(same)

    def do_skills() -> None:
        for n in names:
            replace_tree(s_sk / n, (arch if n in archived else t_sk) / n)
    note = f"; {len(archived)} in the archive" if archived else ""
    note += f"; yours stay: {', '.join(extra[:8])}{f' +{len(extra) - 8} more' if len(extra) > 8 else ''}" if extra else ""
    note += f"; yours used instead of the template's: {', '.join(same)}" if same else ""
    plan.add("update", f".claude/skills/ ({len(names)} template skills{note})", do_skills, [".claude/skills"])

    if retired:
        def do_retired() -> None:
            for rel in retired:
                p = unit_path(T, rel)
                shutil.rmtree(p) if p.is_dir() else p.unlink()
        what = [rel.replace(".claude/skills/", "skill ") for rel in retired]
        plan.add("remove", f"Maestro's, not in this version, unchanged here: {', '.join(what[:6])}"
                           f"{f' +{len(what) - 6} more' if len(what) > 6 else ''}", do_retired,
                 [unit_path(T, rel).relative_to(T).as_posix() for rel in retired])

    # 4. Codex adapter and workflows: template files win, your extra files stay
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

    # 5. framework docs
    docs = []
    for rel in FRAMEWORK_DOCS:
        src, dst = S / rel, T / rel
        if src.exists():
            if dst.exists() and (rel == "COMMAND.md" and mode == "install" or rel == ".markdownlint.json"
                                 and "doc conventions" not in dst.read_text(encoding="utf-8", errors="ignore")):
                plan.add("keep", f"{rel} (yours)", lambda: None)
                continue
            docs.append(rel)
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
            body = re.sub(r"(?m)^@\.(?:maestro|claude|workspace/framework)/(?:INSTRUCTIONS|MAESTRO)\.md\s*\n?", "", body)  # old one-line imports
            parts = []
            if rel == "AGENTS.md" or one_file:
                parts.append("## Maestro\n\nThis repository is operated by Maestro. Before any task, read "
                             "`.claude/MAESTRO-AGENTS.md` and follow it.\n")
            if rel == "CLAUDE.md" or one_file:
                parts.append("@.claude/MAESTRO.md\n")
            block = f"{IMPORT_START}\n" + "\n".join(parts) + f"{IMPORT_END}\n"
            (T / rel).write_text(body.rstrip("\n") + "\n\n" + block, encoding="utf-8")
        plan.add("merge", f"{rel} (yours kept) + Maestro instructions in .claude/{side.name}", do_side, [rel])

    # 7. settings.json: Maestro's guards and keys; your hooks, permissions, env, and other keys
    def do_settings() -> None:
        dst = T / ".claude/settings.json"
        new = json.loads((S / ".claude/settings.json").read_text(encoding="utf-8"))
        old = json.loads(dst.read_text(encoding="utf-8")) if dst.exists() else {}
        if (old.get("framework") or {}).get("name") == "maestro":
            del old["framework"]  # before version 3 this key held the version
        new["hooks"] = merge_hooks(old.get("hooks", {}), new["hooks"])
        for key in ("permissions", "env"):
            for k, v in (old.get(key) or {}).items():
                have = new.setdefault(key, {}).get(k, [])
                new[key][k] = list(dict.fromkeys(v + have)) if isinstance(v, list) else v
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps({**old, **new}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    plan.add("merge", ".claude/settings.json (Maestro's guards; your hooks, permissions, and env kept)", do_settings,
             [".claude/settings.json"])

    # 8. .gitignore, .gitattributes + skills-lock.json: union
    for name in (".gitignore", ".gitattributes"):
        if (S / name).exists():
            def do_lines(name=name):
                p = T / name
                have = p.read_text(encoding="utf-8") if p.exists() else ""
                new = merge_lines(have, (S / name).read_text(encoding="utf-8"))
                if new != have:
                    p.write_text(new, encoding="utf-8")
            plan.add("merge", f"{name} (Maestro's lines; yours stay)", do_lines, [name])
    if (S / "skills-lock.json").exists():
        def do_lock():
            new = json.loads((S / "skills-lock.json").read_text(encoding="utf-8"))
            p = T / "skills-lock.json"
            if p.exists():
                old = json.loads(p.read_text(encoding="utf-8"))
                for n, e in old.get("skills", {}).items():
                    if n in same or n not in new["skills"] and f".claude/skills/{n}" not in retired:
                        new["skills"][n] = e
            p.write_text(json.dumps(new, indent=2) + "\n", encoding="utf-8")
        plan.add("merge", "skills-lock.json (template + your installed skills)", do_lock, ["skills-lock.json"])

    # 9. config: new agents and profiles come from the template; your model_overrides are carried over
    if (T / CONFIG).is_dir():
        def do_config():
            for f in files_in(S / CONFIG):
                dst, new = T / f.relative_to(S), f.read_text(encoding="utf-8")
                mine = MODEL_OVERRIDES.search(dst.read_text(encoding="utf-8")) if dst.exists() else None
                if mine:
                    new = MODEL_OVERRIDES.sub(lambda _m: mine.group(0), new, count=1)
                copy_file(f, dst)
                dst.write_text(new, encoding="utf-8")
        plan.add("merge", f"{CONFIG}/ (this template's routing for its agents; your model_overrides kept)", do_config, [CONFIG])

    # 10. everything else in .workspace/, and docs/ for another template: add what is missing, never overwrite
    seeds = [p.relative_to(S).as_posix() for p in sorted((S / WORKSPACE).iterdir())
             if p.name not in {"framework", "local", "custom", "README.md", "install.json", *JUNK}]
    seeds += [f"{LOCAL}/README.md"] + (["docs"] if mode == "switch" and (S / "docs").is_dir() else [])

    def do_seed() -> None:
        for rel in seeds:
            if (S / rel).is_dir():
                seed_tree(S / rel, T / rel)
            elif not (T / rel).exists():
                copy_file(S / rel, T / rel)
    plan.add("seed", f"what is missing, and nothing of yours overwritten: {', '.join(seeds)}", do_seed)
    policy = skill_policy(T / SKILL_REGISTRY)
    if policy and policy != skill_policy(S / SKILL_REGISTRY):
        if policy == read_lock(T).get("skill_policy"):
            plan.add("replace", f"{SKILL_REGISTRY} (never edited here: this template's skill groups and risk levels)",
                     lambda: copy_file(S / SKILL_REGISTRY, T / SKILL_REGISTRY), [SKILL_REGISTRY])
        else:
            plan.add("keep", f"{SKILL_REGISTRY} (your skill groups and risk levels; the template's may have news)", lambda: None)
    for d in INBOX_DIRS:  # an upgrade too: the entry docs send people there
        if (S / d).is_dir() and not (T / d).exists():
            plan.add("seed", f"{d}/ (drop specs, bug reports, logs here)", lambda d=d: seed_tree(S / d, T / d))
    if mode == "install":
        reg = S / f"{WORKSPACE}/registry/components.yaml"
        roots = re.findall(r'(?m)^    - path: "([^"]+)"', reg.read_text(encoding="utf-8")) if reg.exists() else []
        if roots and not any((T / r).exists() for r in roots):
            def do_roots():
                p = T / f"{WORKSPACE}/registry/components.yaml"
                txt = p.read_text(encoding="utf-8")
                txt = re.sub(r'(?m)^(  scan_roots:\n)(?:    .*\n)+', r'\1    - path: "."\n      kinds: ["service", "worker", "gateway", "app", "package", "module"]\n', txt, count=1)
                p.write_text(txt, encoding="utf-8")
                y = T / f"{WORKSPACE}/project.yaml"  # seeded from the template above: say where the code really is
                if y.exists():
                    ytxt = re.sub(r'(?m)^component_roots:\n(?:  .*\n)+',
                                  'component_roots:\n  project: "."               # installed in place: the code stays where it is\n',
                                  y.read_text(encoding="utf-8"), count=1)
                    y.write_text(ytxt, encoding="utf-8")
            plan.add("adapt", f"component scan roots {roots} -> '.' (your code stays where it is)", do_roots)
    if mode == "switch":
        framework_top = {".claude", WORKSPACE, ".codex", ".github", "docs", *INBOX_DIRS, *JUNK}
        for d in sorted(x.name for x in S.iterdir() if x.is_dir() and x.name not in framework_top):
            if not (T / d).exists():
                plan.add("seed", f"{d}/ (structure of {s_variant})", lambda d=d: seed_tree(S / d, T / d))
        m = re.search(r"(?m)^methodology_default:\s*\"?([\w-]+)", (S / RECORD).read_text(encoding="utf-8"))
        if m:
            def setting(folder: Path, key: str) -> str:
                f = folder / f"{WORKSPACE}/methodology.yaml"
                found = re.search(rf'(?m)^  {key}: "([^"]+)"', f.read_text(encoding="utf-8")) if f.exists() else None
                return found.group(1) if found else ""
            # what the guards do with an order of the user belongs to the template, not to the project (R-017-16)
            orders = setting(S, "user_orders") or "confirm"
            # the execution mode follows, unless the user chose another one than the old template had
            was = re.search(r"(?m)^execution_mode_default:\s*\"?([\w-]+)",
                            (T / RECORD).read_text(encoding="utf-8") if (T / RECORD).exists() else "")
            own = setting(T, "execution_mode")
            mode_now = own if own and (not was or own != was.group(1)) else setting(S, "execution_mode")

            def do_method(meth=m.group(1)):
                p = T / f"{WORKSPACE}/methodology.yaml"
                if p.exists():
                    txt = re.sub(r'(?m)^methodology: "[^"]+"$', f'methodology: "{meth}"', p.read_text(encoding="utf-8"))
                    txt = re.sub(r'(?m)^(  execution_mode: )"[^"]+"', rf'\g<1>"{mode_now}"', txt, count=1)
                    txt, known = re.subn(r'(?m)^  user_orders:.*$', f'  user_orders: "{orders}"', txt)
                    if not known:
                        txt = re.sub(r'(?m)^(  execution_mode: .*)$', rf'\1\n  user_orders: "{orders}"', txt, count=1)
                    p.write_text(txt, encoding="utf-8")
            plan.add("adapt", f"methodology -> {m.group(1)}, execution mode -> {mode_now}, your orders -> {orders} "
                     f"({t_variant} -> {s_variant})", do_method, [f"{WORKSPACE}/methodology.yaml"])
    return plan


# ------------------------------------------------------------------ run
def offer_skill_focus(target: Path, ask: bool) -> None:
    """Every loaded skill costs context in every session. When the project's files show its stack, offer to load only
    the skills it needs: skills-focus.py asks for the user's OK (R-011-12), and --restore all undoes it.
    Without that question (--yes, an upgrade) only the command is printed."""
    script = target / FRAMEWORK / "scripts/skills-focus.py"
    if not script.is_file():
        return
    r = subprocess.run([sys.executable, str(script), "--suggest"], cwd=target, capture_output=True, text=True)
    m = re.search(r"(?m)^archive (\d+) skills \(saves ~([\d.]+)k tokens per session\)", r.stdout)
    if not m or m.group(1) == "0":
        return  # no stack in the files yet (onboarding offers it later), or nothing left to archive
    if ask:
        print("\nSkills: every loaded skill costs context in every session.", flush=True)
        subprocess.run([sys.executable, str(script), "--apply"], cwd=target)
    else:
        print(f"  skills: {m.group(1)} do not match this project's stack and cost ~{m.group(2)}k tokens in every "
              f"session; to load only the others: python3 {FRAMEWORK}/scripts/skills-focus.py --apply")


def finish(target: Path) -> int:
    py = sys.executable
    for gen in ("build-skill-catalog.py", "build-codex-prompts.py"):  # the project may bring its own skills/commands
        subprocess.run([py, f"{FRAMEWORK}/scripts/{gen}"], cwd=target, capture_output=True, text=True)
    ok = True
    for cmd in (["selftest.py"], ["architecture-health-check.py", "--strict"]):
        if (target / FRAMEWORK / "scripts" / cmd[0]).exists():
            r = subprocess.run([py, f"{FRAMEWORK}/scripts/{cmd[0]}", *cmd[1:]], cwd=target, capture_output=True, text=True)
            lines = [l for l in r.stdout.splitlines() if l.strip()]
            print(f"   {cmd[0]}: " + (lines[0] if cmd[0] == "selftest.py" and lines else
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
    stop_if_unsafe(target)
    move = old_layout.is_old(target)
    agents = {n[:-len(".agent.md")] for n in SHIPPED[".claude/agents"] if n.endswith(".agent.md")}
    if move:  # plan against a copy that was moved already; the project itself is untouched until you agree
        with tempfile.TemporaryDirectory(prefix="maestro-plan-") as tmp:
            copy = Path(tmp) / target.name
            old_layout.planning_copy(target, copy)
            moved, _ = old_layout.migrate(copy, TEMPLATE, agents)
            plan = build_plan(copy, args.switch_variant, moved=True)
    else:
        moved, plan = [], build_plan(target, args.switch_variant)
    print(f"Maestro apply-to: {plan.mode.upper()}  {variant_name(target) or '(no Maestro)'} -> "
          f"{variant_name(TEMPLATE) or TEMPLATE.name}\n  target: {target}")
    for kind, desc in [("move", m) for m in moved] + plan.steps:
        print(f"  [{kind:7}] {desc}")
    edited = edited_here(target)
    if edited:
        print(f"  ! {len(edited)} of Maestro's files were changed in this project. The new version replaces them, and yours "
              "are kept next to the backup:")
        print("\n".join(f"      {rel}" for rel in edited[:15]) + (f"\n      +{len(edited) - 15} more" if len(edited) > 15 else ""))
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
    bdir = target / BACKUPS
    saved = sorted({r for r in (*plan.backup, *(old_layout.old_parts(target) if move else ())) if (target / r).exists()})
    bdir.mkdir(parents=True, exist_ok=True)
    backup = bdir / f"{stamp}.tgz"
    with tarfile.open(backup, "w:gz") as tar:
        for rel in saved:
            tar.add(str(target / rel), arcname=rel, filter=lambda i: None if "apply-backups" in i.name.split("/") else i)
    print(f"  backup: {backup.relative_to(target)}  (restore: tar -xzf it inside the project)", flush=True)
    changed = bdir / f"{stamp}-your-changes"
    for rel in edited:
        src = unit_path(target, rel)
        shutil.copytree(src, changed / rel) if src.is_dir() else copy_file(src, changed / rel)
    conflicts: list[str] = []
    if move:
        _, conflicts = old_layout.migrate(target, TEMPLATE, agents)
        plan = build_plan(target, args.switch_variant, moved=True)
    for action in plan.actions:
        action()
    if edited:
        print(f"  your changed versions: {changed.relative_to(target)}/  (put what you still need into files of your own: "
              "they survive every upgrade)")
    for c in conflicts:
        print(f"  ! both the old and the new place had this file: the old version is {c}; review and delete one")
    offer_skill_focus(target, ask=plan.mode == "install" and not args.yes)
    code = finish(target)
    write_lock(target)  # last: the steps above may still adapt a file
    if plan.mode == "install" and code == 0:
        print(f"  next: cd {target} && claude (or codex), then just say: analyze this project / phân tích dự án này")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
