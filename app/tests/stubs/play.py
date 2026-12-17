"""What the two stand-ins share: the file STUB_PLAY says what each turn does, so the tests need no model and no login.

{"claude": [[action, ...], ...], "codex": [...]}: one list of actions per start of the program. Everything that a stand-in
was told goes into STUB_PLAY.log, one JSON line per start.
"""
import difflib
import json
import os
import sys
from pathlib import Path

PLAY = Path(os.environ["STUB_PLAY"])


def turn(tool):
    """The actions for this start, and its number."""
    counter = PLAY.with_suffix(f".{tool}.n")
    number = int(counter.read_text()) if counter.exists() else 0
    counter.write_text(str(number + 1))
    turns = json.loads(PLAY.read_text(encoding="utf-8")).get(tool) or []
    return turns[number] if number < len(turns) else [{"end": "Không còn gì để diễn.\nMAESTRO: done"}]


def log(tool, **what):
    with open(str(PLAY) + ".log", "a", encoding="utf-8") as f:
        f.write(json.dumps({"tool": tool, "cwd": os.getcwd(), **what}, ensure_ascii=False) + "\n")


def out(message):
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


def read_file(path):
    return Path(path).read_text(encoding="utf-8") if Path(path).exists() else None


def patch(was, now):
    """Without the two lines that name the file."""
    return list(difflib.unified_diff((was or "").splitlines(), now.splitlines(), lineterm=""))[2:]
