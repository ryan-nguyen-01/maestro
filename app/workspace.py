"""Read what a project's .workspace/ says about its work. Nothing here changes a project."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

MAESTRO = Path(__file__).resolve().parents[1]
SCRIPTS = MAESTRO / "platform/.workspace/framework/scripts"
RECORD = ".workspace/framework/VARIANT.yaml"
TASKS = ".workspace/work/tasks"
DOMAIN_RULE = ".workspace/custom/rules/40-domain-{}.md"

# where a task stands, in the five bars of the overview
PHASES = {
    "waiting": ("NEW", "NEED_ONBOARDING", "ONBOARDED", "NEED_AGENT_CREATION_APPROVAL", "AGENTS_READY", "READY_FOR_ANALYSIS"),
    "analysis": ("ANALYZED", "ARCHITECTURE_REVIEWING", "PLANNED"),
    "building": ("IN_DEV", "DEV_BLOCKED", "FIXING", "DEV_VERIFYING"),
    "checking": ("DEV_DONE", "QC_READY", "QC_TESTING", "QC_RETESTING", "BLOCKED_BY_BUG"),
    "done": ("QC_DONE", "MEMORY_SYNCING", "DONE"),
}
PHASE_OF = {state: phase for phase, states in PHASES.items() for state in states}
# the states in which the work stands still until a person says something
NEEDS_PERSON = {
    "NEED_AGENT_CREATION_APPROVAL": "Đợi bạn duyệt danh sách agent viết code",
    "ANALYZED": "Đã phân tích xong, đợi bạn xem rồi cho làm tiếp",
    "DEV_BLOCKED": "Đang kẹt khi viết code",
    "BLOCKED_BY_BUG": "Kiểm tra thấy lỗi phải sửa trước",
}


def load_script(name: str):
    """A script of the platform as a module: one reader for these files, also for the app."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


dashboard = load_script("status-dashboard")
installer = load_script("apply-to")


def parse(text: str) -> dict:
    """The files are written by agents, so a broken one is ordinary: it must not take the page down."""
    try:
        data = dashboard.parse_simple_yaml(text)
    except Exception:  # noqa: BLE001 - whatever the small parser stumbles over
        data = {}
    if not isinstance(data, dict):
        data = {}
    for key in ("state", "task_id", "updated_at", "created_at"):  # the lines that the overview cannot do without
        if not data.get(key):
            m = re.search(rf"(?m)^{key}:[ \t]*[\"']?([^\"'#\n]+)", text)
            if m:
                data[key] = m.group(1).strip()
    return data


def read_text(path: Path, limit: int = 200_000) -> str:
    try:
        with path.open(encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def read_yaml(path: Path) -> dict:
    return parse(read_text(path))


def git(root: Path, *args: str, timeout: int = 8) -> str:
    """Read-only Git. The project's own hooks and file watchers stay off."""
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "-C", str(root), *args],
                           capture_output=True, text=True, errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout if r.returncode == 0 else ""


def text_of(value) -> str:
    value = "" if value is None else str(value).strip()
    return "" if value in ("null", "none", "unknown") or value.startswith("{{") else value


def kind(root: Path) -> str:
    """current | old (before version 3) | none | missing"""
    if not root.is_dir():
        return "missing"
    if (root / ".workspace/framework/manifest.yaml").is_file():
        return "current"
    return "old" if installer.has_maestro(root) else "none"


# ------------------------------------------------------------------ tasks
def title_of(words: str, task_id: str) -> str:
    """The user's own first sentence; the id only when nobody wrote anything down."""
    for line in words.splitlines():
        line = re.sub(r"^[#>*\-\s]+", "", line).strip()
        if line and not re.match(r"(?i)(task input|source|nguồn|date|from)\b.{0,40}$", line):
            first = re.split(r"(?<=[.!?])\s", line)[0]
            return first if len(first) <= 110 else first[:107].rstrip() + "…"
    return re.sub(r"^TASK-[\d-]+-?", "", task_id).replace("-", " ").strip() or task_id


def make_task(manifest: str, words: str, folder: str, **more) -> dict:
    data = parse(manifest)
    state = text_of(data.get("state")).upper() or "NEW"
    task_id = text_of(data.get("task_id")) or folder
    return {"id": task_id, "folder": folder, "title": title_of(words, task_id), "state": state,
            "phase": PHASE_OF.get(state, "building"), "created_at": text_of(data.get("created_at")),
            "updated_at": text_of(data.get("updated_at")) or text_of(data.get("created_at")), **more}


def own_tasks(root: Path) -> list[dict]:
    found = []
    for manifest in sorted((root / TASKS).glob("*/task.yaml")):
        words = read_text(manifest.parent / "task-input.md", 4000)
        found.append(make_task(read_text(manifest), words, manifest.parent.name))
    return found


_branches: dict[tuple[str, str], list[dict]] = {}  # (project, commit) -> its tasks: a commit never changes


