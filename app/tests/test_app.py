"""python3 -m unittest discover -s app/tests   (from the repository's root; no third-party package, no model call)"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import helpers  # noqa: F401 - first: it makes the app's modules importable

import actions
import workspace as ws

WORK = Path(os.path.realpath(tempfile.mkdtemp(prefix="maestro-app-work-")))


def tearDownModule():  # not addModuleCleanup: some 3.9 releases run that when the module before this one ends
    helpers.shutil.rmtree(WORK, True)


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=Linh", "-c", "user.email=linh@example.com", "-C", str(root), *args],
                   check=True, capture_output=True)


def selftest(root):
    r = subprocess.run([sys.executable, str(root / ".workspace/framework/scripts/selftest.py")], capture_output=True, text=True)
    return r.stdout.splitlines()[-1] if r.returncode == 0 else r.stdout


class Projects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = actions.create("Ví điện tử Sen", str(WORK), "maestro-sdlc", "banking")

    def test_new_project_is_a_working_workspace(self):
        p = ws.read_project(self.root)
        self.assertEqual((self.root.name, p["name"], p["kind"], p["domain"]), ("vi-dien-tu-sen", "Ví điện tử Sen", "current", "banking"))
        self.assertFalse(p["version"]["update"])
        self.assertIn(str(self.root), actions.projects())
        self.assertIn("PASS", selftest(self.root))

    def test_create_refuses_what_would_do_harm(self):
        for name, parent, template in (("Ví điện tử Sen", WORK, "maestro-sdlc"), ("", WORK, "maestro-sdlc"), ("x", WORK / "no", "maestro-sdlc"),
                                       ("x", ws.MAESTRO, "maestro-sdlc"), ("x", WORK, "../platform")):
            with self.assertRaises(actions.Problem, msg=f"{name} {parent} {template}"):
                actions.create(name, str(parent), template, "")

    def test_domain_changes_and_keeps_what_the_team_wrote(self):
        root = actions.create("Doi linh vuc", str(WORK), "maestro-adlc", "banking")  # its CLAUDE.md imports AGENTS.md
        before = {n: (root / n).read_text(encoding="utf-8") for n in ("AGENTS.md", "CLAUDE.md")}
        self.assertIn("40-domain-banking.md", before["AGENTS.md"])
        self.assertNotIn("40-domain", before["CLAUDE.md"])
        (root / "AGENTS.md").write_text(before["AGENTS.md"] + "\nOURS: use pnpm.\n", encoding="utf-8")
        rule = root / ws.DOMAIN_RULE.format("banking")
        rule.write_text(rule.read_text(encoding="utf-8") + "\nOURS\n", encoding="utf-8")
        actions.set_domain(root, "banking")
        self.assertIn("OURS", rule.read_text(encoding="utf-8"))
        kept = actions.set_domain(root, "ecommerce")
        self.assertIn("OURS", (root / kept).read_text(encoding="utf-8"))
        text = (root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual((ws.domain_of(root), text.count("maestro domain -->"), "OURS: use pnpm." in text, "banking" in text.split("OURS")[1]),
                         ("ecommerce", 2, True, False))
        actions.set_domain(root, "")
        self.assertEqual((ws.domain_of(root), "40-domain" in (root / "AGENTS.md").read_text(encoding="utf-8")), ("", False))

    def test_domain_survives_an_update(self):
        lock = self.root / ".workspace/install.json"
        record = json.loads(lock.read_text(encoding="utf-8"))
        record["version"], record["files"]["COMMAND.md"] = "0.9.0", "0" * 12
        lock.write_text(json.dumps(record), encoding="utf-8")
        self.assertTrue(ws.read_project(self.root)["version"]["update"])
        plan = actions.update(self.root, "", dry=True)
        self.assertTrue(plan["ok"] and plan["steps"], plan["log"])
        self.assertTrue(ws.read_project(self.root)["version"]["update"], "a plan changes nothing")
        self.assertTrue(actions.update(self.root, "", dry=False)["ok"])
        p = ws.read_project(self.root)
        self.assertEqual((p["version"]["update"], p["domain"]), (False, "banking"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertEqual((self.root / name).read_text(encoding="utf-8").count("<!-- maestro domain -->"), 1, name)

    def test_the_overview_agrees_with_update_py(self):
        r = subprocess.run([sys.executable, str(ws.MAESTRO / "update.py"), str(self.root), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode == 3, ws.read_project(self.root)["version"]["update"], r.stdout)

    def test_install_beside_existing_code(self):
        root = WORK / "old-code"
        root.mkdir()
        (root / "main.py").write_text("print(1)\n")
        self.assertTrue(actions.install(str(root), "maestro-brownfield", "ecommerce", dry=True)["ok"])
        self.assertEqual(ws.kind(root), "none")
        self.assertTrue(actions.install(str(root), "maestro-brownfield", "ecommerce", dry=False)["ok"])
        self.assertEqual((ws.read_project(root)["domain"], (root / "main.py").read_text()), ("ecommerce", "print(1)\n"))


class Tasks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = actions.create("Nhom", str(WORK), "maestro-lite", "")
        cls.words = 'Chuyển tiền: tối đa 20 triệu.\n  "Ghi chú" giữ nguyên; kể cả # dấu này'
        cls.task = actions.new_task(cls.root, cls.words)

    def test_words_stay_unchanged(self):
        t = ws.read_task(self.root, self.task)
        self.assertEqual((t["words"], t["state"], t["phase"], t["title"]), (self.words, "NEW", "waiting", "Chuyển tiền: tối đa 20 triệu."))
        self.assertNotEqual(actions.new_task(self.root, self.words), self.task)
        with self.assertRaises(actions.Problem):
            actions.new_task(self.root, "  \n ")

    def test_a_teammates_branch_is_visible_without_a_checkout(self):
        root = actions.create("Hai nhanh", str(WORK), "maestro-lite", "")
        shared = actions.new_task(root, "Việc chung")
        git(root, "add", "-A"), git(root, "commit", "-qm", "a"), git(root, "branch", "-M", "develop")
        git(root, "checkout", "-qb", "feature/x")
        theirs = actions.new_task(root, "Việc của Linh")
        f = root / ws.TASKS / shared / "task.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace('state: "NEW"', 'state: "IN_DEV"'), encoding="utf-8")
        git(root, "add", "-A"), git(root, "commit", "-qm", "b"), git(root, "checkout", "-q", "develop")
        team = {t["folder"]: (t["branch"], t["author"], t["phase"]) for t in ws.read_project(root)["team"]}
        self.assertEqual(team, {theirs: ("feature/x", "Linh", "waiting"), shared: ("feature/x", "Linh", "building")})
        self.assertEqual(ws.read_task(root, theirs, "feature/x")["words"], "Việc của Linh")
        self.assertIsNone(ws.read_task(root, theirs, "--output=x"))

    def test_broken_files_do_not_break_the_page(self):
        broken = self.root / ws.TASKS / actions.new_task(self.root, "Tệp hỏng") / "task.yaml"
        for text in ("", "state: [", "\x00\xff", "state: IN_DEV\n  bad: : :\n- x"):
            broken.write_text(text, encoding="utf-8")
            ws.read_project(self.root)
        (self.root / ".workspace/local/session-handoff.yaml").write_text("adapter: 5\nopen_questions: 7\nprogress:\n  blocker: \"x\"\n")
        (self.root / ".workspace/install.json").write_text("[]")
        self.assertEqual(ws.read_project(self.root)["kind"], "current")

    def test_files_outside_the_task_stay_closed(self):
        self.assertIsNotNone(ws.read_task_file(self.root, self.task, "task-input.md"))
        (self.root / ws.TASKS / self.task / "link").symlink_to("/etc/hosts")
        for task, name in ((self.task, "../../../project.yaml"), (self.task, "/etc/hosts"), (self.task, "link"), ("..", "index.yaml"), ("", "../index.yaml")):
            self.assertIsNone(ws.read_task_file(self.root, task, name), (task, name))

    def test_going_on_opens_the_users_own_tool_in_the_project(self):
        root = WORK / "it's $(touch hacked) here"
        actions.create("tam", str(WORK), "maestro-lite", "").rename(root)
        task, fake = actions.new_task(root, "Việc"), WORK / "bin"
        fake.mkdir(exist_ok=True)
        (fake / "codex").write_text('#!/bin/sh\npwd\nprintf "%s" "$1"\n')
        (fake / "codex").chmod(0o755)
        r = subprocess.run(["sh", "-c", actions.command_for(root, "codex", task)], capture_output=True, text=True, cwd=WORK,
                           env={"PATH": f"{fake}:/usr/bin:/bin"})
        where, _, said = r.stdout.partition("\n")
        self.assertEqual((Path(where).resolve(), task in said, (WORK / "hacked").exists()), (root.resolve(), True, False), r.stderr)
        for tool, name in (("rm", task), ("claude", "x; rm -rf ~"), ("claude", "../x")):
            with self.assertRaises(actions.Problem):
                actions.command_for(root, tool, name)

    @unittest.skipUnless(sys.platform == "darwin", "Terminal.app")
    def test_the_terminal_gets_a_script_that_runs(self):
        opened, fake = [], WORK / "bin2"
        fake.mkdir()
        (fake / "claude").write_text('#!/bin/sh\npwd\nprintf "%s" "$1"\n')
        (fake / "claude").chmod(0o755)
        done = actions.open_terminal(self.root, "claude", self.task, start=lambda cmd, **_: opened.append(cmd) or SimpleNamespace(returncode=0))
        self.assertTrue(done["opened"])
        self.assertEqual((opened[0][0], Path(opened[0][1]).stat().st_mode & 0o777), ("open", 0o700))
        self.assertIn(str(helpers.STUBS / "shell"), Path(opened[0][1]).read_text(encoding="utf-8"))  # not the real one, with the real claude
        r = subprocess.run([opened[0][1]], capture_output=True, text=True, env={"PATH": f"{fake}:/usr/bin:/bin", "TERM": "dumb"},
                           stdin=subprocess.DEVNULL, start_new_session=True, timeout=30)
        self.assertIn(f"{self.root}\nLàm task {self.task}", r.stdout, r.stderr)


class Opening(unittest.TestCase):
    def test_a_file_in_the_editor_or_the_finder(self):
        root = Path(tempfile.mkdtemp(prefix="maestro-open-", dir=WORK))
        (root / "src").mkdir()
        (root / "src/a.js").write_text("x")
        bin_ = root.parent / f"{root.name}-bin"
        bin_.mkdir()
        (bin_ / "code").write_text("#!/bin/sh\n")
        (bin_ / "code").chmod(0o755)
        opened = []
        start = lambda cmd, **_: opened.append(cmd) or SimpleNamespace(returncode=0)
        path, helpers.agents._env["PATH"] = helpers.agents._env["PATH"], f"{bin_}:/usr/bin:/bin"
        self.addCleanup(helpers.agents._env.__setitem__, "PATH", path)
        self.assertEqual(actions.show_file(root, "src/a.js", "editor", 3, start=start), {"opened": True, "with": "VS Code"})
        self.assertEqual(opened[-1][1:], ["-g", f"{(root / 'src/a.js').resolve()}:3"])
        actions.show_file(root, "src/a.js", "finder", start=start)
        self.assertEqual(opened[-1][-1], str((root / "src/a.js").resolve()) if sys.platform == "darwin" else str((root / "src").resolve()))
        for bad in ("../x", "/etc/passwd", "src/nothing.js"):
            with self.assertRaises(actions.Problem):
                actions.show_file(root, bad, "editor", start=start)
        with self.assertRaises(actions.Problem):
            actions.show_file(root, "src/a.js", "rm", start=start)
        helpers.agents._env["PATH"] = "/usr/bin:/bin"
        self.assertEqual(actions.show_file(root, "src/a.js", "editor", start=start)["with"], "app mặc định")

    def test_sign_in_and_install_in_a_terminal_the_user_watches(self):
        opened = []
        start = lambda cmd, **_: opened.append(cmd) or SimpleNamespace(returncode=0)
        done = actions.set_up("codex", "sign-in", start=start)
        self.assertEqual(done["command"].split()[1:], ["login"])
        self.assertEqual(Path(done["command"].split()[0]).parent, helpers.STUBS)  # the stand-in, never the real one
        self.assertEqual(actions.set_up("claude", "install", start=start)["command"], helpers.agents.INSTALL["claude"])
        if sys.platform == "darwin":
            self.assertIn(helpers.agents.INSTALL["claude"], Path(opened[-1][-1]).read_text())
        switch = actions.set_up("claude", "switch", start=start)["command"]  # out first, so that the sign-in asks which account
        self.assertEqual([part.split()[1:] for part in switch.split("; ")], [["auth", "logout"], ["auth", "login"]])
        for tool, what in (("vim", "sign-in"), ("claude", "rm")):
            with self.assertRaises(actions.Problem):
                actions.set_up(tool, what, start=start)


class Contents(unittest.TestCase):
    def test_every_template_and_domain_is_described(self):
        found = {p.name for p in ws.MAESTRO.glob("maestro-*") if (p / ws.RECORD).is_file()}
        self.assertEqual(found, set(ws.TEMPLATES))
        for d in ws.domains():
            text = (Path(ws.__file__).parent / "domains" / d["id"] / "rules.md").read_text(encoding="utf-8")
            self.assertTrue(d["title"] and d["about"] and len(d["highlights"]) >= 3, d["id"])
            for part in ("# R-040:", "## Applies to", "## Rules", "## Violation handling"):
                self.assertIn(part, text, d["id"])
            # what the user reads when choosing is the same as what the agents get: every rule group, test, and question
            groups = re.findall(r"(?m)^([A-Z][A-Z ]+?)(?: \(.*)?$", text.split("## Rules")[1].split("```")[1])
            asks = [g for g in groups if g.startswith("CONFIRM")]
            self.assertEqual(len(d["groups"]), len(groups) - len(asks), d["id"])
            self.assertTrue(all(g["name"] and g["items"] for g in d["groups"]), d["id"])
            tests = text.split("## Tests that always belong to the work")[1].split("```")[1]
            self.assertEqual(len(d["tests"]), tests.count("\n- "), d["id"])
            self.assertEqual(bool(d["ask"]), bool(asks), d["id"])

    def test_every_workflow_state_has_a_place(self):
        text = (ws.MAESTRO / "platform/.workspace/framework/workflow.md").read_text(encoding="utf-8")
        states = text.split("## 2. Workflow states")[1].split("```")[1].split()[1:]
        self.assertEqual(set(states), set(ws.PHASE_OF))


if __name__ == "__main__":
    unittest.main()
