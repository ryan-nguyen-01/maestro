"""The app's engine as a web server: for this computer only, and only for the person who started it.

The server can start agents, so a page or a program must show two things before it gets an answer: the key, which is in
a file that only this user can read and comes in as a cookie, and the token of this run, which only our own page knows.
"""
from __future__ import annotations

import errno
import json
import mimetypes
import os
import re
import secrets
import socket
import socketserver
import sys
import threading
import traceback
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import actions
import agents
import flow
import paper
import prove
import records
import workspace as ws

STATIC = Path(__file__).parent / "static"
HERE = "http://localhost:* http://127.0.0.1:*"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; "
       f"frame-src {HERE}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
CLOSED = """<!doctype html><html lang="vi"><meta charset="utf-8"><title>Maestro</title><meta name="viewport" content="width=device-width">
<p>Mở Maestro từ app trên máy, hoặc từ địa chỉ mà lệnh <code>python3 maestro/app</code> in ra.</p></html>"""
PREFS = ("theme", "care", "writer", "models", "mode", "panel", "width", "folded", "quiet", "last", "ports")
desk: flow.Desk = None  # type: ignore[assignment] - made when the server is
programs: dict[str, dict] = {}
menus: dict[str, list] = {}


def known(b: dict) -> Path:
    """Only folders on the user's list are read or changed."""
    path = text(b, "project")
    if path not in actions.projects():
        raise actions.Problem("Dự án này không còn trong danh sách.")
    return Path(path)


def text(b: dict, key: str) -> str:
    return b[key] if isinstance(b.get(key), str) else ""


def items(b: dict, key: str) -> list:
    return b[key] if isinstance(b.get(key), list) else []


def job(b: dict) -> flow.Job:
    return desk.job(known(b), text(b, "task"))


def how(b: dict) -> dict:
    """What the user chose about a run, only what is there."""
    return {k: text(b, k) for k in ("care", "writer", "model", "effort", "mode", "checker") if k in b}


# ------------------------------------------------------------------ reading
def project(path: str) -> dict:
    try:
        p = ws.read_project(Path(path))
    except Exception:  # noqa: BLE001 - one unreadable project must not hide the others
        traceback.print_exc()
        p = {**ws.read_project(Path(path) / ".nothing"), "path": path, "folder": Path(path).name, "name": Path(path).name, "kind": "broken"}
    jobs, away = desk.of(path), actions.shelf(path)
    mine = [n for n in p["needs"] if not (n["task"] in jobs and jobs[n["task"]]["stage"] != "new")]  # the app knows these better
    for t in p["tasks"]:
        j = jobs.get(t["folder"])
        if j and j["stage"] != "new":
            t.update(job=j, phase=j["phase"], needs=j["needs"][0]["why"] if j["needs"] else "")
            mine += [{**n, "task": t["folder"], "act": "task"} for n in j["needs"]]
    for t in p["tasks"] + p["team"]:
        t["away"] = t["folder"] in away
    mine = [n for n in mine if n["task"] not in away]
    p["needs"] = sorted(mine, key=lambda n: ({"permission": 0, "question": 0, "plan": 0}.get(n.get("kind"), 1), n.get("since", 0)))
    return p


def state() -> dict:
    number = desk.bus.number  # before the reading: what happens meanwhile is told again
    with ThreadPoolExecutor(8) as pool:
        return {"projects": list(pool.map(project, actions.projects())), "templates": ws.templates(), "domains": ws.domains(), "maestro": str(ws.MAESTRO),
                "home": str(actions.HOME), "terminal": sys.platform == "darwin", "editor": actions.editor()[1], "programs": programs, "limits": desk.limits, "number": number,
                "prefs": actions.load("prefs.json"), "old": "window" if actions.window_is_old() else "engine" if code_on_disk() != STARTED_WITH else ""}


def code_on_disk() -> list:
    """After a `git pull` the window is new and this process is not. The window can say so."""
    return sorted((f.name, f.stat().st_mtime_ns) for f in Path(__file__).parent.glob("*.py"))


STARTED_WITH = code_on_disk()


