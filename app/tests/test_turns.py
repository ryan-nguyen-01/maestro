"""Several tasks in one folder, one after the other: whose change is whose, to the line."""
import unittest

from helpers import Case, run_git, small_project, wait

import flow
from actions import Problem

LINES = "".join(f"dòng {i}\n" for i in range(1, 21))


class Together(Case):
    def setUp(self):
        super().setUp()
        self.root = small_project(self.tmp / "dự án")
        self.put("a.txt", LINES)
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-qm", "feat: a")
        self.desk = flow.Desk()
        self.addCleanup(self.desk.close)

    def put(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.root / name).read_text(encoding="utf-8")

    def do(self, words, *actions, job=None):
        """One quick task, up to the user's turn. Or the next message in one that is there."""
        self.play(claude=[[*actions, {"end": "Xong.\nMAESTRO: done"}]])
        if job:
            n = len(job.sheet["runs"])
            job.say(words)
            wait(lambda: len(job.sheet["runs"]) > n and job.sheet["stage"] == "review")
            return job
        job = self.desk.job(self.root, self.desk.give(self.root, words, care="quick", checks=[]))
        wait(lambda: job.sheet["stage"] == "review")
        return job

    @staticmethod
    def files(job, *more):
        return [(f["path"], *(f.get(k) for k in more)) for f in job.mine()["files"] if not f["records"]]

    def accept(self, job):
        job.accept(anyway=True)
        return job

    def commit(self, job, *paths):
        about = job.to_commit()
        job.commit("feat: x", [f["path"] for f in about["files"] if not paths or f["path"] in paths])
        return {f["path"]: f["how"] for f in about["files"] if not f["path"].startswith(".workspace/")}

    def two(self):
        one = self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"}, {"write": "một.txt", "text": "1\n"})
        two = self.do("Việc hai", {"edit": "a.txt", "old": "dòng 18\n", "new": "dòng 18 của hai\n"}, {"write": "hai.txt", "text": "2\n"})
        return one, two

    def test_each_shows_its_own_part(self):
        one, two = self.two()
        self.assertEqual(self.files(one, "added", "removed", "also"), [("a.txt", 1, 1, ["Việc hai"]), ("một.txt", 1, 0, None)])
        self.assertEqual(self.files(two, "added", "removed", "also"), [("a.txt", 1, 1, None), ("hai.txt", 1, 0, None)])  # the other was there before it began
        self.assertIn("+dòng 2 của một", one.patch("a.txt"))
        self.assertNotIn("của hai", one.patch("a.txt"))
        self.assertIn("+dòng 18 của hai", two.patch("a.txt"))
        self.assertNotIn("+dòng 2 của một", two.patch("a.txt"))

    def test_each_goes_back_alone(self):
        one, two = self.two()
        both = self.read("a.txt")
        self.assertEqual(one.go_back(), 2)
        self.assertEqual(self.read("a.txt"), LINES.replace("dòng 18\n", "dòng 18 của hai\n"))
        self.assertEqual([p.exists() for p in (self.root / "một.txt", self.root / "hai.txt")], [False, True])
        self.assertEqual((self.files(one), len(self.files(two))), ([], 2))
        self.assertEqual(one.go_back(again=True), 2)
        self.assertEqual((self.read("a.txt"), (self.root / "một.txt").exists()), (both, True))
        self.assertEqual((two.go_back(), one.go_back()), (2, 2))
        self.assertEqual(run_git(self.root, "status", "--porcelain", "--", "*.txt"), "")
        with self.assertRaises(Problem):
            one.go_back()

    def test_what_comes_back_keeps_what_came_after(self):
        one, two = self.two()
        one.go_back()
        self.do("Thêm nữa", {"edit": "a.txt", "old": "dòng 10\n", "new": "dòng 10 của hai\n"}, job=two)
        self.put("tay.txt", "của tôi\n")
        one.go_back(again=True)
        self.assertEqual([self.read("a.txt").count(x) for x in ("dòng 2 của một", "dòng 10 của hai", "dòng 18 của hai")], [1, 1, 1])
        self.assertEqual(self.read("tay.txt"), "của tôi\n")

    def test_the_same_lines(self):
        one = self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"}, {"write": "mới.txt", "text": "1\n2\n3\n"})
        two = self.do("Việc hai", {"edit": "a.txt", "old": "dòng 2 của một\n", "new": "dòng 2 của hai\n"}, {"edit": "mới.txt", "old": "2\n", "new": "hai\n"})
        self.assertEqual([x[1:] for x in self.files(one, "mixed", "also")], [(True, ["Việc hai"])] * 2)
        before = self.read("a.txt"), self.read("mới.txt")
        with self.assertRaisesRegex(Problem, "Việc hai"):
            one.go_back()
        self.assertEqual((self.read("a.txt"), self.read("mới.txt")), before)  # all or nothing
        self.assertEqual(two.go_back(), 2)
        self.assertEqual((self.read("a.txt"), self.read("mới.txt")), (LINES.replace("dòng 2\n", "dòng 2 của một\n"), "1\n2\n3\n"))
        self.assertEqual(one.go_back(), 2)
        self.assertEqual((self.read("a.txt"), (self.root / "mới.txt").exists()), (LINES, False))

    def test_what_the_user_changes_by_hand(self):
        self.put("trước.txt", "của tôi từ trước\n")
        one = self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"}, {"write": "một.txt", "text": "1\n"})
        self.put("a.txt", self.read("a.txt").replace("dòng 18\n", "dòng 18 sửa tay\n").replace("dòng 2 của một", "dòng 2 của một, sửa tay"))
        self.put("tay.txt", "của tôi\n")
        self.assertEqual(self.files(one, "you"), [("a.txt", None), ("một.txt", None), ("tay.txt", True)])
        self.assertEqual(one.go_back(), 2)
        self.assertEqual(self.read("a.txt"), LINES.replace("dòng 18\n", "dòng 18 sửa tay\n"))  # what was on its own line goes with it
        self.assertEqual([self.read(x) for x in ("tay.txt", "trước.txt")], ["của tôi\n", "của tôi từ trước\n"])
        self.assertFalse((self.root / "một.txt").exists())

    def test_what_came_with_a_pull(self):
        one = self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"})
        self.put("đồng đội.txt", "x\n")
        run_git(self.root, "add", "đồng đội.txt")
        run_git(self.root, "commit", "-qm", "feat: của đồng đội")
        self.assertEqual(self.files(one), [("a.txt",)])
        one.go_back()
        self.assertEqual((self.read("đồng đội.txt"), self.read("a.txt")), ("x\n", LINES))

    def test_each_commits_its_own_part(self):
        one, two = self.two()
        self.put("a.txt", self.read("a.txt").replace("dòng 10\n", "dòng 10 sửa tay\n"))
        self.accept(one), self.accept(two)
        self.put("a.txt", self.read("a.txt").replace("dòng 12\n", "dòng 12 sau khi nhận\n"))
        run_git(self.root, "add", "hai.txt")  # the user has staged something else
        folder, about = self.read("a.txt"), one.to_commit()
        self.assertEqual(about["rest"], ["hai.txt"])  # it was there when the proofs ran, and is not in this commit
        self.assertEqual(self.commit(one), {"a.txt": "part", "một.txt": "whole"})
        self.assertEqual(self.read("a.txt"), folder)
        self.assertEqual(run_git(self.root, "show", "HEAD:a.txt"), LINES.replace("dòng 2\n", "dòng 2 của một\n").replace("dòng 10\n", "dòng 10 sửa tay\n"))
        self.assertIn("A  hai.txt", run_git(self.root, "status", "--porcelain").splitlines())
        self.assertNotIn("một.txt", run_git(self.root, "status", "--porcelain"))
        self.assertEqual(self.commit(two), {"a.txt": "part", "hai.txt": "whole"})
        self.assertEqual(run_git(self.root, "diff", "-U0", "--", "a.txt").count("\n+dòng 12 sau khi nhận"), 1)
        self.assertEqual(run_git(self.root, "diff", "--shortstat").strip().split(",")[0], "1 file changed")

    def test_a_commit_of_lines_that_two_tasks_changed(self):
        one = self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"})
        two = self.do("Việc hai", {"edit": "a.txt", "old": "dòng 2 của một\n", "new": "dòng 2 của hai\n"})
        self.accept(one), self.accept(two)
        self.assertEqual(self.commit(two), {"a.txt": "mixed"})  # the user was told, and wanted it
        self.assertIn("dòng 2 của hai", run_git(self.root, "show", "HEAD:a.txt"))
        self.assertEqual(run_git(self.root, "status", "--porcelain", "--", "a.txt"), "")

    def test_files_that_go_and_move(self):
        self.put("cũ.txt", LINES.upper())
        self.put("bỏ.txt", "x\n")
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-qm", "feat: b")
        one = self.do("Việc một", {"run": "mv cũ.txt mới.txt && rm bỏ.txt"}, {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"})
        self.do("Việc hai", {"edit": "a.txt", "old": "dòng 18\n", "new": "dòng 18 của hai\n"})
        self.assertEqual(self.files(one, "state", "was"), [("a.txt", "M", None), ("bỏ.txt", "D", None), ("mới.txt", "R", "cũ.txt")])
        self.assertEqual(one.go_back(), 3)
        self.assertEqual([(self.root / x).exists() for x in ("cũ.txt", "bỏ.txt", "mới.txt")], [True, True, False])
        one.go_back(again=True)
        self.accept(one)
        self.assertEqual(self.commit(one), {"a.txt": "part", "bỏ.txt": "whole", "cũ.txt": "whole", "mới.txt": "whole"})
        self.assertEqual(set(run_git(self.root, "show", "--name-status", "--no-renames", "--format=", "HEAD", "--", "*.txt").split("\n")[:-1]),
                         {"M\ta.txt", "D\tbỏ.txt", "D\tcũ.txt", "A\tmới.txt"})
        self.assertEqual(run_git(self.root, "status", "--porcelain", "--", "*.txt"), " M a.txt\n")

    def test_after_a_commit_a_new_list_begins(self):
        one = self.accept(self.do("Việc một", {"edit": "a.txt", "old": "dòng 2\n", "new": "dòng 2 của một\n"}))
        self.commit(one)
        self.assertEqual(self.files(one), [("a.txt",)])  # still what was accepted
        with self.assertRaisesRegex(Problem, "đã commit"):
            one.go_back()
        self.do("Thêm dòng cuối", {"edit": "a.txt", "old": "dòng 20\n", "new": "dòng 20 nữa\n"}, job=one)
        self.assertNotIn("của một", one.patch("a.txt").replace(" dòng 2 của một", ""))
        self.assertEqual((one.sheet["accepted"], one.sheet["commit"], one.go_back()), ("", "", 1))
        self.assertEqual(self.read("a.txt"), LINES.replace("dòng 2\n", "dòng 2 của một\n"))

    def test_a_folder_inside_a_repository(self):
        inner = small_project(self.root / "app", git=False)
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-qm", "feat: app")
        self.root = inner
        self.put("a.txt", LINES)
        run_git(inner, "add", "-A")
        run_git(inner, "commit", "-qm", "feat: a trong app")
        one, two = self.two()
        self.accept(one), self.accept(two)
        self.assertEqual(self.commit(one), {"a.txt": "part", "một.txt": "whole"})
        self.assertEqual(run_git(inner, "show", "--name-only", "--format=", "HEAD", "--", "*.txt").split("\n")[:-1], ["app/a.txt", "app/một.txt"])
        self.assertIn("dòng 2 của một", run_git(inner, "show", "HEAD:app/a.txt"))
        self.assertNotIn("của hai", run_git(inner, "show", "HEAD:app/a.txt"))

    def test_without_git(self):
        root = small_project(self.tmp / "không git", git=False)
        self.root = root
        self.put("a.txt", LINES)
        one, two = self.two()
        self.assertEqual((self.files(one), one.go_back()), ([("a.txt",), ("một.txt",)], 2))
        self.assertEqual(self.read("a.txt"), LINES.replace("dòng 18\n", "dòng 18 của hai\n"))
        self.assertFalse(self.accept(two).to_commit()["git"])


if __name__ == "__main__":
    unittest.main()
