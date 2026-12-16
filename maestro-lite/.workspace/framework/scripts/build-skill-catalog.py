#!/usr/bin/env python3
"""Build a discoverability layer over the flat .claude/skills/ collection.

Skills MUST stay physically flat (`.claude/skills/<name>/SKILL.md`) for harness
discovery, so instead of moving folders this script taxonomises them:

  1. Reads name + description from each SKILL.md frontmatter.
  2. Classifies into ~12 domains (heuristic on name + description).
  3. Adds `category: <domain>` as the last frontmatter line when a skill has none. A skill that is neither
     Maestro's nor in skills-lock.json was written for this project: it gets `category: project`.
  4. Writes machine index   -> .workspace/registry/skill-taxonomy.yaml
  5. Writes human catalog    -> .workspace/framework/docs/skill-catalog.md  (quick-selection tables)

Usage:
  python3 .workspace/framework/scripts/build-skill-catalog.py            # write taxonomy + catalog + inject category
  python3 .workspace/framework/scripts/build-skill-catalog.py --check     # report only, no writes (CI drift check)
  python3 .workspace/framework/scripts/build-skill-catalog.py --no-inject # build outputs but don't touch SKILL.md files
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILLS = ROOT / ".claude" / "skills"
TAXONOMY_YAML = ROOT / ".workspace" / "registry" / "skill-taxonomy.yaml"
REGISTRY_YAML = ROOT / ".workspace" / "registry" / "skills.yaml"
CATALOG_MD = ROOT / ".workspace" / "framework" / "docs" / "skill-catalog.md"
REGISTRY_START = "# >>> generated skill catalog >>>"
REGISTRY_END = "# <<< generated skill catalog <<<"

# (category, label) in match priority order. First matching rule wins.
CATEGORY_LABELS = {
    "project": "This project's own skills",
    "workflow": "Workflow (control-plane skills)",
    "knowledge-patch": "Framework knowledge patches (post-cutoff updates)",
    "game": "Game development",
    "payments": "Payments & billing",
    "mobile": "Mobile",
    "data-ai": "Data & AI",
    "testing": "Testing & QA",
    "security": "Security & auth",
    "database": "Database & data stores",
    "devops-cloud": "DevOps, cloud & infra",
    "frontend": "Frontend & UI",
    "backend": "Backend & APIs",
    "meta-process": "Engineering process & meta",
    "misc": "Misc / cross-cutting",
}

# Ordered (category, keywords) — keyword matched against "<name> <description>".
RULES = [
    ("workflow", [r"^skill-"]),  # name-prefix rule
    ("knowledge-patch", [r"knowledge-patch$"]),  # name-suffix rule
    ("game", ["game", "phaser", "pixijs", "threejs", "godot", "unity", "canvas2d", "blender", "pixel-art", "playtest", "level-design", "procedural-generation", "multiplayer-netcode", "asset-pipeline", "core-loop"]),
    ("payments", ["stripe", "paypal", "payment", "billing-ops", "finance-billing", "customer-billing"]),
    ("mobile", ["android", "kotlin", "flutter", "swift", "capacitor", "react-native", "expo", "native-ui", "building-native"]),
    ("data-ai", ["genkit", "claude-api", "foundry", "firebase-ai", "machine learning", " ml ", "ml-", "llm", "data-engineer", "data pipeline", "analytics", "rag-", "retrieval-augmented", "embedding"]),
    ("testing", ["test", "playwright", "rspec", "tdd", "webapp-testing", "verification-before", "python-testing"]),
    ("security", ["security", "owasp", "auth", " iam", "iam ", "cognito", "vulnerab"]),
    ("database", ["postgres", "mysql", "redis", "mongo", "prisma", "drizzle", "typeorm", "sql", "dynamodb", "neon", "supabase", "oracle-database", "query-expert", "convex", "database", "kql", "upstash", "firestore"]),
    ("devops-cloud", ["docker", "kubernetes", "k8s", "aws", "azure", "gcp", "cloud", "terraform", "cloudformation", "lambda", " s3", "eventbridge", "sqs", "cloudwatch", "serverless", "nginx", "traefik", "github-actions", "deploy", "firebase", "cost", "infra", "container"]),
    ("frontend", ["react", "vue", "angular", "svelte", "next", "astro", "tailwind", "shadcn", "css", " ui ", "ui ", "frontend", "framer", "gsap", " mui", "redux", "zustand", "accessibility", "web-design", "styled", "postcss", "scss", "vite", "vercel", "storefront", "admin-dashboard"]),
    ("backend", ["fastapi", "nestjs", "node", "spring", "django", "laravel", " php", "ruby", "rails", "golang", "go-", " go ", "rust", "koa", "fastify", "celery", "graphql", "rest", "websocket", "java", "aspnet", "blazor", "csharp", "axum", "tokio", "serde", "microservices", "kafka", "event-driven", "loom", "medusa", "notification", "python", "typescript", "email", "resend", "messages-ops", "performance-optim", "uv"]),
    ("meta-process", ["dispatching-parallel", "executing-plans", "writing-plans", "subagent-driven", "git-worktree", "systematic-debugging", "finishing-a-development", "code-review", "find-skills", "deep-research", "discover-", "incident-rca", "legacy-code", "source-analysis"]),
]


def parse_frontmatter(text: str) -> dict:
    """Top-level keys; a value that continues on indented lines (`description: >`) is joined into one line."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fm, key = {}, None
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            fm[key] = re.sub(r"^[>|][+-]?$", "", m.group(2).strip())
        elif key and line[:1] in " \t" and line.strip():
            fm[key] = f"{fm[key]} {line.strip()}".strip()
    return {k: unquote(v) for k, v in fm.items()}


