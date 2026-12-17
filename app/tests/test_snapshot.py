"""What changed since a moment, without a trace in the project's own Git."""
import os
import subprocess
import unittest

from helpers import Case
from snapshot import Lost, Shadow


class Snapshots(Case):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "dự án"
        self.root.mkdir()
        self.shadow = Shadow(self.root, self.tmp / "home")

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True, check=True).stdout

    def in_both(self, check):
        """With and without a Git repository of the project's own."""
        for own in (False, True):
            with self.subTest(git=own):
                self.tearDown()
                self.setUp()
                if own:
                    self.git("init", "-q")
                check()

    def test_what_changed(self):
        def check():
            self.put("giữ.txt", "a\nb\n")
            self.put("bỏ.txt", "1\n")
            self.put("tên cũ.txt", "".join(f"dòng {i}\n" for i in range(20)))
            a = self.shadow.take()
            self.assertEqual(self.shadow.take(), a)
            self.put("giữ.txt", "a\nc\nd\n")
            (self.root / "bỏ.txt").unlink()
            (self.root / "tên cũ.txt").rename(self.root / "tên mới.txt")
            self.put("mới/ảnh.bin", "\0\1")
            self.put(".workspace/work/tasks/T/task.yaml", "state: NEW\n")
            b = self.shadow.take()
            self.assertEqual([(f["path"], f["state"], f["added"], f["removed"], f["records"]) for f in self.shadow.files(a, b)], [
                ("bỏ.txt", "D", 0, 1, False), ("giữ.txt", "M", 2, 1, False), ("mới/ảnh.bin", "A", None, None, False),
                ("tên mới.txt", "R", 0, 0, False), (".workspace/work/tasks/T/task.yaml", "A", 1, 0, True)])
            self.assertIn("-b\n+c\n+d", self.shadow.patch(a, b, "giữ.txt"))
            self.assertNotIn("bỏ.txt", self.shadow.patch(a, b, "giữ.txt"))
            self.assertEqual(self.shadow.files(b, b), [])
        self.in_both(check)

    def test_notes_do_not_make_a_proof_old(self):
        self.put("a.txt", "1")
        a = self.shadow.take()
        self.put(".workspace/work/tasks/T/task.yaml", "state: IN_DEV\n")
        b = self.shadow.take()
        self.assertNotEqual(a, b)
        self.assertTrue(self.shadow.same(a, b))
        self.put("a.txt", "2")
        self.assertFalse(self.shadow.same(a, self.shadow.take()))
        self.assertFalse(self.shadow.same("", a))

    def test_the_projects_own_git_stays_as_it_is(self):
        self.git("init", "-q")
        self.put("a.txt", "1\n")
        self.put("b.txt", "1\n")
        self.git("add", "a.txt")
        self.git("commit", "-qm", "one")
        self.git("add", "b.txt")
        self.put("a.txt", "2\n")

        def everything():  # not the times: Git marks an object that it meets again as still in use
            return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in (self.root / ".git").rglob("*") if p.is_file()}
        before = everything()
        a = self.shadow.take()
        self.put("c.txt", "3\n")
        self.assertEqual([f["path"] for f in self.shadow.files(a, self.shadow.take())], ["c.txt"])
        self.assertEqual(everything(), before)
        self.assertEqual(self.git("status", "--porcelain"), " M a.txt\nA  b.txt\n?? c.txt\n")

    def test_secrets_and_heavy_folders_stay_out(self):
        def check():
            for name in (".env", ".env.local", "server.key", "node_modules/x/index.js", ".workspace/local/state.yaml", "dist/app.js"):
                self.put(name, "PASSWORD=1")
            if (self.root / ".git").is_dir():  # tracked by mistake
                self.git("add", "-f", ".env", "node_modules/x/index.js")
                self.git("commit", "-qm", "oops")
            self.put(".env.example", "PASSWORD=")
            self.put("a.txt", "1")
            tree = self.shadow.take()
            self.assertEqual(self.shadow.git("ls-tree", "-r", "--name-only", tree).split(), [".env.example", "a.txt"])
        self.in_both(check)

    def test_the_projects_gitignore_counts(self):
        self.put(".gitignore", "secret.txt\n")
        self.put("secret.txt", "1")
        self.put("dist/kept.js", "1")
        self.assertEqual(self.shadow.git("ls-tree", "-r", "--name-only", self.shadow.take()).split(), [".gitignore", "dist/kept.js"])

    def test_a_huge_file_is_not_copied(self):
        with open(self.root / "video.mov", "wb") as f:
            f.truncate(21_000_000)
        self.put("a.txt", "1")
        self.assertEqual(self.shadow.git("ls-tree", "-r", "--name-only", self.shadow.take()).split(), ["a.txt"])

    def test_put_back(self):
        self.put("sửa.txt", "cũ\n")
        self.put("xoá.txt", "còn\n")
        self.put("tên [1].txt", "".join(f"dòng {i}\n" for i in range(20)))
        a = self.shadow.take()
        self.put("sửa.txt", "mới\n")
        (self.root / "xoá.txt").unlink()
        (self.root / "tên [1].txt").rename(self.root / "khác.txt")
        self.put("thêm.txt", "1\n")
        self.shadow.put_back(a, self.shadow.files(a, self.shadow.take()))
        self.assertEqual(self.shadow.take(), a)
        self.assertEqual((self.root / "sửa.txt").read_text(encoding="utf-8"), "cũ\n")

    def test_a_snapshot_that_is_gone(self):
        self.put("a.txt", "1")
        tree = self.shadow.take()
        with self.assertRaises(Lost):
            self.shadow.files("0" * 40, tree)

    def test_folder_inside_a_bigger_repository(self):
        self.git("init", "-q")
        self.put("app/a.txt", "1\n")
        self.put("other.txt", "1\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        inner = Shadow(self.root / "app", self.tmp / "home2")
        a = inner.take()
        self.assertEqual(inner.git("ls-tree", "-r", "--name-only", a).split(), ["a.txt"])
        self.assertFalse(os.path.exists(self.root / "app/.git"))


    def test_export(self):
        self.put("a.txt", "cũ\n")
        self.put("con/b.txt", "b\n")
        self.put(".env", "BI_MAT=1\n")
        a = self.shadow.take()
        self.put("a.txt", "mới\n")
        out = self.tmp / "ra"
        out.mkdir()
        self.shadow.export(a, out)
        self.assertEqual(sorted(str(x.relative_to(out)) for x in out.rglob("*") if x.is_file()), ["a.txt", "con/b.txt"])
        self.assertEqual((out / "a.txt").read_text(encoding="utf-8"), "cũ\n")
        self.assertEqual((self.root / "a.txt").read_text(encoding="utf-8"), "mới\n")  # the project is not touched

if __name__ == "__main__":
    unittest.main()
