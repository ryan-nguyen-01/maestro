#!/usr/bin/env python3
"""Update the Maestro in THIS project to the newest version of the same template. Run it in the project.

  python3 .workspace/framework/scripts/maestro-update.py [option]

  (no option)   show the plan, ask, update, run the checks
  --check       which version runs here, and is there a newer one? changes nothing
  --dry-run     only the plan
  --source X    get it from this folder or Git address, from now on

Where the new version comes from, first match:
  1. --source: a folder that holds Maestro, or a Git address
  2. the folder this machine used last time (.workspace/local/maestro-source, not in Git)
  3. the address in .workspace/install.json (in Git, so a teammate who only cloned the project can update too):
     downloaded to ~/.cache/maestro/. The update runs the installer from there, so it asks before the first download.
A folder is used as it is: run `git pull` there yourself. A download is refreshed every time.

The work is done by the NEW version's own apply-to.py. Your code, documents, tasks, knowledge, and settings stay.
It warns when the source does not contain the installed version: that would be a step back.
Exit: 0 up to date or updated · 1 failed or cancelled · 3 with --check, a different version is available.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = Path(".workspace/framework/scripts")
RECORD = ".workspace/framework/VARIANT.yaml"
CACHE = Path.home() / ".cache" / "maestro"
ADDRESS = re.compile(r"(?:https://|ssh://|[\w.-]+@[\w.-]+:)[^\s]+")


def installer(template: Path):
    """The functions of a template's apply-to.py; its TEMPLATE is that template."""
    spec = importlib.util.spec_from_file_location("maestro_apply_to", template / SCRIPTS / "apply-to.py")
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def find_template(source: Path, name: str) -> Path | None:
    """By the name in its record, not by its folder: folders may move. A template that was renamed lists its
    earlier names in `formerly:`."""
    for depth in ("", "*/", "*/*/"):
        for v in sorted(source.glob(depth + RECORD)):
            text = v.read_text(encoding="utf-8")
            names = re.findall(r"(?m)^name:[ \t]*\"?([\w.-]+)", text)
            for line in re.findall(r"(?m)^formerly:(.*)$", text):
                names += re.findall(r"[\w.-]+", line)
            template = v.parents[len(Path(RECORD).parts) - 1]
            if name in names and (template / SCRIPTS / "apply-to.py").is_file():
                return template
    return None


def download(url: str, yes: bool) -> Path:
    folder = CACHE / hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    if (folder / ".git").is_dir():
        cmd = ["git", "-C", str(folder), "pull", "--ff-only", "--quiet"]
    else:
        print(f"Maestro is not on this machine yet. It comes from {url}\nand its installer runs on this project.")
        if not yes and (not sys.stdin.isatty() or input("Download it? [y/N] ").strip().lower() not in ("y", "yes")):
            sys.exit("Nothing was changed. Use --yes to download it without a question, or --source <folder>.")
        CACHE.mkdir(parents=True, exist_ok=True)
        cmd = ["git", "clone", "--filter=blob:none", "--quiet", "--", url, str(folder)]
    quiet = dict(os.environ)
    if not sys.stdin.isatty():  # nobody can answer: fail, do not wait for a password
        quiet.update(GIT_TERMINAL_PROMPT="0", GIT_SSH_COMMAND=os.environ.get("GIT_SSH_COMMAND", "ssh -o BatchMode=yes"))
    r = subprocess.run(cmd, capture_output=True, text=True, env=quiet)
    github = re.match(r"(?:ssh://)?git@github\.com[:/](.+)$", url)
    if r.returncode != 0 and github:  # this machine has no SSH key for GitHub; a public repository needs none over HTTPS
        cmd = [f"https://github.com/{github.group(1)}" if part == url else part for part in cmd]
        if "pull" in cmd:
            cmd[cmd.index("--quiet"):] = ["--quiet", f"https://github.com/{github.group(1)}", "HEAD"]
        r2 = subprocess.run(cmd, capture_output=True, text=True, env=quiet)
        r = r2 if r2.returncode == 0 else r
    if r.returncode != 0:
        sys.exit(f"Could not get Maestro from {url}:\n{r.stderr.strip()}\nNothing was changed. "
                 "With a copy on this machine: --source <folder>")
    return folder


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="compare versions and change nothing")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and change nothing")
    ap.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    ap.add_argument("--source", help="a folder that holds Maestro, or a Git address")
    return update(ROOT, ap.parse_args())


