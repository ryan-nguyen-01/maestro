"""What the app changes, each thing only after a click: the list of projects, a new project, a task, a domain, an update."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import workspace as ws

HOME = Path(os.environ.get("MAESTRO_APP_HOME") or Path.home() / ".config" / "maestro")
BLOCK = re.compile(r"\n*<!-- maestro domain -->.*?<!-- /maestro domain -->\n?", re.S)
_lock = threading.RLock()


class Problem(Exception):
    """Something the user can read and act on."""


# ------------------------------------------------------------------ what the app remembers
def load(name: str) -> dict:
    try:
        data = json.loads((HOME / name).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def store(name: str, data: dict) -> None:
    with _lock:
        HOME.mkdir(parents=True, exist_ok=True)
        part = HOME / f"{name}.part"
        part.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        part.replace(HOME / name)


def projects() -> list[str]:
    paths = load("app.json").get("projects")
    return [p for p in paths if isinstance(p, str)] if isinstance(paths, list) else []


def save(paths: list[str]) -> None:
    store("app.json", {**load("app.json"), "projects": paths})


def folder(text: str) -> Path:
    if not text.strip():
        raise Problem("Bạn chưa chọn thư mục.")
    return Path(text.strip()).expanduser().resolve()


def add(path: str) -> Path:
    root = folder(path)
    found = ws.kind(root)
    if found == "missing":
        raise Problem(f"Không có thư mục {root}.")
    if root == ws.MAESTRO or ws.MAESTRO in root.parents:
        raise Problem("Đây là chính repo Maestro. Hãy chọn thư mục dự án của bạn.")
    if found == "none":
        raise Problem("Thư mục này chưa có Maestro. Chọn “Cài vào code có sẵn” để thêm một mẫu vào đó.")
    with _lock:
        paths = projects()
        if str(root) not in paths:
            save([*paths, str(root)])
    return root


def forget(path: str) -> None:
    with _lock:
        save([p for p in projects() if p != path])
        store("shelf.json", {k: v for k, v in load("shelf.json").items() if k != path})


def browse(path: str) -> dict:
    here = Path(path).expanduser().resolve() if path.strip() else ws.MAESTRO.parent
    if not here.is_dir():
        raise Problem(f"Không có thư mục {here}.")
    try:
        names = sorted((d for d in here.iterdir() if d.is_dir() and not d.name.startswith(".")), key=lambda d: d.name.lower())
    except OSError:
        raise Problem(f"Không mở được {here}.") from None
    inside = here == ws.MAESTRO
    return {"path": str(here), "parent": str(here.parent) if here.parent != here else "",
            "maestro": not inside and ws.kind(here) in ("current", "old"),
            "folders": [{"name": d.name, "path": str(d), "maestro": not inside and ws.kind(d) in ("current", "old")}
                        for d in names[:300]]}


# ------------------------------------------------------------------ a new project
def slug(text: str, limit: int = 48) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:limit].strip("-")


def template_folder(template: str) -> Path:
    if template not in ws.TEMPLATES or not (ws.MAESTRO / template).is_dir():
        raise Problem("Không có mẫu này.")
    return ws.MAESTRO / template


def create(name: str, parent: str, template: str, domain: str, with_git: bool = True) -> Path:
    name, source = name.strip(), template_folder(template)
    if not slug(name):
        raise Problem("Bạn chưa đặt tên dự án.")
    base = folder(parent)
    root = base / slug(name)
    if base == ws.MAESTRO or ws.MAESTRO in base.parents:
        raise Problem("Đừng đặt dự án bên trong repo Maestro. Hãy chọn thư mục khác.")
    if not base.is_dir():
        raise Problem(f"Không có thư mục {base}.")
    if root.exists():
        raise Problem(f"Đã có {root}. Đổi tên dự án, hoặc thêm thư mục đó như dự án có sẵn.")
    check_domain(domain)
    shutil.copytree(source, root, ignore=shutil.ignore_patterns(".git", ".agent", "__pycache__", ".DS_Store", "*.pyc"))
    card = root / ".workspace/project.yaml"
    quoted = json.dumps(name, ensure_ascii=False)
    card.write_text(re.sub(r"(?m)^(  display_name: )null\b", lambda m: m.group(1) + quoted,
                           card.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    remember_source(root)
    if domain:
        set_domain(root, domain)
    if with_git and shutil.which("git") and not ws.git(root, "rev-parse", "--git-dir"):
        subprocess.run(["git", "init", "-q", str(root)], capture_output=True)
    return add(str(root))


def remember_source(root: Path) -> None:
    note = root / ws.installer.SOURCE_NOTE
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(f"{ws.MAESTRO}\n", encoding="utf-8")


def install(path: str, template: str, domain: str, dry: bool) -> dict:
    """Add Maestro to a folder that has code already. Only what the installer itself would do."""
    root, source = folder(path), template_folder(template)
    if ws.kind(root) == "missing":
        raise Problem(f"Không có thư mục {root}.")
    if root == ws.MAESTRO or ws.MAESTRO in root.parents:
        raise Problem("Đây là chính repo Maestro. Hãy chọn thư mục dự án của bạn.")
    if ws.kind(root) != "none":
        raise Problem("Thư mục này đã có Maestro. Hãy thêm nó như dự án có sẵn.")
    check_domain(domain)
    result = run([sys.executable, str(source / ".workspace/framework/scripts/apply-to.py"), str(root),
                  "--dry-run" if dry else "--yes"])
    if not dry and result["ok"]:
        if domain:
            set_domain(root, domain)
        add(str(root))
    return {**result, "path": str(root)}


# ------------------------------------------------------------------ update
def run(cmd: list[str]) -> dict:
    with _lock:  # one at a time: two updates of one project would fight over its files
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=600)
        except subprocess.TimeoutExpired:
            return {"ok": False, "log": "Quá 10 phút mà chưa xong, nên đã dừng.", "steps": []}
    log = (r.stdout + r.stderr).strip()
    steps = [{"kind": k.strip(), "text": t} for k, t in re.findall(r"(?m)^  \[(\w+) *\] (.+)$", log)]
    return {"ok": r.returncode == 0, "log": log, "steps": steps}


def update(root: Path, to: str, dry: bool) -> dict:
    if to:
        template_folder(to)
    return run([sys.executable, str(ws.MAESTRO / "update.py"), str(root), "--dry-run" if dry else "--yes",
                *(["--to", to] if to else [])])


# ------------------------------------------------------------------ domain
def check_domain(domain: str) -> None:
    if domain and domain not in {d["id"] for d in ws.domains()}:
        raise Problem("Không có lĩnh vực này.")


def set_domain(root: Path, domain: str) -> str:
    """The rules of one domain, in the folder for a team's own rules, plus the line in the entry documents that makes the
    agents read them. Returns where an older, changed rule file went."""
    check_domain(domain)
    kept, folder_ = "", root / ".workspace/custom/rules"
    for old in folder_.glob("40-domain-*.md"):
        shipped = Path(__file__).parent / "domains" / old.stem[len("40-domain-"):] / "rules.md"
        if not shipped.is_file() or shipped.read_bytes() != old.read_bytes():
            if old.stem == f"40-domain-{domain}":
                continue  # the team's own version of the same domain stays
            backup = root / ".workspace/local/backups" / f"{datetime.now():%Y%m%d-%H%M%S}-{old.name}"
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(old, backup)
            kept = backup.relative_to(root).as_posix()
        old.unlink()
    rel, block = ws.DOMAIN_RULE.format(domain), ""
    if domain:
        if not (root / rel).exists():
            folder_.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(__file__).parent / "domains" / domain / "rules.md", root / rel)
        block = (f"\n<!-- maestro domain -->\nThis product belongs to the domain **{domain}**. Read [{rel}]({rel}) before you work on "
                 "requirements, data,\ncode, or tests, and keep its rules.\n<!-- /maestro domain -->\n")
    for name in ("AGENTS.md", "CLAUDE.md"):
        doc = root / name
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        plain = BLOCK.sub("\n", text) if BLOCK.search(text) else text
        imports = name == "CLAUDE.md" and re.search(r"(?m)^@AGENTS\.md\s*$", plain)
        new = plain if imports or not block else plain.rstrip("\n") + "\n" + block
        if new != text:
            doc.write_text(new, encoding="utf-8")
    return kept


# ------------------------------------------------------------------ a task, and going on with the work
def new_task(root: Path, words: str) -> str:
    """Work for later or for a teammate: state NEW, and the user's words unchanged (R-010-22)."""
    if not words.strip():
        raise Problem("Bạn chưa viết việc cần làm.")
    if ws.kind(root) != "current":
        raise Problem("Cập nhật dự án trước rồi mới thêm việc được.")
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    with _lock:
        base, day = root / ws.TASKS, datetime.now().strftime("%Y%m%d")
        taken = [int(m.group(1)) for d in base.glob(f"TASK-{day}-*") if (m := re.match(rf"TASK-{day}-(\d+)", d.name))]
        number, name = max(taken, default=0) + 1, slug(words.strip().splitlines()[0], 40) or "viec-moi"
        task = f"TASK-{day}-{number:03d}-{name}"
        (base / task).mkdir(parents=True)
        (base / task / "task-input.md").write_text(words.rstrip() + "\n", encoding="utf-8")
        (base / task / "task.yaml").write_text(
            f'task_id: "{task}"\ntask_number: "{number:03d}"\nslug: "{name}"\nfolder: "{ws.TASKS}/{task}"\nstate: "NEW"\n'
            f'created_at: "{stamp}"\nupdated_at: "{stamp}"\nowner: "coordinator"\n\nsource:\n  type: "text"\n'
            f'  artifact: "{ws.TASKS}/{task}/task-input.md"\n\nhistory:\n  - at: "{stamp}"\n    by: "user"\n    from: null\n'
            '    to: "NEW"\n    note: "Ghi trong app Maestro"\n', encoding="utf-8")
    return task