def unquote(value: str) -> str:
    """A double-quoted YAML value reads as a JSON string, so its escaped quotes and dashes come out as text."""
    if len(value) > 1 and value[0] == value[-1] == '"':
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            pass
    return value.strip('"')


def summary(description: str, limit: int) -> str:
    """The start of a description, cut at a word: enough to choose by; the SKILL.md holds the rest."""
    text = " ".join(description.split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0].rstrip(" .,;:(-—–") + "…"


def anchored(kw: str) -> bool:
    return kw.startswith("^") or kw.endswith("$")


def hits(kw: str, hay: str) -> bool:
    """A keyword matches at a word start ("test" hits "testing", never "latest"); a trailing space in the
    keyword also requires a word end (" ml ", "iam ")."""
    pat = r"(?<![a-z0-9])" + re.escape(kw.strip()) + (r"(?![a-z0-9])" if kw.endswith(" ") else "")
    return re.search(pat, hay) is not None


def classify(name: str, description: str) -> str:
    """The skill NAME decides first (fastify-typescript is backend although its description mentions
    testing); the description decides only when the name matches no rule."""
    name = name.lower()
    for category, keywords in RULES:
        if any(re.search(kw, name) for kw in keywords if anchored(kw)):
            return category
    for hay in (f" {name} ", f" {description.lower()} "):
        for category, keywords in RULES:
            if any(hits(kw, hay) for kw in keywords if not anchored(kw)):
                return category
    return "misc"


