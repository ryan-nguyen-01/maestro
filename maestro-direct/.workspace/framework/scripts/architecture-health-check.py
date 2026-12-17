#!/usr/bin/env python3
"""Deterministic architecture drift check for the framework distribution.

This script is an optional CI/local safety net. It does not replace the
agent-native `/policy-check`, whose contract intentionally has no runtime
dependency. The checks here focus on things deterministic code is good at:
required files, counts, cross-tool entrypoint drift, model/profile consistency,
response UI consistency, generated status artifacts, and script smoke tests.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[2]
ENGINE = ROOT / ".workspace" / "framework"
KNOWLEDGE = ROOT / ".workspace" / "knowledge"
REGISTRY = ROOT / ".workspace" / "registry"
CONFIG = ROOT / ".workspace" / "config"
RUNTIME = ROOT / ".workspace" / "local"
WORK = ROOT / ".workspace" / "work"
REPORT_JSON = RUNTIME / "reports" / "architecture-health-report.json"
REPORT_MD = RUNTIME / "reports" / "architecture-health-report.md"

# What this template ships (counts, advisors, built-in coders, product folders). build-variant.py writes the file, so
# that this script is the same in every template.
EXPECTED = json.loads((ENGINE / "expected.json").read_text(encoding="utf-8"))
EXPECTED_COUNTS = EXPECTED["counts"]
EXPECTED_SPECIALIST_COUNT = EXPECTED["specialists"]
BUILT_IN_CODERS = set(EXPECTED["built_in_coders"])
SPECIALIST_CATEGORIES = {
    "architecture", "quality-security", "product", "data-ai", "ops-devex", "research-qa",
    "game-design", "game-art", "game-tech",
}
AGENTS_DIR = ROOT / ".claude" / "agents"

EXPECTED_WORKFLOW_AGENTS = {
    "coordinator",
    "onboarding",
    "agent-factory",
    "task-analysis",
    "solution-architect",
    "coder-leader",
    "dev-verification",
    "qc-handoff",
    "qc-runner",
    "bug-router",
    "memory-update",
    "workflow-policy",
}

EXPECTED_PROFILES = {
    "fast_router",
    "deep_reasoning",
    "coding",
    "coding_planner",
    "verification",
    "memory_light",
}

EXPECTED_PROVIDER_PROFILES = {"deep_reasoning", "coding", "fast"}

EXPECTED_RESPONSE_MODES = {
    "compact",
    "concise",
    "dashboard",
    "models",
    "dev",
    "review",
    "policy",
}

EXPECTED_STATUS_JSON_KEYS = {
    "workflow_state",
    "execution_mode",
    "verification_owner",
    "active_run_id",
    "active_runs",
    "project_knowledge",
    "project_brain",
    "components_detected",
    "active_coder_agents",
    "response_ui",
    "agent_model_profiles",
    "activity_status",
}

REQUIRED_PATHS = [
    "AGENTS.md",
    "CLAUDE.md",
    "COMMAND.md",
    ".workspace/framework/workflow.md",
    ".workspace/framework/rules/15-model-routing-observability-rules.md",
    ".workspace/project.yaml",
    ".workspace/methodology.yaml",
    ".workspace/framework/manifest.yaml",
    ".workspace/registry/components.yaml",
    ".workspace/registry/skills.yaml",
    ".workspace/registry/artifacts.yaml",
    ".workspace/knowledge/project.yaml",
    ".workspace/work/index.yaml",
    ".workspace/framework/templates/workflow-state.template.yaml",
    ".workspace/framework/templates/run.template.yaml",
    ".workspace/framework/templates/trace-summary.template.yaml",
    ".workspace/framework/templates/eval-run.template.yaml",
    ".workspace/framework/templates/approval-record.template.yaml",
    ".workspace/framework/templates/audit-view.template.md",
    ".workspace/config/model-routing.yaml",
    ".workspace/framework/templates/agent-activity.template.yaml",
    ".workspace/framework/templates/active-context.template.yaml",
    ".workspace/config/response-ui.yaml",
    ".workspace/framework/INSTRUCTIONS.md",
    ".workspace/local/README.md",
    ".workspace/work/runs/index.yaml",
    ".workspace/framework/scripts/status-dashboard.py",
    ".workspace/framework/scripts/agent-activity.py",
    ".workspace/framework/scripts/agent-run.py",
    ".workspace/framework/scripts/architecture-health-check.py",
    ".workspace/framework/scripts/selftest.py",
    ".workspace/framework/scripts/apply-to.py",
    ".workspace/framework/scripts/maestro-update.py",
    ".workspace/framework/scripts/skills-focus.py",
    ".workspace/framework/scripts/behavior-eval.py",
    ".workspace/framework/contracts/handoff.schema.yaml",
    ".workspace/framework/standards/README.md",
    ".workspace/framework/standards/code.md",
    ".workspace/framework/standards/design.md",
    ".workspace/framework/standards/architecture.md",
    ".workspace/framework/standards/writing.md",
    ".workspace/framework/standards/agents.md",
    ".workspace/framework/rules/28-challenge-protocol-rules.md",
    ".workspace/framework/rules/29-craft-standards-rules.md",
    ".workspace/framework/rules/30-learning-loop-rules.md",
    ".workspace/framework/docs/operating-model.md",
    ".workspace/framework/contracts/result.schema.yaml",
]

ENTRYPOINT_REQUIREMENTS = {
    "AGENTS.md": [
        ".workspace/config/model-routing.yaml",
        ".workspace/local/agent-activity.yaml",
        ".workspace/config/response-ui.yaml",
        ".workspace/framework/scripts/status-dashboard.py",
        "R-015-01..22",
    ],
    "CLAUDE.md": [
        ".workspace/config/model-routing.yaml",
        ".workspace/local/agent-activity.yaml",
        ".workspace/config/response-ui.yaml",
        ".workspace/framework/scripts/status-dashboard.py",
    ],
    ".codex/AGENTS.md": [
        ".workspace/config/model-routing.yaml",
        ".workspace/local/agent-activity.yaml",
        ".workspace/config/response-ui.yaml",
        ".workspace/framework/scripts/status-dashboard.py",
    ],
}

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.I),
    re.compile(r"\b(password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|cookie)\s*[:=]", re.I),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}", re.I),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}", re.I),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}", re.I),
]


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def status_dashboard_module() -> Any:
    module_path = SCRIPTS / "status-dashboard.py"
    spec = importlib.util.spec_from_file_location("status_dashboard", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_yaml(path: Path) -> dict[str, Any]:
    return status_dashboard_module().load_yaml(path)


def add(findings: list[dict[str, str]], severity: str, code: str, message: str, evidence: str) -> None:
    findings.append(
        {
            "severity": severity,
            "code": code,
            "message": message,
            "evidence": evidence,
        }
    )


def agent_files() -> list[Path]:
    """Every agent definition. The folder is flat: any tool finds them without folder conventions."""
    return sorted(AGENTS_DIR.glob("*.agent.md"))


def specialist_files() -> list[Path]:
    """An advisor is an agent with `category:` in its frontmatter."""
    return [p for p in agent_files() if re.search(r"(?m)^category:", p.read_text(encoding="utf-8", errors="ignore"))]


def count_framework_agents() -> int:
    """Workflow agents, advisors, and built-in coders. Coders generated for a project are not counted."""
    own = sum((AGENTS_DIR / f"{a}.agent.md").exists() for a in EXPECTED_WORKFLOW_AGENTS | BUILT_IN_CODERS)
    return own + len(specialist_files())


def count_files() -> dict[str, int]:
    return {
        "agents": count_framework_agents(),
        "skills": len(list((ROOT / ".claude" / "skills").glob("*/SKILL.md"))),
        "rules": len([p for p in (ENGINE / "rules").glob("*.md") if p.name != "README.md"]),
        "templates": len([p for p in (ENGINE / "templates").iterdir() if p.is_file()]),
        "commands": len([p for p in (ROOT / ".claude" / "commands").glob("*.md") if p.name != "README.md"]),
    }


def check_required_paths(findings: list[dict[str, str]], exact: bool) -> None:
    """A workspace owns its product folders (docs/, apps/, source/, ...): their READMEs are required of a template only."""
    framework = (".claude", ".workspace", ".codex", ".claude-plugin", "scripts")
    for raw in [*REQUIRED_PATHS, *EXPECTED["required_paths"]]:
        if not exact and "/" in raw and raw.split("/")[0] not in framework:
            continue
        if not (ROOT / raw).exists():
            add(findings, "error", "missing-required-file", f"Missing required file: {raw}", raw)


def check_counts(findings: list[dict[str, str]], exact: bool) -> dict[str, int]:
    """A workspace may add its own skills, commands, or templates, and archive skills its stack does not need
    (.workspace/framework/scripts/skills-focus.py): only a missing one is drift there. With --template the numbers must match exactly."""
    counts = count_files()
    archived = len(list((ROOT / ".workspace" / "skills-archive").glob("*/SKILL.md")))
    for key, expected in EXPECTED_COUNTS.items():
        actual = counts.get(key, 0)
        present = actual + (archived if key == "skills" else 0)
        if actual != expected if exact else present < expected:
            add(findings, "error", "count-drift", f"{key} count drift: expected {expected}, got {actual if exact else present}", key)
    return counts


# --template only: counts written in framework docs must equal the files on disk (they drifted silently
# before). Engine docs should not carry counts at all: the entry docs do, and this check keeps them true.
DOC_COUNT_PATTERNS = [
    (r"\b(\d+) skills at\b", "skills"),
    (r"\b(\d+) skills \(\d+ workflow \+ \d+ technical\)", "skills"),
    (r"\b\d+ skills \((\d+) workflow \+ \d+ technical\)", "workflow_skills"),
    (r"\b\d+ skills \(\d+ workflow \+ (\d+) technical\)", "technical_skills"),
    (r"\*\*(\d+) technical skills\*\*", "technical_skills"),
    (r"\*\*(\d+) workflow skills\*\*", "workflow_skills"),
    (r"\ball (\d+) skills\b", "skills"),
    (r"(?m)^## Commands \((\d+)", "commands"),
    (r"(?m)^## Slash commands \((\d+)\)", "commands"),
    (r"\b(\d+) slash commands\b", "commands"),
    (r"(?m)^## Specialist Advisors \((\d+) advisors\)", "specialists"),
    (r"\b(\d+) specialist advisors\b", "specialists"),
    (r"(?m)^## Rules \((\d+) workflow rules\)", "rules"),
    (r"\b(\d+) workflow rules at\b", "rules"),
    (r"\bAll (\d+) rules\b", "rules"),
    (r"\b(\d+) rules, \d+ templates\b", "rules"),
    (r"\b\d+ rules, (\d+) templates\b", "templates"),
    (r"\b(\d+) templates at\b", "templates"),
    (r"SKILL\.md`: (\d+) skills\b", "skills"),
    (r"\((\d+) advisor-only experts\b", "specialists"),
    (r"\b(\d+) domain experts\b", "specialists"),
    (r"\b(\d+) technical skills\b", "technical_skills"),
    (r"\| (\d+) skills \|", "skills"),
    (r"\| (\d+) commands \|", "commands"),
    (r"\| (\d+) agents:", "agents"),
    (r"\b(\d+) (?:installed )?skills in\b", "skills"),
    (r"\b(\d+) skill definitions\b", "skills"),
    (r"\b(\d+) (?:workflow|engine) rules\b", "rules"),
    (r"\b(\d+) workflow commands\b", "commands"),
    (r"\b(\d+) artifact templates\b", "templates"),
    (r"/badge/Agents-(\d+)-", "agents"),
    (r"/badge/Skills-(\d+)-", "skills"),
]
DOC_COUNT_SKIP = ("skills", "marketplace", "local", "packs", ".agent", ".git", "node_modules")


def actual_doc_counts() -> dict[str, int]:
    counts = dict(count_files())
    counts["workflow_skills"] = len(list((ROOT / ".claude" / "skills").glob("skill-*/SKILL.md")))
    counts["technical_skills"] = counts["skills"] - counts["workflow_skills"]
    counts["specialists"] = len(specialist_files())
    return counts


def framework_docs(*suffixes: str) -> list[Path]:
    return [p for p in sorted(ROOT.rglob("*")) if p.suffix in suffixes and p.name != "CHANGELOG.md"
            and not set(DOC_COUNT_SKIP) & set(p.relative_to(ROOT).parts[:-1])]


def check_doc_counts(findings: list[dict[str, str]]) -> None:
    actual = actual_doc_counts()
    for path in framework_docs(".md"):
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8", errors="ignore")
        seen = set()  # one finding per number in the text, however many patterns match it
        for pattern, key in DOC_COUNT_PATTERNS:
            for m in re.finditer(pattern, text):
                if int(m.group(1)) != actual[key] and m.start(1) not in seen:
                    seen.add(m.start(1))
                    where = f"{rel.as_posix()}:{text.count(chr(10), 0, m.start()) + 1}"
                    add(findings, "error", "doc-count-drift",
                        f"{where} says {m.group(0).strip()!r} but there are {actual[key]} ({key})", where)


# Letters only Vietnamese uses, plus three unaccented words no English text has.
VIETNAMESE = re.compile(r"[ăđơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]|\b(?:khong|duoc|nguoi)\b", re.I)


def check_language(findings: list[dict[str, str]]) -> None:
    """--template only: framework documents are English (language-policy.md). Sample user phrases stay in quotes."""
    for path in framework_docs(".md", ".yaml"):
        rel = path.relative_to(ROOT).as_posix()
        text = re.sub(r'"[^"\n]*(?:\n[^"\n]+)?"', lambda m: "\n" * m.group(0).count("\n"),
                      path.read_text(encoding="utf-8", errors="ignore"))
        for i, line in enumerate(text.splitlines(), 1):
            if VIETNAMESE.search(line):
                add(findings, "error", "language-drift",
                    f"{rel}:{i} is not English outside quoted examples: {line.strip()[:90]}", f"{rel}:{i}")


def check_commands(findings: list[dict[str, str]]) -> None:
    """--template only: the / menu says what each command does, and each entry doc that lists commands names them
    all (both drifted silently before)."""
    names = []
    for path in sorted((ROOT / ".claude" / "commands").glob("*.md")):
        rel = path.relative_to(ROOT).as_posix()
        if path.name == "README.md":
            add(findings, "error", "command-readme", f"{rel}: Claude Code turns every .md here into a command, so this one shows up as /README; the index is COMMAND.md", rel)
            continue
        names.append(path.stem)
        if not re.match(r"---\n(?:.*\n)*?description: *\S", path.read_text(encoding="utf-8")):
            add(findings, "error", "command-description-missing", f"{rel}: no description frontmatter for the / menu", rel)
    for raw in ("CLAUDE.md", "AGENTS.md", "COMMAND.md"):
        path = ROOT / raw
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for imp in re.findall(r"(?m)^@([\w./-]+)\s*$", text):  # CLAUDE.md may import AGENTS.md
            if (ROOT / imp).is_file():
                text += (ROOT / imp).read_text(encoding="utf-8")
        missing = [n for n in names if not re.search(rf"/{re.escape(n)}(?![\w-])", text)]
        if raw != "COMMAND.md" and len(names) - len(missing) < 3 and "COMMAND.md" in text:
            continue  # no list in this document: it points to the index
        if missing:
            add(findings, "error", "command-list-drift",
                f"{raw} does not name {len(missing)} command(s): " + ", ".join(f"/{n}" for n in missing), raw)


def check_agent_frontmatter(findings: list[dict[str, str]]) -> None:
    """--template only: an agent runs on the model and effort its routing profile names, and a built-in coder has one
    write scope (its file = the registry the scope guard reads) that never covers the framework or workspace state."""
    routing = load_yaml(CONFIG / "model-routing.yaml")
    defaults = routing.get("provider_defaults", {}).get("claude", {})
    want: dict[str, tuple[str, str]] = {}
    for group in ("workflow_agents", "built_in_coders", "specialist_advisors"):
        for agent, cfg in (routing.get("agent_model_map", {}).get(group) or {}).items():
            profile = routing.get("model_profiles", {}).get(cfg.get("model_profile"), {})
            default = defaults.get(profile.get("default_provider_profile"), {})
            want[agent] = (default.get("model_id", ""), default.get("reasoning_effort", ""))
    scopes = {a.get("id"): a.get("permissions", {}) for a in load_yaml(REGISTRY / "agents.yaml").get("agents") or []}
    for path in sorted((ROOT / ".claude" / "agents").rglob("*.agent.md")):
        agent, rel, text = path.name.removesuffix(".agent.md"), path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")
        head = re.match(r"---\n(.*?)\n---\n", text, re.S)
        meta = dict(re.findall(r"(?m)^(\w+): *\"?([^\"\n]*)", head.group(1))) if head else {}
        if (meta.get("model"), meta.get("effort")) != want.get(agent):
            add(findings, "error", "agent-model-drift", f"{rel} runs on {meta.get('model')}/{meta.get('effort')}, model-routing.yaml says {'/'.join(want.get(agent, ('nothing',)))}", rel)
        if re.search(r"\bTask\b", meta.get("tools", "")):
            add(findings, "error", "agent-tool-renamed", f"{rel} lists the tool 'Task'; Claude Code calls it 'Agent'", rel)
        for key in ("allowed_write_paths", "forbidden_paths") if agent in BUILT_IN_CODERS else ():
            block = re.search(rf"(?m)^{key}:\n((?:  (?:- |#).*\n)+)", text)
            mine = set(re.findall(r'(?m)^  - "([^"]+)"', block.group(1))) if block else set()
            if mine != set(scopes.get(agent, {}).get(key) or []):
                add(findings, "error", "coder-scope-drift", f"{rel}: {key} differs from .workspace/registry/agents.yaml", rel)
            if key == "forbidden_paths" and not {".claude/**", ".workspace/**"} <= mine:
                add(findings, "error", "coder-scope-open", f"{rel}: forbidden_paths must hold .claude/** and .workspace/**", rel)


def check_layout_docs(findings: list[dict[str, str]]) -> None:
    """--template only: a folder list in the docs (a fenced block naming two or more real root folders) names only
    folders this template has, each once; a folder created on demand says so ("optional")."""
    for path in sorted(ROOT.rglob("*.md")):
        rel = path.relative_to(ROOT)
        if path.name == "CHANGELOG.md" or set(DOC_COUNT_SKIP) & set(rel.parts[:-1]):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for block in re.finditer(r"(?ms)^```\w*\n(.*?)^```", text):
            rows = [m for m in re.finditer(r"(?m)^([a-z][a-z0-9-]*)/(?:[ {].*)?$", block.group(1)) if "optional" not in m.group(0)]
            names = [m.group(1) for m in rows]
            if len({n for n in names if (ROOT / n).is_dir()}) < 2:
                continue
            for i, m in enumerate(rows):
                if names[i] in names[:i] or not (ROOT / names[i]).is_dir():
                    where = f"{rel.as_posix()}:{text.count(chr(10), 0, block.start(1) + m.start()) + 1}"
                    add(findings, "error", "layout-drift", f"{where} lists {names[i]}/ " + ("twice" if names[i] in names[:i] else "but there is no such folder"), where)


def check_state_machine(findings: list[dict[str, str]]) -> None:
    """--template only: allowed_transitions is the source of the state machine. The list in workflow.md, the table in
    workflow-reference.md and the diagram in visual-flow.md repeat it for the reader and must say the same."""
    source = ENGINE / "templates" / "workflow-state.template.yaml"
    state, moves = "", set()
    for line in source.read_text(encoding="utf-8").split("allowed_transitions:\n", 1)[-1].splitlines():
        hit = re.match(r"  (\w+):|    - (\w+)", line)
        if hit and hit.group(1):
            state = hit.group(1)
        elif hit:
            moves.add((state, hit.group(2)))
        elif re.match(r"\w", line):
            break
    listed = re.search(r"(?s)## 2\. Workflow states\s+```text\n(.*?)```", (ENGINE / "workflow.md").read_text(encoding="utf-8"))
    rows = re.findall(r"(?m)^\| ([A-Z_]+) \| [^|]* \| ([^|]*) \|", (ENGINE / "docs" / "workflow-reference.md").read_text(encoding="utf-8"))
    diagram = (ENGINE / "docs" / "visual-flow.md").read_text(encoding="utf-8").split("stateDiagram-v2", 1)[-1].split("```", 1)[0]
    for doc, want, got in (
            ("workflow.md", {(s,) for move in moves for s in move}, {(s,) for s in (listed.group(1).split() if listed else [])}),
            ("docs/workflow-reference.md", moves, {(s, n) for s, cell in rows for n in re.findall(r"[A-Z_]{3,}", cell)}),
            ("docs/visual-flow.md", moves, set(re.findall(r"(?m)^\s*(\w+) --> (\w+)", diagram)))):
        rel = (ENGINE / doc).relative_to(ROOT).as_posix()
        for pairs, what in ((want - got, "does not show"), (got - want, "shows, against the template,")):
            if pairs:
                add(findings, "error", "state-machine-drift", f"{rel} {what} " + ", ".join(" -> ".join(p) for p in sorted(pairs)) + f" (source: {source.name})", rel)


def check_codex_config(findings: list[dict[str, str]]) -> None:
    """--template only: TOML gives a key below a [table] line to that table, and Codex ignores it there without a word.
    The commented examples count too: someone will uncomment them."""
    table = ""
    for i, line in enumerate((ROOT / ".codex" / "config.toml").read_text(encoding="utf-8").splitlines(), 1):
        head = re.match(r"\[+([^\]]+)\]", line)
        key = re.match(r"(?:# ?)?(approval_policy|sandbox_mode|web_search|model\w*|project_\w+) *=", line)
        if head:
            table = head.group(1)
        elif key and table:
            add(findings, "error", "codex-config-misplaced", f".codex/config.toml:{i} sets {key.group(1)} inside [{table}], where Codex ignores it; move it above the first [table]", f".codex/config.toml:{i}")


IMPORT_RE = re.compile(r"(?<![`\w])@([\w./-]+\.md)\b")


def expand_imports(path: Path, depth: int = 0) -> str:
    """Return file text with Claude Code `@path` imports inlined (max 4 hops, like the harness)."""
    text = path.read_text(encoding="utf-8")
    if depth >= 4:
        return text
    parts = [text]
    for rel in IMPORT_RE.findall(re.sub(r"```.*?```|`[^`]*`", "", text, flags=re.S)):
        target = (path.parent / rel).resolve()
        if target.is_file() and ROOT in target.parents:
            parts.append(expand_imports(target, depth + 1))
    return "\n".join(parts)


def check_entrypoints(findings: list[dict[str, str]]) -> None:
    for raw, fragments in ENTRYPOINT_REQUIREMENTS.items():
        path = ROOT / raw
        if not path.exists():
            add(findings, "error", "entrypoint-missing", f"Missing entrypoint {raw}", raw)
            continue
        text = expand_imports(path)
        # installed into an existing project (.workspace/framework/scripts/apply-to.py): the project's own CLAUDE.md / AGENTS.md
        # import Maestro's copy from .claude/, so the fragments may live there
        side = {"CLAUDE.md": ".claude/MAESTRO.md", "AGENTS.md": ".claude/MAESTRO-AGENTS.md"}.get(raw)
        if side and (ROOT / side).exists():
            if side not in text and any(fragment not in text for fragment in fragments):
                add(findings, "error", "entrypoint-not-imported", f"{raw} no longer points to {side}, so Maestro is not loaded; rerun .workspace/framework/scripts/apply-to.py from the template", raw)
            text += (ROOT / side).read_text(encoding="utf-8")
        for fragment in fragments:
            if fragment not in text:
                add(findings, "error", "entrypoint-drift", f"{raw} missing required fragment: {fragment}", raw)


def check_model_routing(findings: list[dict[str, str]]) -> None:
    routing = load_yaml(CONFIG / "model-routing.yaml")
    profiles = routing.get("model_profiles", {})
    if not isinstance(profiles, dict):
        add(findings, "error", "model-routing-invalid", "model_profiles is missing or not a map", "model-routing.yaml")
        return
    profile_names = set(profiles.keys())
    missing_profiles = EXPECTED_PROFILES - profile_names
    if missing_profiles:
        add(findings, "error", "model-profile-missing", f"Missing model profiles: {sorted(missing_profiles)}", "model-routing.yaml")

    agent_map = routing.get("agent_model_map", {})
    workflow_agents = agent_map.get("workflow_agents", {}) if isinstance(agent_map, dict) else {}
    if not isinstance(workflow_agents, dict):
        add(findings, "error", "agent-model-map-invalid", "workflow_agents is missing or not a map", "model-routing.yaml")
        return
    actual_agents = set(workflow_agents.keys())
    if actual_agents != EXPECTED_WORKFLOW_AGENTS:
        add(
            findings,
            "error",
            "workflow-agent-map-drift",
            f"Workflow agent model map mismatch: missing={sorted(EXPECTED_WORKFLOW_AGENTS - actual_agents)} extra={sorted(actual_agents - EXPECTED_WORKFLOW_AGENTS)}",
            "model-routing.yaml",
        )

    for agent_id, cfg in workflow_agents.items():
        profile = cfg.get("model_profile") if isinstance(cfg, dict) else None
        if profile not in profile_names:
            add(findings, "error", "agent-profile-invalid", f"{agent_id} uses unknown model_profile {profile}", "model-routing.yaml")

    built_in = agent_map.get("built_in_coders", {}) if isinstance(agent_map, dict) else {}
    for coder in sorted(BUILT_IN_CODERS):
        cfg = built_in.get(coder) if isinstance(built_in, dict) else None
        profile = cfg.get("model_profile") if isinstance(cfg, dict) else None
        if profile not in profile_names:
            add(findings, "error", "builtin-profile-invalid", f"{coder} uses unknown model_profile {profile}", "model-routing.yaml")

    defaults = routing.get("provider_defaults", {})
    for provider in ("claude", "codex", "generic"):
        provider_cfg = defaults.get(provider) if isinstance(defaults, dict) else None
        if not isinstance(provider_cfg, dict):
            add(findings, "error", "provider-default-missing", f"Missing provider defaults for {provider}", "model-routing.yaml")
            continue
        for profile in ("deep_reasoning", "coding", "fast"):
            if profile not in provider_cfg:
                add(findings, "error", "provider-profile-missing", f"{provider} missing {profile} default", "model-routing.yaml")
    check_model_overrides(findings, routing, profile_names, defaults if isinstance(defaults, dict) else {})


def model_profile_map(agent_map: dict[str, Any], group_name: str) -> dict[str, str]:
    group = agent_map.get(group_name, {})
    if not isinstance(group, dict):
        return {}
    result: dict[str, str] = {}
    for agent_id, cfg in group.items():
        if isinstance(cfg, dict) and cfg.get("model_profile"):
            result[str(agent_id)] = str(cfg["model_profile"])
    return result


def check_model_routing_template(findings: list[dict[str, str]]) -> None:
    runtime = load_yaml(CONFIG / "model-routing.yaml")
    template = load_yaml(ENGINE / "templates" / "model-routing.template.yaml")
    runtime_map = runtime.get("agent_model_map", {})
    template_map = template.get("agent_model_map", {})
    if not isinstance(runtime_map, dict) or not isinstance(template_map, dict):
        add(findings, "error", "model-routing-template-invalid", "runtime/template agent_model_map must both be maps", "model-routing.template.yaml")
        return

    for group_name in ("workflow_agents", "built_in_coders"):
        runtime_profiles = model_profile_map(runtime_map, group_name)
        template_profiles = model_profile_map(template_map, group_name)
        if runtime_profiles != template_profiles:
            missing = sorted(set(runtime_profiles) - set(template_profiles))
            extra = sorted(set(template_profiles) - set(runtime_profiles))
            changed = sorted(
                agent_id
                for agent_id in set(runtime_profiles) & set(template_profiles)
                if runtime_profiles[agent_id] != template_profiles[agent_id]
            )
            add(
                findings,
                "error",
                "model-routing-template-drift",
                f"{group_name} profile map differs from runtime seed: missing={missing} extra={extra} changed={changed}",
                "model-routing.template.yaml",
            )

    runtime_generated = runtime_map.get("generated_service_coders", {})
    template_generated = template_map.get("generated_service_coders", {})
    runtime_default = runtime_generated.get("default_model_profile") if isinstance(runtime_generated, dict) else None
    template_default = template_generated.get("default_model_profile") if isinstance(template_generated, dict) else None
    if runtime_default != template_default:
        add(
            findings,
            "error",
            "model-routing-generated-default-drift",
            f"generated_service_coders.default_model_profile differs: runtime={runtime_default} template={template_default}",
            "model-routing.template.yaml",
        )


def override_reason_required(overrides: dict[str, Any]) -> bool:
    policy = overrides.get("policy", {})
    return isinstance(policy, dict) and policy.get("require_reason") is True


def check_override_reason(
    findings: list[dict[str, str]],
    code: str,
    cfg: Any,
    evidence: str,
    required: bool,
) -> None:
    if required and isinstance(cfg, dict) and cfg and not cfg.get("reason"):
        add(findings, "error", code, f"Model override missing required reason: {evidence}", "model-routing.yaml")


def check_model_overrides(
    findings: list[dict[str, str]],
    routing: dict[str, Any],
    profile_names: set[str],
    defaults: dict[str, Any],
) -> None:
    overrides = routing.get("model_overrides")
    if not isinstance(overrides, dict):
        add(findings, "error", "model-overrides-missing", "model_overrides map is required for safe model switching", "model-routing.yaml")
        return

    policy = overrides.get("policy", {})
    if not isinstance(policy, dict):
        add(findings, "error", "model-overrides-policy-invalid", "model_overrides.policy must be a map", "model-routing.yaml")
        policy = {}
    valid_provider_profiles = policy.get("valid_provider_profiles", [])
    if set(valid_provider_profiles) != EXPECTED_PROVIDER_PROFILES:
        add(
            findings,
            "error",
            "model-overrides-provider-profiles-invalid",
            "model_overrides.policy.valid_provider_profiles must be deep_reasoning/coding/fast",
            "model-routing.yaml",
        )

    reason_required = override_reason_required(overrides)
    provider_overrides = overrides.get("provider_profile_overrides", {})
    if not isinstance(provider_overrides, dict):
        add(findings, "error", "provider-profile-overrides-invalid", "provider_profile_overrides must be a map", "model-routing.yaml")
    else:
        for provider, provider_cfg in provider_overrides.items():
            if provider not in defaults:
                add(findings, "error", "provider-override-unknown-provider", f"Override uses unknown provider {provider}", "model-routing.yaml")
            if not isinstance(provider_cfg, dict):
                add(findings, "error", "provider-override-invalid", f"Override for provider {provider} must be a map", "model-routing.yaml")
                continue
            for provider_profile, cfg in provider_cfg.items():
                if provider_profile not in EXPECTED_PROVIDER_PROFILES:
                    add(
                        findings,
                        "error",
                        "provider-override-unknown-profile",
                        f"Override uses unknown provider profile {provider}.{provider_profile}",
                        "model-routing.yaml",
                    )
                if not isinstance(cfg, dict):
                    add(findings, "error", "provider-override-entry-invalid", f"Override {provider}.{provider_profile} must be a map", "model-routing.yaml")
                    continue
                if not cfg.get("model_id"):
                    add(findings, "error", "provider-override-model-missing", f"Override {provider}.{provider_profile} missing model_id", "model-routing.yaml")
                check_override_reason(findings, "provider-override-reason-missing", cfg, f"{provider}.{provider_profile}", reason_required)

    agent_overrides = overrides.get("agent_overrides", {})
    known_agent_ids = EXPECTED_WORKFLOW_AGENTS | BUILT_IN_CODERS | {"generated-service-coders"}
    if not isinstance(agent_overrides, dict):
        add(findings, "error", "agent-overrides-invalid", "agent_overrides must be a map", "model-routing.yaml")
    else:
        for agent_id, cfg in agent_overrides.items():
            if agent_id not in known_agent_ids and not str(agent_id).startswith("coder-"):
                add(findings, "error", "agent-override-unknown-agent", f"Agent override targets unknown agent {agent_id}", "model-routing.yaml")
            if not isinstance(cfg, dict):
                add(findings, "error", "agent-override-entry-invalid", f"Agent override {agent_id} must be a map", "model-routing.yaml")
                continue
            profile = cfg.get("model_profile")
            if profile is not None and profile not in profile_names:
                add(findings, "error", "agent-override-profile-invalid", f"Agent override {agent_id} uses unknown model_profile {profile}", "model-routing.yaml")
            check_override_reason(findings, "agent-override-reason-missing", cfg, str(agent_id), reason_required)

    phase_overrides = overrides.get("phase_overrides", {})
    if not isinstance(phase_overrides, dict):
        add(findings, "error", "phase-overrides-invalid", "phase_overrides must be a map", "model-routing.yaml")
    else:
        for phase, cfg in phase_overrides.items():
            if not isinstance(cfg, dict):
                add(findings, "error", "phase-override-entry-invalid", f"Phase override {phase} must be a map", "model-routing.yaml")
                continue
            profile = cfg.get("model_profile")
            provider_profile = cfg.get("provider_profile")
            if profile is not None and profile not in profile_names:
                add(findings, "error", "phase-override-profile-invalid", f"Phase override {phase} uses unknown model_profile {profile}", "model-routing.yaml")
            if provider_profile is not None and provider_profile not in EXPECTED_PROVIDER_PROFILES:
                add(findings, "error", "phase-override-provider-profile-invalid", f"Phase override {phase} uses unknown provider_profile {provider_profile}", "model-routing.yaml")
            check_override_reason(findings, "phase-override-reason-missing", cfg, str(phase), reason_required)

    emergency = overrides.get("emergency_runtime_override", {})
    if not isinstance(emergency, dict):
        add(findings, "error", "emergency-override-invalid", "emergency_runtime_override must be a map", "model-routing.yaml")
    elif emergency.get("enabled") is True:
        if not emergency.get("model_id"):
            add(findings, "error", "emergency-override-model-missing", "Enabled emergency override requires model_id", "model-routing.yaml")
        if not emergency.get("reason"):
            add(findings, "error", "emergency-override-reason-missing", "Enabled emergency override requires reason", "model-routing.yaml")
        if policy.get("require_expires_at_for_emergency") is True and not emergency.get("expires_at"):
            add(findings, "error", "emergency-override-expiry-missing", "Enabled emergency override requires expires_at", "model-routing.yaml")
        provider_profile = emergency.get("provider_profile")
        if provider_profile is not None and provider_profile not in EXPECTED_PROVIDER_PROFILES:
            add(findings, "error", "emergency-override-provider-profile-invalid", f"Emergency override uses unknown provider_profile {provider_profile}", "model-routing.yaml")


def check_response_ui(findings: list[dict[str, str]]) -> None:
    response_ui = load_yaml(CONFIG / "response-ui.yaml")
    modes = response_ui.get("modes", {})
    if not isinstance(modes, dict):
        add(findings, "error", "response-ui-invalid", "modes is missing or not a map", "response-ui.yaml")
        return
    missing = EXPECTED_RESPONSE_MODES - set(modes.keys())
    if missing:
        add(findings, "error", "response-mode-missing", f"Missing response modes: {sorted(missing)}", "response-ui.yaml")

    intent_routing = response_ui.get("intent_routing", {})
    if isinstance(intent_routing, dict):
        for intent, cfg in intent_routing.items():
            mode = cfg.get("mode") if isinstance(cfg, dict) else None
            if mode not in modes:
                add(findings, "error", "intent-mode-invalid", f"intent_routing.{intent} points to unknown mode {mode}", "response-ui.yaml")

    artifacts = response_ui.get("status_artifacts", {})
    if not isinstance(artifacts, dict) or not artifacts.get("markdown") or not artifacts.get("html"):
        add(findings, "error", "status-artifacts-missing", "response-ui status_artifacts markdown/html paths are required", "response-ui.yaml")


def check_status_dashboard(findings: list[dict[str, str]]) -> None:
    module = status_dashboard_module()
    for mode in ("compact", "concise", "dashboard", "models"):
        try:
            rendered = module.render(mode=mode, show_models=False)
        except Exception as exc:  # noqa: BLE001 - surface exact smoke-test failure.
            add(findings, "error", "status-render-failed", f"status-dashboard render failed for {mode}: {exc}", "status-dashboard.py")
            continue
        if "Maestro Status" not in rendered and mode != "compact":
            add(findings, "error", "status-render-invalid", f"status-dashboard output for {mode} is missing title", "status-dashboard.py")
        if mode == "dashboard":
            required_fragments = ["Project Knowledge", "freshness:", "Response UI", "selected mode:"]
            missing = [fragment for fragment in required_fragments if fragment not in rendered]
            if missing:
                add(
                    findings,
                    "error",
                    "status-contract-missing-section",
                    f"dashboard mode missing required /progress fragments: {missing}",
                    "status-dashboard.py",
                )
    try:
        data = json.loads(module.render(mode="json", show_models=False))
        missing_keys = sorted(EXPECTED_STATUS_JSON_KEYS - set(data.keys()))
        if missing_keys:
            add(findings, "error", "status-json-contract-drift", f"status json missing keys: {missing_keys}", "status-dashboard.py")
        response_ui = data.get("response_ui")
        if not isinstance(response_ui, dict) or not response_ui.get("selected_mode"):
            add(findings, "error", "status-json-response-ui-drift", "status json missing response_ui.selected_mode", "status-dashboard.py")
        if data.get("project_brain") not in {"fresh", "stale", "missing", "unknown"}:
            add(findings, "error", "status-json-brain-drift", f"status json has invalid project_brain value: {data.get('project_brain')}", "status-dashboard.py")
    except Exception as exc:  # noqa: BLE001
        add(findings, "error", "status-json-invalid", f"status-dashboard json mode failed: {exc}", "status-dashboard.py")

    response_ui = load_yaml(CONFIG / "response-ui.yaml")
    artifacts = response_ui.get("status_artifacts", {}) if isinstance(response_ui, dict) else {}
    html_style = artifacts.get("html_style") if isinstance(artifacts, dict) else None
    for key in ("markdown", "html"):
        raw = artifacts.get(key) if isinstance(artifacts, dict) else None
        if not raw:
            continue
        path = ROOT / str(raw)
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "Generated at:" not in text:
                add(findings, "error", "generated-status-stale-format", f"Generated status artifact lacks Generated at marker: {raw}", str(raw))
            if key == "html" and html_style == "github-readme-card" and 'data-view="github-readme-card"' not in text:
                add(findings, "error", "generated-status-html-style-drift", "Generated HTML status does not use github-readme-card style", str(raw))


def check_component_roots(findings: list[dict[str, str]]) -> None:
    """--template only: every code root the template registers is there and says what belongs in it."""
    registry = load_yaml(REGISTRY / "components.yaml")
    discovery = registry.get("discovery", {}) if isinstance(registry, dict) else {}
    for item in discovery.get("scan_roots") or []:
        readme = f"{item.get('path')}/README.md"
        if not (ROOT / readme).is_file():
            add(findings, "error", "component-root-missing", f"Missing component root documentation: {readme}", readme)


def collect_task_bug_refs(value: Any) -> list[Any]:
    refs: list[Any] = []

    def visit(item: Any) -> None:
        if isinstance(item, list):
            for child in item:
                visit(child)
            return
        if isinstance(item, dict):
            if item.get("bug_id") or item.get("id") or item.get("canonical_path"):
                refs.append(item)
                return
            for key in ("bugs", "blockers", "non_blockers", "non-blockers", "open", "assigned", "fixed", "retest"):
                if key in item:
                    visit(item[key])
            return
        if isinstance(item, str) and item.strip().startswith("BUG-"):
            refs.append(item.strip())

    raw = value.get("_raw") if isinstance(value, dict) and "_raw" in value else value
    visit(raw)
    return refs


def bug_ref_field(ref: Any, *keys: str) -> str | None:
    if isinstance(ref, str):
        return ref if "bug_id" in keys or "id" in keys else None
    if not isinstance(ref, dict):
        return None
    for key in keys:
        value = ref.get(key)
        if value:
            return str(value)
    return None


def canonical_bug_path(ref: Any) -> Path | None:
    raw_path = bug_ref_field(ref, "canonical_path", "path", "artifact")
    if raw_path:
        path = Path(raw_path)
        return path if path.is_absolute() else ROOT / path

    bug_id = bug_ref_field(ref, "bug_id", "id")
    if not bug_id:
        return None

    severity = (bug_ref_field(ref, "severity") or "").lower()
    candidate_dirs: list[Path]
    if severity == "blocker":
        candidate_dirs = [WORK / "bugs" / "blockers"]
    elif severity in {"non-blocker", "non_blocker", "nonblocker"}:
        candidate_dirs = [WORK / "bugs" / "non-blockers"]
    else:
        candidate_dirs = [WORK / "bugs" / "blockers", WORK / "bugs" / "non-blockers"]

    for directory in candidate_dirs:
        candidate = directory / f"{bug_id}.yaml"
        if candidate.exists():
            return candidate
    matches = list((WORK / "bugs").glob(f"**/{bug_id}.yaml"))
    return matches[0] if matches else candidate_dirs[0] / f"{bug_id}.yaml"


def check_bug_artifact_integrity(findings: list[dict[str, str]]) -> None:
    tasks_root = WORK / "tasks"
    if not tasks_root.exists():
        return
    for bugs_index in tasks_root.glob("*/bugs.yaml"):
        rel_index = bugs_index.relative_to(ROOT).as_posix()
        data = load_yaml(bugs_index)
        refs = collect_task_bug_refs(data)
        for ref in refs:
            bug_id = bug_ref_field(ref, "bug_id", "id") or str(ref)
            path = canonical_bug_path(ref)
            if path is None or not path.exists():
                add(
                    findings,
                    "error",
                    "bug-canonical-missing",
                    f"{rel_index} references {bug_id} but matching canonical .workspace/work/bugs artifact is missing",
                    rel_index,
                )


def check_feedback_loop_contract(findings: list[dict[str, str]]) -> None:
    required_fragments = {
        ".workspace/framework/templates/bug.template.yaml": [
            "prevention:",
            "root_cause:",
            "prevention_rule:",
            "regression_check:",
            "recurrence_key:",
        ],
        ".workspace/framework/templates/dev-verification.template.yaml": [
            "feedback_loop:",
            "repeated_error_detected:",
            "new_coding_error_feedback:",
            "memory_update_required:",
        ],
        ".workspace/framework/templates/memory-update.template.yaml": [
            "coding-error-feedback",
            "coding_errors_captured:",
            "prevention_rules_added:",
            "regression_checks_added:",
        ],
        ".workspace/framework/templates/agent-coder.template.md": [
            "feedback_preflight:",
            "coding_error_feedback:",
            "known_error_patterns:",
            "regression_checks:",
        ],
        ".workspace/memory/project/feedback/inbox.md": [
            "coding-error",
            "root_cause:",
            "prevention_rule:",
            "regression_check:",
            "recurrence_key:",
        ],
        ".workspace/memory/project/feedback/anti-patterns.md": [
            "recurrence_key:",
            "prevention_rule:",
            "regression_check:",
        ],
    }
    for raw, fragments in required_fragments.items():
        path = ROOT / raw
        if not path.exists():
            add(findings, "error", "feedback-contract-file-missing", f"Missing feedback-loop contract file: {raw}", raw)
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        missing = [fragment for fragment in fragments if fragment not in text]
        if missing:
            add(
                findings,
                "error",
                "feedback-loop-contract-drift",
                f"{raw} missing feedback-loop fragments: {missing}",
                raw,
            )


def check_agent_activity(findings: list[dict[str, str]]) -> None:
    activity_path = RUNTIME / "agent-activity.yaml"
    if not activity_path.is_file():
        activity_path = ENGINE / "templates" / "agent-activity.template.yaml"
    activity = load_yaml(activity_path)
    if not isinstance(activity, dict):
        add(findings, "error", "agent-activity-invalid", "agent-activity.yaml is not a map", "agent-activity.yaml")
        return
    automation = activity.get("automation", {})
    if not isinstance(automation, dict) or "agent-activity.py" not in str(automation.get("update_cli", "")):
        add(findings, "error", "activity-automation-missing", "agent-activity.yaml must advertise .workspace/framework/scripts/agent-activity.py automation", "agent-activity.yaml")
    text = json.dumps(activity, ensure_ascii=False)
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            add(findings, "error", "activity-secret-risk", "agent-activity.yaml appears to contain secret-like text", "agent-activity.yaml")


def check_specialists(findings: list[dict[str, str]], exact: bool) -> None:
    if not AGENTS_DIR.is_dir():
        add(findings, "error", "agents-dir-missing", "Missing .claude/agents/ directory", "agents")
        return
    files = specialist_files()
    if len(files) < EXPECTED_SPECIALIST_COUNT or (exact and len(files) != EXPECTED_SPECIALIST_COUNT):
        add(findings, "error", "specialist-count-drift", f"specialist count drift: expected {EXPECTED_SPECIALIST_COUNT}, got {len(files)}", "specialists")

    routing = load_yaml(CONFIG / "model-routing.yaml")
    agent_map = routing.get("agent_model_map", {}) if isinstance(routing, dict) else {}
    advisors = agent_map.get("specialist_advisors", {}) if isinstance(agent_map, dict) else {}
    advisor_ids = set(advisors.keys()) if isinstance(advisors, dict) else set()

    file_ids = set()
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        name_m = re.search(r"^name:\s*(.+)$", text, re.M)
        cat_m = re.search(r"^category:\s*(.+)$", text, re.M)
        name = name_m.group(1).strip().strip('"') if name_m else f.stem.replace(".agent", "")
        file_ids.add(name)
        if cat_m.group(1).strip().strip('"') not in SPECIALIST_CATEGORIES:
            add(findings, "error", "specialist-category-invalid", f"{f.name} has unknown category {cat_m.group(1).strip()}", f.name)
        # advisor-only contract guard
        if "Advisor-only" not in text and "advisor-only" not in text.lower():
            add(findings, "error", "specialist-advisory-contract-missing", f"{f.name} lacks advisor-only contract text", f.name)

    if isinstance(advisors, dict):
        missing = sorted(file_ids - advisor_ids)
        extra = sorted(advisor_ids - file_ids)
        if missing or extra:
            add(findings, "error", "specialist-routing-drift", f"specialist_advisors map vs files mismatch: missing={missing} extra={extra}", "model-routing.yaml")
        profile_names = set(routing.get("model_profiles", {}).keys()) if isinstance(routing, dict) else set()
        for sid, cfg in advisors.items():
            prof = cfg.get("model_profile") if isinstance(cfg, dict) else None
            if prof not in profile_names:
                add(findings, "error", "specialist-profile-invalid", f"specialist {sid} uses unknown model_profile {prof}", "model-routing.yaml")
    else:
        add(findings, "error", "specialist-routing-missing", "model-routing.yaml missing agent_model_map.specialist_advisors", "model-routing.yaml")

    # Guard the integration: specialists must be operationally wired into the agents that invoke them,
    # not just defined. Each of these workflow agents must reference the advisory contract. A template that ships
    # no specialist wires none (R-016-16).
    wiring = {} if not files else {
        "task-analysis": "advisory_required",
        "solution-architect": "advisor",
        "coder-leader": "advisor",
        "dev-verification": "advisor",
        "qc-handoff": "advisor",
    }
    for agent_id, needle in wiring.items():
        path = AGENTS_DIR / f"{agent_id}.agent.md"
        text = path.read_text(encoding="utf-8", errors="ignore").lower() if path.is_file() else ""
        if needle.lower() not in text or "advisor" not in text:
            add(findings, "error", "specialist-wiring-missing", f"{agent_id}.agent.md does not wire specialist advisories (R-016 integration)", f"{agent_id}.agent.md")


def check_claude_native(findings: list[dict[str, str]]) -> None:
    """Where AGENTS.md is the one shared text (expected.json: claude_imports_agents), CLAUDE.md holds only the Claude notes:
    without its import Claude never loads AGENTS.md. In a project with its own CLAUDE.md Maestro's copy is .claude/MAESTRO.md."""
    if not EXPECTED.get("claude_imports_agents"):
        return
    path = next((p for p in (ROOT / ".claude" / "MAESTRO.md", ROOT / "CLAUDE.md") if p.is_file()), None)
    if path and not re.search(r"(?m)^@(?:\.\./|MAESTRO-)?AGENTS\.md\s*$", path.read_text(encoding="utf-8")):
        rel = path.relative_to(ROOT).as_posix()
        add(findings, "error", "claude-md-no-agents-import", f"{rel} must import the shared AGENTS.md with a line '@AGENTS.md'", rel)