# ------------------------------------------------------------------ pictures the user pastes or drops into the words
PICTURE = re.compile(r"[0-9a-f]{16}\.(?:png|jpg|webp|gif)")
PICTURE_KINDS = {"image/png": ("png", b"\x89PNG"), "image/jpeg": ("jpg", b"\xff\xd8\xff"), "image/webp": ("webp", b"RIFF"), "image/gif": ("gif", b"GIF8")}
MOST_PICTURES, PICTURE_BYTES = 6, 8_000_000


def keep_picture(data: str) -> dict:
    """A picture, kept in the app's own folder until the words it goes with are sent."""
    m = re.fullmatch(r"data:(image/[a-z]+);base64,([A-Za-z0-9+/=]+)", data or "")
    kind = PICTURE_KINDS.get(m.group(1)) if m else None
    if not kind:
        raise Problem("Chỉ dán được ảnh PNG, JPG, WebP hoặc GIF.")
    try:
        body = base64.b64decode(m.group(2), validate=True)
    except ValueError:
        raise Problem("Không đọc được ảnh này.") from None
    if not body.startswith(kind[1]):
        raise Problem("Không đọc được ảnh này.")
    if len(body) > PICTURE_BYTES:
        raise Problem("Ảnh lớn quá 8 MB. Chụp nhỏ lại rồi dán.")
    folder = HOME / "pictures"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.iterdir():  # what was pasted and never sent
        if old.stat().st_mtime < time.time() - 7 * 86400:
            old.unlink(missing_ok=True)
    name = f"{hashlib.sha256(body).hexdigest()[:16]}.{kind[0]}"
    (folder / name).write_bytes(body)
    return {"id": name, "size": len(body)}


