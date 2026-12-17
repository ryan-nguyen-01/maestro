#!/usr/bin/env python3
"""Monorepo consistency check (platform-only: build-variant.py never copies it into a template).

  generated  each template (packs/*/pack.yaml) still matches the content_digest its last build recorded (a mismatch
             means the generated folder was edited by hand) and equals a fresh build of this platform made in a
             temp folder (no platform change left unpropagated)
  version    one version everywhere: VERSION, the Claude and Codex plugins, every template, and a section in CHANGELOG.md
  readme     the template tables in ../README.md, README.md, and packs/README.md list exactly the
             maestro-* folders that exist, with their real skill counts and methodology; the README
             "Current Counts" table matches the health check
  standards  the house standards hold together: ids unique and without gaps, every cited id exists, every MUST
             is on its own review checklist, the code review order names each CS id once, the default UI
             tokens meet the contrast floor they are sold with (DS-04)
  known      apply-to.py tells Maestro's files from the user's by name or text: it must recognise every agent and
             command we ship, where the user's own text in CLAUDE.md and AGENTS.md begins, and every Codex config
             that Git says we ever shipped
  templates  every template passes `selftest.py --template` and `architecture-health-check.py --strict
             --template` (exact counts); the platform passes `selftest.py --all` and the same health check
  install    each template installs into a project that already has its own agents, commands, skills, hooks, and
             settings, and then upgrades it; a project from before version 3 moves to .workspace/ and keeps its work:
             every file of the user survives and the project passes its checks
  claude     the marketplace at the repository root leads to the plugin in platform/, so `/plugin marketplace add
             <repository>` works; PLUGIN.md names only what the plugin has; no command or skill has a name that
             Claude Code uses itself. With the CLI and without --fast also: `claude plugin validate --strict`
             accepts the plugin and every .claude/, and a session in each folder, and one with the plugin, loads
             every agent, command, and skill (it has no login, so it costs nothing)
  app        the tests of the Maestro app in ../app/ pass (they run stand-ins for Claude and Codex, never the real
             tools; a test that needs a browser, IPv6, or macOS skips itself where there is none)

Usage:
  python3 scripts/repo-check.py           # everything (a few minutes)
  python3 scripts/repo-check.py --fast    # only what needs no build, install, per-template run, or app test (seconds)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# The check runs scripts inside the templates; a Python that writes __pycache__ beside them would leave the very junk the
# template selftest refuses. Apple's Python writes it elsewhere, which is why only other machines would see it.
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]  # platform/
REPO = ROOT.parent
FRAMEWORK = ".workspace/framework"
OLD_LAYOUT = "54d9f3e"  # the last commit whose templates kept their files in .maestro/ and .claude/engine/
# standards file -> (id prefix, heading of the checklist that must name every MUST of that file)
STANDARDS = {"code.md": ("CS", "## Review order"), "design.md": ("DS", "## Design review checklist"),
             "architecture.md": ("AS", "## Architecture review checklist"),
             "writing.md": ("WS", "## Before sending any document"), "agents.md": ("AG", "## Agent review checklist"),
             "game.md": ("GS", "## Craft review checklist")}
CONTRAST = [("--color-text", 4.5), ("--color-text-muted", 4.5), ("--color-primary", 4.5), ("--color-success", 4.5),
            ("--color-warning", 4.5), ("--color-danger", 4.5), ("--color-info", 4.5), ("--color-border-strong", 3.0)]
# Commands, bundled skills, and aliases of Claude Code (code.claude.com/docs/en/commands, read on 2026-12-16). A file of
# ours with such a name takes a command away from the user, or is never loaded: `ship` and `steward` are reserved.
CLAUDE_NAMES = set("""
    access add-dir advisor agents allowed-tools android app artifact-capabilities artifact-diagramming artifacts
    auto-mode-setup autocompact autofix-pr background bashes batch bg branch btw buddy bug cd changelog checkpoint checkup
    chrome claude-api claude-approvals claude-in-chrome clear code-review color compact config context continue copy cost
    dataviz debug deep-research design design-login design-sync desktop diff doctor effort eval-builder exit export fast
    feedback fewer-permission-prompts focus fork goal heapdump help hooks ide import init insights install-github-app
    install-slack-app ios keybindings list-agents login logout loop mcp memory mobile model motion new output-style passes
    peers permissions plan plugin plugin-authoring powerup pr-comments privacy-settings proactive quit radio
    rate-limit-options rc recap release-notes reload-plugins reload-skills remote-control remote-env rename reset restart
    resume review rewind routines run run-skill-generator sandbox schedule scroll-speed security-review settings
    setup-bedrock setup-vertex share ship ship-local simplify skill-doctor skills slides stats status statusline steward
    stickers stop subtask tags tasks team-onboarding teleport terminal-setup theme tp tui ultraplan ultrareview undo update
    update-config upgrade usage usage-credits verify vim voice web-setup whiteboard workflow-authoring workflows""".split())
COUNT_ROWS = {"Framework agents": "agents", "Skills": "skills", "Rules": "rules", "Templates": "templates",
              "Commands": "commands"}


def load_script(path: str):
    """A script of the platform, by its path."""
    spec = importlib.util.spec_from_file_location(Path(path).stem.replace("-", "_"), ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod


def templates() -> list[Path]:
    return sorted(p for p in REPO.glob("maestro-*") if (p / "CLAUDE.md").is_file())


def generated() -> dict[str, Path]:
    """pack name -> output folder, read from packs/*/pack.yaml."""
    out = {}
    for m in sorted((ROOT / "packs").glob("*/pack.yaml")):
        hit = re.search(r'(?m)^output:[ \t]*"?([^"\n#]+?)"?[ \t]*(?:#.*)?$', m.read_text(encoding="utf-8"))
        if hit:
            out[m.parent.name] = (ROOT / hit.group(1).strip()).resolve()
    return out


