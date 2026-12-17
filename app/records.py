"""What the app writes into a project's .workspace/: the same files that an agent in a terminal reads and writes, so the
work goes on there, or at a teammate's, without the app.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import workspace as ws

STATE = ".workspace/local/workflow-state.yaml"
NAMES = {"claude": "Claude", "codex": "Codex"}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dump(value, depth: int = 0) -> str:
    """YAML for plain data. Text is quoted as in JSON, which every YAML reader takes."""
    pad, lines = "  " * depth, []
    if isinstance(value, dict):
        for k, v in value.items():
            lines.append(f"{pad}{k}:\n{dump(v, depth + 1)}" if isinstance(v, (dict, list)) and v else f"{pad}{k}: {scalar(v)}")
    else:
        for v in value:
            if isinstance(v, dict) and v:
                lines.append(f"{pad}- {dump(v, depth + 1).lstrip()}")
            else:
                lines.append(f"{pad}- {scalar(v)}")
    return "\n".join(lines)


def scalar(v) -> str:
    return "null" if v is None else "[]" if v == [] else "{}" if v == {} else json.dumps(v, ensure_ascii=False)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    part.replace(path)


def put_line(text: str, key: str, value) -> str:
    """One top-level line of a YAML file, the rest unchanged."""
    line = f"{key}: {scalar(value)}"
    new, n = re.subn(rf"(?m)^{key}:[^\n]*$", lambda _: line, text, count=1)
    return new if n else f"{line}\n{text}"


def folder(root: Path, task: str) -> Path:
    return Path(root) / ws.TASKS / task


def set_state(root: Path, task: str, state: str, note: str, by: str = "app") -> None:
    """The state of a task, with one more line in its history."""
    path = folder(root, task) / "task.yaml"
    if not path.is_file():
        return
    text, at = path.read_text(encoding="utf-8"), now()
    old = re.search(r"(?m)^state:[ \t]*[\"']?([\w]+)", text)
    if old and old.group(1) == state:
        return
    text = put_line(put_line(text, "state", state), "updated_at", at)
    item = dump([{"at": at, "by": by, "from": old.group(1) if old else None, "to": state, "note": note}], 1)
    m = re.search(r"(?m)^history:[ \t]*(\[\])?[ \t]*\n((?:[ \t]+[^\n]*\n|[ \t]*\n)*)", text if text.endswith("\n") else text + "\n")
    text = text if text.endswith("\n") else text + "\n"
    if m:
        kept = m.group(2).rstrip("\n")
        text = f"{text[:m.start()]}history:\n{kept + chr(10) if kept else ''}{item}\n{text[m.end():]}"
    else:
        text += f"\nhistory:\n{item}\n"
    write(path, text)


def activate(root: Path, task: str | None, state: str) -> None:
    """Where this machine stands. The guards read it before they let an agent edit the product."""
    path = Path(root) / STATE
    text = ws.read_text(path)
    if not text:
        text = ws.read_text(Path(root) / ".workspace/framework/templates/workflow-state.template.yaml") or "version: 1\n"
    for key, value in (("active_task_id", task), ("current_state", state), ("updated_at", now()), ("updated_by", "maestro-app"),
                       ("reason", "Đang làm trong app Maestro" if task else "Không có việc nào đang làm")):
        text = put_line(text, key, value)
    write(path, text)


def hand_over(root: Path, task: str, tool: str, state: str, step: str, question: str = "") -> None:
    """So that "go on" in a terminal finds the place (R-027). The project's own script writes the file."""
    script = Path(root) / ".workspace/framework/scripts/session-handoff.py"
    if not script.is_file():
        return
    cmd = [sys.executable, "-B", str(script), "--adapter", tool, "--state", state, "--task", task, "--step", step[:400], "--owner", "coordinator",
           "--read", f"{ws.TASKS}/{task}/task-input.md", f"{ws.TASKS}/{task}/task-analysis.yaml", "--unblocked", "--open-question", *([question[:400]] if question else [])]
    subprocess.run(cmd, cwd=str(root), capture_output=True, stdin=subprocess.DEVNULL, timeout=30)


def analysis(root: Path, task: str, sheet: dict) -> None:
    write(folder(root, task) / "task-analysis.yaml", dump({
        "task_id": task, "source_type": "text", "created_at": now(), "analyzed_by": f"{NAMES[sheet['writer']]} trong app Maestro",
        "intent": {"fix": "bugfix", "chore": "ops"}.get(sheet["type"], sheet["type"] or "feature"), "summary": sheet["understood"],
        "acceptance_criteria": [{"id": c["id"], "description": c["text"], "critical": c["critical"],
                                 "proof": {k: v for k, v in c["proof"].items() if v}} for c in sheet["criteria"]],
        "approval": {"by": "user", "at": sheet["agreed"], "where": "app Maestro"},
        "requires_user_clarification": False,
        "answered_questions": [{"question": q["question"], "answer": q["answer"]} for q in sheet["questions"] if q.get("answer")],
        "planned_steps": sheet["steps"], "risks": sheet["risks"]}) + "\n")


