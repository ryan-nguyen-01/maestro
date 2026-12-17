"""The app's own proofs: a command, and a page in three sizes."""
import json
import threading
import time
import unittest

from helpers import Case, wait  # first: it makes the app's modules importable

import prove

CHROME = any(prove.Path(b).is_file() or prove.shutil.which(b) for b in prove.BROWSERS)


class Proofs(Case):
    def prove(self, **proof):
        self.news = []
        self.proof = prove.Proof(self.tmp, self.tmp / "shots", lambda **n: self.news.append(n))
        return self.proof.run("AC-01", proof)

    def put(self, name, text):
        (self.tmp / name).write_text(text, encoding="utf-8")

    def test_command(self):
        found = self.prove(kind="command", command="echo được; exit 0")
        self.assertEqual((found["state"], found["exit"], found["out"]), ("pass", 0, "được"))
        found = self.prove(kind="command", command="echo hỏng >&2; exit 3")
        self.assertEqual((found["state"], found["exit"], found["out"]), ("fail", 3, "hỏng"))
        found = self.prove(kind="command", command="khong-co-lenh-nay")
        self.assertEqual((found["state"], found["exit"]), ("fail", 127))
        self.assertEqual(self.prove(kind="command", command='test "$CI" = 1 && ! read x')["state"], "pass")  # nobody is there to press a key

    def test_a_command_that_destroys_is_no_proof(self):
        self.put("giữ.txt", "1")
        for command in ("rm -rf .", "git reset --hard && npm test", "psql -c 'DROP TABLE users'"):
            found = self.prove(kind="command", command=command)
            self.assertEqual((found["state"], found["exit"]), ("fail", None))
            self.assertIn("phá dữ liệu", found["out"])
        self.assertTrue((self.tmp / "giữ.txt").exists())

    def test_stop_takes_the_children_too(self):
        box = {}
        worker = threading.Thread(target=lambda: box.update(self.prove(kind="command", command="sleep 60 & echo $! > pid; wait")))
        worker.start()
        pid = wait(lambda: (self.tmp / "pid").exists() and (self.tmp / "pid").read_text().strip())
        self.proof.stop()
        worker.join(10)
        self.assertEqual(box["state"], "stopped")
        left = prove.subprocess.run(["ps", "-o", "stat=", "-p", pid], capture_output=True, text=True).stdout.strip()
        self.assertTrue(left == "" or left.startswith("Z"), left)  # Z: ended, and only waits for a parent that collects nobody, as in a CI container

    def test_too_long(self):
        prove.LIMIT, old = 1, prove.LIMIT
        self.addCleanup(setattr, prove, "LIMIT", old)
        began = time.monotonic()
        found = self.prove(kind="command", command="echo a; sleep 30")
        self.assertLess(time.monotonic() - began, 10)
        self.assertEqual(found["state"], "fail")

    @unittest.skipUnless(CHROME, "no browser on this machine")
    def test_page(self):
        self.put("index.html", "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Ổn</title><h1>Xin chào</h1><script type=module src=a.js></script>")
        self.put("a.js", "document.body.append('ok')")
        found = self.prove(kind="screen", url="index.html")
        self.assertEqual((found["state"], found.get("faults")), ("pass", []), found)
        self.assertEqual([s["width"] for s in found["shots"]], [360, 768, 1280])
        for s in found["shots"]:
            picture = (self.tmp / "shots" / s["file"]).read_bytes()
            self.assertEqual(picture[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(int.from_bytes(picture[16:20], "big"), s["width"] * (2 if s["width"] < 500 else 1))

    @unittest.skipUnless(CHROME, "no browser on this machine")
    def test_page_with_faults(self):
        self.put("index.html", "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><div class=rộng style='width:600px'>x</div>"
                               "<img src=mất.png alt=x><script>console.error('sai rồi'); thieu()</script>")
        found = self.prove(kind="screen", url="index.html")
        self.assertEqual(found["state"], "fail")
        text = found["out"]
        for part in ("sai rồi", "thieu is not defined", "404", "Ở cỡ 360 px trang tràn ngang", "div.rộng"):
            self.assertIn(part, text)
        self.assertNotIn("1280 px trang tràn", text)
        self.assertEqual(len(found["shots"]), 3)  # the pictures help to see why
        self.put("index.html", "<!doctype html><title>x</title>xin chào")
        self.assertIn("UTF-8", self.prove(kind="screen", url="index.html")["out"])

    @unittest.skipUnless(CHROME, "no browser on this machine")
    def test_the_projects_own_server(self):
        self.put("index.html", "<!doctype html><meta charset=utf-8><title>Ổn</title>xin chào")
        port = 18000 + int(time.time()) % 2000
        found = self.prove(kind="screen", url=f"http://localhost:{port}/", serve=f"python3 -m http.server {port} --bind 127.0.0.1")
        self.assertEqual(found["state"], "pass", found)
        self.assertFalse(prove.answers(f"http://localhost:{port}/"))  # it has gone again

    def test_where_the_app_does_not_go(self):
        self.assertIn("không mở https://example.com/", self.prove(kind="screen", url="https://example.com/")["out"])
        self.assertIn("Không có file ../x.html", self.prove(kind="screen", url="../x.html")["out"])
        self.assertIn("không ghi lệnh mở server", self.prove(kind="screen", url="http://localhost:1/")["out"])
        self.assertIn("nothing here", self.prove(kind="screen", url="http://localhost:1/", serve="echo nothing here; exit 4")["out"])

    def test_checks_that_a_project_has(self):
        self.assertEqual(prove.checks_of(self.tmp), [])
        self.put("package.json", json.dumps({"scripts": {"test": 'echo "Error: no test specified" && exit 1', "lint": "eslint .", "build": "vite build", "dev": "vite"}}))
        self.assertEqual(prove.checks_of(self.tmp), ["npm run lint", "npm run build"])
        self.put("pnpm-lock.yaml", "")
        self.put("pyproject.toml", "[tool.pytest.ini_options]\n")
        self.assertEqual(prove.checks_of(self.tmp), ["pnpm run lint", "pnpm run build", "python3 -m pytest -q"])


if __name__ == "__main__":
    unittest.main()
