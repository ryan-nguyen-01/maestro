"""Shared by the tests: a home and projects in a temporary folder, and the two stand-ins for Claude Code and Codex."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
if "MAESTRO_APP_HOME" not in os.environ:
    os.environ["MAESTRO_APP_HOME"] = tempfile.mkdtemp(prefix="maestro-app-home-")

# No test may reach the real claude or codex: they would work on the user's account. The stand-ins come first in PATH, and
# the stand-in for the shell keeps it that way.
STUBS = APP / "tests/stubs"
os.environ.update(SHELL=str(STUBS / "shell"), PATH=os.pathsep.join([str(STUBS), os.environ["PATH"]]))

import agents  # noqa: E402

agents._env = dict(agents.user_env())
for tool in agents.NAMES:
    assert Path(agents.find(tool)).parent == STUBS, f"a test would start the real {tool}"


def wait(check, seconds: float = 15):
    """The value of check() as soon as it is true."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = check()
        if found:
            return found
        time.sleep(0.02)
    raise AssertionError("waited too long")


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="maestro-app-")))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def play(self, **turns):
        """What the stand-ins do, one list of actions per start."""
        path = self.tmp / "play.json"
        for old in self.tmp.glob("play*"):
            old.unlink()
        path.write_text(json.dumps(turns, ensure_ascii=False), encoding="utf-8")
        agents._env["STUB_PLAY"] = str(path)

    def log(self, tool="", key=""):
        """What the stand-ins were told."""
        path = self.tmp / "play.json.log"
        lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        return [x[key] if key else x for x in lines if tool in ("", x["tool"]) and (not key or key in x)]


def small_project(root: Path, git: bool = True) -> Path:
    """A folder with just the parts of Maestro that a task needs."""
    platform = APP.parent / "platform/.workspace/framework"
    for part in ("templates/workflow-state.template.yaml", "scripts/session-handoff.py", "scripts/agent-activity.py",
                 "scripts/status-dashboard.py"):
        (root / ".workspace/framework" / part).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(platform / part, root / ".workspace/framework" / part)
    (root / ".workspace/framework/manifest.yaml").write_text("version: 3\n")
    (root / ".gitignore").write_text(".workspace/local/*\n")
    (root / "app.txt").write_text("cũ\n", encoding="utf-8")
    if git:
        run_git(root, "init", "-q", "-b", "main")
        for key, value in (("user.name", "Thử"), ("user.email", "thu@example.invalid"), ("commit.gpgsign", "false")):
            run_git(root, "config", key, value)
        run_git(root, "add", "-A")
        run_git(root, "commit", "-qm", "feat: bắt đầu")
    return root


def run_git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout
