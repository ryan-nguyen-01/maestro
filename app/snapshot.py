"""What changed since a moment, to the byte, without a trace in the project's own Git.

Each snapshot is a Git tree in a repository of the app's own, outside the project. It knows every file that the project
does not ignore, so the app can show what one task changed in a folder that was not clean before, can tell when a proof
is older than the code, and can put a file back. Several tasks work in one folder, one after the other. From the snapshots
around their turns it can tell whose change is whose, down to the lines of one file.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

# never copied: what belongs to this machine, what can be made again, and what may hold a secret
LEFT_OUT = """.git
.agent/
.workspace/local/
node_modules/
.venv/
__pycache__/
.DS_Store
.env
.env.*
!.env.example
!.env.sample
*.pem
*.key
"""
MADE_AGAIN = "dist/\nbuild/\n.next/\ntarget/\ncoverage/\n"  # only where no .gitignore speaks for the project
BIG = 20_000_000
RECORDS = ".workspace/"  # Maestro's own notes: they change with every step, and are not the product


class Lost(Exception):
    """A snapshot that cannot be taken or read."""


class Shadow:
    def __init__(self, root: Path, home: Path):
        self.root, self.home = Path(root), Path(home) / "snap.git"
        self.lock = threading.RLock()
        self.known: dict[tuple, object] = {}  # about snapshots, and those never change

    def git(self, *args: str, given: str = "", index: str = "") -> str:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_DIR=str(self.home), GIT_WORK_TREE=str(self.root), GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
        if index:
            env["GIT_INDEX_FILE"] = index
        try:
            r = subprocess.run(["git", "-c", "core.quotepath=off", "-c", "core.fsmonitor=false", "-c", "core.autocrlf=false",
                                "-c", "advice.addEmbeddedRepo=false", *args], cwd=str(self.root), env=env, input=given.encode("utf-8", "surrogateescape"),
                               capture_output=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise Lost(str(e)) from None
        if r.returncode:
            raise Lost(r.stderr.decode("utf-8", "replace").strip() or f"git {args[0]}")
        return r.stdout.decode("utf-8", "surrogateescape")

    def own(self, *args: str) -> str:
        """The project's own Git, only to look."""
        r = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, errors="replace", timeout=20)
        return r.stdout.strip() if r.returncode == 0 else ""

    def ready(self) -> None:
        if (self.home / "HEAD").is_file():
            return
        if not shutil.which("git"):
            raise Lost("Máy này chưa có Git.")
        self.home.parent.mkdir(parents=True, exist_ok=True)
        kind, objects = self.own("rev-parse", "--show-object-format") or "sha1", self.own("rev-parse", "--git-path", "objects")
        subprocess.run(["git", "init", "-q", "--bare", f"--object-format={kind}", str(self.home)], capture_output=True, timeout=20, check=True)
        os.chmod(self.home, 0o700)
        ignores = (self.root / ".gitignore").is_file()
        (self.home / "info").mkdir(exist_ok=True)
        (self.home / "info/exclude").write_text(LEFT_OUT + ("" if ignores else MADE_AGAIN), encoding="utf-8")
        if objects:  # what the project has committed is read there, not copied
            base = Path(objects) if os.path.isabs(objects) else self.root / objects
            (self.home / "objects/info").mkdir(exist_ok=True)
            (self.home / "objects/info/alternates").write_text(f"{base.resolve()}\n", encoding="utf-8")
            index = self.own("rev-parse", "--git-path", "index")
            index = Path(index) if os.path.isabs(index) else self.root / index
            if index.is_file() and os.path.realpath(self.own("rev-parse", "--show-toplevel") or "/") == os.path.realpath(self.root):
                shutil.copyfile(index, self.home / "index")  # nothing that is unchanged has to be read again

    def take(self) -> str:
        """The folder as it is now, as one id. The same content gives the same id."""
        with self.lock:
            self.ready()
            try:
                self._add()
            except Lost:  # a copied index of a kind that does not work here
                (self.home / "index").unlink(missing_ok=True)
                self._add()
            return self.git("write-tree").strip()

    def _add(self) -> None:
        big = []
        for name in self.git("ls-files", "-o", "-z", "--exclude-standard").split("\0"):
            try:
                if name and (self.root / name).lstat().st_size > BIG:
                    big.append(name)
            except OSError:
                pass
        # the project's .gitignore does not reach what it tracks already, so the private files are taken out by name
        self.git("add", "-A", "--", ".", *(f":(exclude,literal){n}" for n in big))
        tracked = self.git("ls-files", "-z", "-c", "-i", "--exclude-from", str(self.home / "info/exclude"))
        if tracked:
            self.git("update-index", "-z", "--force-remove", "--stdin", given=tracked)

    def files(self, a: str, b: str) -> list[dict]:
        """[{path, state, added, removed, records}]; state is A, M, D, or R (with `was`). added is None for a binary file."""
        if a == b:
            return []
        if ("files", a, b) in self.known:
            return [dict(f) for f in self.known["files", a, b]]
        names, found = self.git("diff", "--name-status", "-z", "-M", a, b).split("\0"), {}
        while len(names) > 1:
            state = names.pop(0)[:1]
            was = names.pop(0)
            path = names.pop(0) if state in "RC" else was
            found[path] = {"path": path, "state": state, "records": path.startswith(RECORDS), **({"was": was} if path != was else {})}
        rows = self.git("diff", "--numstat", "-z", "-M", a, b).split("\0")
        while len(rows) > 1:
            added, removed, path = rows.pop(0).split("\t")
            if not path:  # a rename: the two names follow
                rows.pop(0)
                path = rows.pop(0)
            if path in found:
                found[path].update(added=None if added == "-" else int(added), removed=None if removed == "-" else int(removed))
        return [dict(f) for f in self.keep(("files", a, b), sorted(found.values(), key=lambda f: (f["records"], f["path"])))]

    def keep(self, key: tuple, value):
        while len(self.known) > 400:
            self.known.pop(next(iter(self.known)), None)
        self.known[key] = value
        return value

    def rows(self, a: str, b: str) -> dict:
        """{path: (before, after)}, each a (mode, id), or None where the file is not there. A rename is two of them."""
        if ("rows", a, b) in self.known:
            return self.known["rows", a, b]
        found, parts = {}, self.git("diff-tree", "-r", "-z", "--no-renames", a, b).split("\0")
        while len(parts) > 1:
            old, new, was, now, _ = parts.pop(0)[1:].split(" ")
            found[parts.pop(0)] = tuple(None if not i.strip("0") else (mode, i) for mode, i in ((old, was), (new, now)))
        return self.keep(("rows", a, b), found)

    def plus(self, tree: str, turns: list[tuple[str, str]]) -> tuple[str, dict]:
        """The snapshot with the changes of these turns on top, without what happened between them: (snapshot, mixed).

        `mixed` is {path: {numbers of the turns}} where lines cannot be told apart; the changes of those lines are left out."""
        key = ("plus", tree, *turns)
        if key in self.known:
            return self.known[key]
        steps: dict[str, list] = {}
        for n, (a, b) in enumerate(turns):
            for path, (was, now) in self.rows(a, b).items():
                done = steps.setdefault(path, [])
                if done and done[-1][1:] == (now, was):  # taken back by a later turn
                    done.pop()
                else:
                    done.append((n, was, now))
        new, mixed, apart = {}, {}, {}
        for path, changes in steps.items():
            for n, was, now in changes:
                a = turns[n][0]
                if a not in apart:
                    apart[a] = self.rows(tree, a)
                have = new[path] if path in new else apart[a][path][0] if path in apart[a] else was
                if have == now:
                    continue
                put, clean = (now, True) if have == was else self.merged(have, was, now)
                new[path] = put
                if not clean:
                    mixed.setdefault(path, set()).add(n)
        return self.keep(key, (self.tree(tree, new), mixed))

    def tree(self, start: str, files: dict) -> str:
        """The snapshot with these files, {path: (mode, id) or None}, put in their place."""
        if not files:
            return start
        with self.lock:
            index = str(self.home / "apart.index")
            self.git("read-tree", start, index=index)
            rows = "".join(f"{mode} {i}\t{path}\0" for path, (mode, i) in ((p, e or ("0", "0" * len(start))) for p, e in files.items()))
            self.git("update-index", "-z", "--replace", "--index-info", given=rows, index=index)
            return self.git("write-tree", index=index).strip()

    def merged(self, have, was, now) -> tuple:
        """What turned `was` into `now`, done to `have`: (file, clean). Where both changed the same lines, `have` keeps its own."""
        if not (have and was and now) or any(e[0][:3] != "100" for e in (have, was, now)):
            return have, False
        with tempfile.TemporaryDirectory(prefix="merge-", dir=self.home) as tmp:
            for name, entry in (("have", have), ("was", was), ("now", now)):
                (Path(tmp) / name).write_bytes(self.blob(entry[1]))
            merge = ["git", "merge-file", "-p", "-q", "have", "was", "now"]
            r = subprocess.run(merge, cwd=tmp, capture_output=True, timeout=60)
            clean = r.returncode == 0  # else the number of such places, or an error, as with a binary file
            if not clean:
                r = subprocess.run([*merge[:2], "--ours", *merge[2:]], cwd=tmp, capture_output=True, timeout=60)
                if r.returncode:
                    return have, False
            (Path(tmp) / "new").write_bytes(r.stdout)
            made = self.git("hash-object", "-w", "--no-filters", str(Path(tmp) / "new")).strip()
        return (now[0] if now[0] != was[0] else have[0], made), clean

    def blob(self, number: str) -> bytes:
        return self.git("cat-file", "blob", number).encode("utf-8", "surrogateescape")


    def patch(self, a: str, b: str, *paths: str) -> str:
        return self.git("diff", "--no-color", "--no-ext-diff", "--no-textconv", "-M", a, b, "--", *(f":(literal){p}" for p in paths))

    def same(self, a: str, b: str) -> bool:
        """Is the product the same? Maestro's own notes do not count."""
        return a == b or bool(a and b) and not self.git("diff", "--name-only", a, b, "--", ".", f":(exclude,literal){RECORDS}").strip()

    def export(self, tree: str, to: Path) -> None:
        """The files of that snapshot, into an empty folder."""
        index = str(Path(to) / ".index")
        r = subprocess.run(["git", "--git-dir", str(self.home), "--work-tree", str(to), "-c", "core.autocrlf=false", "read-tree", "--reset", "-u", tree],
                           env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_INDEX_FILE": index}, capture_output=True, timeout=180)
        Path(index).unlink(missing_ok=True)
        if r.returncode:
            raise Lost(r.stderr.decode("utf-8", "replace").strip() or "git read-tree")

    def put_back(self, tree: str, files: list[dict]) -> None:
        """These files as they were in that snapshot."""
        with self.lock:
            for f in files:
                if f["state"] in "AR":
                    (self.root / f["path"]).unlink(missing_ok=True)
                if f["state"] != "A":
                    self.git("checkout", "-f", tree, "--", f":(literal){f.get('was', f['path'])}")
