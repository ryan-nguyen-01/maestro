"""The app's own proof: it runs a command, or opens a page in three sizes, and keeps what it saw.

What an agent says about its own work is not a proof. A command passes when it exits with 0. A page passes when it loads
without an error in its console and without anything that sticks out sideways; how it looks is for the user's eye, so
the pictures are kept.
"""
from __future__ import annotations

import base64
import fcntl
import functools
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlsplit

import agents
import workspace as ws

LIMIT = 600  # seconds for one command
WIDTHS = (360, 768, 1280)
BROWSERS = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser")


def load_guard():
    path = ws.SCRIPTS / "hooks/destructive-guard.py"
    spec = importlib.util.spec_from_file_location("destructive_guard", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = load_guard()


def danger(command: str, root: Path) -> str:
    """Why this command may not be a proof, "" when it may. The rules are those of the guard that watches the agents."""
    return guard.find_reason(command, Path(root), Path(root))


class Stopped(Exception):
    pass


class Proof:
    """One proof at work. stop() ends it, and everything that it started."""

    def __init__(self, root: Path, shots: Path, tell=lambda **news: None):
        self.root, self.shots, self.tell = Path(root), Path(shots), tell
        self.halt = threading.Event()
        self.children: list[subprocess.Popen] = []

    def stop(self) -> None:
        self.halt.set()
        for p in self.children:
            end(p)

    def run(self, name: str, proof: dict) -> dict:
        """{state: pass or fail, secs, out, and: exit for a command, shots and faults for a page}"""
        began = time.monotonic()
        try:
            found = self.command(proof.get("command", "")) if proof.get("kind") == "command" else self.page(name, proof)
        except Stopped:
            found = {"state": "stopped", "out": ""}
        return {**found, "secs": round(time.monotonic() - began, 1)}

    # ---------------------------------------------------------------- a command
    def spawn(self, command: str) -> subprocess.Popen:
        env = {**agents.user_env(), "CI": "1", "NO_COLOR": "1", "FORCE_COLOR": "0"}  # a test runner must not wait for a key
        p = subprocess.Popen(["/bin/sh", "-c", command], cwd=str(self.root), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", bufsize=1, start_new_session=True)
        self.children.append(p)
        if self.halt.is_set():
            end(p)
        return p

    def command(self, command: str) -> dict:
        why = danger(command, self.root)
        if why:
            return {"state": "fail", "exit": None, "out": f"App không chạy lệnh này, vì nó có thể phá dữ liệu ({why}). Hãy đổi lệnh chứng cứ."}
        p = self.spawn(command)
        late = threading.Timer(LIMIT, end, [p])
        late.start()
        lines, said = [], 0.0
        with p.stdout:
            for line in p.stdout:
                lines.append(line)
                del lines[:-600]
                if time.monotonic() - said > 0.3:
                    said = time.monotonic()
                    self.tell(out=agents.tail("".join(lines[-12:]), 1200))
        code = p.wait()
        over = not late.is_alive()
        late.cancel()
        if self.halt.is_set():
            raise Stopped
        out = agents.tail("".join(lines), 6000)
        if over:
            out += f"\nQuá {LIMIT // 60} phút nên app đã dừng lệnh."
        return {"state": "pass" if code == 0 and not over else "fail", "exit": code, "out": out}

    # ---------------------------------------------------------------- a page
    def page(self, name: str, proof: dict) -> dict:
        url, served = str(proof.get("url", "")).strip(), None
        host = urlsplit(url).hostname or "" if re.match(r"https?://", url) else "localhost"
        if host not in ("localhost", "127.0.0.1", "::1") and not host.endswith(".localhost"):
            return {"state": "fail", "out": f"App chỉ mở trang chạy trên máy này, không mở {url}."}
        try:
            if not re.match(r"https?://", url):
                served, url = self.files(url)
            elif not answers(url):
                trouble = self.serve(str(proof.get("serve", "")), url)
                if trouble:
                    return {"state": "fail", "out": trouble}
            chrome = next((b for b in BROWSERS if Path(b).is_file() or not b.startswith("/") and shutil.which(b)), "")  # last: what is wrong with the criterion is told on any machine
            if not chrome:
                return {"state": "fail", "out": "Cần Google Chrome, Edge, Brave hoặc Chromium trên máy để app tự mở trang."}
            with Browser(shutil.which(chrome) or chrome, self) as browser:
                return self.look(browser, url, name)
        except Problem as problem:
            return {"state": "fail", "out": str(problem)}
        finally:
            if served:
                served.shutdown()
                served.server_close()
            for p in self.children:
                end(p)

    def files(self, name: str):
        """A page that is only files: served for this moment, as it would be on the web."""
        path, rest = re.match(r"([^?#]*)(.*)", name, re.S).groups()
        full = (self.root / (path or "index.html")).resolve()
        if full.is_dir():
            full = full / "index.html"
        if self.root.resolve() not in full.parents or not full.is_file():
            raise Problem(f"Không có file {path or 'index.html'} trong dự án.")

        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(self.root)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server, f"http://127.0.0.1:{server.server_address[1]}/{quote(full.relative_to(self.root.resolve()).as_posix())}{rest}"

    def serve(self, command: str, url: str) -> str:
        """The project's own server, when nobody answers there yet. Returns what went wrong."""
        if not command:
            return f"Không có gì trả lời ở {url}, và phiếu không ghi lệnh mở server."
        why = danger(command, self.root)
        if why:
            return f"App không chạy lệnh mở server này ({why})."
        self.tell(out=f"Đang mở server: {command}")
        p = self.spawn(command)
        said: list[str] = []
        threading.Thread(target=lambda: [said.append(x) or said.__delitem__(slice(None, -40)) for x in p.stdout], daemon=True).start()
        for _ in range(240):
            if self.halt.wait(0.25):
                raise Stopped
            if answers(url):
                return ""
            if p.poll() not in (None, 0):
                break
        return f"Server không trả lời ở {url}.\n" + agents.tail("".join(said), 3000)

    def look(self, browser: "Browser", url: str, name: str) -> dict:
        self.shots.mkdir(parents=True, exist_ok=True)
        shots, faults = [], []
        for width in WIDTHS:
            self.tell(out=f"Đang mở {url} ở cỡ {width} px")
            seen = browser.open(url, width)
            file = f"{name}-{width}-{int(time.time())}.png"
            (self.shots / file).write_bytes(seen["picture"])
            shots.append({"width": width, "file": file, "height": seen["height"]})
            faults += [f for f in seen["faults"] if f not in faults]
            if seen["over"] > 1:
                faults.append(f"Ở cỡ {width} px trang tràn ngang {seen['over']} px" + (f": {', '.join(seen['who'])}" if seen["who"] else "") + ".")
        return {"state": "fail" if faults else "pass", "shots": shots, "faults": faults[:12],
                "out": "\n".join(faults[:12]) or f"Mở được ở {', '.join(map(str, WIDTHS))} px, không lỗi console, không tràn ngang."}


class Problem(Exception):
    pass


def end(p: subprocess.Popen) -> None:
    for sign in (signal.SIGTERM, signal.SIGKILL):
        if p.poll() is not None and sign is signal.SIGKILL:
            return
        try:
            os.killpg(p.pid, sign)
        except OSError:
            return
        try:
            p.wait(3)
        except subprocess.TimeoutExpired:
            pass


def answers(url: str) -> bool:
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=2):
            return True
    except urllib.error.HTTPError:
        return True
    except (OSError, ValueError):
        return False


# ------------------------------------------------------------------ a browser, over its own pipe: no extra package, no open port
START = "import os,sys;r,w=map(int,sys.argv[1:3]);os.dup2(r,3);os.dup2(w,4);os.execv(sys.argv[3],sys.argv[3:])"
MEASURE = """(() => { const v = document.documentElement.clientWidth, out = [];
  for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect();
    if (r.width && r.right > v + 1 && out.length < 3 && getComputedStyle(e).position !== 'fixed')
      out.push(e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList[0] ? '.' + e.classList[0] : '')); }
  return { over: Math.max(0, document.documentElement.scrollWidth - v), who: out, charset: document.characterSet,
    height: document.documentElement.scrollHeight }; })()"""


class Browser:
    def __init__(self, exe: str, proof: Proof):
        self.exe, self.proof, self.number = exe, proof, 0
        self.home = Path(os.path.realpath(tempfile.mkdtemp(prefix="maestro-browser-")))

    def __enter__(self) -> "Browser":
        ours, theirs = os.pipe(), os.pipe()  # theirs reads ours[0], and writes theirs[1]
        high = [fcntl.fcntl(fd, fcntl.F_DUPFD, 20) for fd in (ours[0], theirs[1])]
        self.process = subprocess.Popen(
            [sys.executable, "-c", START, *map(str, high), self.exe, "--headless=new", "--remote-debugging-pipe", f"--user-data-dir={self.home}",
             "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-networking",
             "--hide-scrollbars", "--mute-audio", "--use-mock-keychain", "--password-store=basic", "about:blank"],
            pass_fds=high, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.proof.children.append(self.process)
        for fd in (*high, ours[0], theirs[1]):
            os.close(fd)
        self.to, self.back, self.rest = ours[1], os.fdopen(theirs[0], "rb", 0), b""
        self.events: list[dict] = []
        self.late = threading.Timer(90, end, [self.process])
        self.late.start()
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        for domain in ("Page", "Runtime", "Log", "Network"):
            self.call(f"{domain}.enable")
        return self

    def __exit__(self, *_) -> None:
        self.late.cancel()
        end(self.process)
        os.close(self.to)
        self.back.close()
        shutil.rmtree(self.home, ignore_errors=True)

    def read(self) -> dict:
        while b"\0" not in self.rest:
            part = self.back.read(65536)
            if not part:
                if self.proof.halt.is_set():
                    raise Stopped
                raise Problem("Trình duyệt đóng giữa chừng.")
            self.rest += part
        line, self.rest = self.rest.split(b"\0", 1)
        return json.loads(line)

    def call(self, method: str, **params) -> dict:
        self.number += 1
        m = {"id": self.number, "method": method, "params": params, **({"sessionId": self.session} if hasattr(self, "session") else {})}
        try:
            os.write(self.to, json.dumps(m).encode() + b"\0")
        except OSError:
            raise Problem("Trình duyệt đóng giữa chừng.") from None
        while True:
            got = self.read()
            if got.get("id") == self.number:
                if got.get("error"):
                    raise Problem(str(got["error"].get("message")))
                return got.get("result") or {}
            self.events.append(got)

    def open(self, url: str, width: int) -> dict:
        tall = {360: 780, 768: 1024}.get(width, 800)
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=tall, deviceScaleFactor=2 if width < 500 else 1, mobile=width < 500)
        self.events = []
        went = self.call("Page.navigate", url=url)
        if went.get("errorText"):
            raise Problem(f"Không mở được {url}: {went['errorText']}")
        self.settle()
        seen = (self.call("Runtime.evaluate", expression=MEASURE, returnByValue=True).get("result") or {}).get("value") or {}
        height = max(tall, min(int(seen.get("height") or tall), 5000))
        picture = self.call("Page.captureScreenshot", format="png", captureBeyondViewport=True,
                            clip={"x": 0, "y": 0, "width": width, "height": height, "scale": 1})
        faults = self.faults(url)
        if seen.get("charset", "UTF-8") != "UTF-8":
            faults.append("Trang không khai báo bảng mã UTF-8 (<meta charset=\"utf-8\">), nên chữ có dấu sẽ hiện sai.")
        return {"picture": base64.b64decode(picture["data"]), "height": height, "over": int(seen.get("over") or 0), "who": seen.get("who") or [],
                "faults": faults}

    def settle(self) -> None:
        """Until the page has loaded and has been quiet for half a second, or 15 seconds have passed."""
        begun = time.monotonic()
        while time.monotonic() - begun < 15:
            loaded = any(e.get("method") == "Page.loadEventFired" for e in self.events)
            known = len(self.events)
            self.call("Runtime.evaluate", expression="new Promise(r => setTimeout(r, 500))", awaitPromise=True)
            busy = [e for e in self.events[known:] if e.get("method", "").startswith("Network.request")]
            if loaded and not busy:
                return

    def faults(self, url: str) -> list[str]:
        found = []
        for e in self.events:
            p, method = e.get("params") or {}, e.get("method")
            if method == "Runtime.exceptionThrown":
                d = p.get("exceptionDetails") or {}
                found.append("Lỗi JavaScript: " + str((d.get("exception") or {}).get("description") or d.get("text") or "").split("\n")[0][:300])
            elif method == "Runtime.consoleAPICalled" and p.get("type") == "error":
                found.append("Lỗi trong console: " + " ".join(str(a.get("value") or a.get("description") or "") for a in p.get("args") or [])[:300])
            elif method == "Log.entryAdded" and (p.get("entry") or {}).get("level") == "error":
                entry = p["entry"]
                if not str(entry.get("url", "")).endswith("/favicon.ico"):
                    found.append(f"{entry.get('text', '')} {entry.get('url', '')}".strip()[:300])
            elif method == "Network.responseReceived" and p.get("type") == "Document" and (p.get("response") or {}).get("status", 200) >= 400 \
                    and p["response"].get("url", "").split("#")[0] == url.split("#")[0]:
                found.append(f"Trang trả về mã {p['response']['status']}.")
        return list(dict.fromkeys(found))


# ------------------------------------------------------------------ the checks that a project has already
def checks_of(root: Path) -> list[str]:
    """Commands that this project uses to check itself, from the files that every developer would look at."""
    found, package = [], {}
    try:
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    scripts = package.get("scripts") if isinstance(package, dict) and isinstance(package.get("scripts"), dict) else {}
    tool = next((t for f, t in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lock", "bun"), ("bun.lockb", "bun")) if (root / f).is_file()), "npm")
    for names in (("typecheck", "type-check", "check-types"), ("lint",), ("test", "test:unit"), ("build",)):
        name = next((n for n in names if n in scripts and "no test specified" not in str(scripts[n])), "")
        if name:
            found.append(f"{tool} run {name}")
    python = [f for f in ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini") if (root / f).is_file()]
    if any("pytest" in ws.read_text(root / f) for f in python) or (root / "conftest.py").is_file():
        found.append("python3 -m pytest -q")
    elif any((root / "tests").glob("test_*.py")):
        found.append("python3 -m unittest discover -s tests")
    if (root / "go.mod").is_file():
        found.append("go test ./...")
    if (root / "Cargo.toml").is_file():
        found.append("cargo test")
    if not found and re.search(r"(?m)^test:", ws.read_text(root / "Makefile")):
        found.append("make test")
    return found
