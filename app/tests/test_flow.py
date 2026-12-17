"""A task from the user's words to their acceptance, with stand-ins for Claude Code and Codex."""
import json
import unittest

from helpers import Case, agents, run_git, small_project, wait

import flow
import paper
import prove
import workspace as ws
from actions import Problem

PLAN = {"understood": "Đổi chữ trong app.txt", "type": "fix", "steps": ["Sửa file"], "risks": [], "questions": [{"question": "Chữ nào?", "options": ["mới", "khác"]}],
        "criteria": [{"text": "app.txt có chữ mới", "critical": True, "proof": {"kind": "command", "command": "grep -q mới app.txt", "url": "", "serve": "", "look": ""}},
                     {"text": "Đọc thấy dễ chịu", "critical": False, "proof": {"kind": "eye", "command": "", "url": "", "serve": "", "look": "Mở app.txt"}}]}
CLEAN = {"summary": "Ổn.", "criteria": [{"id": "AC-01", "verdict": "met", "why": "có chữ mới", "where": "app.txt:1"}], "doubts": []}
DOUBT = {"title": "Mất dòng cũ", "level": "should", "file": "app.txt", "line": 1, "problem": "Dòng cũ bị ghi đè", "how_to_see": "Mở file", "fix": "Giữ lại dòng cũ"}
GOOD, BAD = {"write": "app.txt", "text": "mới\n"}, {"write": "app.txt", "text": "sai\n"}