def set_prefs(b: dict) -> dict:
    """How the user likes the window. Kept here and not in the browser, so the desktop app and every port show the same."""
    news = {k: b[k] for k in PREFS if k in b}
    if len(json.dumps(news)) > 50_000:
        raise actions.Problem("Tuỳ chọn quá dài.")
    prefs = {**actions.load("prefs.json"), **news}
    actions.store("prefs.json", prefs)
    return prefs


def task(q: dict) -> dict:
    root, name, branch = known(q), text(q, "task"), text(q, "branch")
    found = ws.read_task(root, name, branch)
    if found is None:
        raise actions.Problem("Không đọc được việc này.")
    if not branch:
        j = desk.job(root, name)
        found["job"] = {"sheet": j.shown(), "thread": short(j.thread)}
        if j.sheet["stage"] == "new" and not j.sheet["criteria"]:
            found["criteria"] = records.criteria_of(root, name)
    return found


def short(thread: list[dict]) -> list[dict]:
    """A step or a proof is told twice, at its start and at its end: once is enough for a window that opens later."""
    def key_of(e: dict) -> tuple:
        return e["kind"], e.get("run"), e.get("id")  # another run may count its steps from the start again
    last = {key_of(e): e for e in thread if e["kind"] in ("step", "proof", "say")}
    seen, found = set(), []
    for e in thread:
        key = key_of(e)
        if key not in last:
            found.append(e)
        elif key not in seen:
            seen.add(key)
            found.append({**e, **last[key], "at": e["at"], "to": last[key]["at"]})
    return found


def file(q: dict) -> dict:
    found = ws.read_task_file(known(q), text(q, "task"), text(q, "file"))
    if found is None:
        raise actions.Problem("Không mở được tài liệu này.")
    return {"text": found}


def look_for_programs(again: bool = False) -> dict:
    """Which of the two programs this computer has, and whether each has a login. Asking costs nothing."""
    if again:
        agents.look_again()
    for tool in agents.NAMES:
        found = agents.version(tool)
        programs[tool] = {"name": agents.NAMES[tool], "version": found, **(agents.account(tool) if found else {"signed": None, "who": ""}),
                          "install": agents.INSTALL[tool], "guide": agents.GUIDE[tool]}
    if programs["codex"]["version"] and programs["codex"]["signed"] is not False:
        windows = agents.codex_limits()
        if windows:
            desk.set_limits("codex", windows)
    desk.bus.put(programs=programs)
    return {"programs": programs}


def set_up(tool: str, what: str) -> dict:
    """A sign-out is for the whole computer: a run of that program that is going on now would lose its login midway."""
    busy = [j.sheet["title"] for j in list(desk.jobs.values()) if j.run and j.sheet["runs"] and j.sheet["runs"][-1]["tool"] == tool]
    if what == "switch" and busy:
        raise actions.Problem(f"{agents.NAMES.get(tool, tool)} đang làm việc “{busy[0]}”. Dừng nó, hoặc đợi xong, rồi đổi tài khoản.")
    return actions.set_up(tool, what)


def put_away(b: dict) -> dict:
    """Out of the lists on this computer. The folder of the task, its code and its records stay, and the team still sees them."""
    root, task, back = known(b), text(b, "task"), b.get("back") is True
    if not back:
        j = desk.job(root, task)
        if j.sheet["stage"] == "queued":
            j.stop("Bạn đã cất việc này.")
        elif j.sheet["stage"] in flow.LIVE:
            raise actions.Problem("Việc này đang chạy. Dừng nó trước, rồi cất.")
    actions.put_away(str(root), task, back)
    desk.bus.put(changed=str(root))
    return {"away": not back}


def models(q: dict) -> dict:
    tool = text(q, "tool")
    if tool not in agents.NAMES:
        raise actions.Problem("Chỉ có Claude và Codex.")
    if not menus.get(tool):
        menus[tool] = agents.models(tool, Path.home())
    return {"models": menus[tool]}


