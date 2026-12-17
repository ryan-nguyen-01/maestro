"""The engine over HTTP: who gets an answer, and one task from the first click to the last."""
import base64
import http.client
import json
import os
import socket
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from helpers import APP, Case, agents, small_project, wait

import actions
import server
from test_flow import GOOD, PLAN


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Server(Case):
    def setUp(self):
        super().setUp()
        self.app = server.make(0)
        self.port = self.app.server_address[1]
        self.cookie = {"Cookie": f"maestro_{self.port}={self.app.key}"}
        self.mine = {**self.cookie, "X-Maestro": self.app.token}
        threading.Thread(target=self.app.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(self.app.server_close)
        self.addCleanup(self.app.shutdown)
        self.addCleanup(server.desk.close)

    def ask(self, path, body=None, **headers):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=None if body is None else json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.build_opener(NoRedirect).open(request) as r:
                return r.status, r.read().decode("utf-8", "replace"), r.headers
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode(), e.headers

    def get(self, where, code=200, **q):
        got, text, _ = self.ask(where + "?" + urllib.parse.urlencode(q), **self.mine)
        self.assertEqual(got, code, text)
        return json.loads(text)

    def post(self, where, code=200, **body):
        got, text, _ = self.ask(where, body, **self.mine)
        self.assertEqual(got, code, text)
        return json.loads(text)

    def test_only_its_own_page_gets_answers(self):
        self.assertEqual(self.ask("/api/state", **self.mine)[0], 200)
        token = {"X-Maestro": self.app.token}
        for path, body, headers in (("/api/state", None, {}), ("/api/state", None, self.cookie), ("/api/state", None, token), ("/api/events", None, self.cookie),
                                    ("/api/forget", {"project": "x"}, {**self.cookie, "X-Maestro": "guess"}), ("/api/ping", None, token),
                                    ("/api/give", {}, self.cookie), ("/shot/", None, token),
                                    ("/api/state", None, {**self.mine, "Host": f"evil.example:{self.port}"}), ("/", None, {**self.cookie, "Host": "evil.example"})):
            self.assertEqual(self.ask(path, body, **headers)[0], 403, (path, headers))
        self.assertEqual(self.app.server_address[0], "127.0.0.1")

    def test_the_door(self):
        code, page, _ = self.ask("/")
        self.assertEqual((code, self.app.token in page, self.app.key in page), (403, False, False))  # another user of this computer
        self.assertEqual(self.ask("/?key=guess")[0], 403)
        code, _, headers = self.ask(f"/?key={self.app.key}")
        self.assertEqual((code, headers["Location"]), (303, "/"))
        self.assertIn("HttpOnly; SameSite=Strict", headers["Set-Cookie"])
        self.assertEqual((actions.HOME / "key").stat().st_mode & 0o777, 0o600)
        self.assertEqual(server.the_key(), self.app.key)  # the same next time

    def test_pages(self):
        code, page, headers = self.ask("/", **self.cookie)
        self.assertEqual((code, self.app.token in page, "{{" in page), (200, True, False))
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertNotIn("unsafe", headers["Content-Security-Policy"])
        for path in ("/../server.py", "/%2e%2e/server.py", "/..%2fserver.py", "/nothing"):
            self.assertEqual(self.ask(path, **self.cookie)[0], 404, path)

    def test_one_engine(self):
        actions.store("engine.json", {"port": self.port})
        self.assertEqual(server.running(), f"http://localhost:{self.port}/?key={self.app.key}")
        actions.store("engine.json", {"port": 1})
        self.assertEqual(server.running(), "")

    @unittest.skipUnless(socket.has_ipv6, "this computer has no IPv6")
    def test_both_addresses_of_localhost_are_ours(self):
        for host in ("127.0.0.1", "::1"):
            c = http.client.HTTPConnection(host, self.port)
            c.request("GET", "/api/ping", headers={**self.cookie, "Host": f"localhost:{self.port}"})
            self.assertEqual(c.getresponse().status, 200, host)
            c.close()
        with socket.socket(socket.AF_INET6) as other:  # another program has one of the two: then neither is used
            other.bind(("::1", 0))
            other.listen()
            with self.assertRaises(OSError):
                server.make(other.getsockname()[1])

    def test_the_engine_closes_with_the_app_around_it(self):
        home = self.tmp / "home"
        env = {**os.environ, "MAESTRO_APP_HOME": str(home), "MAESTRO_DESKTOP": "1"}
        p = subprocess.Popen([sys.executable, "-u", str(APP), "--no-browser", "--port", "0"], env=env, text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(p.kill)
        self.assertRegex(p.stdout.readline(), r"http://localhost:\d+/\?key=\S+")
        self.assertTrue(json.loads((home / "engine.json").read_text())["port"])
        p.stdin.close()  # what the engine sees when the app is closed, and also when it crashes
        self.assertEqual(p.wait(15), 0)
        self.assertEqual(json.loads((home / "engine.json").read_text()), {})
        p.stdout.close(), p.stderr.close()

    def test_what_is_older_than_the_repository(self):
        self.assertEqual(self.get("/api/state")["old"], "")
        with mock.patch.object(server, "STARTED_WITH", []):
            self.assertEqual(self.get("/api/state")["old"], "engine")
        with mock.patch.dict(os.environ, {"MAESTRO_SHELL": "built from something else", "MAESTRO_BUNDLE": "/x/Maestro.app"}):
            self.assertEqual(self.get("/api/state")["old"], "window")
        self.assertIn("app Mac", self.post("/api/rebuild", 400)["error"])  # a browser has nothing to build

    def test_preferences(self):
        self.assertEqual(self.post("/api/prefs", theme="dark", nothing="x")["theme"], "dark")
        prefs = self.post("/api/prefs", care="careful")
        self.assertEqual((prefs["theme"], prefs["care"], "nothing" in prefs), ("dark", "careful", False))
        self.assertEqual(self.get("/api/state")["prefs"], prefs)
        self.post("/api/prefs", 400, last="x" * 60_000)

    def test_only_listed_projects_and_only_plain_requests(self):
        root = str(small_project(self.tmp / "không có trong danh sách"))
        for path, body in (("/api/update", {"project": "/etc", "dry": False}), ("/api/domain", {"project": root, "domain": "banking"}),
                           ("/api/give", {"project": root, "words": "x"}), ("/api/add", {"path": str(self.tmp)}), ("/api/add", {"path": ["x"]}), ("/api/add", {})):
            self.post(path, 400, **body)
        for raw in (b"[1]", b"{", b"[" * 100_000):
            c = http.client.HTTPConnection("127.0.0.1", self.port)
            c.request("POST", "/api/add", raw, self.mine)
            self.assertEqual(c.getresponse().status, 400)
            c.close()

    def test_a_task_from_the_first_click_to_the_last(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        heard = []
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        c.request("GET", "/api/events", headers=self.mine)
        stream = c.getresponse()
        self.assertEqual(stream.status, 200)
        threading.Thread(target=lambda: [heard.extend(json.loads(line)["items"]) for line in stream], daemon=True).start()
        self.addCleanup(c.close)

        self.play(claude=[[{"data": PLAN}], [{"say": "Để tôi sửa."}, GOOD]])
        task = self.post("/api/give", project=root, words="Đổi chữ", care="standard", writer="claude", mode="edits")["task"]
        here = {"project": root, "task": task}
        sheet = wait(lambda: [i["sheet"] for i in heard if i.get("task") == task and i.get("sheet", {}).get("stage") == "agree"])[0]
        p = next(p for p in self.get("/api/state")["projects"] if p["path"] == root)
        self.assertEqual([(n["kind"], n["task"]) for n in p["needs"]], [("agree", task)])
        self.assertEqual(p["tasks"][0]["job"]["stage"], "agree")
        self.assertEqual(self.get("/api/code", **here)["files"], [])
        self.post("/api/agree", **here, criteria=sheet["criteria"], answers={"Chữ nào?": "mới"})
        wait(lambda: [i for i in heard if i.get("sheet", {}).get("stage") == "review"])
        self.assertTrue([i for i in heard if i.get("live", {}).get("kind") == "say"])
        self.assertEqual([f["path"] for f in self.get("/api/code", **here)["files"] if not f["records"]], ["app.txt"])
        self.assertIn("+mới", self.get("/api/patch", **here, file="app.txt")["patch"])
        self.get("/api/patch", 400, **here, file="../x")
        found = self.get("/api/task", **here)
        self.assertEqual((found["words"], found["job"]["sheet"]["stage"]), ("Đổi chữ", "review"))
        self.assertNotIn("sessions", found["job"]["sheet"])
        steps = [e for e in found["job"]["thread"] if e["kind"] == "step"]
        self.assertEqual([(s["state"], s["to"] >= s["at"]) for s in steps], [("ok", True)])  # told once, with its start and its end
        self.post("/api/accept", 400, **here)
        self.post("/api/eye", **here, criterion="AC-02", ok=True)
        self.post("/api/accept", **here)
        about = self.get("/api/commit", **here)
        self.assertTrue(self.post("/api/commit", **here, message=about["message"], files=[f["path"] for f in about["files"]])["commit"])
        self.assertIn("AC-01", self.get("/api/report", **here)["text"])
        sheet = self.get("/api/paper", **here)
        self.assertEqual(sheet["name"], f"bien-ban-{task}.html")
        for part in ("<!doctype html>", "Đã nghiệm thu", "grep -q mới app.txt", "Đổi chữ", "img-src data:", "app.txt"):
            self.assertIn(part, sheet["html"])
        self.assertNotIn("<script", sheet["html"])

    def test_for_later(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        self.play()
        task = self.post("/api/give", project=root, words="Để sau", start=False)["task"]
        self.assertEqual(self.get("/api/task", project=root, task=task)["job"]["sheet"]["stage"], "new")
        self.assertEqual(self.log(), [])
        self.assertEqual(next(p for p in self.get("/api/state")["projects"] if p["path"] == root)["needs"], [])

    def test_pictures_only_from_their_own_place(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        task = self.post("/api/give", project=root, words="Để sau", start=False)["task"]
        place = server.desk.job(root, task).dir
        (place / "shots").mkdir(parents=True)
        (place / "shots/AC-01-360-1.png").write_bytes(b"\x89PNG")
        (place / "x.png").write_bytes(b"no")
        ask = "/shot/?" + urllib.parse.urlencode({"project": root, "task": task}) + "&file="
        self.assertEqual(self.ask(ask + "AC-01-360-1.png", **self.cookie)[0], 200)
        for name in ("../x.png", "..%2Fx.png", "x.png", ""):
            self.assertEqual(self.ask(ask + name, **self.cookie)[0], 404, name)

    def test_pictures_go_with_the_words(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"o" * 40).decode()
        given = self.post("/api/picture", data=png)["id"]
        self.assertRegex(given, r"^[0-9a-f]{16}\.png$")
        self.assertEqual(self.post("/api/picture", data=png)["id"], given)  # the same picture twice is one
        for bad in ("data:text/html;base64,PGI+", "data:image/png;base64," + base64.b64encode(b"GIF89a").decode(), "data:image/png;base64,@@", "x"):
            self.post("/api/picture", 400, data=bad)
        with mock.patch.object(actions, "PICTURE_BYTES", 10):
            self.assertIn("8 MB", self.post("/api/picture", 400, data=png)["error"])
        tasks = lambda: sorted(p.name for p in (Path(root) / ".workspace/work/tasks").glob("TASK-*"))
        before = tasks()
        self.post("/api/give", 400, project=root, words="Nút lệch", start=False, pictures=["0123456789abcdef.png"])
        self.assertEqual(tasks(), before)  # a picture that is gone leaves no task behind
        self.play(codex=[[{"data": PLAN}]])
        task = self.post("/api/give", project=root, words="Nút lệch như ảnh", writer="codex", care="standard", pictures=[given])["task"]
        words = (Path(root) / ".workspace/work/tasks" / task / "task-input.md").read_text(encoding="utf-8")
        self.assertTrue(words.startswith("Nút lệch như ảnh\n\nẢnh kèm theo"), words)
        self.assertIn(f"`.workspace/work/tasks/{task}/pictures/{given}`", words)
        wait(lambda: self.log("codex", "images"))
        self.assertEqual(self.log("codex", "images")[0], [str(Path(root) / ".workspace/work/tasks" / task / "pictures" / given)])  # Codex sees it, not only its name
        self.assertEqual(self.get("/api/task", project=root, task=task)["title"], "Nút lệch như ảnh")
        ask = "/picture/?" + urllib.parse.urlencode({"project": root, "task": task}) + "&file="
        got, body, headers = self.ask(ask + given, **self.cookie)
        self.assertEqual((got, headers["Content-Type"]), (200, "image/png"))
        for name in ("../task-input.md", "x.png", "0123456789abcdef.png", ""):
            self.assertEqual(self.ask(ask + name, **self.cookie)[0], 404, name)
        wait(lambda: server.desk.job(root, task).sheet["stage"] == "agree")
        self.post("/api/say", project=root, task=task, text="", pictures=[given])  # a picture alone is a message too
        said = wait(lambda: [e for e in server.desk.job(root, task).thread if e["kind"] == "user"])
        self.assertIn(f"pictures/{given}`", said[-1]["text"])

    def test_put_away(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        self.play(claude=[[{"say": "Đọc đã."}, {"sleep": 4}, {"data": PLAN}]])
        task = self.post("/api/give", project=root, words="Đổi chữ", care="standard")["task"]
        here = {"project": root, "task": task}
        mine = lambda: next(p for p in self.get("/api/state")["projects"] if p["path"] == root)
        wait(lambda: server.desk.job(root, task).sheet["stage"] == "agreeing")
        self.assertIn("Dừng nó trước", self.post("/api/away", 400, **here)["error"])
        wait(lambda: server.desk.job(root, task).sheet["stage"] == "agree", 20)
        self.assertEqual([n["task"] for n in mine()["needs"]], [task])
        self.post("/api/away", **here)
        p = mine()
        self.assertEqual(([t["away"] for t in p["tasks"]], p["needs"]), ([True], []))  # nothing waits for the user from a task put away
        self.assertTrue((Path(root) / ".workspace/work/tasks" / task / "task-input.md").is_file())  # and nothing is deleted
        self.post("/api/away", **here, back=True)
        self.assertEqual([n["task"] for n in mine()["needs"]], [task])
        self.post("/api/away", **here)
        actions.forget(root)
        self.assertNotIn(root, actions.load("shelf.json"))

    def test_throw_away(self):
        root = str(actions.add(str(small_project(self.tmp / "dự án"))))
        self.addCleanup(actions.forget, root)
        self.play(claude=[[{"data": PLAN}], [{"say": "Để tôi sửa."}, GOOD]])
        talk = self.post("/api/give", project=root, words="Để sau", start=False)["task"]
        work = self.post("/api/give", project=root, words="Đổi chữ", care="standard")["task"]
        wait(lambda: server.desk.job(root, work).sheet["stage"] == "agree")
        job = server.desk.job(root, work)
        job.agree(job.sheet["criteria"])
        wait(lambda: job.sheet["stage"] == "review")
        self.assertIn("1 file đã sửa", self.post("/api/throw-away", 400, project=root, task=work)["error"])  # the code it changed is not lost by a click
        self.post("/api/away", project=root, task=talk)
        self.post("/api/throw-away", project=root, task=talk)
        self.assertFalse((Path(root) / ".workspace/work/tasks" / talk).exists())
        self.assertEqual([t["folder"] for t in next(p for p in self.get("/api/state")["projects"] if p["path"] == root)["tasks"]], [work])
        self.assertNotIn(root, actions.load("shelf.json"))
        self.get("/api/task", 400, project=root, task=talk)
        job.go_back()
        self.post("/api/throw-away", project=root, task=work)  # after the way back, nothing is left but words and records
        self.assertFalse((Path(root) / ".workspace/work/tasks" / work).exists())
        self.assertNotIn(work, (Path(root) / ".workspace/local/workflow-state.yaml").read_text(encoding="utf-8"))

    def test_programs(self):
        self.play()
        server.look_for_programs()  # as the engine does at its start, here with the stand-ins in place
        found = wait(lambda: len(server.programs) == 2 and all(p["version"] != "?" for p in server.programs.values()) and self.get("/api/state")["programs"])
        self.assertEqual({k: v["version"] for k, v in found.items()}, {"claude": "2.1.0", "codex": "0.147.0"})
        self.assertEqual({k: (v["signed"], v["who"]) for k, v in found.items()}, {"claude": (True, "thu@example.invalid, gói Max"), "codex": (True, "tài khoản ChatGPT")})
        windows = wait(lambda: self.get("/api/state")["limits"].get("codex"))["windows"]  # asked of Codex at the start, before any run
        self.assertEqual([(w["name"], w["used"]) for w in windows], [("5 giờ", 0.31), ("7 ngày", 0.12)])
        self.play()
        self.assertEqual([m["id"] for m in self.get("/api/models", tool="codex")["models"]], ["gpt-stub"])
        self.get("/api/models", 400, tool="rm")
        self.assertTrue(os.path.realpath(agents.find("codex")).endswith("stubs/codex"))


class Accounts(unittest.TestCase):
    def test_no_change_of_account_while_that_program_works(self):
        working = mock.Mock(run=object(), sheet={"title": "Sửa giỏ hàng", "runs": [{"tool": "claude"}]})
        with mock.patch.object(server, "desk", mock.Mock(jobs={"x": working})), mock.patch.object(actions, "set_up", return_value={"opened": True}) as opened:
            with self.assertRaisesRegex(actions.Problem, "Sửa giỏ hàng"):
                server.set_up("claude", "switch")
            self.assertEqual(server.set_up("codex", "switch"), {"opened": True})  # the other program is free
            self.assertEqual(server.set_up("claude", "sign-in"), {"opened": True})
            self.assertEqual(opened.call_count, 2)


if __name__ == "__main__":
    unittest.main()