def skill_count(t: Path) -> int:
    return len(list((t / ".claude" / "skills").glob("*/SKILL.md")))


def recorded_digest(t: Path) -> str:
    v = t / FRAMEWORK / "VARIANT.yaml"
    hit = re.search(r"(?m)^content_digest:\s*(\S+)", v.read_text(encoding="utf-8")) if v.is_file() else None
    return hit.group(1) if hit else ""


def file_hashes(bundle: Path, bv) -> dict[str, str]:
    """Per-file hashes over exactly what content_digest covers, to name the files that differ."""
    hashes = {}
    for p in sorted(bundle.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(bundle)
        r = rel.as_posix()
        if r in (bv.RECORD, bv.LOCK) or {"__pycache__", ".git"} & set(rel.parts) or p.name == ".DS_Store" \
                or p.suffix == ".pyc" or (r.startswith(".codex/marketplace/plugins/") and "/skills/" in r) \
                or (r.startswith(".workspace/local/") and p.name != "README.md"):
            continue
        hashes[r] = hashlib.sha256(p.read_bytes()).hexdigest()
    return hashes


def diff_names(a: Path, b: Path, bv, limit: int = 8) -> str:
    ha, hb = file_hashes(a, bv), file_hashes(b, bv)
    names = sorted(k for k in set(ha) | set(hb) if ha.get(k) != hb.get(k))
    more = f" (+{len(names) - limit} more)" if len(names) > limit else ""
    return ", ".join(names[:limit]) + more


def copy_ignore(dir_: str, names: list[str]) -> set[str]:
    """Junk, plus the gitignored skill copies under .codex/marketplace/plugins/<p>/ (the build recreates them)."""
    skip = {n for n in names if n in {".git", "__pycache__", ".DS_Store", ".agent"} or n.endswith(".pyc")}
    d = Path(dir_)
    if d.parent.name == "plugins" and d.parent.parent.name == "marketplace":
        skip |= {"skills"} & set(names)
    return skip


def check_generated(fails: list[str], fast: bool) -> None:
    bv = load_script("scripts/build-variant.py")
    outputs = generated()
    fails += [f"[generated] {t.name}/ has no pack in packs/" for t in templates() if t.resolve() not in outputs.values()]
    for name, out in outputs.items():
        if not out.is_dir():
            fails.append(f"[generated] {out.name}: missing — run scripts/build-variant.py {name}")
            continue
        if bv.content_digest(out) != recorded_digest(out):
            fails.append(f"[generated] {out.name}: content differs from its last build (edited by hand?) — "
                         f"edit the platform and rerun scripts/build-variant.py {name}")
    if fast:
        return
    with tempfile.TemporaryDirectory(prefix="maestro-repo-check-") as tmp:
        src = Path(tmp) / ROOT.name
        shutil.copytree(ROOT, src, ignore=copy_ignore)
        r = subprocess.run([sys.executable, "scripts/build-variant.py", "--all"], cwd=src,
                           capture_output=True, text=True)
        if r.returncode != 0:
            fails.append(f"[generated] temp rebuild failed: {(r.stderr or r.stdout).strip()[-400:]}")
            return
        for name, out in outputs.items():
            fresh = Path(tmp) / out.name
            if out.is_dir() and fresh.is_dir() and bv.content_digest(fresh) != bv.content_digest(out):
                fails.append(f"[generated] {out.name}: stale against the platform — run scripts/build-variant.py "
                             f"--all (differs: {diff_names(fresh, out, bv)})")


def check_version(fails: list[str]) -> None:
    want = (ROOT / FRAMEWORK / "VERSION").read_text(encoding="utf-8").strip()
    found = {f"{t.name}/{FRAMEWORK}/VERSION": (t / FRAMEWORK / "VERSION").read_text(encoding="utf-8").strip()
             for t in templates() if (t / FRAMEWORK / "VERSION").is_file()}
    for t in [ROOT] + templates():
        for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
                    ".codex/marketplace/plugins/maestro/.codex-plugin/plugin.json"):
            if (t / rel).is_file():
                data = json.loads((t / rel).read_text(encoding="utf-8"))
                found[f"{t.name}/{rel}"] = data.get("version") or (data.get("metadata") or {}).get("version")
    fails += [f"[version] {where} says {v}, VERSION says {want}" for where, v in found.items() if v != want]
    if not re.search(rf"(?m)^## \[{re.escape(want)}\]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")):
        fails.append(f"[version] CHANGELOG.md has no section for {want}")


