#!/usr/bin/env python3
"""PreToolUse(Write|Edit|MultiEdit|NotebookEdit | Codex apply_patch) hook: source-edit workflow gate + coder scope.

Turns the prompt-level scope rules (R-000, R-006) into a hard guardrail:

  - Gates only likely APPLICATION source: any path with a source token (src/, services/, apps/, game/,
    agents/, source/, ...) or under a code root registered in .workspace/registry/components.yaml
    (scan_roots[].path, components[].path — so a project installed in place with code in backend/ or
    web/ is gated too). Framework and state files (.workspace/**, .claude/**, .codex/**, scripts/**,
    docs/**, deliverables/**, root *.md) are never gated, so framework maintenance is unaffected (R-017-02).
  - Mode = workflow-state active_execution_mode, else its default_execution_mode, else the template's
    .workspace/methodology.yaml defaults.execution_mode, else assisted.
      direct    allowed (user-owned or shared verification, no workflow artifacts)
      assisted  needs the active task's task.yaml (resumable across conversations)
      governed  needs task-analysis.yaml + context_plan (R-000-06), architecture-review approval when
                required, implementation-plan + service-assignments, and an ACTIVE coder in
                .workspace/registry/agents.yaml whose allowed_write_paths cover the file (R-006).
      autonomous  an autopilot run (R-019): the same checks as governed
  - Every file of a multi-file edit (Codex apply_patch) is checked.

Profiles: minimal = disabled · standard = fail closed (default) · strict = same as standard.
Disable with MAESTRO_DISABLED_HOOKS=scope-guard (a user-approved exception, R-017-08).
"""

from __future__ import annotations

import fnmatch
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _lib  # noqa: E402

HOOK_ID = "scope-guard"

# A path component that marks application source in any template layout: generic code dirs plus the
# purpose roots of the hand-maintained templates (adlc agents/evals/app, gdlc game/assets/tools/playtests,
# brownfield source). Broad on purpose: applied workspaces may be single-repo apps, CLIs, libs, data jobs,
# or Go/Rust layouts.
SOURCE_DIR_TOKENS = (
    "services", "src", "app", "packages", "apps", "cmd", "internal", "pkg",
    "lib", "libs", "crates", "notebooks", "dags", "jobs", "pipelines", "tests",
    "source", "agents", "evals", "game", "assets", "tools", "playtests",
)
VENDOR_TOKENS = ("node_modules", ".git", "dist", "build", ".next", "__pycache__", ".venv")
# Framework/control-plane roots are never gated, even when they contain a source token
# (.workspace/work/tasks/<id>/tests/, .claude/agents/, .claude/skills/<x>/lib/, ...).
FRAMEWORK_ROOTS = (".workspace", ".claude", ".codex", ".agents", "scripts", "docs", "deliverables")

FAST_TRACK_INTENTS = {
    "typo", "comment", "format", "rename-local", "docs-only",
    "dependency-version-bump", "config-value-tweak",
}
MODES = ("direct", "assisted", "governed", "autonomous")


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def yaml_scalar(text: str, key: str) -> str:
    m = re.search(rf'^[ \t]*{re.escape(key)}:[ \t]*"?([^"#\n]+)"?', text, re.M)
    return m.group(1).strip() if m else ""


def registered_roots(root: Path) -> set[str]:
    """Code roots the project registered: every `path:` in components.yaml (scan_roots + components)."""
    text = read_text(root / ".workspace/registry/components.yaml")
    roots = set()
    for m in re.finditer(r'(?m)^[ \t]*(?:-[ \t]+)?path:[ \t]*["\']?([^"\'#\n]+?)["\']?[ \t]*(?:#.*)?$', text):
        p = m.group(1).strip().rstrip("/")
        p = p[2:] if p.startswith("./") else p
        if p and not p.startswith(("/", "..")) and not any(c in p for c in "*?[{<"):
            roots.add(p or ".")
    return roots


def is_source_path(rel_path: str, roots: set[str] | None = None) -> bool:
    """Classify a PROJECT-RELATIVE path. Paths outside the project are not gated here, and tokens in
    the absolute prefix (e.g. a checkout under ~/src/) never count."""
    parts = rel_path.replace("\\", "/").split("/")
    if not parts or parts[0] in ("", "..") or parts[0] in FRAMEWORK_ROOTS:
        return False
    if any(tok in parts for tok in VENDOR_TOKENS):
        return False
    if len(parts) == 1 and parts[0].lower().endswith(".md"):
        return False  # root entry/readme docs (CLAUDE.md, AGENTS.md, README.md) are framework surface
    if any(tok in parts for tok in SOURCE_DIR_TOKENS):
        return True
    return any(r == "." or rel_path == r or rel_path.startswith(r + "/") for r in (roots or ()))


