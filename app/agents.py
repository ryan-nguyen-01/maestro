"""Claude Code and Codex as one kind of run.

A run is one turn of the user's own program, with the user's own login. Both programs speak JSON lines on stdin and
stdout; this module turns what they say into one short list of events, so the rest of the app never has to know which of
the two is at work:

  begin  session, model                      end      ok, why (done, stopped, limit, login, lost, model, error), text, data, usage
  say    id, text (part=True: more follows)  step     id, verb, target, state (run, ok, fail, no), note, out, added, removed
  think                                      ask      id, what (permission, question, plan), and what it is about
  todo   items [{text, state}]               settled  id, how (yes, stay, no, gone)
  limits windows [{name, used, resets}]      warn     text
"""
from __future__ import annotations

import collections
import difflib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

NAMES = {"claude": "Claude", "codex": "Codex"}
OUT = 4000  # characters of a command's output that are worth showing
KEEP = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")
_env: dict | None = None
_env_lock = threading.Lock()


# ------------------------------------------------------------------ the user's own terminal
def user_env() -> dict:
    """What a command sees in the user's terminal. An app that is opened from the Finder starts with next to nothing, not even
    the PATH to node, claude, or codex, so the user's login shell is asked once what it has."""
    global _env
    with _env_lock:
        if _env is None:
            env = {k: v for k, v in os.environ.items() if not k.startswith("MAESTRO_")}
            if env.get("CLAUDECODE"):  # opened from inside Claude Code: that session must not leak into ours
                env = {k: v for k, v in env.items() if not k.startswith("CLAUDE") or k in KEEP}
            theirs = ask_shell(env)
            own, shell = (e.get("PATH", "").split(os.pathsep) for e in (env, theirs))
            if os.environ.get("MAESTRO_DESKTOP"):
                env.update({k: v for k, v in theirs.items() if k not in ("_", "PWD", "OLDPWD", "SHLVL")})
                env.setdefault("LANG", "en_US.UTF-8")  # as the Terminal does
                own, shell = shell, own
            usual = [str(Path.home() / ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"]
            env["PATH"] = os.pathsep.join(dict.fromkeys(p for p in own + shell + usual if p))
            _env = env
        return _env


def look_again() -> None:
    """After the user installed a program, the next command asks their shell again, for the new PATH."""
    global _env
    with _env_lock:
        _env = None


def ask_shell(env: dict) -> dict:
    """The environment of the user's login shell, {} when it does not say."""
    say = f"printf '\\n<<'; {shlex.quote(sys.executable)} -I -c 'import json, os; print(json.dumps(dict(os.environ)), end=\"\")'; printf '>>\\n'"
    try:
        out = subprocess.run([env.get("SHELL") or "/bin/sh", "-ilc", say], env=env, text=True, errors="replace", stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=12, start_new_session=True).stdout
        return json.loads(re.findall(r"(?m)^<<(\{.*\})>>$", out)[-1])
    except (OSError, subprocess.TimeoutExpired, IndexError, ValueError):
        return {}


def find(tool: str) -> str:
    return shutil.which(tool, path=user_env()["PATH"]) or ""


def version(tool: str) -> str:
    """"" when the program is not there."""
    exe = find(tool)
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, "--version"], env=user_env(), capture_output=True, text=True, errors="replace",
                             stdin=subprocess.DEVNULL, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return "?"
    found = re.search(r"\d+\.\d+[\w.\-]*", out)
    return found.group(0) if found else "?"


PICTURES = re.compile(r"`(\.workspace/work/tasks/TASK-[\w-]+/pictures/[0-9a-f]{16}\.(?:png|jpg|webp|gif))`")  # as actions.attach names them
LOGIN = re.compile(r"not logged in|please run /login|run `?(claude|codex) login|invalid api key|authentication_error|"
                   r"oauth token (has )?expired|401 unauthorized|login required", re.I)
SIGN_IN = {"claude": ["auth", "login"], "codex": ["login"]}
SIGN_OUT = {"claude": ["auth", "logout"], "codex": ["logout"]}
PLANS = {"pro": "gói Pro", "max": "gói Max", "team": "gói Team", "enterprise": "gói Enterprise", "free": "gói Free"}
INSTALL = {"claude": "curl -fsSL https://claude.ai/install.sh | bash", "codex": "curl -fsSL https://chatgpt.com/codex/install.sh | sh"}
GUIDE = {"claude": "https://code.claude.com/docs/en/setup", "codex": "https://learn.chatgpt.com/docs/codex/cli"}


def account(tool: str) -> dict:
    """Whether the program has a login on this computer, and which one, by its own status command: it asks no server and
    costs nothing. signed is None when it cannot tell, as with an older version that has no such command. This stays on
    this computer: the page that shows it is the user's own."""
    exe = find(tool)
    if not exe:
        return {"signed": None, "who": ""}
    ask = {"claude": [exe, "auth", "status", "--json"], "codex": [exe, "login", "status"]}[tool]
    try:
        done = subprocess.run(ask, env=user_env(), capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return {"signed": None, "who": ""}
    if tool == "claude":
        try:
            d = json.loads(done.stdout)
        except ValueError:
            return {"signed": None, "who": ""}
        if not isinstance(d, dict) or d.get("loggedIn") is not True:
            return {"signed": False if isinstance(d, dict) else None, "who": ""}
        how = "khoá API" if d.get("authMethod") in ("apiKey", "api_key") else PLANS.get(str(d.get("subscriptionType") or ""), "")
        return {"signed": True, "who": ", ".join(x for x in (str(d.get("email") or ""), how) if x)}
    said = (done.stdout + done.stderr).strip()
    if "not logged in" in said.lower():
        return {"signed": False, "who": ""}
    found = re.search(r"logged in using (.+)", said, re.I)
    if done.returncode != 0 or not found:
        return {"signed": None, "who": ""}
    how = found.group(1).strip().rstrip(".")
    return {"signed": True, "who": "khoá API" if "api key" in how.lower() else f"tài khoản {how}"}


def tail(text, most: int = OUT) -> str:
    text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", str(text or "")).strip("\n")
    return text if len(text) <= most else "…" + text[-most:]


def count(diff: str) -> tuple[int, int]:
    lines = diff.splitlines()
    return (sum(1 for x in lines if x.startswith("+") and not x.startswith("+++")),
            sum(1 for x in lines if x.startswith("-") and not x.startswith("---")))


def change(was: str, now: str, most: int = 60_000) -> str:
    """What would change, as a patch with three lines around each place: the user has to see it before they allow it."""
    lines = list(difflib.unified_diff(was.splitlines(), now.splitlines(), lineterm=""))[2:]
    patch = "\n".join(lines)
    return patch if len(patch) <= most else patch[:patch.rfind("\n", 0, most)] + "\n@@ -0,0 +0,0 @@ còn nữa, dài quá nên không hiện hết ở đây"


# ------------------------------------------------------------------ what both have in common
class Run:
    """One turn. `emit` gets the events, from a thread of the run; the event `end` comes exactly once, and last."""
    tool = ""

    def __init__(self, root: Path, emit, *, model: str = "", effort: str = "", mode: str = "edits", session: str = "",
                 schema: dict | None = None, guide: str = "", look_only: bool = False):
        self.root, self.emit = Path(root), emit
        self.model, self.effort, self.mode = model, effort, mode
        self.session, self.schema, self.guide, self.look_only = session, schema, guide, look_only
        self.asks: dict[str, dict] = {}
        self.steps: dict[str, dict] = {}
        self.process = None
        self.readers: list[threading.Thread] = []
        self.stopping = False
        self.ended = threading.Event()
        self.errors: collections.deque = collections.deque(maxlen=30)
        self._lock = threading.RLock()

    # -------- to be filled in per program
    def command(self) -> list[str]:
        raise NotImplementedError

    def hello(self, text: str) -> None:
        raise NotImplementedError

    def hear(self, m: dict) -> None:
        raise NotImplementedError

    def interrupt(self) -> None:
        raise NotImplementedError

    def reply(self, ask: dict, how: str, note: str, answers: dict) -> None:
        raise NotImplementedError

    # -------- the process
    def start(self, text: str) -> None:
        try:
            exe = find(self.tool)
            if not exe:
                raise FileNotFoundError
            self.process = subprocess.Popen([exe, *self.command()], cwd=str(self.root), env=user_env(), stdin=subprocess.PIPE,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                                            bufsize=1, start_new_session=True)
        except OSError:
            self.finish(False, "error", f"Không mở được {NAMES[self.tool]}. Kiểm tra xem lệnh `{self.tool}` có chạy trong terminal không.")
            return
        self.readers = [threading.Thread(target=t, daemon=True) for t in (self._errors, self._read)]
        for reader in self.readers:
            reader.start()
        self.hello(text)

    def send(self, m: dict) -> bool:
        with self._lock:
            try:
                self.process.stdin.write(json.dumps(m, ensure_ascii=False) + "\n")
                self.process.stdin.flush()
                return True
            except (OSError, ValueError, AttributeError):  # it has gone; the reader reports that
                return False

    def _errors(self) -> None:
        for line in self.process.stderr:
            self.errors.append(line.rstrip())

    def _read(self) -> None:
        for line in self.process.stdout:
            if not line.startswith("{"):
                continue
            try:
                self.hear(json.loads(line))
            except Exception:  # noqa: BLE001 - one message that nobody expected must not end the run
                traceback.print_exc()
        code = self.process.wait()
        why = [x for x in self.errors if x.strip()][-6:]
        self.finish(False, "error", "\n".join(why) or f"{NAMES[self.tool]} dừng giữa chừng (mã thoát {code}).")

    def finish(self, ok: bool, why: str, text: str = "", data=None, usage: dict | None = None) -> None:
        with self._lock:
            if self.ended.is_set():
                return
            self.ended.set()
        for ask in list(self.asks):
            self.settle(ask, "gone")
        for step in [s for s in self.steps.values() if s["state"] == "run"]:
            self.step(step["id"], state="no" if self.stopping else "fail")
        if self.stopping and not ok:
            why, text = "stopped", ""
        elif not ok and why == "error" and LOGIN.search(text or ""):
            why = "login"
        try:
            self.process.stdin.close()
        except (OSError, ValueError, AttributeError):
            pass
        threading.Thread(target=self._gone, daemon=True).start()
        self.emit({"kind": "end", "ok": ok, "why": why, "text": text, "data": data, "usage": usage or {}})

    def _gone(self) -> None:
        """The program gets a moment to save its session, then it has to go, with everything that it started."""
        if not self.process:
            return
        for wait, sign in ((8, signal.SIGTERM), (4, signal.SIGKILL), (4, None)):
            try:
                self.process.wait(wait)
                break
            except subprocess.TimeoutExpired:
                if sign:
                    try:
                        os.killpg(self.process.pid, sign)
                    except OSError:
                        break
        for reader in self.readers:  # both end with the program; then the pipes can be closed
            reader.join(4)
        for pipe in (self.process.stdout, self.process.stderr):
            try:
                pipe.close()
            except (OSError, ValueError):
                pass

    def stop(self) -> None:
        if self.ended.is_set() or self.stopping:
            return
        self.stopping = True
        self.interrupt()
        threading.Thread(target=lambda: self.ended.wait(6) or self.finish(False, "stopped"), daemon=True).start()

    # -------- words for both
    def step(self, key: str, **news) -> None:
        step = self.steps.setdefault(key, {"kind": "step", "id": key, "verb": "tool", "target": "", "state": "run"})
        step.update(news)
        self.emit(dict(step))

    def ask(self, key: str, **about) -> None:
        self.asks[key] = {"kind": "ask", "id": key, **about}
        self.emit({k: v for k, v in self.asks[key].items() if not k.startswith("_")})

    def settle(self, key: str, how: str) -> None:
        if self.asks.pop(key, None):
            self.emit({"kind": "settled", "id": key, "how": how})

    def answer(self, key: str, how: str, note: str = "", answers: dict | None = None) -> bool:
        """how: yes, stay (yes, and the same for the rest of this run), or no. False when nobody waits for it any more."""
        with self._lock:
            ask = self.asks.get(key)
            if not ask or ask.get("_answered"):
                return False
            ask["_answered"] = True
        self.reply(ask, how, note.strip(), answers or {})
        self.settle(key, how)
        return True

    def path(self, text: str) -> str:
        """Short, when the file is in the project."""
        for base in {str(self.root), os.path.realpath(self.root)}:
            if text.startswith(base + os.sep):
                return text[len(base) + 1:]
        return text


# ------------------------------------------------------------------ Claude Code
CLAUDE_VERBS = {"Read": "read", "Grep": "search", "Glob": "search", "LSP": "search", "Edit": "edit", "MultiEdit": "edit", "Write": "edit",
                "NotebookEdit": "edit", "Bash": "run", "BashOutput": "run", "WebFetch": "web", "WebSearch": "web", "Task": "agent",
                "Agent": "agent", "Skill": "skill"}
QUIET = ("AskUserQuestion", "TodoWrite", "StructuredOutput", "ToolSearch", "ExitPlanMode", "EnterPlanMode")


class Claude(Run):
    tool = "claude"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.sent = self.heard = 0
        self.begun = False
        self.message, self.block, self.parts, self.flushed = "", "", "", 0.0
        self.denied: set[str] = set()
        self.limit: dict = {}

    def command(self) -> list[str]:
        cmd = ["-p", "--output-format", "stream-json", "--input-format", "stream-json", "--verbose", "--include-partial-messages",
               "--replay-user-messages", "--permission-prompt-tool", "stdio"]
        if self.look_only:
            cmd += ["--tools", "Read,Grep,Glob", "--strict-mcp-config", "--permission-mode", "dontAsk"]
        else:
            cmd += ["--permission-mode", {"ask": "manual", "auto": "auto"}.get(self.mode, "acceptEdits")]
        for flag, value in (("--resume", self.session), ("--model", self.model), ("--effort", self.effort),
                            ("--append-system-prompt", self.guide), ("--json-schema", self.schema and json.dumps(self.schema))):
            if value:
                cmd += [flag, value]
        return cmd

    def hello(self, text: str) -> None:
        self.control("initialize", hooks=None)
        self.say(text)

    def control(self, subtype: str, **more) -> None:
        self.send({"type": "control_request", "request_id": f"maestro-{time.monotonic_ns()}", "request": {"subtype": subtype, **more}})

    def say(self, text: str) -> bool:
        """Also in the middle of a turn: Claude reads it before its next step."""
        self.sent += 1
        return self.send({"type": "user", "message": {"role": "user", "content": text}, "parent_tool_use_id": None, "session_id": "default"})

    def interrupt(self) -> None:
        self.control("interrupt")

    def hear(self, m: dict) -> None:
        kind, sub = m.get("type"), m.get("subtype")
        if kind == "system" and sub == "init":
            if not self.begun:  # it comes again with each message
                self.begun, self.session = True, m.get("session_id") or self.session
                self.emit({"kind": "begin", "session": self.session, "model": m.get("model", "")})
        elif kind == "system" and sub == "api_retry":
            self.emit({"kind": "warn", "text": "Máy chủ của Claude đang bận, đang thử lại."})
        elif kind == "control_request":
            self.asked(str(m.get("request_id")), m.get("request") or {})
        elif kind == "control_cancel_request":
            self.settle(str(m.get("request_id")), "gone")
        elif kind == "stream_event" and not m.get("parent_tool_use_id"):
            self.stream(m.get("event") or {})
        elif kind == "assistant":
            self.wrote(m)
        elif kind == "user":
            self.returned(m)
        elif kind == "rate_limit_event":
            self.limits(m.get("rate_limit_info") or {})
        elif kind == "result":
            self.result(m)

    def stream(self, e: dict) -> None:
        kind = e.get("type")
        if kind == "message_start":
            self.message = (e.get("message") or {}).get("id", "")
        elif kind == "content_block_start":
            block = (e.get("content_block") or {}).get("type")
            self.block, self.parts = f"{self.message}:{e.get('index')}", ""
            if block == "thinking":
                self.emit({"kind": "think"})
        elif kind == "content_block_delta" and (e.get("delta") or {}).get("type") == "text_delta":
            self.parts += e["delta"].get("text", "")
            if time.monotonic() - self.flushed > 0.06:  # the eye does not need each token
                self.flushed = time.monotonic()
                self.emit({"kind": "say", "id": self.block, "text": self.parts, "part": True})

    def wrote(self, m: dict) -> None:
        inside = m.get("parent_tool_use_id") or ""
        for b in (m.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and b.get("text", "").strip() and not inside:
                self.emit({"kind": "say", "id": self.block or (m.get("message") or {}).get("id", ""), "text": b["text"]})
            elif b.get("type") == "tool_use":
                name, given = b.get("name", ""), b.get("input") or {}
                if name == "TodoWrite" and not inside:
                    self.emit({"kind": "todo", "items": [
                        {"text": str(t.get("content", "")), "state": {"completed": "ok", "in_progress": "run"}.get(t.get("status"), "wait")}
                        for t in given.get("todos") or [] if isinstance(t, dict)]})
                if name not in QUIET:
                    self.step(b.get("id", ""), **self.about(name, given), **({"inside": inside} if inside else {}))

    def about(self, name: str, given: dict) -> dict:
        """A tool call in the words of the log: a verb, what it is done to, and why."""
        verb = CLAUDE_VERBS.get(name, "tool")
        target = next((str(given[k]) for k in ("file_path", "notebook_path", "command", "pattern", "url", "query", "skill", "description")
                       if given.get(k)), "")
        if verb in ("read", "edit"):
            target = self.path(target)
        if verb == "tool":
            target = " ".join(x for x in (name.replace("mcp__", "").replace("__", ": "), target) if x)
        return {"verb": verb, "target": target[:OUT], "note": str(given.get("description") or "")[:300] if verb == "run" else ""}

    def returned(self, m: dict) -> None:
        if m.get("isReplay"):
            self.heard += 1
            return
        content = (m.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict) or b.get("type") != "tool_result" or b.get("tool_use_id") not in self.steps:
                continue
            key, more = b["tool_use_id"], m.get("tool_use_result")
            text = b.get("content")
            if isinstance(text, list):
                text = "\n".join(str(x.get("text", "")) for x in text if isinstance(x, dict))
            news = {"state": "no" if key in self.denied else "fail" if b.get("is_error") else "ok"}
            step = self.steps[key]
            if step["verb"] == "edit" and isinstance(more, dict) and news["state"] == "ok":
                lines = [x for part in more.get("structuredPatch") or [] for x in part.get("lines", [])]
                made = more.get("type") == "create" and str(more.get("content") or "")
                news["added"], news["removed"] = (len(made.splitlines()), 0) if made else count("\n".join(lines))
            elif step["verb"] in ("run", "tool", "agent", "web") or news["state"] == "fail":
                news["out"] = tail(text)
            self.step(key, **news)

    def asked(self, key: str, r: dict) -> None:
        if r.get("subtype") != "can_use_tool":
            self.send({"type": "control_response", "response": {"subtype": "error", "request_id": key, "error": "not supported by Maestro"}})
            return
        name, given = r.get("tool_name", ""), r.get("input") or {}
        hidden = {"_input": given, "_tool": r.get("tool_use_id", ""), "_more": r.get("permission_suggestions") or []}
        if name == "AskUserQuestion":
            self.ask(key, what="question", **hidden, questions=[
                {"id": str(q.get("question", "")), "question": str(q.get("question", "")), "header": str(q.get("header", "")),
                 "many": bool(q.get("multiSelect")), "options": [{"label": str(o.get("label", "")), "about": str(o.get("description", ""))}
                                                                 for o in q.get("options") or [] if isinstance(o, dict)]}
                for q in given.get("questions") or [] if isinstance(q, dict)])
        elif name == "ExitPlanMode":
            self.ask(key, what="plan", text=str(given.get("plan", "")), **hidden)
        else:
            about = self.about(name, given)
            if about["verb"] == "edit":
                about["files"] = [{"path": about["target"], "diff": self.wants(given)}]
            self.ask(key, what="permission", **about, why=str(r.get("decision_reason") or ""), stay=bool(hidden["_more"]), **hidden)

    def wants(self, given: dict) -> str:
        """The patch of an edit that waits for the user's yes."""
        try:
            was = (self.root / str(given.get("file_path") or "")).read_text(encoding="utf-8", errors="replace")
        except OSError:  # a new file, or a notebook
            was = ""
        now = given.get("content")
        if now is None:
            now = was
            for e in given.get("edits") or [given]:
                old, new = str(e.get("old_string") or ""), str(e.get("new_string") or e.get("new_source") or "")
                if not old or old not in now:  # not where it is expected: then only the piece itself can be shown
                    return change(old, new)
                now = now.replace(old, new, -1 if e.get("replace_all") else 1)
        return change(was, str(now))

    def reply(self, ask: dict, how: str, note: str, answers: dict) -> None:
        if how == "no":
            self.denied.add(ask["_tool"])
            said = f"Người dùng không cho làm việc này. Họ nói: {note}" if note else "Người dùng không cho làm việc này. Tìm cách khác, hoặc hỏi."
            answer = {"behavior": "deny", "message": said}
        elif ask["what"] == "question":
            answer = {"behavior": "allow", "updatedInput": {**ask["_input"], "answers": {
                q: ", ".join(a) if isinstance(a, list) else str(a) for q, a in answers.items()}}}
        else:
            answer = {"behavior": "allow", "updatedInput": ask["_input"]}
            if how == "stay":  # for this run only: nothing is written into the project's settings
                answer["updatedPermissions"] = [{**s, "destination": "session"} for s in ask["_more"]]
        self.send({"type": "control_response", "response": {"subtype": "success", "request_id": ask["id"], "response": answer}})

    def limits(self, info: dict) -> None:
        names = {"five_hour": "5 giờ", "seven_day": "7 ngày"}
        windows = [{"name": names.get(k, k), "used": v.get("utilization") or 0, "resets": v.get("resetsAt") or 0}
                   for k, v in (info.get("unifiedWindows") or {}).items() if isinstance(v, dict)]
        if info.get("status") == "rejected":
            self.limit = info
        if windows:
            self.emit({"kind": "limits", "windows": windows})

    def result(self, m: dict) -> None:
        if self.sent > self.heard and m.get("subtype") == "success" and not self.stopping:
            return  # a message that came in late has its own turn now
        u = m.get("usage") or {}
        usage = {"in": sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
                 "out": u.get("output_tokens") or 0}
        text = str(m.get("result") or "")
        ok = m.get("subtype") == "success" and not m.get("is_error")
        why = "done" if ok else "limit" if self.limit or re.search(r"hit your .*limit|usage limit", text, re.I) else "error"
        if not ok and not text:
            text = "\n".join(str(e) for e in m.get("errors") or []) or f"Claude dừng: {m.get('subtype')}."
        if "No conversation found" in text:
            why = "lost"
        self.finish(ok, why, text, m.get("structured_output"), usage)

    def finish(self, ok: bool, why: str, text: str = "", data=None, usage: dict | None = None) -> None:
        if why == "error" and "No conversation found" in text:
            why = "lost"
        super().finish(ok, why, text, data, usage)


# ------------------------------------------------------------------ Codex
class Codex(Run):
    tool = "codex"

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.calls: dict[int, tuple] = {}
        self.number = 0
        self.turn, self.last, self.phase = "", "", {}
        self.usage: dict = {}
        self.trouble = ""
        self.flushed = 0.0
        self.parts: dict[str, str] = {}
        self.patches: dict[str, list[dict]] = {}  # what each edit changes, for when Codex asks about it

    def command(self) -> list[str]:
        return ["app-server"]

    def call(self, method: str, params: dict, then=None, failed=None) -> None:
        with self._lock:
            self.number += 1
            self.calls[self.number] = (then, failed)
            number = self.number
        self.send({"method": method, "id": number, "params": params})

    def rights(self) -> dict:
        if self.look_only:
            return {"approvalPolicy": "never", "sandbox": "read-only"}
        if self.mode == "auto":  # still inside the sandbox; a second model decides about the way out of it
            return {"approvalPolicy": "on-request", "approvalsReviewer": "auto_review", "sandbox": "workspace-write"}
        return {"approvalPolicy": "on-request", "sandbox": "read-only" if self.mode == "ask" else "workspace-write"}

    def hello(self, text: str) -> None:
        def ready(_):
            self.send({"method": "initialized", "params": {}})
            common = {"cwd": str(self.root), **self.rights(), **({"model": self.model} if self.model else {}),
                      **({"developerInstructions": self.guide} if self.guide else {})}
            if self.session:
                self.call("thread/resume", {"threadId": self.session, **common}, begun, lambda e: self.finish(False, "lost", e))
            else:
                self.call("thread/start", common, begun)

        def begun(r):
            self.session = (r.get("thread") or {}).get("id", "")
            self.emit({"kind": "begin", "session": self.session, "model": str(r.get("model") or self.model)})
            self.call("turn/start", {"threadId": self.session, "input": self.given(text),
                                     **({"effort": self.effort} if self.effort else {}), **({"model": self.model} if self.model else {}),
                                     **({"outputSchema": self.schema} if self.schema else {})},
                      lambda r: self.turn or setattr(self, "turn", (r.get("turn") or {}).get("id", "")))
        self.call("initialize", {"clientInfo": {"name": "maestro", "title": "Maestro", "version": "1"}}, ready)

    def given(self, text: str) -> list[dict]:
        """The words, and the pictures that they name, so that Codex sees them without being asked to open them."""
        found = [self.root / m for m in dict.fromkeys(PICTURES.findall(text))]
        return [{"type": "text", "text": text}, *({"type": "localImage", "path": str(p)} for p in found if p.is_file())]

    def say(self, text: str) -> bool:
        if not self.turn:
            return False
        self.call("turn/steer", {"threadId": self.session, "expectedTurnId": self.turn, "input": self.given(text)},
                  failed=lambda e: self.emit({"kind": "warn", "text": f"Codex chưa nhận được lời nhắn: {e}"}))
        return True

    def interrupt(self) -> None:
        if self.turn:
            self.call("turn/interrupt", {"threadId": self.session, "turnId": self.turn})

    @staticmethod
    def plain(text) -> str:
        """The server's own sentence, out of the JSON that some errors are wrapped in."""
        text = str(text or "")
        try:
            inner = json.loads(text)
            return str((inner.get("error") or {}).get("message") or inner.get("message") or text)
        except (ValueError, AttributeError):
            return text

    def hear(self, m: dict) -> None:
        if "method" not in m:
            then, failed = self.calls.pop(m.get("id"), (None, None))
            if m.get("error"):
                said = self.plain(m["error"].get("message"))
                if failed:
                    failed(said)
                elif not self.stopping:
                    self.finish(False, self.cause(said), said)
            elif then:
                then(m.get("result") or {})
            return
        method, p = m["method"], m.get("params") or {}
        if p.get("threadId") and self.session and p["threadId"] != self.session:
            return  # a helper of Codex works in a thread of its own
        if "id" in m:
            return self.asked(m["id"], method, p)
        if method == "turn/started":
            self.turn = (p.get("turn") or {}).get("id", "")
        elif method in ("item/started", "item/completed"):
            self.item(p.get("item") or {}, method.endswith("completed"))
        elif method == "item/agentMessage/delta":
            key = p.get("itemId", "")
            self.parts[key] = self.parts.get(key, "") + p.get("delta", "")
            if time.monotonic() - self.flushed > 0.06:
                self.flushed = time.monotonic()
                self.emit({"kind": "say", "id": key, "text": self.parts[key], "part": True})
        elif method == "turn/plan/updated":
            self.emit({"kind": "todo", "items": [{"text": str(s.get("step", "")), "state": {"completed": "ok", "inProgress": "run"}.get(s.get("status"), "wait")}
                                                 for s in p.get("plan") or [] if isinstance(s, dict)]})
        elif method == "account/rateLimits/updated":
            self.emit({"kind": "limits", "windows": codex_windows(p.get("rateLimits") or {})})
        elif method == "thread/tokenUsage/updated":
            last = (p.get("tokenUsage") or {}).get("last") or (p.get("tokenUsage") or {}).get("total") or {}
            self.usage = {"in": self.usage.get("in", 0) + (last.get("inputTokens") or 0), "out": self.usage.get("out", 0) + (last.get("outputTokens") or 0)}
        elif method == "error":
            said = self.plain((p.get("error") or {}).get("message"))
            if p.get("willRetry"):
                self.emit({"kind": "warn", "text": said})
            else:
                self.trouble = said
        elif method == "warning" and p.get("message"):
            self.emit({"kind": "warn", "text": str(p["message"])})
        elif method == "serverRequest/resolved":
            self.settle(str(p.get("requestId")), "gone")
        elif method == "turn/completed":
            self.done(p.get("turn") or {})

    def item(self, i: dict, over: bool) -> None:
        kind, key = i.get("type"), i.get("id", "")
        if kind == "reasoning" and not over:
            self.emit({"kind": "think"})
        elif kind == "agentMessage" and over and i.get("text", "").strip():
            self.last = i["text"]
            if not self.schema:
                self.emit({"kind": "say", "id": key, "text": i["text"]})
        elif kind == "commandExecution":
            state = {"completed": "ok", "failed": "fail", "declined": "no"}.get(i.get("status"), "run")
            if state == "ok" and i.get("exitCode"):
                state = "fail"
            acts = [a for a in i.get("commandActions") or [] if isinstance(a, dict)]
            kinds = {a.get("type") for a in acts}
            verb = "read" if kinds == {"read"} else "search" if kinds and kinds <= {"search", "listFiles", "read"} else "run"
            target = ", ".join(str(a.get("name") or a.get("query") or a.get("path") or "") for a in acts) if verb != "run" else ""
            self.step(key, verb=verb, target=target.strip(", ") or unwrapped(i.get("command", "")), state=state,
                      **({"out": tail(i.get("aggregatedOutput"))} if over and (verb == "run" or state == "fail") else {}))
        elif kind == "fileChange":
            files = [{"path": self.path(str(c.get("path", ""))), "diff": patch_of(c)} for c in i.get("changes") or [] if isinstance(c, dict)]
            sums = [count(f["diff"]) for f in files]
            self.step(key, verb="edit", target=", ".join(f["path"] for f in files), added=sum(a for a, _ in sums), removed=sum(r for _, r in sums),
                      state={"completed": "ok", "failed": "fail", "declined": "no"}.get(i.get("status"), "run"))
            self.patches[key] = files
        elif kind == "mcpToolCall":
            self.step(key, verb="tool", target=f"{i.get('server')}: {i.get('tool')}",
                      state={"completed": "ok", "failed": "fail"}.get(i.get("status"), "run"))
        elif kind == "webSearch":
            self.step(key, verb="web", target=str(i.get("query", "")), state="ok" if over else "run")

    def asked(self, number, method: str, p: dict) -> None:
        key = str(number)
        if method == "item/commandExecution/requestApproval":
            net = p.get("networkApprovalContext") or {}
            self.ask(key, what="permission", verb="web" if net else "run", target=str(net.get("host") or "") or unwrapped(p.get("command") or ""),
                     note="", why=str(p.get("reason") or ""), stay=True, _number=number, _as="decision")
        elif method == "item/fileChange/requestApproval":
            files = self.patches.get(p.get("itemId", ""), [])
            self.ask(key, what="permission", verb="edit", target=", ".join(f["path"] for f in files), note="", why=str(p.get("reason") or ""), stay=True,
                     files=files[:30], _number=number, _as="decision")
        elif method == "item/permissions/requestApproval":
            wants = p.get("permissions") or {}
            net = (wants.get("network") or {}).get("enabled")
            files = wants.get("fileSystem") or {}
            places = [str(x.get("path") if isinstance(x, dict) else x) for k in ("entries", "write", "read") for x in files.get(k) or []]
            self.ask(key, what="permission", verb="web" if net and not places else "tool", target=", ".join(places) or "Dùng mạng", note="",
                     why=str(p.get("reason") or ""), stay=True, _number=number, _as="permissions", _wants=wants)
        elif method == "item/tool/requestUserInput":
            asked = [q for q in p.get("questions") or [] if isinstance(q, dict)]
            if any(q.get("isSecret") for q in asked):  # a password belongs in a .env file, not in a chat
                self.send({"id": number, "result": {"answers": {}}})
                self.emit({"kind": "warn", "text": "Codex hỏi mật khẩu hoặc khoá. App không nhận bí mật: hãy tự đặt nó vào file .env."})
                return
            self.ask(key, what="question", _number=number, _as="answers", questions=[
                {"id": str(q.get("id", "")), "question": str(q.get("question", "")), "header": str(q.get("header", "")), "many": False,
                 "options": [{"label": str(o.get("label", "")), "about": str(o.get("description", ""))} for o in q.get("options") or []]} for q in asked])
        elif method == "mcpServer/elicitation/request":
            self.send({"id": number, "result": {"action": "decline"}})
            self.emit({"kind": "warn", "text": f"Công cụ {p.get('serverName', 'MCP')} hỏi thêm thông tin. App chưa trả lời được, nên đã từ chối."})
        else:
            self.send({"id": number, "error": {"code": -32601, "message": "not supported by Maestro"}})

    def reply(self, ask: dict, how: str, note: str, answers: dict) -> None:
        kind = ask["_as"]
        if kind == "decision":
            result = {"decision": {"yes": "accept", "stay": "acceptForSession"}.get(how, "decline")}
        elif kind == "permissions":
            result = {"permissions": ask["_wants"] if how != "no" else {}, "scope": "session" if how == "stay" else "turn"}
        else:
            result = {"answers": {q: {"answers": a if isinstance(a, list) else [str(a)]} for q, a in answers.items()}}
        self.send({"id": ask["_number"], "result": result})
        if how == "no" and note:
            self.say(note)

    @staticmethod
    def cause(text: str) -> str:
        if re.search(r"model is not supported|model.*(?:not found|does not exist|not available)", text, re.I):
            return "model"
        return "limit" if re.search(r"usage limit|rate limit", text, re.I) else "error"

    def done(self, turn: dict) -> None:
        status, trouble = turn.get("status"), self.plain((turn.get("error") or {}).get("message")) or self.trouble
        if status == "completed":
            data = None
            if self.schema:
                try:
                    data = json.loads(self.last)
                except ValueError:
                    return self.finish(False, "error", "Codex trả lời không đúng mẫu đã hẹn.", usage=self.usage)
            return self.finish(True, "done", self.last, data, self.usage)
        self.finish(False, "stopped" if status == "interrupted" else self.cause(trouble), trouble or "Codex dừng giữa chừng.", usage=self.usage)


def unwrapped(command: str) -> str:
    """Codex runs everything through a shell: /bin/zsh -lc "npm test" is npm test."""
    m = re.fullmatch(r"""(?:/\S+/)?(?:ba|z|da)?sh -l?c (["'])(.*)\1""", command, re.S)
    return (m.group(2) if m else command)[:OUT]


def patch_of(c: dict) -> str:
    """Codex gives a patch for a file that it changes, and the plain text of one that it adds or deletes."""
    kind, diff = (c.get("kind") or {}).get("type"), str(c.get("diff") or "")
    if kind in ("add", "delete") and not diff.startswith("@@"):
        return change("", diff) if kind == "add" else change(diff, "")
    return diff[:60_000]


def codex_windows(limits: dict) -> list[dict]:
    found = []
    for key in ("primary", "secondary"):
        w = limits.get(key) or {}
        if w:
            minutes = w.get("windowDurationMins") or 0
            name = f"{minutes // 60} giờ" if minutes < 1440 else f"{minutes // 1440} ngày"
            found.append({"name": name, "used": (w.get("usedPercent") or 0) / 100, "resets": w.get("resetsAt") or 0})
    return found


def codex_limits(wait: float = 12) -> list[dict]:
    """What Codex has left, from the program itself and without a run: it reads the account and spends nothing.
    Claude has no such question outside a run; its windows come with each run."""
    exe = find("codex")
    if not exe:
        return []
    try:
        p = subprocess.Popen([exe, "app-server"], cwd=str(Path.home()), env=user_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, errors="replace")
    except OSError:
        return []
    lines: "collections.deque[str]" = collections.deque()
    threading.Thread(target=lambda: [lines.append(x) for x in p.stdout], daemon=True).start()
    def call(number: int, method: str, params: dict) -> dict | None:
        p.stdin.write(json.dumps({"method": method, "id": number, "params": params}) + "\n")
        p.stdin.flush()
        end = time.time() + wait
        while time.time() < end and p.poll() is None:
            while lines:
                try:
                    m = json.loads(lines.popleft())
                except ValueError:
                    continue
                if m.get("id") == number and "method" not in m:
                    return m.get("result")
            time.sleep(0.05)
        return None
    try:
        if call(1, "initialize", {"clientInfo": {"name": "maestro", "title": "Maestro", "version": "1"}}) is None:
            return []
        p.stdin.write(json.dumps({"method": "initialized", "params": {}}) + "\n")
        found = call(2, "account/rateLimits/read", {}) or {}
        return codex_windows(found.get("rateLimits") or {})
    except (OSError, ValueError):
        return []
    finally:
        p.kill()
        p.wait()
        p.stdin.close()
        p.stdout.close()


KINDS = {"claude": Claude, "codex": Codex}


# ------------------------------------------------------------------ asking without a turn: it costs nothing
def talk(tool: str, args: list[str], root: Path, messages: list[dict], found, wait: float = 25):
    """Start the program, send the messages, and give back the first answer in which found() sees something."""
    exe = find(tool)
    if not exe:
        return None
    with subprocess.Popen([exe, *args], cwd=str(root), env=user_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          encoding="utf-8", errors="replace", bufsize=1, start_new_session=True) as p:
        late = threading.Timer(wait, p.kill)
        late.start()
        try:
            for m in messages:
                p.stdin.write(json.dumps(m) + "\n")
            p.stdin.flush()
            for line in p.stdout:
                got = found(json.loads(line)) if line.startswith("{") else None
                if got is not None:
                    return got
        except (OSError, ValueError):
            pass
        finally:
            late.cancel()
            p.kill()
    return None


def ask_codex(method: str, params: dict, root: Path) -> dict:
    """One question to Codex itself, such as its models or the limits of the account."""
    return talk("codex", ["app-server"], root, [
        {"method": "initialize", "id": 1, "params": {"clientInfo": {"name": "maestro", "title": "Maestro", "version": "1"}}},
        {"method": "initialized", "params": {}}, {"method": method, "id": 2, "params": params}],
        lambda m: (m.get("result") or {}) if m.get("id") == 2 else None) or {}


def models(tool: str, root: Path) -> list[dict]:
    """[{id, name, about, efforts, usual}], as the program itself offers them to this account."""
    if tool == "codex":
        return [{"id": m.get("model") or m.get("id"), "name": m.get("displayName") or m.get("id"), "about": m.get("description") or "",
                 "efforts": [e.get("reasoningEffort") for e in m.get("supportedReasoningEfforts") or []], "usual": bool(m.get("isDefault"))}
                for m in ask_codex("model/list", {}, root).get("data") or [] if not m.get("hidden")]
    found = talk("claude", ["-p", "--output-format", "stream-json", "--input-format", "stream-json", "--verbose"], root,
                 [{"type": "control_request", "request_id": "1", "request": {"subtype": "initialize", "hooks": None}}],
                 lambda m: ((m.get("response") or {}).get("response") or {}).get("models") or [] if m.get("type") == "control_response" else None)
    return [{"id": "" if m.get("value") == "default" else m.get("value"), "name": m.get("displayName"), "about": m.get("description") or "",
             "efforts": m.get("supportedEffortLevels") or [], "usual": m.get("value") == "default"} for m in found or []]