def pictures_ready(ids: list) -> list[str]:
    ids = list(dict.fromkeys(i for i in ids if isinstance(i, str)))
    if len(ids) > MOST_PICTURES:
        raise Problem(f"Mỗi lần gửi tối đa {MOST_PICTURES} ảnh.")
    if any(not PICTURE.fullmatch(i) or not (HOME / "pictures" / i).is_file() for i in ids):
        raise Problem("Không còn ảnh đã dán. Dán lại ảnh rồi gửi.")
    return ids


def attach(root: Path, task: str, ids: list) -> str:
    """The pictures go beside the words in the task's folder, where the agents and the team see them. The lines say where."""
    ids = pictures_ready(ids)
    if not ids:
        return ""
    base = root / ws.TASKS / task / "pictures"
    base.mkdir(parents=True, exist_ok=True)
    for i in ids:
        shutil.copyfile(HOME / "pictures" / i, base / i)
    return "Ảnh kèm theo, mở từng file để xem:\n" + "\n".join(f"- `{ws.TASKS}/{task}/pictures/{i}`" for i in ids)


def picture_of(root: Path, task: str, name: str) -> Path | None:
    path = root / ws.TASKS / task / "pictures" / name
    return path if re.fullmatch(r"TASK-[\w-]+", task) and PICTURE.fullmatch(name) and path.is_file() else None


# ------------------------------------------------------------------ tasks put away: on this computer only, the folders stay
def shelf(root: str) -> set[str]:
    return {t for t in load("shelf.json").get(root, []) if isinstance(t, str)}


def put_away(root: str, task: str, back: bool = False) -> None:
    with _lock:
        all_, mine = load("shelf.json"), shelf(root)
        if back:
            mine.discard(task)
        else:
            mine.add(task)
        all_[root] = sorted(mine)
        store("shelf.json", {k: v for k, v in all_.items() if v})


def prompt_for(root: Path, task: str) -> str:
    if not task:
        return "Tiếp tục việc đang dở: đọc .workspace/local/session-handoff.yaml và task đang mở, nói một dòng đang ở đâu, rồi làm tiếp."
    if not re.fullmatch(r"[\w.-]+", task) or not (root / ws.TASKS / task / "task.yaml").is_file():
        raise Problem("Không có việc này trong thư mục làm việc. Nó có thể nằm ở nhánh khác.")
    return f"Làm task {task}: đọc {ws.TASKS}/{task}/ và làm tiếp từ bước hiện tại."