GET = {
    "/api/state": lambda q: state(),
    "/api/task": task,
    "/api/code": lambda q: job(q).code(),
    "/api/patch": lambda q: {"patch": job(q).patch(text(q, "file"))},
    "/api/file": file,
    "/api/browse": lambda q: actions.browse(text(q, "path")),
    "/api/checks": lambda q: {"checks": prove.checks_of(known(q))},
    "/api/models": models,
    "/api/commit": lambda q: job(q).to_commit(),
    "/api/report": lambda q: {"text": job(q).report()},
    "/api/paper": lambda q: {"name": f"bien-ban-{text(q, 'task')}.html", "html": paper.page(job(q), ws.read_project(known(q))["name"])},
}

# ------------------------------------------------------------------ changing, each only after a click
POST = {
    "/api/add": lambda b: {"path": str(actions.add(text(b, "path")))},
    "/api/forget": lambda b: actions.forget(text(b, "project")),
    "/api/create": lambda b: {"path": str(actions.create(text(b, "name"), text(b, "parent"), text(b, "template"), text(b, "domain"), b.get("git") is not False))},
    "/api/install": lambda b: actions.install(text(b, "path"), text(b, "template"), text(b, "domain"), b.get("dry") is not False),
    "/api/update": lambda b: actions.update(known(b), text(b, "to"), b.get("dry") is not False),
    "/api/domain": lambda b: {"kept": actions.set_domain(known(b), text(b, "domain"))},
    "/api/command": lambda b: {"command": actions.command_for(known(b), text(b, "tool"), text(b, "task"))},
    "/api/prefs": set_prefs,
    "/api/rebuild": lambda b: actions.rebuild(),
    "/api/show": lambda b: actions.show_file(known(b), text(b, "file"), text(b, "how"), int(b.get("line") or 0) if str(b.get("line") or "0").isdigit() else 0),
    "/api/terminal": lambda b: actions.open_terminal(known(b), text(b, "tool"), text(b, "task")),
    "/api/set-up": lambda b: set_up(text(b, "tool"), text(b, "what")),
    "/api/programs": lambda b: look_for_programs(again=True),
    "/api/picture": lambda b: actions.keep_picture(text(b, "data")),
    "/api/away": put_away,
    "/api/throw-away": lambda b: desk.throw_away(known(b), text(b, "task")),
    "/api/give": lambda b: {"task": desk.give(known(b), text(b, "words"), b.get("start") is not False, pictures=items(b, "pictures"), **how(b),
                                              **({"checks": [str(c) for c in items(b, "checks")]} if b.get("start") is not False and "checks" in b else {}))},
    "/api/begin": lambda b: job(b).begin(**how(b)),
    "/api/agree": lambda b: job(b).agree(items(b, "criteria"), b["answers"] if isinstance(b.get("answers"), dict) else {}, **how(b)),
    "/api/say": lambda b: job(b).say(text(b, "text"), items(b, "comments"), items(b, "pictures")),
    "/api/answer": lambda b: job(b).answer(text(b, "ask"), text(b, "how"), text(b, "note"), b["answers"] if isinstance(b.get("answers"), dict) else {}),
    "/api/stop": lambda b: job(b).stop(),
    "/api/go-on": lambda b: job(b).go_on(),
    "/api/choose": lambda b: job(b).choose(**how(b)),
    "/api/prove": lambda b: job(b).prove_now([str(x) for x in items(b, "only")]),
    "/api/check": lambda b: job(b).check_now(text(b, "tool")),
    "/api/eye": lambda b: job(b).eye(text(b, "criterion"), b.get("ok") is True, text(b, "note")),
    "/api/doubt": lambda b: job(b).doubt(items(b, "ids"), text(b, "act"), text(b, "note")),
    "/api/accept": lambda b: job(b).accept(b.get("anyway") is True),
    "/api/commit": lambda b: {"commit": job(b).commit(text(b, "message"), items(b, "files"))},
    "/api/go-back": lambda b: {"files": job(b).go_back(b.get("again") is True)},
}


# ------------------------------------------------------------------ the door
def the_key() -> str:
    """The same for every start, so a bookmark keeps working. Only this user can read it."""
    path = actions.HOME / "key"
    try:
        key = path.read_text(encoding="ascii").strip()
        if len(key) >= 32:
            return key
    except OSError:
        pass
    actions.HOME.mkdir(parents=True, exist_ok=True)
    key = secrets.token_urlsafe(32)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(key)
    return key