def check_claude_hooks(findings: list[dict[str, str]]) -> None:
    """Each guard must be registered under a matcher that really covers its tools (R-017-01), in Claude
    (.claude/settings.json) and, when present, Codex (.codex/hooks.json)."""
    required = {  # script -> tools it must see
        "scope-guard.py": ("Write", "Edit", "MultiEdit", "NotebookEdit"),
        "secret-guard.py": ("Write", "Edit", "MultiEdit", "NotebookEdit", "Bash"),
        "destructive-guard.py": ("Bash",),
    }
    codex_required = {
        "scope-guard.py": ("apply_patch",),
        "secret-guard.py": ("apply_patch", "Bash"),
        "destructive-guard.py": ("Bash",),
    }
    for script in required:
        if not (SCRIPTS / "hooks" / script).is_file():
            add(findings, "error", "claude-hook-script-missing", f"Missing hook script .workspace/framework/scripts/hooks/{script}", f".workspace/framework/scripts/hooks/{script}")
    for rel, needs, full in ((".claude/settings.json", required, True), (".codex/hooks.json", codex_required, False)):
        path = ROOT / rel
        if not path.is_file():
            if full:
                add(findings, "error", "claude-settings-invalid", f"Missing {rel}", rel)
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            add(findings, "error", "claude-settings-invalid", f"Cannot parse {rel}: {exc}", rel)
            continue
        hooks = data.get("hooks", {}) if isinstance(data, dict) else {}
        groups = hooks.get("PreToolUse", []) if isinstance(hooks, dict) else []
        for script, tools in needs.items():
            for tool in tools:
                covered = False
                for group in groups if isinstance(groups, list) else []:
                    if not isinstance(group, dict):
                        continue
                    try:
                        hit = re.fullmatch(str(group.get("matcher", "")), tool) if full else re.search(str(group.get("matcher", "")), tool)
                    except re.error:
                        hit = None
                    cmds = " ".join(str(h.get("command", "")) for h in group.get("hooks", []) if isinstance(h, dict))
                    covered = covered or bool(hit and script in cmds)
                if not covered:
                    add(findings, "error", "claude-hook-missing", f"{rel} PreToolUse: {script} does not cover {tool}", rel)