def command_for(root: Path, tool: str, task: str) -> str:
    if tool not in ("claude", "codex"):
        raise Problem("Chỉ có Claude và Codex.")
    return f"cd {shlex.quote(str(root))} && {tool} {shlex.quote(prompt_for(root, task))}"


def open_terminal(root: Path, tool: str, task: str, start=subprocess.run) -> dict:
    """The user's own Claude Code or Codex, in their own terminal, with their own login. Nothing runs inside the app."""
    return in_terminal(tool, command_for(root, tool, task), start)


def set_up(tool: str, what: str, start=subprocess.run) -> dict:
    """The program's own sign-in, a change of its account, or its official installer, in a Terminal window that the user
    watches and answers.
    The app never sees a password or a token: the program keeps its own login."""
    import agents  # here: actions is read by agents' own tests without it
    if tool not in agents.NAMES or what not in ("sign-in", "switch", "install"):
        raise Problem("App không hiểu việc này.")
    if what == "install":
        command = agents.INSTALL[tool]
    else:
        exe = agents.find(tool)
        if not exe:
            raise Problem(f"Chưa thấy {agents.NAMES[tool]} trên máy này. Cài nó trước.")
        command = shlex.join([exe, *agents.SIGN_IN[tool]])
        if what == "switch":  # out of this account first, so that the sign-in asks which one
            command = f"{shlex.join([exe, *agents.SIGN_OUT[tool]])}; {command}"
    return in_terminal(f"{tool}-{what}", command, start)


def in_terminal(name: str, command: str, start=subprocess.run) -> dict:
    if sys.platform != "darwin":
        return {"opened": False, "command": command}
    script = HOME / "run" / f"{name}.command"
    script.parent.mkdir(parents=True, exist_ok=True)
    shell = os.environ.get("SHELL") or "/bin/zsh"
    script.write_text(f"#!/bin/sh\nclear\nexec {shlex.quote(shell)} -lic {shlex.quote(command)}\n", encoding="utf-8")
    script.chmod(0o700)
    done = start(["open", str(script)], capture_output=True)
    return {"opened": done.returncode == 0, "command": command}


EDITORS = (("code", "VS Code"), ("cursor", "Cursor"), ("zed", "Zed"), ("subl", "Sublime Text"), ("idea", "IntelliJ IDEA"), ("webstorm", "WebStorm"))


def editor() -> tuple[str, str]:
    """(program, name) of the first code editor that the user has on their PATH, ("", "") when none."""
    import agents  # here: actions is read by agents' own tests without it
    for exe, name in EDITORS:
        found = shutil.which(exe, path=agents.user_env()["PATH"])
        if found:
            return found, name
    return "", ""


def show_file(root: Path, file: str, how: str, line: int = 0, start=subprocess.run) -> dict:
    """A file of the project in the user's editor, or in the Finder. Only inside the project."""
    path = (Path(root) / file).resolve() if file else Path(root).resolve()
    if path != Path(root).resolve() and Path(root).resolve() not in path.parents or not path.exists():
        raise Problem("File này không còn trong dự án.")
    if how == "finder":
        cmd = ["open", "-R", str(path)] if sys.platform == "darwin" else ["xdg-open", str(path if path.is_dir() else path.parent)]
        name = "Finder" if sys.platform == "darwin" else "trình quản lý file"
    elif how == "editor":
        exe, name = editor()
        if exe:
            cmd = [exe, "-g", f"{path}:{line}"] if line and Path(exe).name in ("code", "cursor") else [exe, str(path)]
        else:
            cmd, name = (["open", "-t", str(path)] if sys.platform == "darwin" else ["xdg-open", str(path)]), "app mặc định"
    else:
        raise Problem("App không hiểu cách mở này.")
    try:
        done = start(cmd, capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return {"opened": False, "with": name}
    return {"opened": done.returncode == 0, "with": name}


# ------------------------------------------------------------------ the Mac app around the page
DESKTOP = Path(__file__).parent / "desktop"


def window_is_old() -> bool:
    """It tells the engine what it was built from."""
    built = os.environ.get("MAESTRO_SHELL", "")
    if not built or not os.environ.get("MAESTRO_BUNDLE"):
        return False
    now = hashlib.sha256(b"".join((DESKTOP / f).read_bytes() for f in ("main.swift", "icon.svg"))).hexdigest()[:16]
    return now != built


def rebuild() -> dict:
    bundle = os.environ.get("MAESTRO_BUNDLE", "")
    if not bundle.endswith("/Maestro.app"):
        raise Problem("Cửa sổ này không phải app Mac của Maestro.")
    return run([sys.executable, str(DESKTOP / "build.py"), "--to", str(Path(bundle).parent)])