def tasks_at(root: Path, commit: str) -> list[dict]:
    key = (str(root), commit)
    if key not in _branches:
        found = []
        names = git(root, "ls-tree", "-r", "--name-only", commit, "--", TASKS).splitlines()
        for path in [n for n in names if re.fullmatch(rf"{TASKS}/[^/]+/task\.yaml", n)][-40:]:
            folder = path.split("/")[-2]
            words = git(root, "show", f"{commit}:./{TASKS}/{folder}/task-input.md")
            found.append(make_task(git(root, "show", f"{commit}:./{path}"), words[:4000], folder))
        if len(_branches) > 400:
            _branches.clear()
        _branches[key] = found
    return _branches[key]


def team_tasks(root: Path, mine: list[dict]) -> list[dict]:
    """Tasks that live only on other branches, or have moved on there: what teammates do, without a checkout."""
    here = {t["folder"]: t["state"] for t in mine}
    head = git(root, "rev-parse", "HEAD").strip()
    refs = git(root, "for-each-ref", "--sort=-committerdate", "--count=20",
               "--format=%(objectname)%09%(refname)%09%(authorname)%09%(committerdate:iso-strict)", "refs/heads", "refs/remotes")
    order = [s for states in PHASES.values() for s in states]
    found: dict[str, dict] = {}
    for line in refs.splitlines():
        commit, ref, author, when = (line.split("\t") + [""] * 4)[:4]
        branch = re.sub(r"^refs/(?:heads|remotes/[^/]+)/", "", ref)
        if commit == head or branch == "HEAD":
            continue
        for t in tasks_at(root, commit):
            at, there = here.get(t["folder"]), t["state"]
            if at and (at == there or (at in order and there in order and order.index(there) <= order.index(at))):
                continue  # known here, and not further along there
            found.setdefault(t["folder"], {**t, "branch": branch, "author": author, "updated_at": t["updated_at"] or when})
    return list(found.values())


# ------------------------------------------------------------------ a project
def version_of(root: Path) -> dict:
    """Which template runs here, and does this copy of Maestro have something newer?"""
    lock = installer.read_lock(root)
    name = lock.get("template") or installer.variant_name(root) or ""
    template = MAESTRO / name if name else None
    if not template or not (template / RECORD).is_file():
        return {"template": name, "version": lock.get("version", ""), "available": "", "update": False, "changes": 0}
    newest = installer.read_lock(template)
    had, has = lock.get("files", {}), newest.get("files", {})
    news = [f for f, i in has.items() if had.get(f) != i and not (f in installer.ENTRY_DOCS and f not in had)]
    changes = len(news) + len([f for f in had if f not in has])
    return {"template": name, "version": lock.get("version", ""), "available": newest.get("version", ""),
            "update": bool(changes) or not lock, "changes": changes}


def domain_of(root: Path) -> str:
    rules = sorted((root / ".workspace/custom/rules").glob("40-domain-*.md"))
    return rules[0].stem[len("40-domain-"):] if rules else ""


def handoff_of(root: Path) -> dict | None:
    data = read_yaml(root / ".workspace/local/session-handoff.yaml")
    part = {k: data.get(k) if isinstance(data.get(k), dict) else {} for k in ("adapter", "position", "progress")}
    step, next_ = text_of(part["progress"].get("last_completed_step")), text_of(part["progress"].get("next_command"))
    if not step and not text_of(part["position"].get("active_task_id")):
        return None
    questions = data.get("open_questions")
    return {"tool": text_of(part["adapter"].get("last")), "at": text_of(part["adapter"].get("updated_at")), "step": step,
            "next": next_, "task": text_of(part["position"].get("active_task_id")),
            "blocker": text_of(part["progress"].get("blocker")),
            "questions": [text_of(q) for q in questions if text_of(q)][:5] if isinstance(questions, list) else []}


def needs_you(project: dict) -> list[dict]:
    """What stands still until the user does something, the most urgent first."""
    found, handoff = [], project["handoff"]
    if handoff:
        for q in handoff["questions"]:
            found.append({"what": q, "why": "Agent hỏi ở lần làm trước", "task": handoff["task"], "act": "continue"})
        if handoff["blocker"]:
            found.append({"what": handoff["blocker"], "why": "Lần làm trước dừng vì bị kẹt", "task": handoff["task"], "act": "continue"})
    for t in project["tasks"]:
        if t["needs"]:
            found.append({"what": t["title"], "why": t["needs"], "task": t["folder"], "act": "task"})
    if project["kind"] == "old":
        found.append({"what": "Dự án dùng Maestro từ trước bản 3", "why": "Cập nhật để xem được công việc", "task": "", "act": "update"})
    return found


