#!/usr/bin/env python3
"""Bring your projects to the Maestro in this folder. Your folder names do not matter: each project says which template it uses.

  python3 maestro/update.py ~/work/my-app                      show the plan, ask, update, run the checks
  python3 maestro/update.py ~/work/my-app ~/work/shop --yes    several projects, without a question
  python3 maestro/update.py ~/work/my-app --check              is it up to date? changes nothing
  python3 maestro/update.py ~/work/my-app --to maestro-direct  change to another template

Run `git pull` in this folder first. Your code, documents, tasks, knowledge, and settings stay; a backup is made.
Exit: 0 everything is up to date or updated · 1 a project failed or was cancelled · 3 with --check, an update is there.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def load():
    script = HERE / "platform/.workspace/framework/scripts/maestro-update.py"
    spec = importlib.util.spec_from_file_location("maestro_update", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="+", help="the folder of a project that uses Maestro")
    ap.add_argument("--to", default="", help="change to this template, for example maestro-direct")
    ap.add_argument("--check", action="store_true", help="compare versions and change nothing")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and change nothing")
    ap.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)  # keep the order with what the installer prints
    args.source = None
    maestro = load()
    to = f"maestro-{args.to.removeprefix('maestro-')}" if args.to else ""
    codes = []
    for given in args.project:
        root = Path(given).expanduser().resolve()
        print(f"== {root}")
        try:
            codes.append(update(maestro, root, args, to))
        except SystemExit as stop:  # the next project still gets its turn
            print(stop.code)
            codes.append(1)
    return 1 if any(c not in (0, 3) for c in codes) else max(codes)


def update(maestro, root: Path, args: argparse.Namespace, to: str) -> int:
    if not root.is_dir():
        sys.exit(f"There is no such folder. A new project: cp -R {HERE}/{to or 'maestro-sdlc'} {root}")
    if root == HERE or HERE in root.parents:
        sys.exit("This is Maestro itself. Name a project of yours.")
    if not maestro.installer(maestro.ROOT).has_maestro(root):
        sys.exit("No Maestro in this folder. Add it with the template that you want:\n"
                 f"  python3 {HERE}/{to or 'maestro-sdlc'}/{maestro.SCRIPTS}/apply-to.py {root}")
    for nested in sorted(root.glob(f"maestro-*/{maestro.RECORD}")):  # what `cp -R` does when the project exists already
        folder = nested.relative_to(root).parts[0]
        print(f"  ! {folder}/ in this project is a whole template, probably from `cp -R` onto an existing folder.\n"
              "    The project does not use it; delete it when nothing in it is yours.")
    return maestro.update(root, args, HERE, to)


if __name__ == "__main__":
    raise SystemExit(main())