def check_plugin_wrapper(findings: list[dict[str, str]]) -> None:
    """The Claude plugin wrapper must exist, be valid JSON, and stay generated from source."""
    plugin_dir = ROOT / ".claude-plugin"
    if not EXPECTED.get("plugin"):
        return  # the plugin is packaged from platform/ only
    for name in ("plugin.json", "hooks.json", "marketplace.json"):
        path = plugin_dir / name
        if not path.is_file():
            add(findings, "error", "plugin-wrapper-missing", f"Missing .claude-plugin/{name} (run scripts/build-plugin.py)", f".claude-plugin/{name}")
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            add(findings, "error", "plugin-wrapper-invalid", f".claude-plugin/{name} is not valid JSON: {exc}", f".claude-plugin/{name}")
    # Shapes Claude Code refuses at install or load: agents must be files, hook events sit under "hooks".
    try:
        manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
        agents = manifest.get("agents")
        if not isinstance(agents, list) or not all(str(a).endswith(".md") and (ROOT / str(a)).is_file() for a in agents):
            add(findings, "error", "plugin-agents-invalid", "plugin.json agents must list existing .md files, not a folder", ".claude-plugin/plugin.json")
        if set(json.loads((plugin_dir / "hooks.json").read_text(encoding="utf-8"))) - {"description", "hooks"}:
            add(findings, "error", "plugin-hooks-invalid", "hooks.json must keep its events inside a top-level \"hooks\" object", ".claude-plugin/hooks.json")
    except (OSError, ValueError, AttributeError):
        pass  # reported above as missing or invalid JSON
    # Drift: wrapper must match scripts/build-plugin.py output (single source of truth).
    try:
        module_path = ROOT / "scripts" / "build-plugin.py"
        spec = importlib.util.spec_from_file_location("build_plugin", module_path)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            version = module.framework_version()
            c = module.counts()
            expected = {
                module.PLUGIN_DIR / "plugin.json": module.dump(module.PLUGIN_DIR / "plugin.json", module.build_manifest(version, c)),
                module.PLUGIN_DIR / "hooks.json": module.dump(module.PLUGIN_DIR / "hooks.json", module.translate_hooks()),
                module.PLUGIN_DIR / "marketplace.json": module.dump(module.PLUGIN_DIR / "marketplace.json", module.build_marketplace(version)),
            }
            for path, exp in expected.items():
                actual = path.read_text(encoding="utf-8") if path.is_file() else None
                if actual != exp:
                    add(findings, "error", "plugin-wrapper-drift", f"{path.relative_to(ROOT).as_posix()} out of sync; run scripts/build-plugin.py", path.name)
    except Exception as exc:  # noqa: BLE001
        add(findings, "error", "plugin-wrapper-check-failed", f"plugin wrapper drift check failed: {exc}", "scripts/build-plugin.py")