def table_rows(text: str, row: str) -> dict[str, tuple[str, ...]]:
    return {m.group(1): m.groups()[1:] for m in re.finditer(row, text, re.M)}


def check_readmes(fails: list[str]) -> None:
    present = {t.name: t for t in templates()}
    root_readme = REPO / "README.md"
    tables = [
        (root_readme, r"^\| \[`(maestro-[a-z]+)/`\]\([^)]*\) \| .*? \| ([a-z-]+) \| (\d+) \|$"),
        (ROOT / "README.md", r"^\| \[`(maestro-[a-z]+)/`\]\([^)]*\) \| .*? \| (\d+) \|$"),
        (ROOT / "packs" / "README.md", r"^\| `(maestro-[a-z]+)/` \| .*? \| ([a-z-]+) \| (\d+) \| .*\|$"),
    ]
    for readme, row in tables:
        if not readme.is_file():
            fails.append(f"[readme] missing {readme}")
            continue
        rows = table_rows(readme.read_text(encoding="utf-8"), row)
        label = readme.relative_to(REPO).as_posix()
        for name in sorted(set(present) - set(rows)):
            fails.append(f"[readme] {label}: template {name}/ is not in the table")
        for name in sorted(set(rows) - set(present)):
            fails.append(f"[readme] {label}: lists {name}/, which does not exist")
        for name in sorted(set(rows) & set(present)):
            cells, t = rows[name], present[name]
            if int(cells[-1]) != skill_count(t):
                fails.append(f"[readme] {label}: {name} skills {cells[-1]}, actual {skill_count(t)}")
            if len(cells) == 2:
                meth = re.search(r'(?m)^methodology:\s*"?([a-z-]+)', (t / ".workspace" / "methodology.yaml")
                                 .read_text(encoding="utf-8"))
                if meth and meth.group(1) != cells[0]:
                    fails.append(f"[readme] {label}: {name} methodology {cells[0]}, actual {meth.group(1)}")
    r = subprocess.run([sys.executable, ".workspace/framework/scripts/architecture-health-check.py", "--strict", "--template"], cwd=ROOT,
                       capture_output=True, text=True)
    m = re.search(r"(?m)^counts:(.*)$", r.stdout)
    counts = dict(re.findall(r"(\w+)=(\d+)", m.group(1))) if m else {}
    if not counts:
        fails.append("[readme] no counts from .workspace/framework/scripts/architecture-health-check.py")
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for label, key in COUNT_ROWS.items():
        m = re.search(rf"(?m)^\| {re.escape(label)} \| (\d+)", text)
        if not m:
            fails.append(f"[readme] README.md Current Counts: no '{label}' row")
        elif counts.get(key) and m.group(1) != counts[key]:
            fails.append(f"[readme] README.md Current Counts: {label} {m.group(1)}, health check {counts[key]}")


def cited_ids(text: str, prefix: str) -> list[int]:
    """Ids a checklist names, with its shorthands expanded: CS-11..24, DS-06/07, AG-06, AG-11..14."""
    out: list[int] = []
    for m in re.finditer(rf"{prefix}-(\d+)((?:(?:\.\.|/)\d+)*)", text):
        out.append(int(m.group(1)))
        for sep, n in re.findall(r"(\.\.|/)(\d+)", m.group(2)):
            out += range(out[-1] + 1, int(n) + 1) if sep == ".." else [int(n)]
    return out


