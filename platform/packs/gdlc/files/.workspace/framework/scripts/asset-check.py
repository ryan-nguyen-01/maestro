#!/usr/bin/env python3
"""Asset provenance gate (GS-09): every file under assets/ is in assets/MANIFEST.yaml with an allowed license.

Usage:
  python3 .workspace/framework/scripts/asset-check.py            # human report, exit 1 on any error
  python3 .workspace/framework/scripts/asset-check.py --json     # machine-readable
  python3 .workspace/framework/scripts/asset-check.py --root <workspace>

Checks:
  - every file under assets/ (except MANIFEST.yaml, README.md, dotfiles) has a manifest entry
  - license is in allowed_licenses
  - origin-specific fields: third-party -> source_url; CC-BY* -> attribution;
    ai-assisted -> ai_tool + human_edit; procedural -> generator
  - entries whose file is missing are reported as warnings (stale manifest)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

SKIP_NAMES = {"MANIFEST.yaml", "README.md", ".gitkeep", ".DS_Store"}
ORIGINS = {"original", "procedural", "ai-assisted", "third-party"}


def load_yaml(path: Path) -> dict:
    here = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location("status_dashboard", here / "status-dashboard.py")
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module.load_yaml(path)


def check(root: Path) -> dict:
    assets = root / "assets"
    manifest_path = assets / "MANIFEST.yaml"
    errors: list[str] = []
    warnings: list[str] = []
    if not manifest_path.exists():
        return {"errors": ["assets/MANIFEST.yaml is missing"], "warnings": [], "files": 0, "entries": 0}

    data = load_yaml(manifest_path)
    allowed = set(data.get("allowed_licenses") or [])
    entries = data.get("assets") or []
    if not isinstance(entries, list):
        errors.append("MANIFEST.yaml: `assets` must be a list")
        entries = []

    by_path: dict[str, dict] = {}
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict) or not entry.get("path"):
            errors.append(f"entry #{i + 1}: missing `path`")
            continue
        rel = str(entry["path"]).lstrip("./")
        if rel in by_path:
            errors.append(f"{rel}: listed twice")
        by_path[rel] = entry
        lic = entry.get("license")
        origin = entry.get("origin")
        if origin not in ORIGINS:
            errors.append(f"{rel}: origin `{origin}` not in {sorted(ORIGINS)}")
        if lic not in allowed:
            errors.append(f"{rel}: license `{lic}` not in allowed_licenses {sorted(allowed)}")
        if origin == "third-party" and not entry.get("source_url"):
            errors.append(f"{rel}: third-party asset needs source_url")
        if isinstance(lic, str) and lic.upper().startswith("CC-BY") and not entry.get("attribution"):
            errors.append(f"{rel}: {lic} needs attribution text")
        if origin == "ai-assisted" and not (entry.get("ai_tool") and entry.get("human_edit")):
            errors.append(f"{rel}: ai-assisted asset needs ai_tool + human_edit (and store disclosure)")
        if origin == "procedural" and not entry.get("generator"):
            errors.append(f"{rel}: procedural asset needs the generator command (+ seed)")
        if not entry.get("originality_note"):
            warnings.append(f"{rel}: no originality_note")
        if not (assets / rel).exists():
            warnings.append(f"{rel}: listed but file not found (stale entry?)")

    files = [
        p for p in assets.rglob("*")
        if p.is_file() and p.name not in SKIP_NAMES and not any(part.startswith(".") for part in p.relative_to(assets).parts)
    ]
    for p in files:
        rel = p.relative_to(assets).as_posix()
        if rel not in by_path:
            errors.append(f"{rel}: not in MANIFEST.yaml (provenance unknown)")

    return {"errors": errors, "warnings": warnings, "files": len(files), "entries": len(by_path)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = check(Path(args.root))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "PASS" if not report["errors"] else "FAIL"
        print(f"asset-check: {status} — files={report['files']} entries={report['entries']} "
              f"errors={len(report['errors'])} warnings={len(report['warnings'])}")
        for e in report["errors"]:
            print(f"  [GS-09][error] {e}")
        for w in report["warnings"]:
            print(f"  [GS-09][warn]  {w}")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