def check_skill_taxonomy(findings: list[dict[str, str]]) -> None:
    tax_path = REGISTRY / "skill-taxonomy.yaml"
    if not tax_path.is_file():
        add(findings, "error", "skill-taxonomy-missing", "Missing .workspace/registry/skill-taxonomy.yaml (run .workspace/framework/scripts/build-skill-catalog.py)", "skill-taxonomy.yaml")
        return
    tax = load_yaml(tax_path)
    total = tax.get("total_skills") if isinstance(tax, dict) else None
    actual = len(list((ROOT / ".claude" / "skills").glob("*/SKILL.md")))
    if total != actual:
        add(findings, "error", "skill-taxonomy-stale", f"skill-taxonomy total_skills={total} but {actual} SKILL.md found; rerun .workspace/framework/scripts/build-skill-catalog.py", "skill-taxonomy.yaml")
    if not (ENGINE / "docs" / "skill-catalog.md").is_file():
        add(findings, "error", "skill-catalog-missing", "Missing .workspace/framework/docs/skill-catalog.md", "skill-catalog.md")

    registry = load_yaml(REGISTRY / "skills.yaml")
    catalog = registry.get("catalog", {}) if isinstance(registry, dict) else {}
    if not isinstance(catalog, dict) or len(catalog) != actual:
        add(
            findings,
            "error",
            "skill-registry-incomplete",
            f"skills.yaml catalog must address all {actual} skills; found {len(catalog) if isinstance(catalog, dict) else 0}; rerun .workspace/framework/scripts/build-skill-catalog.py",
            ".workspace/registry/skills.yaml",
        )
        return
    for skill_id, entry in catalog.items():  # "<domain> | <what it is for>"
        if not (ROOT / ".claude/skills" / str(skill_id) / "SKILL.md").is_file() or not str(entry).partition(" | ")[2]:
            add(findings, "error", "skill-registry-entry-invalid",
                f"Skill {skill_id}: the catalog must name an installed skill and say what it is for; rerun .workspace/framework/scripts/build-skill-catalog.py",
                ".workspace/registry/skills.yaml")