def contrast(a: str, b: str) -> float:
    def luminance(h: str) -> float:
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_standards(fails: list[str]) -> None:
    for t in [ROOT] + templates():
        std, known = t / FRAMEWORK / "standards", set()
        for name, (pfx, heading) in STANDARDS.items():
            if not (std / name).is_file():
                continue
            label, text = f"[standards] {t.name}/{name}", (std / name).read_text(encoding="utf-8")
            rows = re.findall(rf"(?m)^{pfx}-(\d+) (MUST|SHOULD|MAY)\b", text)
            ids = [int(n) for n, _ in rows]
            known |= {f"{pfx}-{n:02d}" for n in ids}
            if sorted(ids) != list(range(1, len(ids) + 1)):
                fails.append(f"{label}: ids repeat or skip a number")
            if heading not in text:
                fails.append(f"{label}: no '{heading}' section")
                continue
            listed = cited_ids(re.split(r"\n## ", text.split(heading, 1)[1])[0], pfx)
            missed = [f"{pfx}-{int(n):02d}" for n, level in rows if level == "MUST" and int(n) not in listed]
            if missed:
                fails.append(f"{label}: MUST items missing from '{heading[3:]}': {', '.join(missed)}")
            if name == "code.md" and sorted(listed) != sorted(ids):
                fails.append(f"{label}: the review order must name every CS id exactly once")
            if name == "design.md":
                token = dict(re.findall(r"(--color-[\w-]+): (#[0-9a-f]{6});", text))
                for var, need in CONTRAST:
                    got = min(contrast(token[var], token[s]) for s in ("--color-bg", "--color-surface")) \
                        if var in token else 0.0
                    if got < need:
                        fails.append(f"{label}: default {var} reaches {got:.2f}:1, DS-04 needs {need}:1")
        for p in sorted(t.rglob("*")):
            if p.suffix not in (".md", ".yaml", ".py") or p.name == "standard-proposals.md" \
                    or {"skills", "marketplace", ".agent", "local", "packs"} & set(p.relative_to(t).parts):
                continue
            for ref in sorted(set(re.findall(r"\b(?:CS|DS|AS|WS|AG|GS)-\d{2}\b",
                                             p.read_text(encoding="utf-8", errors="ignore"))) - known):
                fails.append(f"[standards] {p.relative_to(REPO)}: cites {ref}, which does not exist in {t.name}")


def committed() -> dict[str, set[str]]:
    """Path -> every Git blob ever committed there; empty outside a Git checkout."""
    r = subprocess.run(["git", "log", "--all", "-m", "--raw", "--no-abbrev", "--no-renames", "--pretty=format:"],
                       cwd=REPO, capture_output=True, text=True)
    found: dict[str, set[str]] = {}
    for blob, path in re.findall(r"(?m)^:\d+ \d+ \w+ (\w+) [AMT]\t(.+)$", r.stdout):
        found.setdefault(path, set()).add(blob)
    return found


def check_known(fails: list[str]) -> None:
    at, trees = load_script(f"{FRAMEWORK}/scripts/apply-to.py"), templates()
    for t in trees:
        for rel in at.SHIPPED:
            for p in sorted((t / rel).rglob("*.md")):
                if not at.is_maestro_definition(p, rel):
                    fails.append(f"[known] {p.relative_to(REPO)}: an upgrade would take it for the user's own file — "
                                 "add its name to SHIPPED in apply-to.py (it needs a section of SHIPPED_TEXT too)")
        own = "## Ours\n\nMINE: use pnpm."  # what a user writes at the end of CLAUDE.md or AGENTS.md
        for rel in ("CLAUDE.md", "AGENTS.md"):
            text = (t / rel).read_text(encoding="utf-8")
            if not at.is_maestro_doc(text) or at.your_part(text) or at.your_part(f"{text.rstrip()}\n\n{own}\n") != own:
                fails.append(f"[known] {t.name}/{rel}: an upgrade cannot tell its end from what a user wrote below it — "
                             "it needs the last line (YOUR_LINE in apply-to.py)")
    configs = [(f"{t.name}/.codex/config.toml", (t / ".codex/config.toml").read_bytes()) for t in trees]
    for path, blobs in committed().items():
        if path == ".codex/config.toml" or path.endswith("/.codex/config.toml"):
            configs += [(path, subprocess.run(["git", "cat-file", "-p", b], cwd=REPO, capture_output=True).stdout) for b in blobs]
    for path, data in configs:
        own = at.own_codex_settings(data.decode("utf-8", "ignore"))
        if own:
            fails.append(f"[known] {path}: an upgrade would take these for the user's settings — add them to CODEX_LINES "
                         f"in apply-to.py: {own}")