def read_project(root: Path, full: bool = False) -> dict:
    root = Path(root)
    data = {"path": str(root), "folder": root.name, "name": root.name, "kind": kind(root), "tasks": [], "team": [],
            "handoff": None, "domain": "", "needs": [], "git": None,
            "version": {"template": "", "version": "", "available": "", "update": False, "changes": 0}}
    if data["kind"] in ("missing", "none"):
        return data
    data["version"] = version_of(root)
    if data["kind"] == "old":
        data["needs"] = needs_you(data)
        return data
    product = read_yaml(root / ".workspace/project.yaml").get("product")
    data["name"] = text_of(product.get("display_name") if isinstance(product, dict) else "") or root.name
    data["domain"] = domain_of(root)
    data["handoff"] = handoff_of(root)
    state = read_yaml(root / ".workspace/local/workflow-state.yaml")
    active, now = text_of(state.get("active_task_id")), text_of(state.get("current_state")).upper()
    for t in own_tasks(root):
        t["active"] = bool(active) and active in (t["id"], t["folder"])
        if t["active"] and now in PHASE_OF:  # the machine's own position is newer than the manifest
            t.update(state=now, phase=PHASE_OF[now])
        t["needs"] = NEEDS_PERSON.get(t["state"], "")
        data["tasks"].append(t)
    data["tasks"].sort(key=lambda t: t["updated_at"] or t["folder"], reverse=True)
    data["team"] = team_tasks(root, data["tasks"])
    branch = git(root, "branch", "--show-current").strip()
    if branch or git(root, "rev-parse", "--git-dir"):
        data["git"] = {"branch": branch, "changed": len(git(root, "status", "--porcelain", "--", ".").splitlines())}
    data["needs"] = needs_you(data)
    return data


def read_task(root: Path, folder: str, branch: str = "") -> dict | None:
    """One task in full: the user's words, what happened, and the documents that the agents wrote."""
    if not re.fullmatch(r"[\w.-]+", folder) or folder.startswith("."):
        return None
    if branch:
        ref = next((r for r in (f"refs/heads/{branch}", *(f"refs/remotes/{x}/{branch}" for x in git(root, "remote").split()))
                    if git(root, "rev-parse", "--verify", "--quiet", r)), "")
        if not ref:
            return None
        names = git(root, "ls-tree", "-r", "--name-only", ref, "--", f"{TASKS}/{folder}").splitlines()
        files = [n.split(f"{folder}/", 1)[1] for n in names]
        words, manifest = (git(root, "show", f"{ref}:./{TASKS}/{folder}/{f}") for f in ("task-input.md", "task.yaml"))
    else:
        base = root / TASKS / folder
        files = [f.relative_to(base).as_posix() for f in sorted(base.rglob("*")) if f.is_file()][:60]
        words, manifest = read_text(base / "task-input.md"), read_text(base / "task.yaml")
    if not manifest:
        return None
    history = parse(manifest).get("history")
    return {**make_task(manifest, words, folder), "words": words.strip(), "branch": branch,
            "files": [f for f in files if f not in ("task.yaml", "task-input.md")],
            "history": [{"at": text_of(h.get("at")), "to": text_of(h.get("to")), "note": text_of(h.get("note"))}
                        for h in history if isinstance(h, dict)][-20:] if isinstance(history, list) else []}


def read_task_file(root: Path, folder: str, name: str) -> str | None:
    base = (root / TASKS / folder).resolve()
    path = (base / name).resolve()
    if base.parent != (root / TASKS).resolve() or base not in path.parents or not path.is_file():
        return None
    return read_text(path)


# ------------------------------------------------------------------ what can be chosen
TEMPLATES = {  # the question that a person has -> the template
    "maestro-sdlc": ("Phần mềm mới, làm bài bản", "Yêu cầu, thiết kế, giao diện mẫu, code, rồi kiểm tra như người dùng thật"),
    "maestro-direct": ("Nói gì làm nấy", "Làm ngay rồi báo cáo, không hỏi lại. Hợp khi bạn làm một mình"),
    "maestro-lite": ("Công cụ nhỏ, bản thử", "Ít thủ tục, làm nhanh"),
    "maestro-brownfield": ("Dự án đã có code", "Tìm hiểu trước, sửa đúng chỗ, hỏi thay vì đoán"),
    "maestro-adlc": ("AI agent, chatbot", "Chỉ coi là xong khi qua bộ đánh giá hành vi"),
    "maestro-gdlc": ("Game", "Có người chơi thử ở từng bước"),
    "maestro-enterprise": ("Có kiểm toán, tuân thủ", "Lưu vết mọi quyết định, có người chịu trách nhiệm"),
}


def templates() -> list[dict]:
    return [{"id": i, "title": t, "about": a} for i, (t, a) in TEMPLATES.items() if (MAESTRO / i / RECORD).is_file()]


def domains() -> list[dict]:
    found = []
    for card in sorted((Path(__file__).parent / "domains").glob("*/domain.json")):
        found.append({"id": card.parent.name, **json.loads(card.read_text(encoding="utf-8"))})
    return found