class Tasks(Case):
    def setUp(self):
        super().setUp()
        self.root = small_project(self.tmp / "dự án")
        self.desk = flow.Desk()
        self.addCleanup(self.desk.close)

    def give(self, words="Đổi chữ trong app.txt thành mới. Giữ tiếng Việt.", **how):
        self.job = self.desk.job(self.root, self.desk.give(self.root, words, **how))
        return self.job

    def until(self, *stages, job=None):
        job = job or self.job
        wait(lambda: job.sheet["stage"] in stages or job.sheet["stage"] in ("stuck", "stopped"), 30)
        self.assertIn(job.sheet["stage"], stages, (job.sheet["why"], job.thread[-4:]))
        return job.sheet

    def agree(self, job=None, **how):
        job = job or self.job
        self.until("agree", job=job)
        job.agree(job.sheet["criteria"], {"Chữ nào?": "mới"}, **how)
        return job

    def yaml(self, name):
        return ws.read_yaml(self.root / ws.TASKS / self.job.task / name)

    def test_a_greeting_is_answered_and_what_follows_may_be_work(self):
        hello = {**{k: v for k, v in PLAN.items()}, "reply": "Chào bạn! Bạn muốn làm gì trong dự án này?", "type": "chore", "criteria": [],
                 "steps": [], "questions": [], "understood": ""}
        self.play(claude=[[{"data": hello}], [{"data": PLAN}]])
        job = self.give("hi")
        self.until("answered")
        self.assertEqual([e["text"] for e in job.thread if e["kind"] == "reply"], ["Chào bạn! Bạn muốn làm gì trong dự án này?"])
        self.assertEqual((job.needs(), job.sheet["criteria"], job.brief()["phase"]), ([], [], "done"))  # nothing waits for the user
        wait(lambda: self.yaml("task.yaml")["state"] == "DONE")  # the record follows the sheet a moment later
        self.assertIn("lời chào", self.log("claude", "prompt")[0])
        job.say("Đổi chữ trong app.txt thành mới.")
        self.until("agree")
        self.assertEqual((job.words, job.sheet["title"]), ("Đổi chữ trong app.txt thành mới.", "Đổi chữ trong app.txt thành mới."))
        self.assertEqual(ws.read_text(self.root / ws.TASKS / job.task / "task-input.md"), "Đổi chữ trong app.txt thành mới.\n")
        planner = self.log("claude", "args")[1]
        self.assertEqual(planner[planner.index("--resume") + 1], self.log("claude", "session")[0])  # it remembers the talk
        self.assertIn("Người dùng nói tiếp", self.log("claude", "prompt")[1])
        wait(lambda: self.yaml("task.yaml")["state"] == "ANALYZED")  # the record follows the sheet a moment later

    def test_a_greeting_in_a_quick_task(self):
        self.play(claude=[[{"end": "Chào bạn! Bạn muốn làm gì?\nMAESTRO: answer"}], [GOOD, {"end": "Đã đổi.\nMAESTRO: done"}]])
        job = self.give("hi", care="quick", checks=["grep -q mới app.txt"])
        self.until("answered")
        self.assertEqual([e["text"] for e in job.thread if e["kind"] == "reply"], ["Chào bạn! Bạn muốn làm gì?"])
        job.say("Đổi chữ trong app.txt thành mới.")
        self.until("review")
        self.assertEqual((job.words, job.sheet["proofs"]["AC-02"]["state"]), ("Đổi chữ trong app.txt thành mới.", "pass"))

    def test_a_question_about_the_sheet_keeps_the_sheet(self):
        self.play(claude=[[{"data": PLAN}], [{"data": {**PLAN, "reply": "Tiêu chí 2 là để bạn tự đọc lại.", "criteria": []}}]])
        job = self.give()
        before = self.until("agree")["criteria"]
        job.say("Sao lại có tiêu chí 2?")
        wait(lambda: any(e["kind"] == "reply" for e in job.thread))
        self.assertEqual((self.until("agree")["criteria"], job.sheet["title"]), (before, "Đổi chữ trong app.txt thành mới."))

    def test_a_computer_where_nobody_signed_in(self):
        self.play(claude=[[{"signed_out": 1}]])
        self.give()
        self.assertIn("chưa đăng nhập trên máy này", self.until("stuck")["why"])

    def test_from_words_to_a_commit(self):
        self.play(claude=[[{"data": PLAN}], [GOOD, {"end": "Đã đổi chữ.\nMAESTRO: done"}]])
        job = self.give(mode="auto")
        sheet = self.until("agree")
        self.assertEqual([(c["id"], c["proof"]["kind"]) for c in sheet["criteria"]], [("AC-01", "command"), ("AC-02", "eye")])
        wait(lambda: self.yaml("task.yaml")["state"] == "ANALYZED")  # the record follows the sheet a moment later
        self.assertEqual((self.root / "app.txt").read_text(encoding="utf-8"), "cũ\n")  # nothing before the user's yes
        self.assertEqual(job.needs()[0]["kind"], "agree")
        self.agree()
        sheet = self.until("review")
        self.assertEqual((sheet["proofs"]["AC-01"]["state"], sheet["proofs"]["AC-01"]["exit"], sheet["rounds"], sheet["said"]), ("pass", 0, 0, "Đã đổi chữ."))
        planner, writer = self.log("claude", "args")
        self.assertIn("--json-schema", planner)
        self.assertEqual(planner[planner.index("--tools") + 1], "Read,Grep,Glob")
        self.assertEqual(writer[writer.index("--resume") + 1], self.log("claude", "session")[0])  # it remembers what it read
        self.assertEqual(writer[writer.index("--permission-mode") + 1], "auto")
        for prompt in self.log("claude", "prompt"):
            self.assertIn("Đổi chữ trong app.txt thành mới. Giữ tiếng Việt.", prompt)
        self.assertIn("Chữ nào? → mới", self.log("claude", "prompt")[1])
        state = ws.read_yaml(self.root / ".workspace/local/workflow-state.yaml")
        self.assertEqual((state["active_task_id"], state["current_state"]), (job.task, "DEV_VERIFYING"))
        self.assertEqual(job.code()["open"], ["AC-02"])
        self.assertEqual([(f["path"], f["state"]) for f in job.code()["files"] if not f["records"]], [("app.txt", "M")])
        self.assertIn("+mới", job.patch("app.txt"))
        with self.assertRaisesRegex(Problem, "AC-02"):
            job.accept()
        job.eye("AC-02", True)
        job.accept()
        self.assertEqual(self.until("accepted")["why"], "")
        task = self.yaml("task.yaml")
        self.assertEqual((task["state"], [h["to"] for h in task["history"]]), ("DONE", [
            "NEW", "READY_FOR_ANALYSIS", "ANALYZED", "IN_DEV", "DEV_VERIFYING", "QC_READY", "DONE"]))
        done = self.yaml("verification.yaml")
        self.assertEqual((done["completion"]["status"], done["verification"]["agent"]["status"], done["verification"]["user"]["status"]), ("verified", "passed", "confirmed"))
        self.assertIsNone(ws.read_yaml(self.root / ".workspace/local/workflow-state.yaml")["active_task_id"])
        run_git(self.root, "commit", "--allow-empty", "-qm", "fix: gì đó")
        (self.root / "riêng.txt").write_text("của tôi")
        run_git(self.root, "add", "riêng.txt")
        about = job.to_commit()
        self.assertEqual((about["message"], about["branch"], about["rest"]), ("fix: đổi chữ trong app.txt thành mới", "main", []))
        files = [f["path"] for f in about["files"]]
        self.assertEqual({f.split("/")[-1] for f in files}, {"app.txt", "task.yaml", "task-input.md", "task-analysis.yaml", "verification.yaml"})
        self.assertEqual({f["how"] for f in about["files"]}, {"whole"})
        job.commit(about["message"], files)
        self.assertEqual(run_git(self.root, "status", "--porcelain").split("\n")[0], "A  riêng.txt")  # still the user's own, and still staged
        self.assertEqual(run_git(self.root, "log", "-1", "--format=%B").strip(), about["message"])
        self.assertIn("| AC-01 app.txt có chữ mới | ✓ `grep -q mới app.txt` |  |", job.report())
        self.assertFalse(job.code()["moved"])  # riêng.txt is none of its files
        (self.root / "app.txt").write_text("mới hơn\n", encoding="utf-8")
        self.assertTrue(job.code()["moved"])  # the sheet still speaks of what was accepted
        self.assertIn("+mới\n", job.patch("app.txt"))

    def test_the_sheet_can_be_read_by_others(self):
        self.play(claude=[[{"data": {**PLAN, "criteria": [{**PLAN["criteria"][0], "proof": {**PLAN["criteria"][0]["proof"], "command": 'grep -q "mới" app.txt # x'}}]}}], [GOOD]])
        self.give()
        self.agree()
        self.until("review")
        import records
        self.assertEqual(records.criteria_of(self.root, self.job.task), self.job.sheet["criteria"])
        self.assertEqual(self.yaml("task-analysis.yaml")["intent"], "bugfix")
        self.assertIn(self.job.task, (self.root / ".workspace/local/session-handoff.yaml").read_text(encoding="utf-8"))

    def test_a_proof_that_fails_goes_back(self):
        self.play(claude=[[{"data": PLAN}], [BAD, {"end": "Xong, test đạt hết!\nMAESTRO: done"}], [GOOD]])
        self.give()
        self.agree()
        sheet = self.until("review")
        self.assertEqual((sheet["rounds"], sheet["proofs"]["AC-01"]["state"]), (1, "pass"))
        self.assertIn("`grep -q mới app.txt` thoát mã 1", self.log("claude", "prompt")[2])
        self.assertEqual([e["state"] for e in self.job.thread if e["kind"] == "proof"], ["run", "fail", "run", "ok"])

    def test_it_does_not_go_round_for_ever(self):
        self.play(claude=[[{"data": PLAN}], [BAD], [BAD], [BAD]])
        self.give()
        self.agree()
        wait(lambda: self.job.sheet["stage"] == "stuck", 30)
        self.assertIn("“app.txt có chữ mới”", self.job.sheet["why"])  # in the user's words, not by its number
        self.assertEqual(len(self.log("claude", "prompt")), 4)
        wait(lambda: self.yaml("task.yaml")["state"] == "DEV_BLOCKED")  # the record follows the sheet a moment later
        with self.assertRaises(Problem):
            self.job.accept()
        self.job.accept(anyway=True)
        self.assertIn("AC-01", self.job.sheet["why"])
        self.assertEqual(self.yaml("verification.yaml")["completion"]["status"], "accepted_with_open_points")

    def test_quick(self):
        (self.root / "package.json").write_text(json.dumps({"scripts": {"test": "node -e 0"}}))
        self.play(claude=[[GOOD]])
        self.give(care="quick", checks=["grep -q mới app.txt"])
        sheet = self.until("review")
        self.assertEqual([c["proof"]["kind"] for c in sheet["criteria"]], ["eye", "command"])
        self.assertEqual(sheet["proofs"]["AC-02"]["state"], "pass")
        self.assertEqual(len(self.log("claude", "prompt")), 1)

    def test_a_second_model_raises_doubts(self):
        self.play(claude=[[{"data": PLAN}], [GOOD], [{"write": "app.txt", "text": "cũ\nmới\n"}]],
                  codex=[[{"data": {**CLEAN, "doubts": [DOUBT, {**DOUBT, "title": "Chuyện nhỏ", "level": "minor"}]}}]])
        self.give(care="careful")
        self.agree()
        sheet = self.until("review")
        self.assertEqual((sheet["check"]["tool"], [d["title"] for d in sheet["doubts"]]), ("codex", ["Mất dòng cũ", "Chuyện nhỏ"]))
        asked = [x["params"] for x in self.log("codex") if x.get("call") == "thread/start"][0]
        self.assertEqual((asked["sandbox"], asked["approvalPolicy"]), ("read-only", "never"))
        prompt = self.log("codex", "prompt")[0]
        self.assertIn("+mới", prompt)
        self.assertIn("AC-01: đạt (app tự chạy)", prompt)
        self.assertNotIn("Đã đổi", prompt)  # not what the writer says about its own work
        self.assertEqual(self.job.code()["open"], ["AC-02"])  # met or not met by another model does not count
        self.assertEqual(self.yaml("reviews/code-01.yaml")["verdict"], "approve_with_findings")
        self.job.doubt(["N2"], "dismiss", "không đáng")
        self.job.doubt(["N1"], "send")
        self.until("working", "proving")
        self.until("review")
        self.assertIn("Mất dòng cũ", self.log("claude", "prompt")[2])
        self.assertNotIn("Chuyện nhỏ", self.log("claude", "prompt")[2])
        self.assertEqual([d["state"] for d in self.job.sheet["doubts"]], ["sent", "dismissed"])
        self.assertFalse(self.job.code()["fresh"]["check"])
        self.assertEqual(len(self.log("codex", "prompt")), 1)  # it looks again only when the user wants that

    def test_a_check_that_fails_does_not_block(self):
        self.play(claude=[[{"data": PLAN}], [GOOD]], codex=[[{"error": "You have hit your usage limit"}]])
        self.give(care="careful")
        self.agree()
        self.assertIn("usage limit", self.until("review")["why"])

    def test_a_question_at_the_end(self):
        self.play(claude=[[{"data": PLAN}], [{"end": "Tôi thấy hai cách.\nMAESTRO: ask Ghi đè hay thêm dòng?"}], [GOOD]])
        self.give()
        self.agree()
        self.assertEqual(self.until("ask")["why"], "Ghi đè hay thêm dòng?")
        self.assertEqual(self.job.needs()[0]["what"], "Ghi đè hay thêm dòng?")
        self.assertFalse([e for e in self.job.thread if e["kind"] == "proof"])
        self.job.say("Ghi đè")
        self.until("review")
        self.assertTrue(self.log("claude", "prompt")[2].startswith("Ghi đè\n"))

    def test_permission_and_question_in_the_app(self):
        self.play(claude=[[{"data": PLAN}], [{**GOOD, "ask": True}, {"question": "Màu?", "options": ["xanh", "đỏ"]}]])
        self.give(mode="ask")
        self.agree()
        need = wait(lambda: [n for n in self.job.needs() if n["kind"] == "permission"])[0]
        self.assertEqual((need["what"], need["why"]), ("app.txt", "Claude xin phép sửa file"))
        self.job.answer(self.job.open_asks()[0]["id"], "yes")
        ask = wait(lambda: [a for a in self.job.open_asks() if a["what"] == "question"])[0]
        self.job.answer(ask["id"], "yes", answers={"Màu?": "đỏ"})
        self.until("review")
        self.assertEqual([e["text"] for e in self.job.thread if e["kind"] == "user"], ["đỏ"])
        with self.assertRaises(Problem):
            self.job.answer(ask["id"], "yes")

    def test_stop_and_go_on(self):
        self.play(claude=[[{"data": PLAN}], [{"run": "true"}, {"sleep": "stop"}], [GOOD]])
        self.give()
        self.agree()
        wait(lambda: [e for e in self.job.thread if e["kind"] == "step" and e["state"] == "ok"])
        self.job.stop()
        wait(lambda: self.job.sheet["stage"] == "stopped")
        self.job.go_on()
        self.until("review")
        self.assertIn("dừng giữa chừng", self.log("claude", "prompt")[2])

    def test_stop_while_it_proves(self):
        slow = {**PLAN, "criteria": [{**PLAN["criteria"][0], "proof": {**PLAN["criteria"][0]["proof"], "command": "test -f go || sleep 60"}}]}
        self.play(claude=[[{"data": slow}], [GOOD]])
        self.give()
        self.agree()
        wait(lambda: self.job.proof and self.job.proof.children)
        self.job.stop()
        wait(lambda: self.job.sheet["stage"] == "stopped")
        (self.root / "go").write_text("")
        self.job.go_on()
        self.until("review")
        self.assertEqual(len(self.log("claude", "prompt")), 2)  # the writer was not needed for that

    def test_one_writer_in_a_folder_the_others_wait(self):
        self.play(claude=[[{"data": PLAN}], [{"run": "true"}, {"sleep": "stop"}], [{"data": PLAN}], [GOOD], [{"write": "ba.txt", "text": "3\n"}]])
        first = self.give()
        self.agree()
        wait(lambda: [e for e in first.thread if e["kind"] == "step"])
        second = self.give("Việc thứ hai")  # reading and planning beside it is fine
        self.until("agree", job=second)
        second.agree(second.sheet["criteria"], {"Chữ nào?": "mới"})
        self.assertEqual(second.sheet["stage"], "queued")
        self.assertIn("Đổi chữ", second.sheet["why"])
        third = self.desk.job(self.root, self.desk.give(self.root, "Việc thứ ba", care="quick", checks=[]))
        self.assertEqual([j.task for j in self.desk.line(self.root)], [second.task, third.task])
        third.stop()  # out of the line, and it says so
        self.assertEqual((third.sheet["stage"], third.sheet["halted"]), ("stopped", "queued"))
        first.stop()
        self.until("review", job=second)  # it began by itself
        self.assertIn("Tới lượt", next(e["text"] for e in second.thread if e["kind"] == "note"))
        self.assertEqual((third.sheet["stage"], len(self.log("claude", "prompt"))), ("stopped", 4))
        third.go_on()
        self.until("review", job=third)
        self.assertTrue((self.root / "ba.txt").exists())
        self.assertEqual([f["path"] for f in third.mine()["files"] if not f["records"]], ["ba.txt"])

    def test_what_the_user_said_was_not_right_is_remembered(self):
        self.play(claude=[[{"data": PLAN}], [GOOD], [{"data": PLAN}]])
        first = self.give()
        self.agree()
        self.until("review")
        first.eye("AC-02", False, "Chữ quá nhỏ trên điện thoại")
        first.eye("AC-01", False)  # without words there is nothing to learn
        self.give("Đổi tiếp chữ khác")
        self.until("agree")
        self.assertIn("tiêu chí “Đọc thấy dễ chịu”: Chữ quá nhỏ trên điện thoại", self.log("claude", "prompt")[2])
        self.assertEqual(len(self.desk.lessons(self.root)), 1)
        self.assertEqual(self.desk.lessons(self.tmp / "khác"), [])

    @unittest.skipUnless(any(prove.Path(b).is_file() or prove.shutil.which(b) for b in prove.BROWSERS), "no browser on this machine")
    def test_pictures_from_before_the_work(self):
        (self.root / "index.html").write_text("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><h1>Cũ</h1>", encoding="utf-8")
        screen = {**PLAN, "criteria": [{"text": "Trang có chữ mới", "critical": True, "proof": {"kind": "screen", "command": "", "url": "index.html", "serve": "", "look": "Tiêu đề"}}]}
        self.play(claude=[[{"data": screen}], [{"write": "index.html", "text": "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><h1>Mới</h1>"}]])
        self.give()
        self.agree()
        self.until("review")
        before = wait(lambda: self.job.sheet["before"].get("AC-01"), 60)["shots"]
        self.assertEqual([x["width"] for x in before], [360, 768, 1280])
        self.assertTrue(all((self.job.dir / "shots" / x["file"]).is_file() and "-truoc-" in x["file"] for x in before))
        self.assertNotEqual((self.job.dir / "shots" / before[0]["file"]).read_bytes(), (self.job.dir / "shots" / self.job.sheet["proofs"]["AC-01"]["shots"][0]["file"]).read_bytes())

    def test_the_record_as_one_file(self):
        self.play(claude=[[{"data": PLAN}], [GOOD]])
        self.give("Đổi chữ <script>alert(1)</script>\nrồi giữ “dấu” & ký hiệu")
        self.agree()
        self.until("review")
        page = paper.page(self.job, "Dự án <i>")
        self.assertNotIn("<script", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("thoát mã 0", page)
        self.assertIn("“dấu” &amp; ký hiệu", page)
        self.assertNotIn("<i>", page)

    def test_the_line_after_a_new_start(self):
        self.play(claude=[[{"data": PLAN}], [GOOD]])
        self.give()
        self.until("agree")
        with self.job.lock:
            self.job.sheet.update(stage="queued", queued={"what": "work", "args": ["Làm đi"], "at": 1.0})
            self.job.save()
        job = flow.Desk().job(self.root, self.job.task)  # as after a restart of the app
        self.assertEqual((job.sheet["stage"], job.sheet["halted"], job.sheet["left"]["args"]), ("stopped", "queued", ["Làm đi"]))
        self.assertEqual(job.desk.line(self.root), [])  # nothing begins without the user

    def test_evidence_grows_old(self):
        self.play(claude=[[{"data": PLAN}], [GOOD]])
        self.give()
        self.agree()
        self.until("review")
        self.job.eye("AC-02", True)
        self.assertEqual(self.job.code()["open"], [])
        (self.root / "app.txt").write_text("mới và khác\n", encoding="utf-8")
        code = self.job.code()
        self.assertEqual((code["open"], code["fresh"]), (["AC-01", "AC-02"], {"proof:AC-01": False, "eye:AC-02": False}))
        self.job.prove_now(["AC-01"])
        wait(lambda: self.job.sheet["stage"] == "review" and self.job.code()["fresh"]["proof:AC-01"])
        self.assertEqual(self.job.code()["open"], ["AC-02"])

    def test_the_app_is_closed_in_between(self):
        self.play(claude=[[{"data": PLAN}], [{"run": "true", "ask": True}], [GOOD]])
        self.give()
        self.agree()
        wait(lambda: self.job.open_asks())
        path = self.job.dir / "sheet.json"
        before = path.read_text(encoding="utf-8")
        self.job.run.stop()
        wait(lambda: self.job.sheet["stage"] == "stopped")
        with self.job.lock:  # it has written all it wants to write
            pass
        path.write_text(before, encoding="utf-8")  # as a crash would leave it
        lines = (self.job.dir / "thread.jsonl").read_text(encoding="utf-8").splitlines()
        cut = next(i for i, x in enumerate(lines) if json.loads(x)["kind"] == "ask") + 1
        (self.job.dir / "thread.jsonl").write_text("\n".join(lines[:cut]) + "\n", encoding="utf-8")
        desk = flow.Desk()
        job = desk.job(self.root, self.job.task)
        self.assertEqual((job.sheet["stage"], job.sheet["halted"], job.open_asks()), ("stopped", "working", []))
        self.assertTrue(job.sheet["runs"][-1]["to"])
        job.go_on()
        self.until("review", job=job)

    def test_a_session_that_is_gone(self):
        self.play(codex=[[{"data": PLAN}], [GOOD], [GOOD]])
        self.give(writer="codex")
        self.until("agree")
        self.job.sheet["sessions"]["codex"] = "gone"
        self.agree()
        self.until("review")
        self.assertTrue([e for e in self.job.thread if e["kind"] == "note" and "không còn nhớ" in e["text"]])
        self.assertIn("Đổi chữ trong app.txt thành mới", self.log("codex", "prompt")[-1])

    def test_out_of_limit_then_the_other_one(self):
        self.play(claude=[[{"data": PLAN}], [{"limit": 1}]], codex=[[GOOD]])
        self.give()
        self.agree()
        wait(lambda: self.job.sheet["stage"] == "stuck")
        self.assertIn("hết hạn mức", self.job.sheet["why"])
        self.job.choose(writer="codex")
        self.job.go_on()
        self.until("review")
        self.assertIn("AC-01 (bắt buộc)", self.log("codex", "prompt")[0])  # it was not there before, so it gets everything

    def test_a_wish_for_the_sheet(self):
        other = {**PLAN, "criteria": PLAN["criteria"][:1], "questions": []}
        self.play(claude=[[{"data": PLAN}], [{"data": other}]])
        self.give()
        self.until("agree")
        self.job.say("Bỏ tiêu chí thứ hai")
        wait(lambda: self.job.sheet["stage"] == "agree" and len(self.job.sheet["criteria"]) == 1)
        self.assertIn("Bỏ tiêu chí thứ hai", self.log("claude", "prompt")[1])

    def test_words_on_the_diff(self):
        self.play(claude=[[{"data": PLAN}], [GOOD], [GOOD]])
        self.give()
        self.agree()
        self.until("review")
        self.job.say("Sửa giúp", [{"file": "app.txt", "line": 1, "code": "mới", "text": "Viết hoa chữ đầu"}])
        self.until("working", "proving")
        self.until("review")
        self.assertIn("- app.txt:1 `mới`\n  Viết hoa chữ đầu", self.log("claude", "prompt")[2])

    def test_put_back(self):
        (self.root / "app.txt").write_text("của tôi, chưa commit\n", encoding="utf-8")
        self.play(claude=[[{"data": PLAN}], [GOOD, {"write": "thêm.txt", "text": "1"}]])
        self.give()
        self.agree()
        self.until("review")
        self.assertEqual([(f["path"], f["how"]) for f in self.job.to_commit()["files"][:2]], [("app.txt", "mixed"), ("thêm.txt", "whole")])  # both changed that line
        self.assertEqual(self.job.go_back(), 2)
        self.assertEqual((self.root / "app.txt").read_text(encoding="utf-8"), "của tôi, chưa commit\n")
        self.assertFalse((self.root / "thêm.txt").exists())
        self.assertEqual(self.job.go_back(again=True), 2)
        self.assertEqual((self.root / "app.txt").read_text(encoding="utf-8"), "mới\n")

    def test_what_the_app_refuses(self):
        self.play(claude=[[{"data": PLAN}]])
        self.give()
        self.until("agree")
        bad = [{"text": "x", "critical": True, "proof": {"kind": "command", "command": "rm -rf src && npm test"}}]
        with self.assertRaisesRegex(Problem, "phá dữ liệu"):
            self.job.agree(bad)
        with self.assertRaises(Problem):
            self.job.agree([])
        with self.assertRaises(Problem):
            self.desk.give(self.root, "x", mode="bypass")
        with self.assertRaises(Problem):
            self.desk.job(self.root, "../../etc")
        self.assertEqual(self.job.sheet["stage"], "agree")

    def test_without_git(self):
        self.root = small_project(self.tmp / "không git", git=False)
        self.play(claude=[[{"data": PLAN}], [GOOD]])
        self.give()
        self.agree()
        self.until("review")
        self.assertEqual([f["path"] for f in self.job.code()["files"] if not f["records"]], ["app.txt"])
        self.assertFalse(self.job.to_commit()["git"])

    def test_every_window_hears_it(self):
        self.play(claude=[[{"data": PLAN}]])
        number, _ = self.desk.bus.after(0, 0)
        self.give()
        self.until("agree")
        _, items = self.desk.bus.after(number, 1)
        self.assertTrue([i for i in items if i.get("sheet", {}).get("stage") == "agree"])
        self.assertTrue([i for i in items if i.get("entry", {}).get("kind") == "run"])
        self.assertTrue([i for i in items if i.get("limits", {}).get("claude")])
        self.assertFalse([i for i in items if "sessions" in i.get("sheet", {})])
        self.assertEqual(self.desk.bus.after(10 ** 9, 0)[1], [{"reset": True}])


if __name__ == "__main__":
    unittest.main()