def path_matches(path: str, pattern: str) -> bool:
    pattern = pattern[2:] if pattern.startswith("./") else pattern
    if not pattern:
        return False
    if fnmatch.fnmatch(path, pattern):
        return True
    # Treat literal **/foo as also matching foo at repository root.
    if pattern.startswith("**/") and fnmatch.fnmatch(path, pattern[3:]):
        return True
    return False


def block_section_has_items(text: str, key: str) -> bool:
    """True if a `key:` mapping/list under context_plan has at least one `- item`."""
    if re.search(rf'^[ \t]*{re.escape(key)}:[ \t]*\[\][ \t]*$', text, re.M):
        return False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(rf'^[ \t]*{re.escape(key)}:[ \t]*$', line):
            base_indent = len(line) - len(line.lstrip())
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    continue
                indent = len(nxt) - len(nxt.lstrip())
                if indent <= base_indent:
                    break
                if nxt.lstrip().startswith("- "):
                    return True
            return False
    return False


def scope_allows_file(rel_path: str, registry_text: str) -> bool:
    """Indent-based scan of .workspace/registry/agents.yaml active coders.

    Layout:
      agents:
        - id: "coder-x"
          status: "active"
          permissions:
            allowed_write_paths:
              - "services/x/**"
            forbidden_paths:
              - "..."
    """
    scope_allowed = False
    agent_seen = False
    status = ""
    allowed = False
    forbidden = False
    section = ""

    def finalize():
        nonlocal scope_allowed
        if agent_seen and status == "active" and allowed and not forbidden:
            scope_allowed = True

    for raw in registry_text.splitlines():
        if re.match(r"^  - id:", raw):
            finalize()
            agent_seen, status, allowed, forbidden, section = True, "", False, False, ""
            continue
        if not agent_seen:
            continue
        if re.match(r"^    status:", raw):
            status = re.sub(r'^[^:]+:[ \t]*"?([^"#]*)"?.*$', r"\1", raw).strip()
            continue
        if re.match(r"^      allowed_write_paths:", raw):
            section = "allow"
            continue
        if re.match(r"^      forbidden_paths:", raw):
            section = "forbid"
            continue
        if re.match(r"^      [A-Za-z0-9_]+:", raw):
            section = ""
            continue
        if section and re.match(r"^        - ", raw):
            pattern = raw.strip()[2:].strip().strip('"').strip("'")
            if path_matches(rel_path, pattern):
                if section == "allow":
                    allowed = True
                else:
                    forbidden = True
    finalize()
    return scope_allowed


def execution_mode(root: Path, state: str) -> tuple[str, str]:
    """(mode, where it came from) — the most specific setting wins."""
    for key in ("active_execution_mode", "default_execution_mode"):
        v = yaml_scalar(state, key)
        if v not in ("", "null", "~"):
            return v, f"workflow-state {key}"
    meth = read_text(root / ".workspace/methodology.yaml")
    m = re.search(r"(?ms)^defaults:[ \t]*\n(.*?)(?=^\S|\Z)", meth)
    v = yaml_scalar(m.group(1), "execution_mode") if m else ""
    if v in MODES:
        return v, "methodology.yaml defaults"
    return "assisted", "built-in default"


