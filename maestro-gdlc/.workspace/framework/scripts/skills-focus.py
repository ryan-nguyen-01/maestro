#!/usr/bin/env python3
"""Focus the skill set on THIS project's stack — fewer skills loaded, less context per session.

Claude Code loads the description of every skill in .claude/skills/ into every session. A template ships
hundreds; a real project uses a handful. This script detects the stack from the project's own files and
moves the unrelated skills to .workspace/skills-archive/ (not loaded, restorable any time).

  python3 .workspace/framework/scripts/skills-focus.py                      # status: loaded / archived, context cost
  python3 .workspace/framework/scripts/skills-focus.py --suggest            # detect the stack, show what would be kept
  python3 .workspace/framework/scripts/skills-focus.py --apply              # apply the suggestion (asks first)
  python3 .workspace/framework/scripts/skills-focus.py --keep react,prisma  # keep these too (substring match on skill names)
  python3 .workspace/framework/scripts/skills-focus.py --restore all        # bring everything back (or --restore name,name)

Workflow, process, and project skills (category: project, written for this project) are never archived.
Changing installed skills needs the user's OK (R-011-12): agents propose --suggest and run --apply only after
the user agrees. No third-party dependencies.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[2]
SKILLS = ROOT / ".claude" / "skills"
ARCHIVE = ROOT / ".workspace" / "skills-archive"
SKIP_DIRS = {".git", ".claude", ".workspace", ".codex", "node_modules", "dist", "build", ".next", "vendor",
             "__pycache__", ".venv", "venv", "scripts"}
ALWAYS_CATEGORIES = {"workflow", "meta-process", "project"}
ALWAYS_NAMES = {"test-driven-development", "systematic-debugging", "verification-before-completion",
                "finishing-a-development-branch", "api-design-principles", "requesting-code-review",
                "receiving-code-review", "writing-plans", "executing-plans", "legacy-code-comprehension"}

# evidence in project files -> substrings of skill names worth keeping
DEPENDENCY_HINTS = {
    "react": ["react"], "next": ["next"], "vue": ["vue"], "nuxt": ["nuxt", "vue"], "@angular/core": ["angular"],
    "svelte": ["svelte"], "astro": ["astro"], "express": ["express", "node"], "@nestjs/core": ["nestjs"],
    "fastify": ["fastify"], "prisma": ["prisma"], "drizzle-orm": ["drizzle"], "tailwindcss": ["tailwind"],
    "@mui/material": ["mui"], "framer-motion": ["framer-motion"], "gsap": ["gsap"], "stripe": ["stripe"],
    "@playwright/test": ["playwright"], "typescript": ["typescript"], "expo": ["expo"],
    "react-native": ["react-native", "expo"], "firebase": ["firebase"], "convex": ["convex"],
    "@medusajs": ["medusa"], "mongoose": ["mongo"], "mongodb": ["mongo"], "redis": ["redis"], "ioredis": ["redis"],
    "pg": ["postgres"], "postgres": ["postgres"], "mysql": ["mysql"], "mysql2": ["mysql"],
    "@aws-sdk": ["aws"], "aws-sdk": ["aws"], "@azure": ["azure"], "@google-cloud": ["gcp", "google-cloud"],
    "better-auth": ["better-auth"], "openai": ["llm", "prompt"], "@anthropic-ai/sdk": ["llm", "prompt"],
    "fastapi": ["fastapi", "python"], "django": ["django", "python"], "flask": ["flask", "python"],
    "celery": ["celery"], "pytest": ["python-testing", "python"], "sqlalchemy": ["sqlalchemy", "postgres"],
    "langchain": ["llm", "rag", "prompt"], "anthropic": ["llm", "prompt"],
}
FILE_HINTS = {
    "go.mod": ["go-", "golang"], "Cargo.toml": ["rust", "axum"], "pom.xml": ["java", "spring"],
    "build.gradle": ["java", "spring", "kotlin"], "build.gradle.kts": ["kotlin", "spring"], "Gemfile": ["ruby", "rails", "rspec"],
    "pubspec.yaml": ["flutter", "dart"], "Dockerfile": ["docker"], "docker-compose.yml": ["docker"],
    "compose.yaml": ["docker"], "vercel.json": ["vercel"], "uv.lock": ["python-uv", "python"],
    "pyproject.toml": ["python"], "requirements.txt": ["python"], "nginx.conf": ["nginx"],
}
SUFFIX_HINTS = {".tf": ["terraform"], ".csproj": ["csharp", "aspnet", "dotnet", "blazor"], ".py": ["python"],
                ".go": ["go-"], ".rs": ["rust"], ".kt": ["kotlin"], ".swift": ["swift", "ios"], ".rb": ["ruby"]}


def skill_meta(d: Path) -> tuple[str, int]:
    text = (d / "SKILL.md").read_text(encoding="utf-8", errors="ignore") if (d / "SKILL.md").exists() else ""
    head = text.split("\n---", 1)[0]
    cat = re.search(r"(?m)^category:\s*(\S+)", head)
    desc = re.search(r"(?ms)^description:\s*(.*?)(?=^\S|\Z)", head)  # a folded value continues on indented lines
    return (cat.group(1) if cat else "misc"), len(desc.group(1)) if desc else 0


def project_files():
    for folder, dirs, files in os.walk(ROOT):
        depth = len(Path(folder).relative_to(ROOT).parts)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS) if depth < 5 else []
        yield from (Path(folder) / f for f in sorted(files))


def detect() -> tuple[set[str], list[str]]:
    keys, evidence = set(), []
    for f in project_files():
        hints = FILE_HINTS.get(f.name, []) + SUFFIX_HINTS.get(f.suffix, [])
        if hints:
            keys.update(hints)
            evidence.append(f"{f.relative_to(ROOT)} -> {', '.join(hints)}")
        if f.name in ("package.json", "requirements.txt", "pyproject.toml"):
            text = f.read_text(encoding="utf-8", errors="ignore")
            deps = set()
            if f.name == "package.json":
                try:
                    data = json.loads(text)
                    for k in ("dependencies", "devDependencies", "peerDependencies"):
                        deps |= set((data.get(k) or {}).keys())
                except json.JSONDecodeError:
                    pass
            else:
                deps = {re.split(r"[<>=\[ ;~!]", l.strip().strip('"'))[0].lower() for l in text.splitlines() if l.strip()}
            for dep in deps:
                for hint, kws in DEPENDENCY_HINTS.items():
                    if dep == hint or dep.startswith(hint + "/") or (hint.startswith("@") and dep.startswith(hint)):
                        keys.update(kws)
                        evidence.append(f"{f.relative_to(ROOT)}: {dep} -> {', '.join(kws)}")
    return keys, evidence


# language-level keywords only match skills that START with them ("python-testing" yes, "fastapi-python" no):
# a .py file says nothing about which Python framework the project uses
GENERIC = {"typescript", "python", "node", "go-", "golang", "java", "kotlin", "rust", "ruby", "swift", "csharp",
           "dotnet", "dart"}


def matches(name: str, key: str) -> bool:
    if name.startswith(key):
        return True
    return key not in GENERIC and ("-" + key) in name


def suggest(extra: set[str]) -> tuple[list[str], list[str], list[str]]:
    keys, evidence = detect()
    keys |= extra
    keep, drop = [], []
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        cat, _ = skill_meta(d)
        yours = (ARCHIVE / d.name).is_dir()  # apply-to.py archived the template's copy: the loaded one is yours
        if yours or cat in ALWAYS_CATEGORIES or d.name in ALWAYS_NAMES or any(matches(d.name, k) for k in keys):
            keep.append(d.name)
        else:
            drop.append(d.name)
    return keep, drop, evidence


def tokens(dirs) -> float:
    return sum(skill_meta(d)[1] for d in dirs) / 3.8 / 1000


def refresh() -> None:
    py = sys.executable
    for script in ("build-skill-catalog.py", "build-codex-plugin.py"):
        if (SCRIPTS / script).exists():
            subprocess.run([py, str(SCRIPTS / script)], cwd=ROOT, capture_output=True, text=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suggest", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--keep", default="", help="comma-separated extra name substrings to keep")
    ap.add_argument("--restore", default="", help="'all' or comma-separated skill names")
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()
    loaded = [p for p in SKILLS.iterdir() if p.is_dir()] if SKILLS.is_dir() else []
    archived = [p for p in ARCHIVE.iterdir() if p.is_dir()] if ARCHIVE.is_dir() else []

    if args.restore:
        names = [p.name for p in archived] if args.restore == "all" else [n.strip() for n in args.restore.split(",")]
        back = [n for n in names if (ARCHIVE / n).is_dir() and not (SKILLS / n).exists()]
        for n in back:
            shutil.move(str(ARCHIVE / n), str(SKILLS / n))
        refresh()
        print(f"restored {len(back)} skill(s); loaded now: {len([p for p in SKILLS.iterdir() if p.is_dir()])}")
        for n in sorted(set(names) - set(back)):
            print(f"  {n}: " + ("already loaded" if (SKILLS / n).exists() else "not in the archive"))
        return 0

    if not (args.suggest or args.apply):
        print(f"loaded: {len(loaded)} skills (~{tokens(loaded):.1f}k tokens of descriptions per session)")
        print(f"archived: {len(archived)} in .workspace/skills-archive/  ->  --suggest to focus, --restore all to undo")
        return 0

    extra = {k.strip() for k in args.keep.split(",") if k.strip()}
    keep, drop, evidence = suggest(extra)
    if not evidence and not extra:
        print("No stack detected yet (no package.json / pyproject / go.mod / Dockerfile ... in the project).")
        print("Run this after onboarding or after the blueprint fixes the stack, or pass --keep react,postgres,...")
        return 0
    print("stack evidence:\n  " + "\n  ".join(evidence[:15]) + ("\n  ..." if len(evidence) > 15 else ""))
    print(f"keep {len(keep)} skills (~{tokens([SKILLS / n for n in keep]):.1f}k tokens): {', '.join(keep)}")
    print(f"archive {len(drop)} skills (saves ~{tokens([SKILLS / n for n in drop]):.1f}k tokens per session)")
    if not args.apply:
        return 0
    if not args.yes and input("Archive them? (restorable with --restore all) [y/N] ").strip().lower() not in ("y", "yes"):
        print("Cancelled.")
        return 1
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for n in drop:
        shutil.move(str(SKILLS / n), str(ARCHIVE / n))
    refresh()
    print(f"done: {len(keep)} loaded, {len(drop)} archived in .workspace/skills-archive/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