def user_project() -> dict[str, str]:
    """A project that used Claude Code and Codex before Maestro came. Each file says MINE; two names clash on purpose."""
    hook = {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo MINE"}]}
    return {
        "CLAUDE.md": "# Our app\n\nMINE: use pnpm.\n",
        "src/index.js": "// MINE\n",
        "docs/guide.md": "# Guide\n\nMINE, see [a page that is gone](gone.md).\n",
        "scripts/deploy.sh": "#!/bin/sh\necho MINE\n",
        ".claude/commands/dev.md": "---\ndescription: MINE\n---\nStart the dev server.\n",
        ".claude/commands/frontend/component.md": "---\ndescription: MINE\n---\nNew component.\n",
        ".claude/agents/release-helper.md": "---\nname: release-helper\ndescription: MINE\n---\nAsks the release coordinator.\n",
        ".claude/agents/backend/reviewer.md": "---\nname: reviewer\ndescription: MINE\n---\nReviews the backend.\n",
        ".claude/agents/onboarding.md": "---\nname: onboarding\ndescription: MINE\n---\nWelcomes new colleagues.\n",
        ".claude/skills/docker/SKILL.md": "---\nname: docker\ndescription: MINE\n---\nOur Docker rules.\n",
        ".claude/skills/our-flow/SKILL.md": "---\nname: our-flow\ndescription: >\n  MINE in\n  two lines\n---\nOur flow.\n",
        ".claude/settings.json": json.dumps({"model": "MINE", "permissions": {"allow": ["Bash(npm test)"]},
                                             "hooks": {"PreToolUse": [hook]}}),
        ".codex/config.toml": 'model = "MINE"\n',
        ".codex/hooks.json": json.dumps({"hooks": {"PreToolUse": [hook]}}),
        ".markdownlint.json": '{"MD013": true, "_": "MINE"}\n',
    }


def apply_to(t: Path, project: Path, *options: str) -> str:
    """Run a template's apply-to.py on a project: what went wrong, or "" when the project passes its checks."""
    r = subprocess.run([sys.executable, str(t / FRAMEWORK / "scripts/apply-to.py"), str(project), "--yes", *options],
                       capture_output=True, text=True)
    out = r.stdout + r.stderr
    if r.returncode == 0 and re.search(r"-> PASS", out) and "result: pass" in out:
        return ""
    return " | ".join(x.strip() for x in out.splitlines()
                      if re.search(r"FAIL|result:|\[error\]|^ +\[|Error", x))[-400:] or "no output"


def check_update(t: Path, project: Path) -> str:
    """.workspace/framework/scripts/maestro-update.py in an installed project: it knows when nothing is new and when something is, and an
    update keeps the user's version of a Maestro file that was changed there."""
    def update(*options: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(project / ".workspace/framework/scripts/maestro-update.py"), *options], capture_output=True, text=True)
    r = update("--check")
    if r.returncode != 0 or "Up to date" not in r.stdout:
        return f"maestro-update.py --check right after an install: {(r.stdout + r.stderr)[-300:]}"
    lock, rule = project / ".workspace/install.json", f"{FRAMEWORK}/rules/00-core-rules.md"
    if str(REPO) in lock.read_text(encoding="utf-8"):
        return ".workspace/install.json holds a path of this machine"
    record = json.loads(lock.read_text(encoding="utf-8"))
    (project / rule).write_text("# an older text, changed here: MINE\n", encoding="utf-8")
    record["files"][rule] = "0" * 12  # as if an older version had been installed
    lock.write_text(json.dumps(record), encoding="utf-8")
    if update("--check").returncode != 3:
        return "maestro-update.py --check does not see a new version"
    r = update("--yes")
    kept = list((project / ".workspace/local/apply-backups").glob(f"*-your-changes/{rule}"))
    if r.returncode != 0 or (project / rule).read_bytes() != (t / rule).read_bytes():
        return f"maestro-update.py --yes did not update: {(r.stdout + r.stderr)[-300:]}"
    return "" if kept and "MINE" in kept[0].read_text(encoding="utf-8") else "an update lost a Maestro file that was changed here"