def update(root: Path, args: argparse.Namespace, folder: Path | None = None, to: str = "") -> int:
    """`folder` and `to` come from update.py in a copy of Maestro's repository: take the new version from that copy, and
    change to the template `to`."""
    outside = folder is not None
    here = installer(ROOT)
    lock = here.read_lock(root)
    name = lock.get("template") or here.variant_name(root)
    if not name:
        sys.exit("This folder does not say which template it uses. Run a template's .workspace/framework/scripts/apply-to.py "
                 "on it once; after that, this command works.")
    note = root / here.SOURCE_NOTE
    last = note.read_text(encoding="utf-8").strip() if note.is_file() else ""
    source = args.source or (last if last and Path(last).is_dir() else "") or lock.get("source", "")
    if not source and not folder:
        sys.exit("Nobody recorded where this project's Maestro came from. Name it once:\n"
                 "  python3 .workspace/framework/scripts/maestro-update.py --source <folder that holds Maestro, or its Git address>")
    folder = folder or Path(source).expanduser()
    if not folder.is_dir():
        if not ADDRESS.fullmatch(source):
            sys.exit(f"Not a folder, and not an https or ssh address: {source}")
        folder = download(source, args.yes)
    folder = folder.resolve()
    template = find_template(folder, to or name)
    if template is None:
        sys.exit(f"{folder} has no template named {to or name}.")
    if template == root:
        sys.exit("This folder is the template itself. Run the command in a project that uses it.")

    new = installer(template)
    if not hasattr(new, "template_version"):
        sys.exit(f"The Maestro in {folder} is older than this command. Get a newer one (git pull), then rerun.")
    there = new.template_version(template)

    def label(v: dict) -> str:
        return f"{v.get('version', 'unknown')}" + (f" ({v['commit']})" if v.get("commit") else "")
    change = template != find_template(folder, name)
    print(f"{name}{f' -> {new.variant_name(template)}' if change else ''}: here "
          f"{label(lock) if lock else 'an install without a record'}, available {label(there)}\n  from {folder}")
    had = lock.get("files", {})
    units = new.shipped_units(template)
    news = [u for u in units if new.unit_id(template, u) != had.get(u) and not (u in new.ENTRY_DOCS and u not in had)]
    gone = [u for u in had if u not in units]
    if lock and not news and not gone and not change:
        if (args.source or outside) and not args.check and not args.dry_run:  # nothing to install: remember the place
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_text(f"{folder}\n", encoding="utf-8")
        print("Up to date.")
        return 0
    if lock:
        print(f"  {len(news)} file(s) or skills are new or changed, {len(gone)} are gone")
    # is the installed commit part of this source's history? If not, the "new" version may be a step back
    commit = lock.get("commit", "").partition("+")[0]
    back = bool(commit and there["commit"]) and subprocess.run(
        ["git", "-C", str(folder), "merge-base", "--is-ancestor", commit, "HEAD"], capture_output=True).returncode != 0
    numbers = [[int(n) for n in re.findall(r"\d+", v.get("version", ""))] for v in (there, lock)]
    back = back or (all(numbers) and numbers[0] < numbers[1])  # a project that began as a copy records no commit
    if back:
        print("  ! this source does not contain the version that runs here, so it may be OLDER. Run git pull in it first.")
        if args.yes and not args.source:
            sys.exit("Nothing was changed. To use it anyway, " + ("leave out --yes and confirm it." if outside else "name it with --source."))
    if args.check:
        print("Update: " + ("the same command without --check" if outside else "python3 .workspace/framework/scripts/maestro-update.py"))
        return 3
    cmd = [sys.executable, str(template / SCRIPTS / "apply-to.py"), str(root)]
    cmd += ["--switch-variant"] * change + ["--dry-run"] * args.dry_run + ["--yes"] * args.yes
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
