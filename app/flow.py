"""A task in the app, from the user's words to their acceptance.

  new > agreeing > agree* > working > proving > (checking) > review* > accepted            * waits for the user
                               ^---------' what does not pass goes back to the writer, twice at most
  on the side: ask* (the writer has a question), stuck*, stopped, queued (the folder is busy: it begins by itself after the other),
               answered (the words were a greeting or a question: the planner answered, and the next words may still be work)

An agent's word is never a proof. A criterion is met when the app's own run of its command or page passed on the code
as it is now, or when the user has looked and said so; a change of the code makes both old. A second model may only
raise doubts. This record is kept outside the project, where no agent writes; what a teammate or a terminal needs goes
into the project's .workspace/ too (records.py).

All tasks of a project work in its folder, and only one of them writes at a time; the others wait in line. The snapshots before and after each such
turn tell whose change is whose, so a task shows, takes back, and commits its own part only.
"""
from __future__ import annotations

import collections
import copy
import functools
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
import traceback
from pathlib import Path

import actions
import agents
import prompts
import prove
import records
import workspace as ws
from actions import Problem
from snapshot import Lost, Shadow

LIVE = ("agreeing", "working", "proving", "checking")
WRITES = ("working", "proving")  # one of these at a time in one folder
WAITS = ("agree", "ask", "review", "stuck")
ROUNDS = 2
STATES = {"new": "NEW", "agreeing": "READY_FOR_ANALYSIS", "agree": "ANALYZED", "working": "IN_DEV", "proving": "DEV_VERIFYING",
          "checking": "DEV_VERIFYING", "review": "QC_READY", "ask": "DEV_BLOCKED", "stuck": "DEV_BLOCKED", "accepted": "DONE", "answered": "DONE"}
CARES, MODES = ("quick", "standard", "careful"), ("ask", "edits", "auto")
BLANK = {"stage": "new", "why": "", "since": 0, "halted": "", "title": "", "care": "standard", "writer": "claude", "model": "", "effort": "", "mode": "edits",
         "checker": "", "sessions": {}, "type": "", "understood": "", "steps": [], "risks": [], "questions": [], "criteria": [], "agreed": "", "base": "", "base_at": 0, "turns": [], "before": {},
         "rounds": 0, "proofs": {}, "eyes": {}, "check": None, "checks": 0, "doubts": [], "runs": [], "said": "", "talked": "", "undone": "", "accepted": "", "accepted_at": 0, "accepted_tree": "", "accepted_head": "", "commit": ""}


class Bus:
    """What happens, for every window that is open. A window says which number it saw last, and waits for the next."""

    def __init__(self):
        self.number, self.items, self.more = 0, collections.deque(maxlen=4000), threading.Condition()

    def put(self, **item) -> None:
        with self.more:
            self.number += 1
            self.items.append((self.number, item))
            self.more.notify_all()

    def after(self, number: int, wait: float) -> tuple[int, list[dict]]:
        with self.more:
            if number > self.number or self.items and number < self.items[0][0] - 1:  # from before a restart, or too long ago
                return self.number, [{"reset": True}]
            if number == self.number:
                self.more.wait(wait)
            return self.number, [i for n, i in self.items if n > number]


class Desk:
    """All tasks that the app has worked on, in all projects."""

    def __init__(self):
        self.bus, self.lock, self.closing = Bus(), threading.RLock(), False
        self.jobs: dict[tuple[str, str], Job] = {}
        self.shadows: dict[str, Shadow] = {}
        self.limits = actions.load("limits.json")
        for path in sorted((actions.HOME / "work").glob("*/*/sheet.json")):
            sheet = read_json(path)
            if sheet.get("project") and (Path(sheet["project"]) / ws.TASKS / path.parent.name / "task.yaml").is_file():
                self.jobs[sheet["project"], path.parent.name] = Job(self, Path(sheet["project"]), path.parent.name)

    def place(self, root: Path) -> Path:
        key = hashlib.sha1(str(root).encode("utf-8", "surrogateescape")).hexdigest()[:8]
        return actions.HOME / "work" / f"{actions.slug(Path(root).name) or 'project'}-{key}"

    def shadow(self, root: Path) -> Shadow:
        with self.lock:
            return self.shadows.setdefault(str(root), Shadow(root, self.place(root)))

    def job(self, root: Path, task: str) -> "Job":
        with self.lock:
            key = (str(root), task)
            if key not in self.jobs:
                if not re.fullmatch(r"[\w.-]+", task) or not (Path(root) / ws.TASKS / task / "task.yaml").is_file():
                    raise Problem("Không có việc này trong thư mục làm việc. Nó có thể nằm ở nhánh khác.")
                self.jobs[key] = Job(self, Path(root), task)
            return self.jobs[key]

    def give(self, root: Path, words: str, start: bool = True, pictures: list | None = None, **how) -> str:
        if start:
            Job.chosen(how)
        actions.pictures_ready(pictures or [])  # before the task is made, so a missing picture leaves nothing behind
        task = actions.new_task(root, words)
        if pictures:
            records.write(root / ws.TASKS / task / "task-input.md", f"{words.rstrip()}\n\n{actions.attach(root, task, pictures)}\n")
        job = self.job(root, task)
        if start:
            job.begin(**how)
        else:
            job.choose(**how)
        self.bus.put(changed=str(root))
        return task

    def throw_away(self, root: Path, task: str) -> None:
        """For good, and only a task that holds nothing more than words and records: its own changes in the code are gone first."""
        j = self.job(root, task)
        if j.sheet["stage"] in (*LIVE, "queued"):
            raise Problem("Việc này đang chạy hoặc đang chờ tới lượt. Dừng nó trước, rồi xoá.")
        mine = [f for f in j.code()["files"] if not f["records"] and not f.get("you")]
        if mine and not j.sheet["commit"] and not j.sheet["undone"]:
            raise Problem(f"Việc này còn {len(mine)} file đã sửa trong thư mục. Bấm “Trả về như trước khi làm” trước, hoặc cất việc thay vì xoá.")
        with self.lock:
            self.jobs.pop((str(root), task), None)
            shutil.rmtree(j.dir, ignore_errors=True)
            shutil.rmtree(Path(root) / ws.TASKS / task, ignore_errors=True)
        state = ws.read_yaml(Path(root) / ".workspace/local/workflow-state.yaml")
        if ws.text_of(state.get("active_task_id")) == task:  # no pointer to a task that is not there
            records.activate(root, None, "DONE")
        actions.put_away(str(root), task, back=True)
        self.bus.put(changed=str(root))

    def busy(self, root: Path, job: "Job | None") -> "Job | None":
        """The task that writes in this folder now, if it is not this one."""
        return next((j for j in list(self.jobs.values()) if j is not job and j.root == Path(root) and j.sheet["stage"] in WRITES), None)

    def free(self, root: Path, job: "Job | None") -> None:
        other = self.busy(root, job)
        if other:
            raise Problem(f"Dự án này đang có việc chạy: “{other.sheet['title']}”. Đợi nó xong, hoặc dừng nó trước.")

    def line(self, root: Path) -> list["Job"]:
        """Who waits for the folder, the first first."""
        return sorted((j for j in list(self.jobs.values()) if j.root == Path(root) and j.sheet["stage"] == "queued" and j.sheet.get("queued")),
                      key=lambda j: j.sheet["queued"]["at"])

    def next(self, root: Path) -> None:
        """The folder is free: the first in line begins."""
        with self.lock:
            if self.closing or self.busy(root, None):
                return
            for j in self.line(root):
                what = j.sheet.pop("queued")  # taken: nobody starts it twice
                j.waited = what["at"]
                j.put({"kind": "note", "text": "Tới lượt việc này, app tự bắt đầu."})
                return j.go(getattr(j, what["what"]), *what["args"])

    def turns(self, root: Path, since: float) -> list[tuple[dict, "Job"]]:
        """Who wrote in this folder, in the order of time."""
        return sorted(((t, j) for j in list(self.jobs.values()) if j.root == Path(root) for t in j.sheet["turns"] if t["at"] >= since), key=lambda x: x[0]["at"])

    def lessons(self, root: Path, most: int = 5) -> list[dict]:
        """What the user looked at in other tasks of this folder and said was not right, the newest first, in their words."""
        found = []
        for j in list(self.jobs.values()):
            if j.root != Path(root):
                continue
            texts = {c["id"]: c["text"] for c in j.sheet["criteria"]}
            found += [{"at": e["at"], "task": j.sheet["title"], "criterion": texts.get(e["criterion"], e["criterion"]), "note": e["note"]}
                      for e in j.thread if e["kind"] == "eye" and not e["ok"] and e.get("note")]
        return [{k: v for k, v in x.items() if k != "at"} for x in sorted(found, key=lambda x: -x["at"])[:most]]

    def of(self, root: str) -> dict:
        """For the overview: {task: where it stands}."""
        return {t: j.brief() for (r, t), j in list(self.jobs.items()) if r == root}

    def set_limits(self, tool: str, windows: list[dict]) -> None:
        self.limits[tool] = {"at": time.time(), "windows": windows}
        actions.store("limits.json", self.limits)
        self.bus.put(limits=self.limits)

    def live(self) -> list["Job"]:
        return [j for j in self.jobs.values() if j.sheet["stage"] in LIVE]

    def close(self) -> None:
        self.closing = True  # what waits in line does not begin now
        jobs = self.live()
        for j in jobs:
            j.stop("App đóng giữa chừng.")
        end = time.monotonic() + 10
        while any(j.sheet["stage"] in LIVE for j in jobs) and time.monotonic() < end:
            time.sleep(0.05)


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