def check_install(fails: list[str]) -> None:
    moved = {".claude/commands/dev.md": ".claude/commands/my-dev.md",
             ".claude/agents/onboarding.md": ".claude/agents/my-onboarding.md",
             f"{FRAMEWORK}/rules/40-our-rule.md": ".workspace/custom/rules/40-our-rule.md"}
    for t in templates():
        with tempfile.TemporaryDirectory(prefix="maestro-install-") as tmp:
            project = Path(tmp) / "app"
            files = user_project()
            for step in ("install", "upgrade"):
                for rel, text in files.items():
                    if step == "install" or rel not in user_project():
                        (project / rel).parent.mkdir(parents=True, exist_ok=True)
                        (project / rel).write_text(text, encoding="utf-8")
                problem = apply_to(t, project)
                if problem:
                    fails.append(f"[install] {t.name}: {step} failed: {problem}")
                    break
                where = {rel: moved.get(rel, rel) for rel in files}
                lost = [rel for rel, p in where.items() if not (project / p).is_file()
                        or "MINE" not in (project / p).read_text(encoding="utf-8")]
                if lost:
                    fails.append(f"[install] {t.name}: {step} lost the user's {', '.join(lost)}")
                    break
                # what people add once Maestro is there; the upgrade must leave it alone
                files[".claude/agents/coder-api.agent.md"] = "---\nname: coder-api\ndescription: MINE\n---\nWrites the API.\n"
                files[f"{FRAMEWORK}/rules/40-our-rule.md"] = "# R-040: MINE\n"
                files[".workspace/knowledge/conventions.md"] = "# Conventions\n\nPC-1: MINE\n"
                files[".workspace/work/tasks/T-1/task.yaml"] = 'id: "T-1"\ntitle: "MINE"\n'
            else:
                problem = check_update(t, project)
                if problem:
                    fails.append(f"[install] {t.name}: {problem}")
    # a project that began as a copy of a template: CLAUDE.md and AGENTS.md are Maestro's, the text at their end is not
    lite = REPO / "maestro-lite"
    with tempfile.TemporaryDirectory(prefix="maestro-install-") as tmp:
        project = Path(tmp) / "app"
        shutil.copytree(lite, project, ignore=copy_ignore)
        own = "\nMINE: use pnpm, see [a page that is gone](gone.md).\n"
        for rel in ("CLAUDE.md", "AGENTS.md"):
            (project / rel).write_text("# Maestro Lite\n\nAn older version.\n\n# <<< maestro (auto) <<<\n" + own, encoding="utf-8")
        problem = apply_to(lite, project) or ", ".join(
            f"{rel} is not Maestro's text followed by the user's" for rel in ("CLAUDE.md", "AGENTS.md")
            if (project / rel).read_text(encoding="utf-8") != (lite / rel).read_text(encoding="utf-8") + own)
        if problem:
            fails.append(f"[install] a copy of maestro-lite: upgrade failed: {problem}")


def check_switch(fails: list[str]) -> None:
    """A change of the template takes over what that template does with the user's orders, in both directions (R-017-16)."""
    with tempfile.TemporaryDirectory(prefix="maestro-switch-") as tmp:
        project = Path(tmp) / "app"
        project.mkdir()
        (project / "main.py").write_text("print(1)\n", encoding="utf-8")
        for name in ("maestro-lite", "maestro-direct", "maestro-sdlc"):
            problem = apply_to(REPO / name, project, "--switch-variant")
            got, want = ([ln for ln in (root / ".workspace/methodology.yaml").read_text(encoding="utf-8").splitlines()
                          if re.match(r"methodology:|  execution_mode:|  user_orders:", ln)] for root in (project, REPO / name))
            if problem or [ln.split("#")[0].strip() for ln in got] != [ln.split("#")[0].strip() for ln in want]:
                fails.append(f"[install] change to {name}: {problem or f'{got}, want {want}'}")
                return
    # update.py: a copied template under another name, which holds the user's files and a Maestro file of an older version
    with tempfile.TemporaryDirectory(prefix="maestro-update-") as tmp:
        project, rule = Path(tmp) / "my-app", f"{FRAMEWORK}/rules/00-core-rules.md"
        shutil.copytree(REPO / "maestro-sdlc", project, ignore=copy_ignore)
        lock = project / ".workspace/install.json"
        record = json.loads(lock.read_text(encoding="utf-8"))
        record["files"][rule], record["version"] = "0" * 12, "0.9.0"
        lock.write_text(json.dumps(record), encoding="utf-8")
        (project / rule).write_text("# older\n", encoding="utf-8")
        (project / ".workspace/work/tasks/T-1").mkdir(parents=True)
        mine = project / ".workspace/work/tasks/T-1/task.yaml"
        mine.write_text('id: "T-1"\ntitle: "MINE"\n', encoding="utf-8")
        for options, code in ((["--check"], 3), (["--yes"], 0), (["--check"], 0), (["--to", "lite", "--yes"], 0)):
            r = subprocess.run([sys.executable, str(REPO / "update.py"), str(project), *options], capture_output=True, text=True)
            if r.returncode != code:
                fails.append(f"[install] update.py {' '.join(options)}: exit {r.returncode}, want {code}: {(r.stdout + r.stderr)[-300:]}")
                return
        if (project / rule).read_bytes() != (REPO / "maestro-lite" / rule).read_bytes() or "MINE" not in mine.read_text(encoding="utf-8"):
            fails.append("[install] update.py did not update a Maestro file, or lost the user's task")
        record = json.loads(lock.read_text(encoding="utf-8"))
        record["version"], record["commit"], record["files"][rule] = "99.0.0", "", "0" * 12
        lock.write_text(json.dumps(record), encoding="utf-8")
        r = subprocess.run([sys.executable, str(REPO / "update.py"), str(project), "--yes"], capture_output=True, text=True)
        if r.returncode != 1 or "may be OLDER" not in r.stdout:
            fails.append("[install] update.py --yes went back to an older version without a warning")


