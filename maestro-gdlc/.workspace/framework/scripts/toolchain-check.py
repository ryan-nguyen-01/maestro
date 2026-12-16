#!/usr/bin/env python3
"""Detect the game-making tools installed on this machine (read-only).

Catalogue and install guidance: .workspace/framework/docs/game-toolchain.md

Usage:
  python3 .workspace/framework/scripts/toolchain-check.py                  # table of every catalogued tool
  python3 .workspace/framework/scripts/toolchain-check.py --engine godot   # mark the tools REQUIRED for that engine
  python3 .workspace/framework/scripts/toolchain-check.py --path blender   # print the absolute binary path (exit 1 if missing)
  python3 .workspace/framework/scripts/toolchain-check.py --json           # machine-readable
  python3 .workspace/framework/scripts/toolchain-check.py --write          # also write .workspace/local/toolchain.yaml

Never installs anything. Exit code 1 when a REQUIRED tool for the selected engine is missing.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HOME = Path.home()

# id: (category, tier, binaries on PATH, macOS app-bundle candidates, version args, install, use)
TOOLS: dict[str, dict] = {
    "git": dict(cat="base", tier=1, bins=["git"], apps=[], ver=["--version"],
                install="xcode-select --install", use="version control"),
    "python3": dict(cat="base", tier=1, bins=["python3"], apps=[], ver=["--version"],
                    install="brew install python", use="framework scripts, tools/ generators"),
    "uv": dict(cat="base", tier=1, bins=["uv"], apps=[], ver=["--version"],
               install="brew install uv", use="Python MCP servers (uvx), isolated tool envs"),
    "node": dict(cat="base", tier=1, bins=["node"], apps=[], ver=["--version"],
                 install="brew install node", use="web games, npm CLIs, Node MCP servers"),
    "ffmpeg": dict(cat="media", tier=1, bins=["ffmpeg"], apps=[], ver=["-version"],
                   install="brew install ffmpeg", use="audio convert, capture -> mp4/gif"),
    "imagemagick": dict(cat="media", tier=1, bins=["magick", "convert"], apps=[], ver=["-version"],
                        install="brew install imagemagick", use="resize, montage sheets, quantize"),
    "rsvg-convert": dict(cat="media", tier=1, bins=["rsvg-convert"], apps=[], ver=["--version"],
                         install="brew install librsvg", use="SVG -> PNG for procedural vector art"),
    "playwright": dict(cat="testing", tier=1, bins=[], apps=[], ver=[],
                       probe="playwright",
                       install="npx playwright install chromium", use="headless smoke/bot runs, screenshots"),
    "godot": dict(cat="engine", tier=2, bins=["godot", "godot4"],
                  apps=["/Applications/Godot.app/Contents/MacOS/Godot",
                        "/Applications/Godot_mono.app/Contents/MacOS/Godot"],
                  ver=["--version"], install="brew install --cask godot", use="Godot engine (headless export/scripts)"),
    "unity-hub": dict(cat="engine", tier=2, bins=[], apps=["/Applications/Unity Hub.app/Contents/MacOS/Unity Hub"],
                      ver=[], install="brew install --cask unity-hub", use="Unity editors (batchmode builds)"),
    "blender": dict(cat="3d", tier=3, bins=["blender"],
                    apps=["/Applications/Blender*.app/Contents/MacOS/Blender"],
                    ver=["--version"], install="brew install --cask blender",
                    use="headless bpy: procedural models, glTF export, 3D->sprite renders"),
    "gltf-transform": dict(cat="3d", tier=3, bins=["gltf-transform"], apps=[], ver=["--version"],
                           install="npm i -g @gltf-transform/cli", use="optimize/compress glTF"),
    "blockbench": dict(cat="3d", tier=3, bins=[], apps=["/Applications/Blockbench.app/Contents/MacOS/Blockbench"],
                       ver=[], install="brew install --cask blockbench", use="low-poly/voxel modelling (GUI)"),
    "aseprite": dict(cat="2d", tier=3, bins=["aseprite"],
                     apps=["/Applications/Aseprite.app/Contents/MacOS/aseprite",
                           str(HOME / "Library/Application Support/Steam/steamapps/common/Aseprite/Aseprite.app/Contents/MacOS/aseprite")],
                     ver=["--version"], install="buy at aseprite.org / Steam / itch.io (or LibreSprite, free)",
                     use="pixel art, sheet export via -b, Lua batch scripts"),
    "inkscape": dict(cat="2d", tier=3, bins=["inkscape"], apps=["/Applications/Inkscape.app/Contents/MacOS/inkscape"],
                     ver=["--version"], install="brew install --cask inkscape", use="SVG batch export"),
    "krita": dict(cat="2d", tier=3, bins=[], apps=["/Applications/krita.app/Contents/MacOS/krita"],
                  ver=[], install="brew install --cask krita", use="painting (GUI)"),
    "free-tex-packer-cli": dict(cat="2d", tier=3, bins=["free-tex-packer-cli"], apps=[], ver=[],
                                install="npm i -g free-tex-packer-cli", use="texture atlases"),
    "ldtk": dict(cat="levels", tier=3, bins=[], apps=["/Applications/LDtk.app/Contents/MacOS/LDtk"],
                 ver=[], install="download the macOS .dmg from ldtk.io (not on Homebrew)", use="level editor (JSON)"),
    "tiled": dict(cat="levels", tier=3, bins=["tiled"], apps=["/Applications/Tiled.app/Contents/MacOS/Tiled"],
                  ver=["--version"], install="brew install --cask tiled", use="tilemap editor, --export-map json"),
    "sox": dict(cat="audio", tier=3, bins=["sox"], apps=[], ver=["--version"],
                install="brew install sox", use="batch normalize/trim/pitch variants"),
    "audacity": dict(cat="audio", tier=3, bins=[], apps=["/Applications/Audacity*.app/Contents/MacOS/[Aa]udacity"],
                     ver=[], install="brew install --cask audacity", use="audio editing (GUI)"),
    "lmms": dict(cat="audio", tier=3, bins=["lmms"], apps=["/Applications/LMMS*.app/Contents/MacOS/lmms"],
                 ver=["--version"], install="optional; Homebrew cask disabled 2026-09 (Gatekeeper) — skip, or GarageBand / lmms.io build", use="music sketches, CLI render"),
    "butler": dict(cat="publish", tier=3, bins=["butler"], apps=[], ver=["--version"],
                   install="download from itch.io/docs/butler", use="push builds to itch.io (user-gated)"),
}

ENGINE_REQUIRED = {
    "web": ["git", "python3", "node", "ffmpeg", "imagemagick", "playwright"],
    "phaser": ["git", "python3", "node", "ffmpeg", "imagemagick", "playwright"],
    "pixijs": ["git", "python3", "node", "ffmpeg", "imagemagick", "playwright"],
    "threejs": ["git", "python3", "node", "ffmpeg", "playwright", "blender", "gltf-transform"],
    "canvas2d": ["git", "python3", "node", "playwright"],
    "godot": ["git", "python3", "ffmpeg", "imagemagick", "godot"],
    "unity": ["git", "python3", "ffmpeg", "unity-hub"],
}


def locate(tool: dict) -> str | None:
    for b in tool["bins"]:
        p = shutil.which(b)
        if p:
            return p
    for a in tool["apps"]:
        for match in glob.glob(a):
            if os.path.exists(match):
                return match
    return None


def probe_playwright() -> tuple[str | None, str | None]:
    """Playwright is present when a Chromium build exists in its cache."""
    cache = HOME / "Library/Caches/ms-playwright"
    if not cache.exists():
        cache = HOME / ".cache/ms-playwright"
    hits = sorted(cache.glob("chromium*")) if cache.exists() else []
    return (str(hits[-1]), hits[-1].name) if hits else (None, None)


BROKEN_MARKERS = ("Library not loaded", "dyld[", "image not found", "cannot open shared object")


def version_of(path: str, args: list[str]) -> tuple[str | None, bool]:
    """Return (version, broken). broken = the binary exists but cannot start (e.g. a missing dylib
    after a Homebrew dependency upgrade)."""
    if not args:
        return None, False
    try:
        out = subprocess.run([path, *args], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return None, False
    if out.returncode != 0 and any(m in (out.stderr or "") for m in BROKEN_MARKERS):
        return None, True
    return parse_version(out), False


def parse_version(out: subprocess.CompletedProcess) -> str | None:
    text = (out.stdout or out.stderr or "").strip().splitlines()
    for line in text[:3]:
        m = re.search(r"\d+\.\d+(?:\.\d+)?", line)
        if m:
            return m.group(0)
    return text[0][:40] if text else None


def scan() -> dict[str, dict]:
    result = {}
    for tid, tool in TOOLS.items():
        if tool.get("probe") == "playwright":
            path, ver = probe_playwright()
            broken = False
        else:
            path = locate(tool)
            ver, broken = version_of(path, tool["ver"]) if path else (None, False)
        result[tid] = {
            "present": bool(path) and not broken, "broken": broken, "path": path, "version": ver, "category": tool["cat"],
            "tier": tool["tier"], "install": tool["install"], "use": tool["use"],
        }
    return result


def to_yaml(data: dict, engine: str | None) -> str:
    lines = ["# Machine-local toolchain snapshot (.workspace/framework/scripts/toolchain-check.py). Do not commit.",
             f"generated_at: \"{datetime.now(timezone.utc).replace(microsecond=0).isoformat()}\"",
             f"engine: {json.dumps(engine)}", "tools:"]
    for tid, t in data.items():
        lines.append(f"  {tid}:")
        for k in ("present", "broken", "version", "path", "tier", "category", "install"):
            lines.append(f"    {k}: {json.dumps(t[k])}")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engine", choices=sorted(ENGINE_REQUIRED))
    ap.add_argument("--path", metavar="TOOL", help="print the binary path of TOOL and exit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true", help="write .workspace/local/toolchain.yaml")
    args = ap.parse_args()

    if args.path:
        tool = TOOLS.get(args.path)
        if not tool:
            print(f"unknown tool: {args.path}", file=sys.stderr)
            return 2
        p = probe_playwright()[0] if tool.get("probe") else locate(tool)
        if not p:
            print(f"{args.path} not found — install: {tool['install']}", file=sys.stderr)
            return 1
        print(p)
        return 0

    data = scan()
    required = set(ENGINE_REQUIRED.get(args.engine or "", []))
    for tid in data:
        data[tid]["required"] = tid in required

    if args.write:
        out = ROOT / ".workspace" / "local" / "toolchain.yaml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(to_yaml(data, args.engine), encoding="utf-8")

    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(f"Game toolchain{' — engine: ' + args.engine if args.engine else ''}")
        print(f"{'tool':<20} {'tier':<5} {'status':<9} {'version':<12} install / use")
        for tid, t in sorted(data.items(), key=lambda kv: (kv[1]["tier"], kv[1]["category"], kv[0])):
            mark = "REQUIRED" if t["required"] and not t["present"] else ("ok" if t["present"] else "-")
            tail = t["use"] if t["present"] else t["install"]
            if t["broken"]:
                mark = "BROKEN"
                tail = "installed but cannot start (missing library) — repair: " + (
                    t["install"].replace("brew install", "brew reinstall", 1)
                    if t["install"].startswith("brew install") else "reinstall it")
            print(f"{tid:<20} {t['tier']:<5} {mark:<9} {str(t['version'] or ''):<12} {tail}")
        present = sum(t["present"] for t in data.values())
        print(f"\n{present}/{len(data)} tools present. Guide: .workspace/framework/docs/game-toolchain.md")
        broken = [tid for tid, t in data.items() if t["broken"]]
        if broken:
            print("BROKEN (installed but cannot start): " + ", ".join(broken))

    missing_required = [t for t, v in data.items() if v["required"] and not v["present"]]
    if missing_required:
        print("Missing REQUIRED: " + ", ".join(missing_required), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