def inject_category(path: Path, text: str, category: str) -> bool:
    """Add `category: <cat>` just before the closing `---`, so it never lands inside a multi-line value."""
    end = text.find("\n---", 3) if text.startswith("---") else -1
    if end == -1 or "category" in parse_frontmatter(text):
        return False
    path.write_text(f"{text[:end].rstrip()}\ncategory: {category}{text[end:]}", encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report only, no writes")
    ap.add_argument("--no-inject", action="store_true", help="build outputs but do not edit SKILL.md")
    args = ap.parse_args()

    lock = ROOT / "skills-lock.json"
    library = set(json.loads(lock.read_text(encoding="utf-8")).get("skills", {})) if lock.is_file() else set()
    entries = []  # (name, category, description)
    injected = 0
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
        fm = parse_frontmatter(text)
        name = fm.get("name") or skill_md.parent.name
        desc = fm.get("description", "")
        category = fm.get("category") or (classify(name, desc) if name in library or name.startswith("skill-")
                                          else "project")
        entries.append((name, category, desc))
        if not args.check and not args.no_inject and "category" not in fm:
            if inject_category(skill_md, text, category):
                injected += 1

    by_cat: dict[str, list] = {c: [] for c in CATEGORY_LABELS}
    for name, category, desc in entries:
        by_cat.setdefault(category, []).append((name, desc))

    # ---- machine index ----
    yaml_lines = [
        "# Generated by .workspace/framework/scripts/build-skill-catalog.py — do not edit by hand.",
        "version: 1",
        f"total_skills: {len(entries)}",
        "categories:",
    ]
    for cat, items in by_cat.items():  # known domains first, then any category a project invented
        label, items = CATEGORY_LABELS.get(cat, cat), sorted(items)
        yaml_lines.append(f"  {cat}:")
        yaml_lines.append(f'    label: "{label}"')
        yaml_lines.append(f"    count: {len(items)}")
        yaml_lines.append("    skills:")
        for name, _ in items:
            yaml_lines.append(f'      - "{name}"')
    yaml_text = "\n".join(yaml_lines) + "\n"

    # ---- canonical runtime registry ----
    registry_lines = [
        REGISTRY_START,
        "# Generated by .workspace/framework/scripts/build-skill-catalog.py: the skills installed here, one line each (domain | what it is for).",
        "# Look one up with grep '^  <name>:'; the skill itself is .claude/skills/<name>/SKILL.md.",
        f"catalog_total: {len(entries)}",
        "catalog:",
    ]
    for name, category, desc in sorted(entries):
        registry_lines.append(f"  {name}: {json.dumps(f'{category} | {summary(desc or name, 160)}', ensure_ascii=False)}")
    registry_lines.append(REGISTRY_END)
    registry_block = "\n".join(registry_lines)

    # ---- human catalog ----
    md = [
        "# Skill Catalog",
        "",
        f"> Generated by `.workspace/framework/scripts/build-skill-catalog.py`. **{len(entries)} skills** across "
        f"{len([c for c in by_cat if by_cat[c]])} domains. Machine index: "
        "`.workspace/registry/skill-taxonomy.yaml`. Skills stay physically flat at "
        "`.claude/skills/<name>/SKILL.md`; this catalog is the discovery layer.",
        "",
        "The table below is enough to choose by domain; the lists after it say what each skill is for. `category:`",
        "in a skill's frontmatter decides its domain.",
        "",
        "## Quick selection",
        "",
        "| Domain | # | Skills |",
        "|--------|---|--------|",
    ]
    for cat, items in by_cat.items():
        label, items = CATEGORY_LABELS.get(cat, cat), sorted(items)
        if not items:
            continue
        names = ", ".join(f"`{n}`" for n, _ in items)
        md.append(f"| **{label}** | {len(items)} | {names} |")
    md.append("")
    for cat, items in by_cat.items():
        label, items = CATEGORY_LABELS.get(cat, cat), sorted(items)
        if not items:
            continue
        md.append(f"### {label} ({len(items)})")
        md.append("")
        for name, desc in items:
            md.append(f"- **`{name}`** — {summary(desc, 200)}")
        md.append("")
    md_text = "\n".join(md)

    if args.check:
        registry_text = REGISTRY_YAML.read_text(encoding="utf-8") if REGISTRY_YAML.is_file() else ""
        pattern = re.compile(
            rf"(?ms)^{re.escape(REGISTRY_START)}$.*?^{re.escape(REGISTRY_END)}$"
        )
        registry_current = bool(
            pattern.search(registry_text)
            and pattern.sub(lambda _: registry_block, registry_text) == registry_text
        )
        print(f"[check] {len(entries)} skills; registry_current={str(registry_current).lower()}.")
        for cat, items in by_cat.items():
            print(f"  {cat:16s} {len(items)}")
        return 0 if registry_current else 1

    TAXONOMY_YAML.write_text(yaml_text, encoding="utf-8")
    CATALOG_MD.write_text(md_text, encoding="utf-8")
    registry_text = REGISTRY_YAML.read_text(encoding="utf-8") if REGISTRY_YAML.is_file() else ""
    pattern = re.compile(
        rf"(?ms)^{re.escape(REGISTRY_START)}$.*?^{re.escape(REGISTRY_END)}$"
    )
    if pattern.search(registry_text):
        registry_text = pattern.sub(lambda _: registry_block, registry_text)
    else:
        registry_text = registry_text.rstrip() + "\n\n" + registry_block + "\n"
    REGISTRY_YAML.write_text(registry_text, encoding="utf-8")
    print(
        f"Wrote {TAXONOMY_YAML.relative_to(ROOT)}, {REGISTRY_YAML.relative_to(ROOT)}, "
        f"and {CATALOG_MD.relative_to(ROOT)}"
    )
    print(f"Injected category frontmatter into {injected} SKILL.md files.")
    for cat, items in by_cat.items():
        print(f"  {cat:16s} {len(items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