def check_old_layout(fails: list[str]) -> None:
    """A project that began as a copy of a template from before version 3: it moves to .workspace/ and loses nothing."""
    for name, engine in (("maestro-sdlc", ".maestro/engine"), ("maestro-brownfield", ".claude/engine")):
        tree = next((c for c in (OLD_LAYOUT, "a9dff89") if subprocess.run(
            ["git", "cat-file", "-e", f"{c}:{name}/{engine}/workflow.md"], cwd=REPO, capture_output=True).returncode == 0), None)
        if not tree:
            print(f"  note: {name} from before version 3 is not in this clone's history; its move was not checked")
            continue
        with tempfile.TemporaryDirectory(prefix="maestro-old-") as tmp:
            project = Path(tmp) / "app"
            project.mkdir()
            data = subprocess.run(["git", "archive", f"{tree}:{name}"], cwd=REPO, capture_output=True).stdout
            subprocess.run(["tar", "-x", "-C", str(project)], input=data, check=True)
            # where the user's file is -> where it must be afterwards
            files = {".maestro/work/tasks/T-1/task.yaml": ".workspace/work/tasks/T-1/task.yaml",
                     ".maestro/runtime/workflow-state.yaml": ".workspace/local/workflow-state.yaml",
                     ".maestro/memory/sessions/s.md": ".workspace/local/sessions/s.md",
                     ".maestro/knowledge/build/notes.md": ".workspace/knowledge/build/notes.md",
                     f"{engine}/rules/40-our-rule.md": ".workspace/custom/rules/40-our-rule.md",
                     ".claude/agents/coders/coder-api.agent.md": ".claude/agents/coder-api.agent.md",
                     ".maestro/config.yaml": ".maestro/config.yaml",  # of mobile.dev's Maestro
                     "scripts/deploy.py": "scripts/deploy.py", "src/app.js": "src/app.js"}
            for rel in files:
                (project / rel).parent.mkdir(parents=True, exist_ok=True)
                (project / rel).write_text("---\nname: coder-api\n---\nMINE\n" if rel.endswith(".agent.md") else "# MINE\n",
                                           encoding="utf-8")
            with (project / "CLAUDE.md").open("a", encoding="utf-8") as f:
                f.write("\nMINE: read .maestro/knowledge/project.yaml\n")
            problem = apply_to(REPO / name, project)
            lost = [old for old, new in files.items() if not (project / new).is_file()
                    or "MINE" not in (project / new).read_text(encoding="utf-8")]
            if problem or lost:
                fails.append(f"[install] {name} from before version 3: {problem or 'lost ' + ', '.join(lost)}")
            elif "MINE: read .workspace/knowledge/project.yaml" not in (project / "CLAUDE.md").read_text(encoding="utf-8"):
                fails.append(f"[install] {name} from before version 3: the user's line in CLAUDE.md was lost or not corrected")
            elif (project / engine).exists() or (project / "scripts/selftest.py").exists():
                fails.append(f"[install] {name} from before version 3: Maestro's old files are still there")