def criteria_of(root: Path, task: str) -> list[dict]:
    """The criteria that an agent, or the app on another machine, has written down."""
    found = []
    for i, c in enumerate(ws.read_yaml(folder(root, task) / "task-analysis.yaml").get("acceptance_criteria") or [], 1):
        if isinstance(c, dict) and plain(c.get("description")):
            p = c.get("proof") if isinstance(c.get("proof"), dict) else {}
            proof = {k: plain(p.get(k)) for k in ("command", "url", "serve", "look")}
            kind = p.get("kind") if p.get("kind") in ("command", "screen") else "eye"
            found.append({"id": plain(c.get("id")) or f"AC-{i:02d}", "text": plain(c["description"]), "critical": c.get("critical") is not False,
                          "proof": {"kind": kind, **proof}})
    return found


def plain(value) -> str:
    """The small YAML reader leaves the escapes of a quoted text as they are."""
    text = ws.text_of(value)
    if "\\" in text:
        try:
            return json.loads(f'"{text}"')
        except ValueError:
            pass
    return text


def verification(root: Path, task: str, sheet: dict, fresh: dict) -> None:
    """The evidence, in the form of the framework: what the app ran, what the user saw."""
    ran, saw, left = [], [], []
    for c in sheet["criteria"]:
        p, eye = sheet["proofs"].get(c["id"]), sheet["eyes"].get(c["id"])
        if p:
            how = f"`{c['proof']['command']}` thoát mã {p.get('exit')}" if c["proof"]["kind"] == "command" else f"mở {c['proof']['url']} ở 360, 768, 1280 px"
            ran.append(f"{c['id']}: {'đạt' if p['state'] == 'pass' else 'chưa đạt'}, app {how}, {p['at']}{'' if fresh.get(c['id'], True) else ', code đã đổi sau đó'}")
        if eye:
            saw.append(f"{c['id']}: người dùng {'đã xem và nhận' if eye['ok'] else 'chưa nhận'}, {eye['at']}{': ' + eye['note'] if eye.get('note') else ''}")
        if c["proof"]["kind"] != "command" and not (eye and eye["ok"]):
            left.append(f"{c['id']}: {c['text']}")
    states = [sheet["proofs"][c["id"]]["state"] for c in sheet["criteria"] if c["id"] in sheet["proofs"]]
    write(folder(root, task) / "verification.yaml", dump({
        "schema_version": "1.0", "task_id": task, "implementation_status": "complete" if sheet["accepted"] else "in_progress",
        "verification": {"owner": "shared",
                         "agent": {"status": "not_run" if not states else "passed" if set(states) == {"pass"} else "failed", "evidence": ran, "unavailable_reasons": []},
                         "user": {"status": "confirmed" if sheet["accepted"] else "pending", "required_checks": left, "evidence": saw}},
        "completion": {"status": "verified" if sheet["accepted"] and not left and set(states) <= {"pass"} else
                       "implemented_pending_user_verification" if not sheet["accepted"] else "accepted_with_open_points"}}) + "\n")


def review(root: Path, task: str, sheet: dict, number: int) -> None:
    """What the second model said, in the form of a craft review (R-029-05)."""
    c, level = sheet["check"], {"blocks": "MUST", "should": "SHOULD", "minor": "MAY"}
    mine = [d for d in sheet["doubts"] if d["check"] == number]
    write(folder(root, task) / f"reviews/code-{number:02d}.yaml", dump({
        "schema_version": "1.0", "task_id": task, "gate": "code", "author": NAMES[sheet["writer"]], "reviewer": NAMES[c["tool"]], "fresh_context": True,
        "reviewed_at": c["at"], "verdict": "changes_required" if any(d["level"] == "blocks" for d in mine) else "approve_with_findings" if mine else "approve",
        "verdict_reason": c["summary"],
        "findings": [{"id": d["id"], "level": level[d["level"]], "location": f"{d['file']}:{d['line']}", "problem": f"{d['title']}. {d['problem']}", "fix": d["fix"],
                      "disposition": {"open": "open", "sent": "fixed", "dismissed": "justified"}[d["state"]], "disposition_note": d.get("note", "")} for d in mine]}) + "\n")