def check(root: Path, rel: str, state: str) -> None:
    """Block (exit 2) when the active workflow does not allow writing `rel`; return when it does."""
    mode, origin = execution_mode(root, state)
    if mode == "direct":
        return
    if mode not in MODES:
        _lib.block(f"Unknown execution mode '{mode}' ({origin}). Expected direct, assisted, governed, or autonomous.")

    task_id = yaml_scalar(state, "active_task_id")
    if task_id in ("", "null", "~"):
        _lib.block(
            f"{rel} is product source and no task is active ({mode} mode, from {origin}).\n"
            "⛔ Open the task first: write .workspace/work/tasks/<TASK-YYYYMMDD-NNN-slug>/task.yaml"
            + ("" if mode == "assisted" else " + task-analysis.yaml")
            + " and set active_task_id in .workspace/local/workflow-state.yaml (R-000).\n"
            "⛔ If the coordinator classified this as direct work (low risk, user-verified), record\n"
            "⛔ active_execution_mode: direct in that file instead.")
    if not task_id.startswith("TASK-"):
        _lib.block(f"Invalid active_task_id: {task_id}. Expected TASK-YYYYMMDD-NNN-slug.")

    task_dir = root / ".workspace/work/tasks" / task_id
    if not task_dir.is_dir():
        _lib.block(f"Active task folder missing: .workspace/work/tasks/{task_id}. Create the task manifest first.")

    if mode == "assisted":
        if not (task_dir / "task.yaml").is_file():
            _lib.block(f"Assisted source edits require .workspace/work/tasks/{task_id}/task.yaml so work can "
                       "continue across conversations.")
        return

    ta_path = task_dir / "task-analysis.yaml"
    if not ta_path.is_file():
        _lib.block(f"Active task {task_id} has no task-analysis.yaml. Analyze the task first (R-000-06).")
    ta = read_text(ta_path)

    if re.search(r"^[ \t]*requires_user_clarification:[ \t]*true", ta, re.M):
        _lib.block("Active task requires user clarification; source edits blocked until resolved.")
    if not re.search(r"^[ \t]*context_plan:", ta, re.M):
        _lib.block("product-component source edits require task-analysis.yaml.context_plan before editing.")
    confidence = yaml_scalar(ta, "confidence")
    if confidence not in ("high", "medium"):
        _lib.block(f"context_plan.confidence is '{confidence or 'missing'}'; require medium or high before source edits.")
    if block_section_has_items(ta, "unresolved_context"):
        _lib.block("task-analysis.yaml.context_plan.unresolved_context is not empty.")

    is_fast_track = bool(re.search(r"^[ \t]*fast_track:[ \t]*true", ta, re.M))
    if is_fast_track:
        intent = yaml_scalar(ta, "intent")
        if intent not in FAST_TRACK_INTENTS:
            _lib.block(f"fast_track: true only allowed for trivial intents; found intent: {intent or 'missing'}.")
        if not re.search(r'^[ \t]*fast_track_reason:[ \t]*"?[^"#\n]+', ta, re.M):
            _lib.block("fast_track: true requires non-empty fast_track_reason.")

    arch_required = bool(re.search(
        r"architecture_review:\s*(?:#.*)?\n(?:[ \t].*\n)*?[ \t]*required:[ \t]*true", ta))
    if arch_required:
        if is_fast_track:
            _lib.block("fast_track: true is not allowed when architecture_review.required is true.")
        ar = read_text(task_dir / "architecture-review.yaml")
        if not ar:
            _lib.block("task-analysis requires architecture review, but architecture-review.yaml is missing.")
        if not re.search(r'^[ \t]*decision:[ \t]*"?approved"?[ \t]*(?:$|#)', ar, re.M):
            _lib.block("architecture-review.yaml must have decision: approved before source edits.")

    if not is_fast_track:
        for name in ("implementation-plan.yaml", "service-assignments.yaml"):
            if not (task_dir / name).is_file():
                _lib.block(f"Standard implementation requires {name} before source edits.")
    elif not (task_dir / "service-assignments.yaml").is_file():
        _lib.block("Fast-track product-component edits require lightweight service-assignments.yaml before source edits.")

    if not scope_allows_file(rel, read_text(root / ".workspace/registry/agents.yaml")):
        _lib.block(f"No active coder in .workspace/registry/agents.yaml allows writes to {rel}, or it is "
                   "forbidden by that coder scope (R-006).")


def main() -> int:
    if _lib.hook_disabled(HOOK_ID) or _lib.profile() == "minimal":
        return 0
    payload = _lib.read_payload()
    if _lib.tool_name(payload) not in _lib.EDIT_TOOLS:
        return 0
    targets = _lib.edit_targets(payload)
    if not targets:
        return 0
    root = _lib.project_dir(payload)
    roots = registered_roots(root)
    state = None
    for path, _added in targets:
        rel = _lib.rel_path(path, root, payload.get("cwd"))
        if not is_source_path(rel, roots):
            continue  # framework / state / out-of-project files are not gated
        if state is None:
            state = read_text(root / ".workspace/local/workflow-state.yaml")
        check(root, rel, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