def loaded_by_claude(folder: Path, config: Path, *options: str) -> dict:
    """The first event of a session in this folder: the names of the agents, skills, and commands that Claude Code loaded.
    The empty config folder has no login and the keys are taken out, so the session ends before any request."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE", "AWS_", "GOOGLE_"))}
    r = subprocess.run(["claude", "-p", "hi", "--output-format", "stream-json", "--verbose", "--max-turns", "1", *options],
                       cwd=folder, env={**env, "CLAUDE_CONFIG_DIR": str(config)}, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    events = (json.loads(line) for line in r.stdout.splitlines() if line.startswith("{"))
    return next((e for e in events if e.get("subtype") == "init"), {})


def claude_names(root: Path) -> dict[str, set[str]]:
    """What Claude Code should load from a folder, under the names of its session event."""
    d, hidden = root / ".claude", re.compile(r"(?m)^user-invocable: *false")  # for the model only: not in the list
    return {"agents": {re.search(r'(?m)^name: *"?([\w-]+)', f.read_text(encoding="utf-8")).group(1)
                       for f in d.rglob("*.agent.md")},
            "slash_commands": {f.stem for f in (d / "commands").glob("*.md")},
            "skills": {f.parent.name for f in (d / "skills").glob("*/SKILL.md")
                       if not hidden.search(f.read_text(encoding="utf-8"))}}


def check_claude(fails: list[str], validate: bool) -> None:
    known = set().union(*claude_names(ROOT).values())
    fails += [f"[claude] PLUGIN.md names maestro:{n}, which the plugin does not have" for n in sorted(set(
        re.findall(r"\bmaestro:([a-z][\w-]*)", (ROOT / "PLUGIN.md").read_text(encoding="utf-8"))) - known)]
    for t in [ROOT] + templates():
        names = [p.stem for p in (t / ".claude/commands").glob("*.md")] + [p.name for p in (t / ".claude/skills").iterdir()]
        fails += [f"[claude] {t.name}: /{n} is a command of Claude Code itself" for n in sorted(set(names) & CLAUDE_NAMES)]
    try:
        for plugin in json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["plugins"]:
            manifest = REPO / plugin["source"] / ".claude-plugin" / "plugin.json"
            name = json.loads(manifest.read_text(encoding="utf-8"))["name"]
            if name != plugin["name"]:
                fails.append(f"[claude] .claude-plugin/marketplace.json: plugin {plugin['name']} leads to a plugin named {name}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        fails.append(f"[claude] .claude-plugin/marketplace.json does not lead to the plugin: {exc}")
    for p in [REPO, ROOT] + [t / ".claude" for t in [ROOT] + templates()] if validate else []:
        r = subprocess.run(["claude", "plugin", "validate", "--strict", str(p)], capture_output=True, text=True)
        if r.returncode != 0:
            lines = [x.strip() for x in (r.stdout + r.stderr).splitlines() if x.strip()]
            fails.append(f"[claude] {p.relative_to(REPO)}: " + " | ".join(lines[1:6])[:400])
    with tempfile.TemporaryDirectory(prefix="maestro-claude-") as config:
        sessions = [(t.name, t, "", loaded_by_claude(t, Path(config))) for t in [ROOT] + templates()] if validate else []
        if validate:  # `claude plugin validate` accepts a hooks.json with which the plugin then does not load
            event = loaded_by_claude(Path(config), Path(config), "--plugin-dir", str(ROOT))
            fails += [f"[claude] the plugin: {e.get('message')}" for e in event.get("plugin_errors") or []]
            sessions.append(("the plugin", ROOT, "maestro:", event))
        for label, root, prefix, event in sessions:
            for kind, names in claude_names(root).items():
                missing = sorted({prefix + n for n in names} - set(event.get(kind, [])))
                if missing:
                    fails.append(f"[claude] {label}: Claude Code does not load {len(missing)} {kind}: {', '.join(missing[:8])}")


def check_templates(fails: list[str]) -> None:
    for t in [ROOT] + templates():
        selftest = [".workspace/framework/scripts/selftest.py", "--all" if t == ROOT else "--template"]
        for cmd in (selftest, [".workspace/framework/scripts/architecture-health-check.py", "--strict", "--template"]):
            r = subprocess.run([sys.executable, *cmd], cwd=t, capture_output=True, text=True)
            if r.returncode != 0:
                tail = " | ".join(x.strip() for x in (r.stdout + r.stderr).strip().splitlines()[-3:])
                fails.append(f"[templates] {t.name}: {cmd[0]} failed: {tail[:300]}")


def check_app(fails: list[str]) -> None:
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-q", "-s", "app/tests"], cwd=REPO,
                       capture_output=True, text=True)
    if r.returncode != 0:
        out = (r.stdout + r.stderr).strip().splitlines()
        failed = [x for x in out if x.startswith(("FAIL:", "ERROR:"))]
        fails.append(f"[app] {len(failed) or 'some'} test(s) failed: " + " | ".join((failed or out[-3:])[:8])[:600])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fast", action="store_true", help="only what needs no build, install, or per-template run")
    args = ap.parse_args()
    results = []
    for name, fn in (("generated", lambda f: check_generated(f, args.fast)), ("readme", check_readmes),
                     ("version", check_version), ("standards", check_standards), ("known", check_known),
                     ("templates", None if args.fast else check_templates),
                     ("install", None if args.fast else check_install),
                     ("switch", None if args.fast else check_switch),
                     ("old layout", None if args.fast else check_old_layout),
                     ("claude", lambda f: check_claude(f, bool(shutil.which("claude")) and not args.fast)),
                     ("app", None if args.fast else check_app)):
        if fn is None:
            results.append((name, "skipped", []))
            continue
        fails: list[str] = []
        fn(fails)
        results.append((name, "PASS" if not fails else "FAIL", fails))
    for name, status, fails in results:
        print(f"{name:10} {status}")
        for f in fails:
            print(f"  {f}")
    bad = sum(len(f) for _, _, f in results)
    print(f"repo-check: {len(templates())} templates, {bad} problem(s) -> {'PASS' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