def running() -> str:
    """The address of an engine of this user that runs already, "" when there is none. Two would write the same tasks."""
    port = actions.load("engine.json").get("port")
    try:
        ask = urllib.request.Request(f"http://127.0.0.1:{int(port)}/api/ping", headers={"Cookie": f"maestro_{port}={the_key()}"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=2) as r:
            return address(port) if json.load(r).get("maestro") else ""
    except (OSError, ValueError, TypeError):
        return ""


def address(port: int) -> str:
    """By name, not by number: a project's own page at http://localhost:3000 keeps its login when it is tried out in our window."""
    return f"http://localhost:{port}/?key={the_key()}"


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version = "Maestro", "", "HTTP/1.1"

    def log_message(self, *args) -> None:
        pass

    def head(self, code: int, kind: str, size: int | None, **more: str) -> None:
        self.send_response(code)
        for name, value in {"Content-Type": kind, **({"Content-Length": str(size)} if size is not None else {"Connection": "close"}), "Cache-Control": "no-store",
                            "Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                            "Cross-Origin-Resource-Policy": "same-origin", **more}.items():
            self.send_header(name, value)
        self.end_headers()

    def send(self, code: int, body: bytes, kind: str, **more: str) -> None:
        self.head(code, kind, len(body), **more)
        if self.command != "HEAD":
            self.wfile.write(body)

    def json(self, code: int, data) -> None:
        self.send(code, json.dumps(data or {}, ensure_ascii=False).encode("utf-8", "replace"), "application/json; charset=utf-8")

    @property
    def port(self) -> int:
        return self.server.server_address[1]

    def local(self) -> bool:
        """A web page elsewhere can send requests to this port, or point a name of its own at it. Neither gets an answer."""
        if self.headers.get("Host") in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"):
            return True
        self.json(403, {"error": "Chỉ dùng được trên máy này."})
        return False

    def has_key(self) -> bool:
        try:
            given = SimpleCookie(self.headers.get("Cookie") or "").get(f"maestro_{self.port}")
        except CookieError:
            given = None
        return bool(given) and secrets.compare_digest(given.value.encode(), self.server.key.encode())

    def answer(self, table: dict, path: str, data: dict) -> None:
        if not self.has_key() or not secrets.compare_digest((self.headers.get("X-Maestro") or "").encode(), self.server.token.encode()):
            return self.json(403, {"error": "Phiên này đã cũ. Hãy tải lại trang."})
        if path not in table:
            return self.json(404, {"error": "Không có địa chỉ này."})
        try:
            self.json(200, table[path](data))
        except actions.Problem as problem:
            self.json(400, {"error": str(problem)})
        except flow.Lost as lost:
            self.json(400, {"error": f"Không chụp lại được thư mục: {lost}"})
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            self.json(500, {"error": "App gặp lỗi. Chi tiết có trong nhật ký của app."})

    def do_GET(self) -> None:
        if not self.local():
            return None
        url = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/" and "key" in q:
            if not secrets.compare_digest(q["key"].encode(), self.server.key.encode()):
                return self.send(403, CLOSED.encode(), "text/html; charset=utf-8")
            return self.send(303, b"", "text/plain", Location="/", **{
                "Set-Cookie": f"maestro_{self.port}={self.server.key}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"})
        if not self.has_key():
            return self.json(403, {"error": "Phiên này đã cũ. Hãy tải lại trang."}) if url.path.startswith("/api/") else \
                self.send(403, CLOSED.encode(), "text/html; charset=utf-8")
        if url.path == "/api/ping":
            return self.json(200, {"maestro": str(ws.MAESTRO)})
        if url.path == "/api/events":
            return self.stream(q.get("after", ""))
        if url.path.startswith("/api/"):
            return self.answer(GET, url.path, q)
        if url.path.startswith("/shot/"):
            return self.shot(q)
        if url.path.startswith("/picture/"):
            return self.picture(q)
        return self.static(url.path)

    do_HEAD = do_GET

    def static(self, path: str) -> None:
        path = (STATIC / (path.lstrip("/") or "index.html")).resolve()
        if STATIC not in path.parents or not path.is_file():
            return self.json(404, {"error": "Không có trang này."})
        body = path.read_bytes()
        if path.name == "index.html":
            body = body.replace(b"{{token}}", self.server.token.encode())
        kind = {".woff2": "font/woff2", ".js": "text/javascript", ".webmanifest": "application/manifest+json"}.get(path.suffix) \
            or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send(200, body, f"{kind}; charset=utf-8" if kind.startswith("text") else kind)
        return None

    def shot(self, q: dict) -> None:
        """A picture that the app took as evidence."""
        name = q.get("file", "")
        try:
            path = job(q).dir / "shots" / name
        except actions.Problem:
            path = None
        if not path or not re.fullmatch(r"[\w-]+\.png", name) or not path.is_file():
            return self.json(404, {"error": "Không còn ảnh này."})
        return self.send(200, path.read_bytes(), "image/png")

    def picture(self, q: dict) -> None:
        """A picture that the user gave with their words."""
        try:
            path = actions.picture_of(known(q), q.get("task", ""), q.get("file", ""))
        except actions.Problem:
            path = None
        if not path:
            return self.json(404, {"error": "Không còn ảnh này."})
        return self.send(200, path.read_bytes(), {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}[path.suffix[1:]])

    def stream(self, after: str) -> None:
        """What happens from now on: one JSON line at a time, for as long as the window is open."""
        if not secrets.compare_digest((self.headers.get("X-Maestro") or "").encode(), self.server.token.encode()):
            return self.json(403, {"error": "Phiên này đã cũ. Hãy tải lại trang."})
        number = int(after) if after.isdigit() else desk.bus.number
        self.close_connection = True
        self.head(200, "application/x-ndjson; charset=utf-8", None)
        try:
            while True:
                number, news = desk.bus.after(number, 15)
                self.wfile.write((json.dumps({"n": number, "items": news}, ensure_ascii=False) + "\n").encode("utf-8", "replace"))
                self.wfile.flush()
        except OSError:  # the window is gone
            return None

    def do_POST(self) -> None:
        if not self.local():
            return None
        try:
            size, most = int(self.headers.get("Content-Length") or 0), 12_000_000 if urlsplit(self.path).path == "/api/picture" else 1_000_000
            if size > most:
                self.close_connection = True
                return self.json(413, {"error": "Gửi một lần quá nhiều. Ảnh tối đa 8 MB, lời nhắn tối đa 1 MB."})
            data = json.loads(self.rfile.read(size)) if size > 0 else {}
        except (ValueError, RecursionError):
            data = None
        if not isinstance(data, dict):
            self.close_connection = True
            return self.json(400, {"error": "Yêu cầu không đọc được."})
        return self.answer(POST, urlsplit(self.path).path, data)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    twin: "Server | None" = None

    def server_bind(self) -> None:  # without the look-up of this computer's name, which can take seconds
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exc_info()[1], ConnectionError):  # a window that went away is no news
            super().handle_error(request, client_address)

    def server_close(self) -> None:
        if self.twin:
            self.twin.shutdown()
            self.twin.server_close()
        super().server_close()


class Server6(Server):
    address_family = socket.AF_INET6


def make(port: int) -> Server:
    """`localhost` has two addresses, and a browser may take either. Both have to be ours, so that nobody else gets the key."""
    global desk
    for _ in range(1 if port else 20):
        server = Server(("127.0.0.1", port), Handler)
        try:
            server.twin = Server6(("::1", server.server_address[1]), Handler)
            break
        except OSError as e:
            if e.errno != errno.EADDRINUSE:  # a computer without IPv6
                break
            server.server_close()
    else:
        raise OSError(errno.EADDRINUSE, "port in use")
    for s in filter(None, (server, server.twin)):
        s.token, s.key = getattr(server, "token", None) or secrets.token_urlsafe(24), the_key()
    if server.twin:
        threading.Thread(target=server.twin.serve_forever, daemon=True).start()
    desk = flow.Desk()
    threading.Thread(target=look_for_programs, daemon=True).start()
    return server