class Job:
    def __init__(self, desk: Desk, root: Path, task: str):
        self.desk, self.root, self.task = desk, root, task
        self.dir = desk.place(root) / task
        self.lock = threading.RLock()
        self.words = ws.read_text(root / ws.TASKS / task / "task-input.md").strip()
        self.sheet = {**copy.deepcopy(BLANK), **read_json(self.dir / "sheet.json"), "project": str(root), "title": ws.title_of(self.words, task)}
        self.thread = []
        for line in ws.read_text(self.dir / "thread.jsonl", 20_000_000).splitlines():
            try:
                self.thread.append(json.loads(line))
            except ValueError:
                pass
        self.run = self.proof = None
        self.role, self.reason, self.waited = "", "", 0.0
        if self.sheet["stage"] == "queued":  # nobody said to begin after a new start of the app
            self.sheet.update(halted="queued", stage="stopped", left=self.sheet.pop("queued", None), why="App đóng khi việc này đang chờ tới lượt. Bấm Làm tiếp để vào hàng lại.")
            self.save()
        if self.sheet["stage"] in LIVE:  # the app was closed, or the machine went down
            self.sheet.update(halted=self.sheet["stage"], stage="stopped", why="App đóng giữa chừng.")
            for r in self.sheet["runs"]:
                if not r["to"]:
                    r.update(to=self.thread[-1]["at"] if self.thread else r["from"], why="stopped")
            for a in self.open_asks():
                self.put({"kind": "settled", "id": a["id"], "how": "gone"})
            self.turn(False)
            self.put({"kind": "stage", "to": "stopped", "why": self.sheet["why"]})
            self.save()

    # ---------------------------------------------------------------- keeping and telling
    def save(self) -> None:
        with self.lock:
            records.write(self.dir / "sheet.json", json.dumps(self.sheet, ensure_ascii=False, indent=1))
            self.desk.bus.put(project=str(self.root), task=self.task, sheet=self.shown())

    def put(self, entry: dict) -> None:
        with self.lock:
            entry = {"n": len(self.thread) + 1, "at": round(time.time(), 2), **entry}
            self.thread.append(entry)
            self.dir.mkdir(parents=True, exist_ok=True)
            with (self.dir / "thread.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.desk.bus.put(project=str(self.root), task=self.task, entry=entry)

    def stage(self, to: str, why: str = "") -> None:
        if to not in WRITES:
            self.turn(False)  # before anybody else can begin
        with self.lock:
            was = self.sheet["stage"]
            if to != "queued":
                self.sheet.pop("queued", None)
            if to == "stopped" and was in LIVE:
                self.sheet["halted"] = was
            self.sheet.update(stage=to, why=why, since=time.time())
            self.put({"kind": "stage", "to": to, "why": why})
            self.save()
        state = STATES.get(to)
        if state:
            records.set_state(self.root, self.task, state, why[:200] or {
                "agree": "Phiếu nghiệm thu đã có, chờ người dùng chốt", "review": "Chứng cứ đã chạy, chờ người dùng nghiệm thu",
                "answered": "Chỉ là lời chào hay câu hỏi, đã trả lời trong app Maestro; không có gì để làm",
                "accepted": "Người dùng đã nghiệm thu"}.get(to, "Trong app Maestro"), "user" if to == "accepted" else "app")
        if to in WRITES:
            records.activate(self.root, self.task, state)
        elif to == "accepted":
            records.activate(self.root, None, "DONE")
        self.desk.bus.put(changed=str(self.root))
        if was in WRITES and to not in WRITES:
            self.desk.next(self.root)

    def shown(self) -> dict:
        return {k: v for k, v in self.sheet.items() if k not in ("sessions", "turns")}

    def open_asks(self) -> list[dict]:
        found = {}
        for e in self.thread:
            if e["kind"] == "ask":
                found[e["id"]] = e
            elif e["kind"] == "settled":
                found.pop(e["id"], None)
        return list(found.values())

    def brief(self) -> dict:
        s = self.sheet
        phase = {"new": "waiting", "agreeing": "analysis", "agree": "analysis", "proving": "checking", "checking": "checking", "review": "checking",
                 "accepted": "done", "answered": "done"}.get(s["stage"], "building" if s["base"] else "analysis")
        return {"stage": s["stage"], "phase": phase, "why": s["why"], "since": s["since"], "tool": s["runs"][-1]["tool"] if s["runs"] else s["writer"], "needs": self.needs(),
                "met": sum(1 for c in s["criteria"] if self.met(c)), "criteria": len(s["criteria"]), "accepted": s["accepted"]}

    def needs(self) -> list[dict]:
        """What stands still until the user says something."""
        tool, found = agents.NAMES[self.sheet["runs"][-1]["tool"]] if self.sheet["runs"] else "", []
        for a in self.open_asks():
            if a["what"] == "question":
                what, why = a["questions"][0]["question"] if a["questions"] else "Có câu hỏi", f"{tool} hỏi"
            elif a["what"] == "plan":
                what, why = "Duyệt kế hoạch", f"{tool} chờ bạn duyệt"
            else:
                what, why = a["target"], f"{tool} xin phép " + {"run": "chạy lệnh", "edit": "sửa file", "web": "dùng mạng"}.get(a["verb"], "dùng công cụ")
            found.append({"what": what, "why": why, "kind": a["what"], "since": a["at"], "ask": a["id"], "verb": a.get("verb", "")})
        stage, why = self.sheet["stage"], self.sheet["why"]
        if stage in WAITS:
            found.append({"what": why if stage == "ask" and why else self.sheet["title"], "kind": stage, "since": self.sheet["since"], "why": {
                "agree": "Phiếu đã sẵn sàng, chờ bạn chốt", "ask": "Agent hỏi trước khi làm tiếp", "review": "Làm xong, chờ bạn nghiệm thu",
                "stuck": f"Đang kẹt: {why.splitlines()[0][:160]}" if why else "Đang kẹt"}[stage]})
        return found

    # ---------------------------------------------------------------- a run
    def go(self, work, *args) -> None:
        def safe():
            try:
                work(*args)
            except Problem as problem:
                self.stage("stuck", str(problem))
            except Lost as lost:
                self.stage("stuck", f"Không chụp lại được thư mục: {lost}")
            except Exception:  # noqa: BLE001 - the task must not hang in a stage that nobody works on
                traceback.print_exc()
                self.stage("stuck", "App gặp lỗi ở bước này. Chi tiết có trong nhật ký của app.")
        threading.Thread(target=safe, daemon=True).start()

    def launch(self, role: str, tool: str, text: str, **kw) -> None:
        with self.lock:
            number = f"r{len(self.sheet['runs']) + 1}"
            own = tool == self.sheet["writer"]
            kw.setdefault("model", self.sheet["model"] if own else "")
            kw.setdefault("effort", self.sheet["effort"] if own else "")
            self.sheet["runs"].append({"id": number, "role": role, "tool": tool, "model": kw["model"], "from": time.time(), "to": None, "ok": None, "why": "", "usage": {}})
            self.role, self.reason = role, ""
            self.run = agents.KINDS[tool](self.root, functools.partial(self.heard, number, tool, role), **kw)
        self.put({"kind": "run", "run": number, "role": role, "tool": tool, "text": text})
        self.save()
        self.run.start(text)

    def heard(self, number: str, tool: str, role: str, e: dict) -> None:
        kind = e["kind"]
        if kind == "limits":
            return self.desk.set_limits(tool, e["windows"])
        if kind == "think" or e.get("part"):
            return self.desk.bus.put(project=str(self.root), task=self.task, live={**e, "run": number})
        if kind == "begin":
            with self.lock:
                self.sheet["runs"][-1]["model"] = e["model"]
                if role != "checker":
                    self.sheet["sessions"][tool] = e["session"]
                self.save()
            return None
        if kind == "end":
            return self.go(self.over, role, e)
        self.put({**e, "run": number})
        if kind in ("ask", "settled"):
            self.desk.bus.put(changed=str(self.root))
        return None

    def over(self, role: str, e: dict) -> None:
        with self.lock:
            self.run = None
            self.sheet["runs"][-1].update(to=time.time(), ok=e["ok"], why=e["why"], usage=e["usage"])
            tool = self.sheet["runs"][-1]["tool"]
            self.save()
        if e["why"] == "stopped":
            return self.stage("stopped", self.reason)
        if e["why"] == "lost" and self.sheet["sessions"].pop(tool, None):  # its memory of the task is gone; the sheet is not
            self.put({"kind": "note", "text": f"{agents.NAMES[tool]} không còn nhớ phiên trước, nên app giao lại từ đầu với phiếu đầy đủ."})
            return self.plan() if role == "planner" else self.work(prompts.work(self.task, self.words, self.sheet))
        return {"planner": self.planned, "writer": self.worked, "checker": self.checked}[role](e)

    # ---------------------------------------------------------------- 1. what "done" means
    @staticmethod
    def chosen(how: dict) -> dict:
        if how.get("care", "standard") not in CARES or how.get("mode", "edits") not in MODES or how.get("writer", "claude") not in agents.NAMES \
                or how.get("checker", "") not in ("", *agents.NAMES):
            raise Problem("App không hiểu lựa chọn này.")
        return {k: how[k] for k in ("care", "writer", "model", "effort", "mode", "checker") if k in how}

    def begin(self, checks: list | None = None, **how) -> None:
        if self.sheet["stage"] in LIVE:
            raise Problem("Việc này đang chạy.")
        with self.lock:
            self.sheet.update(self.chosen(how))
            self.save()
        if self.sheet["care"] != "quick":
            return self.plan()
        own = [{"id": "", "text": f"Kiểm tra sẵn có của dự án vẫn đạt: {c}", "critical": True, "proof": {"kind": "command", "command": c}}
               for c in (checks if checks is not None else prove.checks_of(self.root))]
        return self.agree([{"id": "", "text": "Kết quả đúng như lời giao", "critical": True, "proof": {"kind": "eye", "look": ""}}, *own])

    def plan(self, wish: str = "") -> None:
        session = self.sheet["sessions"].get(self.sheet["writer"], "") if wish else ""
        text = prompts.plan(self.words, prove.checks_of(self.root), self.desk.lessons(self.root))
        if wish and self.sheet["stage"] == "answered":
            self.sheet["talked"] = wish  # these words become the task's own when they turn out to be work
            text = prompts.talk(wish) if session else prompts.plan(wish, prove.checks_of(self.root), self.desk.lessons(self.root))
        elif wish:
            change = f"Người dùng muốn đổi phiếu nghiệm thu:\n{prompts.quoted(wish)}\n"
            text = f"{change}\nTrả lại cả phiếu theo mẫu đã hẹn." if session else f"{text}\n\n{change}"
        self.stage("agreeing")
        self.launch("planner", self.sheet["writer"], text, session=session, schema=prompts.PLAN, look_only=True)

    def planned(self, e: dict) -> None:
        data = e["data"] if isinstance(e["data"], dict) else {}
        reply = str(data.get("reply") or "").strip()
        if e["ok"] and reply and not self.clean(data.get("criteria") or []):
            self.put({"kind": "reply", "text": reply[:20_000]})
            return self.stage("agree" if self.sheet["criteria"] and not self.sheet["agreed"] else "answered")  # a question about the sheet keeps it
        if not e["ok"] or not data.get("criteria"):
            return self.stuck(e, "Chưa lập được phiếu.")
        said = self.sheet.get("talked", "")
        if said and not self.sheet["criteria"]:  # the talk turned into work: what was said last is what is to be done
            self.became(said)
        with self.lock:
            self.sheet["talked"] = ""
            self.sheet.update(understood=str(data.get("understood", "")), type=str(data.get("type", "")), steps=[str(s) for s in data.get("steps") or []][:8],
                              risks=[str(r) for r in data.get("risks") or []][:5], criteria=self.clean(data["criteria"]), agreed="", questions=[
                                  {"question": str(q.get("question", "")), "options": [str(o) for o in q.get("options") or []][:5], "answer": ""}
                                  for q in data.get("questions") or [] if q.get("question")][:4])
        return self.stage("agree")

    def became(self, said: str) -> None:
        """The task's own words, when what came first was only talk. The words are the user's, unchanged."""
        self.words = said.strip()
        records.write(self.root / ws.TASKS / self.task / "task-input.md", self.words + "\n")
        self.sheet["title"] = ws.title_of(self.words, self.task)

    @staticmethod
    def clean(criteria: list) -> list[dict]:
        found = []
        for c in criteria[:12]:
            p = c.get("proof") if isinstance(c.get("proof"), dict) else {}
            p = {k: str(p.get(k) or "").strip() for k in ("kind", "command", "url", "serve", "look")}
            if p["kind"] not in ("command", "screen", "eye") or p["kind"] == "command" and not p["command"] or p["kind"] == "screen" and not p["url"]:
                p["kind"] = "eye"
            if str(c.get("text") or "").strip():
                found.append({"id": f"AC-{len(found) + 1:02d}", "text": str(c["text"]).strip(), "critical": c.get("critical") is not False, "proof": p})
        return found

    def agree(self, criteria: list, answers: dict | None = None, **how) -> None:
        """The user's yes to the sheet. Only commands that stand on it now are run later."""
        if self.sheet["stage"] in LIVE:
            raise Problem("Việc này đang chạy.")
        mine = self.clean(criteria)
        if not mine:
            raise Problem("Phiếu chưa có tiêu chí nào.")
        for c in mine:
            for command in (c["proof"]["command"], c["proof"]["serve"]):
                why = command and prove.danger(command, self.root)
                if why:
                    raise Problem(f"{c['id']}: app không chạy `{command}` làm chứng cứ, vì nó có thể phá dữ liệu ({why}).")
        with self.lock:
            self.sheet.update(self.chosen(how))
            for q in self.sheet["questions"]:
                q["answer"] = str((answers or {}).get(q["question"], q["answer"]))[:2000]
            self.sheet.update(criteria=mine, agreed=records.now(), proofs={}, eyes={}, check=None, doubts=[], rounds=0, accepted="", commit="")
            self.put({"kind": "agreed", "criteria": len(mine)})
        records.analysis(self.root, self.task, self.sheet)
        self.work(prompts.work(self.task, self.words, self.sheet))

    # ---------------------------------------------------------------- 2. the work
    def work(self, text: str) -> None:
        with self.desk.lock:
            if not self.when_free("work", text):
                return
            self.stage("working")
        first = not self.sheet["base"]
        self.turn(True)
        if first:
            threading.Thread(target=self.pictures_before, daemon=True).start()
        s = self.sheet
        s["undone"] = ""
        self.launch("writer", s["writer"], text, mode=s["mode"], session=s["sessions"].get(s["writer"], ""))

    @property
    def shadow(self) -> Shadow:
        return self.desk.shadow(self.root)

    def when_free(self, what: str, *args) -> bool:
        """True when this task may write now. Else it waits in line, and begins by itself when the other one is done."""
        other = self.desk.busy(self.root, self)
        if not other:
            return True
        at, self.waited = self.waited or time.time(), 0.0  # one that lost the race keeps its place
        self.stage("queued", f"Chờ việc “{other.sheet['title']}” xong, rồi tự bắt đầu.")
        with self.lock:
            self.sheet["queued"] = {"what": what, "args": list(args), "at": at}
            self.save()
        return False

    def pictures_before(self) -> None:
        """The pages of the sheet as they were before the work, from the snapshot, so the user can hold the two side by side.
        A page of a running server shows the folder as it is now, so only pages that are files are taken."""
        todo = [c for c in self.sheet["criteria"] if c["proof"]["kind"] == "screen" and not re.match(r"https?://", c["proof"]["url"])]
        if not todo:
            return
        try:
            with tempfile.TemporaryDirectory(prefix="before-", dir=self.desk.place(self.root)) as tmp:
                self.shadow.export(self.sheet["base"], Path(tmp))
                for c in todo:
                    seen = prove.Proof(Path(tmp), self.dir / "shots").run(f"{c['id']}-truoc", c["proof"])
                    if seen.get("shots"):
                        with self.lock:
                            self.sheet["before"][c["id"]] = {"shots": seen["shots"], "at": records.now()}
                            self.save()
        except (Lost, OSError):
            traceback.print_exc()  # only a picture is missing

    def turn(self, on: bool) -> None:
        """From here on only this task writes in the folder, or no longer."""
        with self.lock:
            turns = self.sheet["turns"]
            if on == bool(turns and not turns[-1]["to"]):
                return
            if on:
                turns.append({"at": time.time(), "from": self.shadow.take(), "to": ""})
                if not self.sheet["base"]:
                    self.sheet.update(base=turns[-1]["from"], base_at=turns[-1]["at"])
            else:
                try:
                    turns[-1]["to"] = self.shadow.take()
                except Lost:  # what it did cannot be told any more
                    turns.pop()

    def turns(self) -> list[dict]:
        """Its own, since the start or the last commit."""
        return [t for t in self.sheet["turns"] if t["at"] >= self.sheet["base_at"]]

    def mine(self, now: str = "") -> dict:
        """What this task adds to the folder: {files, before, now}, where `before` is the folder without it.

        What another task did is left out. What the user changed by hand since the start is in, and says so; what came in with a
        pull is not. A file says in `also` which other tasks changed it, and is `mixed` when they changed the same lines."""
        s = self.sheet
        if not s["base"]:
            return {"files": [], "before": "", "now": now}
        end, until = (s["accepted_tree"], s["accepted_at"]) if s["accepted"] else (now or self.shadow.take(), time.time())
        head = s["accepted_head"] if s["accepted"] else self.head()
        others = [(self.shadow.rows(t["from"], t["to"] or end), (t["from"], t["to"] or end), j.sheet["title"]) for t, j in self.desk.turns(self.root, s["base_at"])
                  if j is not self and t["at"] <= until]
        own = {p for t in self.turns() for p in self.shadow.rows(t["from"], t["to"] or end)} if s["turns"] else None  # None: from before the app kept turns
        before, mixed = self.shadow.plus(s["base"], [pair for _, pair, _ in others])
        uncommitted, files = self.shadow.rows(head, end) if head else None, []
        for f in self.shadow.files(before, end):
            names = {f["path"], f.get("was", f["path"])}
            if f["records"] and f["path"].startswith(f"{ws.TASKS}/") and not f["path"].startswith(f"{ws.TASKS}/{self.task}/"):
                continue
            if own is not None and not names & own and not f["records"]:
                if uncommitted is not None and not names & uncommitted.keys():
                    continue
                f["you"] = True
            also = sorted({title for rows, _, title in others if names & rows.keys()})
            files.append({**f, **({"also": also} if also and not f["records"] else {}), **({"mixed": True} if names & mixed.keys() else {})})
        return {"files": files, "before": before, "now": end}

    def head(self) -> str:
        """What is committed of this folder, as a snapshot; "" without Git."""
        return self.shadow.own("rev-parse", "--verify", "-q", "HEAD:./")

    def worked(self, e: dict) -> None:
        said, state, rest = prompts.ending(e["text"])
        self.sheet["said"] = said
        if not e["ok"]:
            return self.stuck(e, "")
        self.hand_over(state, rest or said)
        if state in ("ask", "stuck"):
            return self.stage(state, rest or said)
        if state == "answer" and self.shadow.same(self.sheet["base"], self.shadow.take()):  # a greeting in a quick task: nothing to prove
            self.put({"kind": "reply", "text": said[:20_000] or "Xong."})
            return self.stage("answered")
        if not any(c["proof"]["kind"] != "eye" for c in self.sheet["criteria"]) or self.proven(self.shadow.take()):
            return self.then_check()
        return self.prove(again=True)

    def stuck(self, e: dict, what: str) -> None:
        tool = agents.NAMES[self.sheet["runs"][-1]["tool"]]
        head = {"limit": f"{tool} hết hạn mức.", "model": f"{tool} không dùng được model này. Chọn model khác rồi làm tiếp.",
                "login": f"{tool} chưa đăng nhập trên máy này. Đăng nhập ở Thiết lập, rồi bấm Làm tiếp."}.get(e["why"], what)
        self.stage("stuck", "\n".join(x for x in (head, e["text"]) if x) or f"{tool} dừng giữa chừng.")

    def hand_over(self, state: str, said: str) -> None:
        tool = self.sheet["writer"]
        try:
            records.hand_over(self.root, self.task, tool, STATES["working"], f"{agents.NAMES[tool]} làm trong app Maestro: {said or 'xong một lượt'}", said if state == "ask" else "")
        except (OSError, subprocess.TimeoutExpired):
            traceback.print_exc()

    # ---------------------------------------------------------------- 3. the app's own proof
    def proven(self, now: str) -> bool:
        return all(self.sheet["proofs"].get(c["id"], {}).get("state") == "pass" and self.shadow.same(self.sheet["proofs"][c["id"]]["tree"], now)
                   for c in self.sheet["criteria"] if c["proof"]["kind"] != "eye")

    def prove(self, only: list | None = None, again: bool = False) -> None:
        """Run the proofs. With `again`, what fails goes back to the writer."""
        todo = [c for c in self.sheet["criteria"] if c["proof"]["kind"] != "eye" and (not only or c["id"] in only)]
        if not todo:
            raise Problem("Không có chứng cứ nào chạy bằng máy.")
        with self.desk.lock:
            if not self.when_free("prove", only, again):
                return
            self.stage("proving")
        self.turn(True)
        done = []
        for c in todo:
            key = f"{c['id']}-{len(self.thread)}"
            about = {"kind": "proof", "id": key, "criterion": c["id"], "how": c["proof"]["kind"], "target": c["proof"]["command"] or c["proof"]["url"]}
            self.put({**about, "state": "run"})
            with self.lock:
                self.proof = prove.Proof(self.root, self.dir / "shots", lambda key=key, **news: self.desk.bus.put(
                    project=str(self.root), task=self.task, live={"kind": "proof", "id": key, **news}))
            seen = self.proof.run(c["id"], c["proof"])
            if seen["state"] == "stopped":
                self.put({**about, "state": "no"})
                self.proof = None
                return self.stage("stopped", self.reason)
            done.append((c, {**seen, "at": records.now()}))
            self.put({**about, "state": "ok" if seen["state"] == "pass" else "fail", "out": seen["out"], "exit": seen.get("exit"), "secs": seen["secs"]})
        self.proof = None
        tree = self.shadow.take()  # what a build or a test writes does not make its own proof old
        with self.lock:
            self.sheet["proofs"].update({c["id"]: {**seen, "tree": tree} for c, seen in done})
            self.save()
        failed = [(c, seen) for c, seen in done if seen["state"] != "pass"]
        self.record()
        if failed and again and self.sheet["rounds"] < ROUNDS:
            self.sheet["rounds"] += 1
            return self.work(prompts.again(failed))
        if failed and again:
            names = "; ".join(f"“{c['text']}”" for c, _ in failed)
            return self.stage("stuck", f"{agents.NAMES[self.sheet['writer']]} đã sửa {ROUNDS} lần mà máy chạy vẫn chưa đạt: {names}. Xem máy thấy gì ở bảng dưới, rồi chỉ cách sửa, hoặc cho làm tiếp.")
        return self.then_check() if again else self.stage("review")

    # ---------------------------------------------------------------- 4. a second pair of eyes
    def then_check(self) -> None:
        if self.sheet["care"] == "careful" and not self.sheet["check"] and self.mine()["files"]:
            return self.check()
        return self.stage("review")

    def check(self, tool: str = "") -> None:
        tool = tool or self.sheet["checker"] or next((t for t in agents.NAMES if t != self.sheet["writer"] and agents.find(t)), self.sheet["writer"])
        m = self.mine()
        files = [f for f in m["files"] if not f["records"]]
        if not files:
            raise Problem("Chưa có thay đổi nào để soi.")
        diff = self.shadow.patch(m["before"], m["now"], *(p for f in files for p in {f["path"], f.get("was", f["path"])}))
        if len(diff) > 80_000:
            diff = diff[:80_000] + "\n… (bản thay đổi dài hơn; đọc nốt trong các file: " + ", ".join(f["path"] for f in files) + ")"
        self.sheet["tree_checked"] = m["now"]
        self.stage("checking")
        self.launch("checker", tool, prompts.check(self.words, self.sheet, diff, self.sheet["proofs"]), schema=prompts.CHECK, look_only=True)

    def checked(self, e: dict) -> None:
        data, tool = e["data"] if isinstance(e["data"], dict) else {}, self.sheet["runs"][-1]["tool"]
        if not e["ok"]:
            return self.stage("review", f"{agents.NAMES[tool]} chưa soi được: {(e['text'] or 'dừng giữa chừng').splitlines()[0]}")
        with self.lock:
            s = self.sheet
            s["checks"] += 1
            s["check"] = {"tool": tool, "at": records.now(), "tree": s.pop("tree_checked", ""), "summary": str(data.get("summary", "")), "verdicts": {
                str(c.get("id")): {"verdict": c.get("verdict"), "why": str(c.get("why", "")), "where": str(c.get("where", ""))} for c in data.get("criteria") or []}}
            for d in (data.get("doubts") or [])[:15]:
                s["doubts"].append({"id": f"N{len(s['doubts']) + 1}", "check": s["checks"], "state": "open", "note": "", "line": int(d.get("line") or 0),
                                    "level": d.get("level") if d.get("level") in ("blocks", "should", "minor") else "minor",
                                    **{k: str(d.get(k, "")) for k in ("title", "file", "problem", "how_to_see", "fix")}})
        records.review(self.root, self.task, self.sheet, self.sheet["checks"])
        return self.stage("review")

    # ---------------------------------------------------------------- 5. what the user says
    def say(self, text: str, comments: list | None = None, pictures: list | None = None) -> None:
        """A message: into the work that is going on, as a wish for the sheet, or as the next thing to do."""
        comments = [c for c in comments or [] if isinstance(c, dict) and str(c.get("text", "")).strip()][:50]
        if pictures and self.sheet["stage"] in LIVE and not (self.sheet["stage"] == "working" and self.run and self.role == "writer"):
            raise Problem("Đợi bước này xong, hoặc dừng nó, rồi nói tiếp.")
        seen = actions.attach(self.root, self.task, pictures or [])
        said = prompts.message("\n\n".join(x for x in (text.strip(), seen) if x), comments)
        if not said:
            raise Problem("Bạn chưa viết gì.")
        stage = self.sheet["stage"]
        if stage == "working" and self.run and self.role == "writer":
            if not self.run.say(said):
                raise Problem("Agent chưa sẵn sàng nghe. Thử lại sau một giây.")
            return self.put({"kind": "user", "text": said, "how": "mid"})
        if stage in LIVE:
            raise Problem("Đợi bước này xong, hoặc dừng nó, rồi nói tiếp.")
        self.put({"kind": "user", "text": said, "how": "wish" if stage == "agree" else "say"})
        if stage == "answered" and self.sheet["agreed"]:  # a quick task that was only talk: what is said now is the work
            self.became(said)
        if stage == "agree" or stage == "new" or not self.sheet["agreed"]:
            return self.go(self.plan, said)
        self.reopen()
        self.sheet["check"] = None
        fresh = not self.sheet["sessions"].get(self.sheet["writer"])  # another writer takes over: it needs the whole sheet
        self.go(self.work, f"{prompts.work(self.task, self.words, self.sheet)}\n\nViệc tiếp theo, lời của người dùng:\n{prompts.quoted(said)}" if fresh
                else prompts.follow_up(said, self.sheet))
        return None

    def reopen(self) -> None:
        """More work on it. What is committed is behind it: the next list of changes begins there."""
        with self.lock:
            if self.sheet["commit"]:
                self.sheet["base"] = ""
            self.sheet.update(rounds=0, accepted="", commit="")

    def answer(self, ask: str, how: str, note: str = "", answers: dict | None = None) -> None:
        if how not in ("yes", "stay", "no"):
            raise Problem("App không hiểu câu trả lời này.")
        given = {str(k): v if isinstance(v, str) else [str(x) for x in v] for k, v in (answers or {}).items() if isinstance(v, (str, list))}
        if not self.run or not self.run.answer(ask, how, note, given):
            raise Problem("Câu này đã qua rồi.")
        if given or note.strip():
            words = [", ".join(v) if isinstance(v, list) else v for v in given.values()]
            self.put({"kind": "user", "text": "\n".join([*words, *([note.strip()] if note.strip() else [])]), "how": "answer"})

    def stop(self, reason: str = "") -> None:
        self.reason = reason
        with self.desk.lock:
            if self.sheet["stage"] == "queued":
                left = self.sheet.get("queued") or {"what": "work", "args": [prompts.GO_ON if self.sheet["sessions"].get(self.sheet["writer"]) else prompts.work(self.task, self.words, self.sheet)]}
                self.stage("stopped", reason or "Bạn đã đưa việc này ra khỏi hàng chờ. Làm tiếp để vào lại.")
                with self.lock:
                    self.sheet.update(halted="queued", left=left)
                    self.save()
                return
        if self.run:
            self.run.stop()
        elif self.proof:
            self.proof.stop()

    def go_on(self) -> None:
        """After a stop, or when something was in the way that is gone now."""
        stage, role = self.sheet["stage"], self.sheet["runs"][-1]["role"] if self.sheet["runs"] else "planner"
        if stage not in ("stopped", "stuck"):
            raise Problem("Việc này không dừng giữa chừng.")
        if stage == "stopped" and self.sheet["halted"] == "queued" and self.sheet.get("left"):
            what = self.sheet.pop("left")
            return self.go(getattr(self, what["what"]), *what["args"])
        if stage == "stopped" and self.sheet["halted"] == "proving":
            return self.go(self.prove, None, True)
        if role == "checker":
            return self.go(self.check)
        if role == "planner" or not self.sheet["agreed"]:
            return self.go(self.plan)
        self.sheet["rounds"] = 0
        return self.go(self.work, prompts.GO_ON if self.sheet["sessions"].get(self.sheet["writer"]) else prompts.work(self.task, self.words, self.sheet))

    def choose(self, **how) -> None:
        with self.lock:
            self.sheet.update(self.chosen(how))
            self.save()

    def prove_now(self, only: list | None = None) -> None:
        if self.sheet["stage"] in LIVE:
            raise Problem("Việc này đang chạy.")
        if self.sheet["accepted"]:
            raise Problem("Việc này đã nghiệm thu.")
        self.go(self.prove, only)

    def check_now(self, tool: str = "") -> None:
        if self.sheet["stage"] in LIVE:
            raise Problem("Việc này đang chạy.")
        if self.sheet["accepted"]:
            raise Problem("Việc này đã nghiệm thu.")
        if tool and tool not in agents.NAMES:
            raise Problem("Chỉ có Claude và Codex.")
        self.go(self.check, tool)

    def eye(self, criterion: str, ok: bool, note: str = "") -> None:
        if criterion not in [c["id"] for c in self.sheet["criteria"]]:
            raise Problem("Không có tiêu chí này.")
        if self.sheet["accepted"]:
            raise Problem("Việc này đã nghiệm thu.")
        with self.lock:
            self.sheet["eyes"][criterion] = {"ok": ok, "note": note.strip()[:2000], "at": records.now(), "tree": self.shadow.take()}
            self.put({"kind": "eye", "criterion": criterion, "ok": ok, "note": note.strip()[:2000]})
            self.save()
        self.record()

    def doubt(self, ids: list, act: str, note: str = "") -> None:
        """What the second model raised: let the writer look into it, or leave it."""
        chosen = [d for d in self.sheet["doubts"] if d["id"] in ids]
        if not chosen or act not in ("send", "dismiss", "open"):
            raise Problem("Không có chỗ nào được chọn.")
        if act == "send":
            if self.sheet["stage"] in LIVE:
                raise Problem("Việc này đang chạy.")
        with self.lock:
            for d in chosen:
                d.update(state={"send": "sent", "dismiss": "dismissed", "open": "open"}[act], note=note.strip()[:500])
            self.save()
        records.review(self.root, self.task, self.sheet, chosen[0]["check"])
        if act == "send":
            self.put({"kind": "user", "text": "Xem và sửa: " + ", ".join(f"{d['id']} {d['title']}" for d in chosen), "how": "say"})
            self.reopen()
            self.go(self.work, prompts.doubts(chosen))

    # ---------------------------------------------------------------- 6. the end
    def met(self, c: dict, now: str = "") -> bool:
        """Without `now`: as far as the last look at the code goes."""
        def good(x, key, want):
            return bool(x) and x[key] == want and (not now or self.shadow.same(x["tree"], now))
        ran, seen = good(self.sheet["proofs"].get(c["id"]), "state", "pass"), good(self.sheet["eyes"].get(c["id"]), "ok", True)
        return {"command": ran or seen, "screen": ran and seen, "eye": seen}[c["proof"]["kind"]]

    def code(self) -> dict:
        """What this task has changed so far, and which evidence is still about the code as it is now."""
        if not self.sheet["base"]:
            return {"files": [], "fresh": {}, "open": [c["id"] for c in self.sheet["criteria"]], "now": "", "moved": False}
        real = self.shadow.take()
        m = self.mine(real)
        now = m["now"]  # an accepted sheet speaks of what was accepted
        old = {x["tree"] for x in (*self.sheet["proofs"].values(), *self.sheet["eyes"].values())} | ({self.sheet["check"]["tree"]} if self.sheet["check"] else set())
        same = {t: self.shadow.same(t, now) for t in old}
        later = self.shadow.rows(now, real)
        return {"now": now, "moved": any(f["path"] in later for f in m["files"] if not f["records"]), "files": m["files"], "open": [c["id"] for c in self.sheet["criteria"] if not self.met(c, now)],
                "fresh": {**{f"proof:{k}": same[v["tree"]] for k, v in self.sheet["proofs"].items()}, **{f"eye:{k}": same[v["tree"]] for k, v in self.sheet["eyes"].items()},
                          **({"check": same[self.sheet["check"]["tree"]]} if self.sheet["check"] else {})}}

    def patch(self, path: str) -> str:
        m = self.mine()
        f = next((f for f in m["files"] if f["path"] == path), None)
        if not f:
            raise Problem("File này không còn thay đổi nào.")
        return self.shadow.patch(m["before"], m["now"], *{path, f.get("was", path)})

    def record(self) -> None:
        records.verification(self.root, self.task, self.sheet, {c["id"]: True for c in self.sheet["criteria"]})

    def accept(self, anyway: bool = False) -> None:
        if self.sheet["stage"] in LIVE:
            raise Problem("Việc này đang chạy.")
        code = self.code()
        if code["open"] and not anyway:
            raise Problem(f"Còn {len(code['open'])} tiêu chí chưa có chứng cứ: {', '.join(code['open'])}.")
        self.sheet.update(accepted=records.now(), accepted_at=time.time(), accepted_tree=code["now"], accepted_head=self.head())
        self.stage("accepted", f"Còn để ngỏ: {', '.join(code['open'])}" if code["open"] else "")
        records.verification(self.root, self.task, self.sheet, {k[6:]: v for k, v in code["fresh"].items() if k.startswith("proof:")})

    def go_back(self, again: bool = False) -> int:
        """Take the changes of this task out of the folder, and only those; `again` brings them back."""
        if self.sheet["stage"] in LIVE:
            raise Problem("Dừng việc này trước.")
        if self.sheet["commit"]:
            raise Problem(f"Việc này đã commit. Muốn bỏ nó, giao một việc mới: “Gỡ commit {self.sheet['commit']}”.")
        with self.desk.lock:  # nobody else begins in the meantime
            self.desk.free(self.root, self)
            out = self.turns()[-1:] if again else self.turns()
            if not out or again != bool(self.sheet["undone"]):
                raise Problem("Không có gì để trả lại.")
            now = self.shadow.take()
            rest, clash = self.without(out, now)
            paths = {p for t in out for p in self.shadow.rows(t["from"], t["to"])}
            files = [f for f in self.shadow.files(rest, now) if not f["records"] and {f["path"], f.get("was", f["path"])} & paths]
            for f in files:
                if f["path"] in clash:
                    raise Problem(f"Việc “{clash[f['path']]}” đã sửa tiếp trên phần của việc này ở {f['path']}, nên app không tách ra được. Trả lại việc đó trước, hoặc giao agent gỡ phần của việc này.")
            if not files:
                raise Problem("Không có gì để trả lại.")
            self.shadow.put_back(rest, files)
            self.sheet["turns"].append({"at": time.time(), "from": now, "to": self.shadow.take()})
            self.sheet["undone"] = "" if again else now
        self.put({"kind": "note", "text": f"Đã {'lấy lại' if again else 'trả'} {len(files)} file {'của việc này' if again else 'về như trước khi làm'}."})
        self.save()
        return len(files)

    def without(self, out: list[dict], now: str) -> tuple[str, dict]:
        """The folder as if these turns had not been: (snapshot, {path: the task that built on their lines})."""
        last, rest, whose = out[0]["from"], [], []
        for t, j in self.desk.turns(self.root, out[0]["at"]):
            rest.append((last, t["from"]))  # by nobody the app knows: the user, or Git
            whose.append("")
            if not any(t is x for x in out):
                rest.append((t["from"], t["to"]))
                whose.append(j.sheet["title"])
            last = t["to"]
        tree, mixed = self.shadow.plus(out[0]["from"], [*rest, (last, now)])
        named = {p: next((whose[n] for n in sorted(ns) if n < len(whose) and whose[n]), "") for p, ns in mixed.items()}
        return tree, {p: title for p, title in named.items() if title}  # what the user changed on those lines goes with them

    # ---------------------------------------------------------------- the project's own Git: only when the user says so
    def to_commit(self) -> dict:
        """{files, message, branch, git, rest}. A file is {path, how, also?, you?}: `whole` as it is in the folder, `part` when only some
        of its changes belong to this task, `mixed` when that cannot be told apart. `rest` was in the folder too when the proofs ran,
        and is not in this commit."""
        if not shutil.which("git") or not ws.git(self.root, "rev-parse", "--git-dir"):
            return {"files": [], "message": "", "branch": "", "rest": [], "git": False}
        m, real, files = self.mine(), self.shadow.take(), []
        head = self.head() or self.shadow.git("hash-object", "-t", "tree", "-w", "--stdin").strip()  # before the first commit: an empty folder
        changes, apart, later = self.shadow.rows(m["before"], m["now"]), self.shadow.rows(head, m["before"]), self.shadow.rows(m["now"], real)
        about = {p: f for f in m["files"] for p in {f["path"], f.get("was", f["path"])} if not p.startswith(f"{ws.TASKS}/")}
        for path in sorted(about, key=lambda p: (p.startswith(".workspace/"), p)):
            was, want = changes[path]
            there = apart[path][0] if path in apart else was
            put, clean = (want, True) if there in (was, want) else self.shadow.merged(there, was, want)
            if clean and put == there:
                continue  # committed already
            put, here = put if clean else want, later[path][1] if path in later else want
            how = "mixed" if not clean or about[path].get("mixed") else "whole" if put == here else "part"
            files.append({"path": path, "how": how, "entry": put, **{k: about[path][k] for k in ("also", "you") if k in about[path]}})
        notes = ws.git(self.root, "-c", "core.quotepath=off", "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", f"{ws.TASKS}/{self.task}/")
        prefix = ws.git(self.root, "rev-parse", "--show-prefix").strip()
        files += [{"path": row[3:][len(prefix):], "how": "whole"} for row in notes.split("\0") if row]  # the notes of the task, as they are now
        subjects = ws.git(self.root, "log", "-12", "--format=%s").splitlines()
        typed = sum(1 for s in subjects if re.match(r"\w+(\([^)]*\))?!?: ", s)) * 2 > len(subjects) or not subjects
        kind = {"feature": "feat", "": "feat"}.get(self.sheet["type"], self.sheet["type"])
        title = re.sub(r"\s+", " ", self.sheet["title"]).rstrip(".…")
        return {"files": files, "git": True, "branch": ws.git(self.root, "branch", "--show-current").strip(),
                "rest": sorted(p for p in self.shadow.rows(head, m["now"]) if p not in about and not p.startswith(".workspace/")),
                "message": f"{kind}: {title[:1].lower()}{title[1:]}" if typed else title}

    def commit(self, message: str, files: list) -> str:
        """Exactly what the user accepted, also when others have worked in these files since."""
        if not self.sheet["accepted"] or self.sheet["undone"]:
            raise Problem("Nghiệm thu trước rồi mới commit.")
        about = self.to_commit()
        chosen = [f for f in about["files"] if f["path"] in files]
        if not message.strip() or not chosen:
            raise Problem("Cần lời ghi và ít nhất một file để commit.")
        if any(ws.git(self.root, "rev-parse", "-q", "--verify", x) for x in ("MERGE_HEAD", "CHERRY_PICK_HEAD")):
            raise Problem("Git đang gộp nhánh dở. Làm xong việc gộp trước, rồi commit.")
        whole, parts = [f["path"] for f in chosen if f["how"] == "whole"], [f for f in chosen if f["how"] != "whole"]

        def git(*args: str, given: bytes = b"", index: str = "") -> str:
            env = {**agents.user_env(), **({"GIT_INDEX_FILE": index} if index else {})}
            r = subprocess.run(["git", "-C", str(self.root), "--literal-pathspecs", *args], env=env, input=given, capture_output=True, timeout=300)
            if r.returncode:
                raise Problem(f"Git không nhận: {agents.tail((r.stderr or r.stdout).decode('utf-8', 'replace'), 800)}")
            return r.stdout.decode("utf-8", "replace").strip()
        if not parts:
            git("add", "-A", "--", *whole)
            git("commit", "-m", message.strip(), "--", *whole)
        else:  # through an index of its own: the folder, and what the user has staged of other files, stay as they are
            index, prefix = str(self.dir / "commit.index"), ws.git(self.root, "rev-parse", "--show-prefix").strip()
            git("read-tree", *(["HEAD"] if self.head() else ["--empty"]), index=index)
            if whole:
                git("add", "-A", "--", *whole, index=index)
            for f in parts:
                if f["entry"]:
                    number = git("hash-object", "-w", "--stdin", given=self.shadow.blob(f["entry"][1]))
                    git("update-index", "--add", "--replace", "--cacheinfo", f"{f['entry'][0]},{number},{prefix}{f['path']}", index=index)
                else:
                    git("update-index", "--force-remove", "--", f["path"], index=index)
            git("commit", "-m", message.strip(), index=index)
            git("reset", "-q", "--", *(f["path"] for f in chosen))
            Path(index).unlink(missing_ok=True)
        self.sheet["commit"] = ws.git(self.root, "rev-parse", "--short", "HEAD").strip()
        self.put({"kind": "note", "text": f"Đã commit {len(chosen)} file: {self.sheet['commit']} trên nhánh {about['branch']}."})
        self.save()
        self.desk.bus.put(changed=str(self.root))
        return self.sheet["commit"]

    def report(self) -> str:
        """The sheet as Markdown, for a pull request or a message."""
        s, fresh = self.sheet, self.code()["fresh"]
        lines = [f"## {s['title']}", "", s["understood"] or "", "", "| Tiêu chí | Máy chạy | Bạn xem |", "| --- | --- | --- |"]
        for c in s["criteria"]:
            p, e = s["proofs"].get(c["id"]), s["eyes"].get(c["id"])
            ran = "" if not p else ("✓" if p["state"] == "pass" else "✗") + (f" `{c['proof']['command']}`" if c["proof"]["kind"] == "command" else f" {c['proof']['url']}") \
                + ("" if fresh.get(f"proof:{c['id']}", True) else " (code đã đổi sau đó)")
            lines.append(f"| {c['id']} {c['text']}".replace("\n", " ") + f" | {ran} | {'' if not e else '✓' if e['ok'] else '✗ ' + e['note']} |")
        if s["check"]:
            left = [d for d in s["doubts"] if d["state"] == "open"]
            lines += ["", f"{agents.NAMES[s['check']['tool']]} soi độc lập: {s['check']['summary']}" + (f" Còn {len(left)} chỗ nghi chưa xử lý." if left else "")]
        return "\n".join(lines).strip() + "\n"