def check_skill_metadata(findings: list[dict[str, str]]) -> None:
    """--template only: Claude picks a skill by its description, so a frontmatter that lost it hides the skill."""
    spec = importlib.util.spec_from_file_location("build_skill_catalog", SCRIPTS / "build-skill-catalog.py")
    catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(catalog)
    for path in sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md")):
        meta, rel = catalog.parse_frontmatter(path.read_text(encoding="utf-8")), path.relative_to(ROOT).as_posix()
        if meta.get("name") != path.parent.name or len(meta.get("description", "")) < 20:
            add(findings, "error", "skill-metadata-invalid", f"{rel}: name must be the folder name and description must say when to use the skill", rel)
        elif meta.get("category") not in set(catalog.CATEGORY_LABELS) - {"project"}:
            add(findings, "error", "skill-category-invalid", f"{rel}: category {meta.get('category', '')[:40]!r} is not a library category", rel)


# Commands excluded from the Codex prompt surface (Claude-plugin-specific). Keep in sync with
# .workspace/framework/scripts/build-codex-prompts.py EXCLUDE.
CODEX_PROMPT_EXCLUDE = {"access-mode"}


def check_codex_plugin(findings: list[dict[str, str]]) -> None:
    """Codex plugin manifests must exist + be valid. The skills copy is build-time/gitignored, so
    it is NOT required here — only the manifests are checked for drift parity with the Claude side."""
    manifest = ROOT / ".codex" / "marketplace" / "plugins" / "maestro" / ".codex-plugin" / "plugin.json"
    market = ROOT / ".codex" / "marketplace" / ".agents" / "plugins" / "marketplace.json"
    for raw, label in ((manifest, "codex-plugin"), (market, "codex-marketplace")):
        if not raw.is_file():
            add(findings, "error", f"{label}-missing", f"Missing {raw.relative_to(ROOT)} (run .workspace/framework/scripts/build-codex-plugin.py)", raw.relative_to(ROOT).as_posix())
            continue
        try:
            data = json.loads(raw.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            add(findings, "error", f"{label}-invalid", f"Cannot parse {raw.relative_to(ROOT)}: {exc}", raw.relative_to(ROOT).as_posix())
            continue
        if data.get("name") != "maestro":
            add(findings, "error", f"{label}-name-drift", f"{raw.relative_to(ROOT)} name != maestro", raw.relative_to(ROOT).as_posix())


def check_codex_prompts(findings: list[dict[str, str]]) -> None:
    """Each command (minus the Codex-excluded set) must have a generated Codex prompt, and there
    must be no stale prompts left over."""
    cmd_dir = ROOT / ".claude" / "commands"
    out_dir = ROOT / ".codex" / "prompts"
    if not out_dir.is_dir():
        add(findings, "error", "codex-prompts-missing", "Missing .codex/prompts/ (run .workspace/framework/scripts/build-codex-prompts.py)", ".codex/prompts")
        return
    expected = {p.stem for p in cmd_dir.glob("*.md") if p.name != "README.md" and p.stem not in CODEX_PROMPT_EXCLUDE}
    actual = {p.stem for p in out_dir.glob("*.md") if p.name != "README.md"}
    missing = sorted(expected - actual)
    stale = sorted(actual - expected)
    if missing or stale:
        add(findings, "error", "codex-prompts-drift", f"Codex prompts out of sync: missing={missing} stale={stale}; rerun .workspace/framework/scripts/build-codex-prompts.py", ".codex/prompts")


def score(findings: list[dict[str, str]]) -> float:
    errors = sum(1 for item in findings if item["severity"] == "error")
    warnings = sum(1 for item in findings if item["severity"] == "warning")
    return max(0.0, round(10.0 - errors * 0.7 - warnings * 0.2, 1))


def build_report(findings: list[dict[str, str]], counts: dict[str, int]) -> dict[str, Any]:
    errors = [item for item in findings if item["severity"] == "error"]
    warnings = [item for item in findings if item["severity"] == "warning"]
    return {
        "generated_at": now_utc(),
        "tool": ".workspace/framework/scripts/architecture-health-check.py",
        "purpose": "Optional deterministic drift check; does not replace agent-native /policy-check.",
        "result": "pass" if not errors else "fail",
        "score": score(findings),
        "counts": counts,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "findings": findings,
    }


def render_text(report: dict[str, Any]) -> str:
    lines = [
        "Architecture Health Check",
        "=========================",
        f"result: {report['result']}",
        f"score: {report['score']}",
        f"errors: {report['error_count']}",
        f"warnings: {report['warning_count']}",
        "counts: "
        + ", ".join(f"{key}={value}" for key, value in report["counts"].items()),
    ]
    if report["findings"]:
        lines.append("")
        lines.append("Findings")
        for item in report["findings"]:
            lines.append(f"- [{item['severity']}] {item['code']}: {item['message']} ({item['evidence']})")
    return "\n".join(lines)


def write_report(report: dict[str, Any]) -> None:
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Architecture Health Report",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        f"- result: `{report['result']}`",
        f"- score: `{report['score']}`",
        f"- errors: `{report['error_count']}`",
        f"- warnings: `{report['warning_count']}`",
        "",
        "## Counts",
        "",
    ]
    for key, value in report["counts"].items():
        lines.append(f"- {key}: {value}")
    if report["findings"]:
        lines.extend(["", "## Findings", ""])
        for item in report["findings"]:
            lines.append(f"- **{item['severity']}** `{item['code']}`: {item['message']} ({item['evidence']})")
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_checks(exact: bool = False) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    check_required_paths(findings, exact)
    counts = check_counts(findings, exact)
    check_entrypoints(findings)
    if exact:
        check_doc_counts(findings)
        check_language(findings)
        check_commands(findings)
        check_agent_frontmatter(findings)
        check_layout_docs(findings)
        check_state_machine(findings)
        check_codex_config(findings)
        check_component_roots(findings)
        check_skill_metadata(findings)
        check_codex_prompts(findings)  # legacy copies that current Codex ignores: no reason to fail a workspace
    check_model_routing(findings)
    check_model_routing_template(findings)
    check_response_ui(findings)
    check_status_dashboard(findings)
    check_bug_artifact_integrity(findings)
    check_feedback_loop_contract(findings)
    check_agent_activity(findings)
    check_specialists(findings, exact)
    check_claude_hooks(findings)
    check_claude_native(findings)
    check_skill_taxonomy(findings)
    check_codex_plugin(findings)
    check_plugin_wrapper(findings)
    return build_report(findings, counts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic architecture health checks.")
    parser.add_argument("--json", action="store_true", help="Print JSON report.")
    parser.add_argument("--write-report", action="store_true", help="Write .workspace/local/reports/architecture-health-report.json and .md.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero on warnings as well as errors.")
    parser.add_argument("--template", action="store_true", help="Framework maintenance: counts on disk and in the docs must match exactly (a workspace may add its own skills and commands).")
    args = parser.parse_args()

    report = run_checks(exact=args.template)
    if args.write_report:
        write_report(report)
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) if args.json else render_text(report))
    if report["error_count"] > 0 or (args.strict and report["warning_count"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
