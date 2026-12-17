"""One run of Claude Code or Codex, against stand-ins that speak the recorded wire formats."""
import os
import shutil
import unittest
from unittest import mock

from helpers import Case, agents, wait

BOTH = ("claude", "codex")


class Runs(Case):
    def run_(self, tool, text="Làm đi", **kw):
        self.events = []
        run = agents.KINDS[tool](self.tmp, self.events.append, **kw)
        run.start(text)
        self.addCleanup(run.stop)
        return run

    def of(self, kind, **match):
        return [e for e in list(self.events) if e["kind"] == kind and all(e.get(k) == v for k, v in match.items())]

    def end(self, run):
        self.assertTrue(run.ended.wait(15), self.events)
        return wait(lambda: self.of("end"))[0]

    def test_work_and_words(self):
        for tool in BOTH:
            with self.subTest(tool):
                shutil.rmtree(self.tmp / "a", ignore_errors=True)
                self.play(**{tool: [[{"say": "Để tôi viết."}, {"write": "a/b.txt", "text": "một\nhai\n"}, {"run": "cat a/b.txt", "why": "xem lại"}]]})
                run = self.run_(tool)
                end = self.end(run)
                self.assertEqual((end["ok"], end["why"], end["text"]), (True, "done", "Xong.\nMAESTRO: done"))
                self.assertEqual((self.tmp / "a/b.txt").read_text(), "một\nhai\n")
                self.assertEqual([e["text"] for e in self.of("say") if not e.get("part")], ["Để tôi viết.", "Xong.\nMAESTRO: done"])
                self.assertTrue(self.of("say", part=True))
                edit = self.of("step", verb="edit")[-1]
                self.assertEqual((edit["target"], edit["state"], edit["added"], edit["removed"]), ("a/b.txt", "ok", 2, 0))
                shell = self.of("step", verb="run")[-1]
                self.assertEqual((shell["target"], shell["state"], shell["out"]), ("cat a/b.txt", "ok", "một\nhai"))
                self.assertEqual(len(self.of("begin")), 1)
                self.assertEqual(self.of("begin")[0]["session"], run.session)
                self.assertEqual([w["name"] for w in self.of("limits")[0]["windows"]], ["5 giờ", "7 ngày"])
                self.assertEqual(end["usage"], {"in": 100, "out": 20})
                self.assertEqual(self.events[-1]["kind"], "end")

    def test_permission(self):
        for tool in BOTH:
            for how, state in (("yes", "ok"), ("stay", "ok"), ("no", "no")):
                with self.subTest(tool=tool, how=how):
                    self.play(**{tool: [[{"run": "echo chạm > touched.txt", "ask": True}]]})
                    (self.tmp / "touched.txt").unlink(missing_ok=True)
                    run = self.run_(tool)
                    ask = wait(lambda: self.of("ask"))[0]
                    self.assertEqual((ask["what"], ask["verb"], ask["target"]), ("permission", "run", "echo chạm > touched.txt"))
                    self.assertFalse([k for k in ask if k.startswith("_")])
                    self.assertTrue(run.answer(ask["id"], how, "dùng file khác" if how == "no" else ""))
                    self.assertFalse(run.answer(ask["id"], "yes"))  # once
                    self.end(run)
                    self.assertEqual((self.tmp / "touched.txt").exists(), how != "no")
                    self.assertEqual(self.of("step", verb="run")[-1]["state"], state)
                    self.assertEqual([e["how"] for e in self.of("settled")], [how])
                    answer = self.log(tool, "answer")[0]
                    if tool == "codex":
                        self.assertEqual(answer["decision"], {"yes": "accept", "stay": "acceptForSession", "no": "decline"}[how])
                    elif how == "stay":  # never into the settings of the project
                        self.assertEqual(answer["updatedPermissions"], [{"type": "setMode", "mode": "acceptEdits", "destination": "session"}])
                    elif how == "no":
                        self.assertIn("dùng file khác", answer["message"])
                    else:
                        self.assertNotIn("updatedPermissions", answer)

    def test_an_edit_shows_what_would_change(self):
        for tool in BOTH:
            with self.subTest(tool):
                (self.tmp / "a.txt").write_text("một\nhai\nba\n", encoding="utf-8")
                (self.tmp / "b.txt").unlink(missing_ok=True)
                self.play(**{tool: [[{"edit": "a.txt", "old": "hai", "new": "hai rưỡi", "ask": True}, {"write": "b.txt", "text": "mới\n", "ask": True}]]})
                run = self.run_(tool)
                ask = wait(lambda: self.of("ask"))[0]
                self.assertEqual((ask["verb"], ask["files"]), ("edit", [{"path": "a.txt", "diff": "@@ -1,3 +1,3 @@\n một\n-hai\n+hai rưỡi\n ba" + "\n" * (tool == "codex")}]))
                run.answer(ask["id"], "yes")
                ask = wait(lambda: self.of("ask")[1:])[0]
                self.assertEqual(ask["files"], [{"path": "b.txt", "diff": "@@ -0,0 +1 @@\n+mới"}])
                run.answer(ask["id"], "yes")
                self.end(run)
                self.assertEqual([(e["target"], e["added"], e["removed"]) for e in self.of("step", state="ok")], [("a.txt", 1, 1), ("b.txt", 1, 0)])

    def test_question(self):
        for tool in BOTH:
            with self.subTest(tool):
                self.play(**{tool: [[{"question": "Màu nào?", "options": ["xanh", "đỏ"]}]]})
                run = self.run_(tool)
                ask = wait(lambda: self.of("ask"))[0]
                q = ask["questions"][0]
                self.assertEqual((q["question"], [o["label"] for o in q["options"]]), ("Màu nào?", ["xanh", "đỏ"]))
                run.answer(ask["id"], "yes", answers={q["id"]: "đỏ"})
                self.assertTrue(self.end(run)["ok"])
                answer = self.log(tool, "answer")[0]
                self.assertEqual(answer["updatedInput"]["answers"] if tool == "claude" else answer["answers"],
                                 {"Màu nào?": "đỏ"} if tool == "claude" else {"q1": {"answers": ["đỏ"]}})

    def test_message_in_the_middle(self):
        for tool in BOTH:
            with self.subTest(tool):
                self.play(**{tool: [[{"say": "Bắt đầu."}, {"hear": 1}, {"say": "Nghe rồi."}]]})
                run = self.run_(tool)
                wait(lambda: self.of("say", text="Bắt đầu."))
                self.assertTrue(run.say("Nhớ thêm tiếng Việt"))
                self.assertTrue(self.end(run)["ok"])
                self.assertEqual(self.log(tool, "heard"), ["Nhớ thêm tiếng Việt"])
                self.assertTrue(self.of("say", text="Nghe rồi."))

    def test_data_in_an_agreed_form(self):
        schema = {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"], "additionalProperties": False}
        for tool in BOTH:
            with self.subTest(tool):
                self.play(**{tool: [[{"data": {"n": 3}}]]})
                self.assertEqual(self.end(self.run_(tool, schema=schema))["data"], {"n": 3})
        self.assertEqual(self.log("codex", "params")[-1]["outputSchema"], schema)

    def test_stop(self):
        for tool in BOTH:
            with self.subTest(tool):
                self.play(**{tool: [[{"run": "true"}, {"sleep": "stop"}]]})
                run = self.run_(tool)
                wait(lambda: self.of("step", state="ok"))
                run.stop()
                end = self.end(run)
                self.assertEqual((end["ok"], end["why"]), (False, "stopped"))
                self.assertIsNotNone(run.process.wait(15))

    def test_stop_settles_what_waits(self):
        self.play(claude=[[{"run": "true", "ask": True}]])
        run = self.run_("claude")
        wait(lambda: self.of("ask"))
        run.stop()
        self.end(run)
        self.assertEqual(self.of("settled")[0]["how"], "gone")
        self.assertEqual(self.of("step")[-1]["state"], "no")

    def test_crash_and_missing_program(self):
        for tool in BOTH:
            with self.subTest(tool):
                self.play(**{tool: [[{"crash": 3, "text": "hết đĩa"}]]})
                end = self.end(self.run_(tool))
                self.assertEqual((end["ok"], end["why"], end["text"]), (False, "error", "hết đĩa"))
        path, agents._env["PATH"] = agents._env["PATH"], str(self.tmp)
        try:
            end = self.end(self.run_("claude"))
        finally:
            agents._env["PATH"] = path
        self.assertEqual(end["why"], "error")
        self.assertIn("claude", end["text"])

    def test_causes_that_the_user_can_act_on(self):
        self.play(claude=[[{"limit": 1}]], codex=[[{"error": '{"type":"error","status":400,"error":{"message":"The \'x\' model is not supported when using Codex with a ChatGPT account."}}'}]])
        end = self.end(self.run_("claude"))
        self.assertEqual((end["why"], end["text"]), ("limit", "You've hit your limit · resets 3pm"))
        end = self.end(self.run_("codex"))
        self.assertEqual((end["why"], end["text"]), ("model", "The 'x' model is not supported when using Codex with a ChatGPT account."))
        self.assertEqual(self.end(self.run_("codex", session="gone"))["why"], "lost")

    def test_rights(self):
        self.play(claude=[[], [], []], codex=[[], [], []])
        for mode, flag in (("ask", "manual"), ("edits", "acceptEdits"), ("auto", "auto")):
            self.end(self.run_("claude", mode=mode))
            args = self.log("claude", "args")[-1]
            self.assertEqual(args[args.index("--permission-mode") + 1], flag)
        for mode, box in (("ask", "read-only"), ("edits", "workspace-write"), ("auto", "workspace-write")):
            self.end(self.run_("codex", mode=mode))
            asked = [x["params"] for x in self.log("codex") if x.get("call") == "thread/start"][-1]
            self.assertEqual((asked["sandbox"], asked["approvalPolicy"], asked.get("approvalsReviewer")), (box, "on-request", "auto_review" if mode == "auto" else None))

    def test_reader_cannot_write(self):
        self.play(claude=[[]], codex=[[]])
        self.end(self.run_("claude", look_only=True, mode="auto"))
        args = self.log("claude", "args")[-1]
        self.assertEqual((args[args.index("--tools") + 1], args[args.index("--permission-mode") + 1]), ("Read,Grep,Glob", "dontAsk"))
        self.end(self.run_("codex", look_only=True, mode="auto"))
        asked = [x["params"] for x in self.log("codex") if x.get("call") == "thread/start"][-1]
        self.assertEqual((asked["sandbox"], asked["approvalPolicy"]), ("read-only", "never"))

    def test_resume_model_effort_guide(self):
        self.play(claude=[[]], codex=[[]])
        self.end(self.run_("claude", session="s-1", model="haiku", effort="low", guide="Ngắn gọn"))
        args = self.log("claude", "args")[-1]
        self.assertEqual([args[args.index(f) + 1] for f in ("--resume", "--model", "--effort", "--append-system-prompt")], ["s-1", "haiku", "low", "Ngắn gọn"])
        self.end(self.run_("codex", session="s-2", model="gpt-stub", effort="low", guide="Ngắn gọn"))
        asked = [x["params"] for x in self.log("codex") if x.get("call") == "thread/resume"][-1]
        self.assertEqual((asked["threadId"], asked["model"], asked["developerInstructions"]), ("s-2", "gpt-stub", "Ngắn gọn"))
        self.assertEqual(self.log("codex", "params")[-1]["effort"], "low")

    def test_signed_in_or_not(self):
        self.play()
        self.assertEqual((agents.account("claude"), agents.account("codex")), (
            {"signed": True, "who": "thu@example.invalid, gói Max"}, {"signed": True, "who": "tài khoản ChatGPT"}))
        agents._env["STUB_SIGNED"] = "no"
        self.addCleanup(agents._env.pop, "STUB_SIGNED", None)
        self.assertEqual((agents.account("claude"), agents.account("codex")), ({"signed": False, "who": ""}, {"signed": False, "who": ""}))
        for said in ("Not logged in · Please run /login", "Invalid API key · Please run /login", "401 Unauthorized"):
            self.assertTrue(agents.LOGIN.search(said), said)
        self.assertFalse(agents.LOGIN.search("You've hit your limit · resets 3pm"))

    def test_models_and_versions(self):
        self.assertEqual((agents.version("claude"), agents.version("codex")), ("2.1.0", "0.147.0"))
        self.assertEqual([(m["id"], m["usual"]) for m in agents.models("claude", self.tmp)], [("", True), ("haiku", False)])
        self.assertEqual([(m["id"], m["efforts"]) for m in agents.models("codex", self.tmp)], [("gpt-stub", ["low"])])

    def test_the_environment_of_the_users_terminal(self):
        shell = self.tmp / "shell"
        shell.write_text("#!/bin/sh\necho Chào bạn\nexport PATH=/theirs/bin:$PATH THEIR_TOOLS=/theirs SHLVL=3 MAESTRO_X=1\nshift\nexec /bin/sh -c \"$@\"\n")
        shell.chmod(0o755)
        with mock.patch.object(agents, "_env", None), mock.patch.dict(os.environ, {"SHELL": str(shell), "PATH": "/usr/bin:/bin", "MAESTRO_HOME": "x"}):
            env = agents.user_env()  # started in a terminal: what it has already comes first
            self.assertEqual((env["PATH"].split(":")[0], "THEIR_TOOLS" in env, "MAESTRO_HOME" in env), ("/usr/bin", False, False))
            self.assertIn("/theirs/bin", env["PATH"].split(":"))
        with mock.patch.object(agents, "_env", None), mock.patch.dict(os.environ, {"SHELL": str(shell), "PATH": "/usr/bin:/bin", "MAESTRO_DESKTOP": "1"}):
            os.environ.pop("LANG", None)
            env = agents.user_env()  # opened from the Finder: the shell knows better
            self.assertEqual((env["PATH"].split(":")[0], env["THEIR_TOOLS"], env["LANG"], "MAESTRO_DESKTOP" in env), ("/theirs/bin", "/theirs", "en_US.UTF-8", False))
        self.assertEqual(agents.ask_shell({"SHELL": "/usr/bin/false"}), {})
        self.assertEqual(agents.ask_shell({"SHELL": "/nothing/here"}), {})

    def test_small_things(self):
        self.assertEqual(agents.unwrapped('/bin/zsh -lc "npm test"'), "npm test")
        self.assertEqual(agents.unwrapped("bash -c 'a && b'"), "a && b")
        self.assertEqual(agents.unwrapped("ls -la"), "ls -la")
        self.assertEqual(agents.tail("\x1b[32mok\x1b[0m\n"), "ok")
        self.assertEqual(agents.count("--- a\n+++ b\n+x\n+y\n-z\n c"), (2, 1))
        self.assertNotIn("CLAUDECODE", agents.user_env())
        self.assertIn(os.path.dirname(os.path.realpath(agents.find("claude"))), str(agents.find("claude")))


if __name__ == "__main__":
    unittest.main()
