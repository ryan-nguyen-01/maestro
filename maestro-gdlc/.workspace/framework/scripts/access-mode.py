#!/usr/bin/env python3
"""Switch your tool-permission posture (access_mode) in Claude Code.

access_mode is ONLY about whether ordinary tool calls (terminal commands, file reads/edits) ask for
permission. It does NOT change the workflow approval gates (R-011) or any hook: the pipeline still asks
for everything it must ask, and the scope/secret/destructive guards still block (R-011-14).

  guarded    (default): tool calls ask as normal.
  fullaccess          : an allowlist lets the terminal and file tools run without asking, also for files
                        outside this folder.

It is your own choice, so it is written to files that stay out of Git:
  - .claude/settings.local.json            permissions.allow (Claude Code merges it with settings.json)
  - .workspace/local/workflow-state.yaml   access_mode (for /progress)
Earlier versions wrote the allowlist to the shared .claude/settings.json; either mode removes it there.

It uses an allowlist, never bypassPermissions / --dangerously-skip-permissions: each tool is named, and
the PreToolUse hooks still run on allowed tools.

Usage:
  python3 .workspace/framework/scripts/access-mode.py --status
  python3 .workspace/framework/scripts/access-mode.py --set full
  python3 .workspace/framework/scripts/access-mode.py --set guarded
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SHARED = ROOT / ".claude" / "settings.json"
LOCAL = ROOT / ".claude" / "settings.local.json"
STATE = ROOT / ".workspace" / "local" / "workflow-state.yaml"

# A bare tool name matches every call of that tool.
FULLACCESS_ALLOW = ["Bash", "Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Glob", "Grep"]


def load(path: Path) -> dict:
    """The settings in this file; {} when it does not exist. An unreadable file stops the script."""
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8") or "{}")
    except ValueError as e:
        raise SystemExit(f"{path.relative_to(ROOT)} is not valid JSON ({e}). Fix it first; nothing was changed.")
    if not isinstance(data, dict):
        raise SystemExit(f"{path.relative_to(ROOT)} does not hold a JSON object. Fix it first; nothing was changed.")
    return data


def has_allowlist(data: dict) -> bool:
    """True when the whole fullaccess list is there. Part of it is the user's own permission."""
    allow = (data.get("permissions") or {}).get("allow") or []
    return all(tool in allow for tool in FULLACCESS_ALLOW)


def without_allowlist(data: dict) -> dict:
    """The same settings without the fullaccess list and without what is empty after that."""
    if has_allowlist(data):
        perms = data["permissions"]
        perms["allow"] = [a for a in perms["allow"] if a not in FULLACCESS_ALLOW]
        if not perms["allow"]:
            perms.pop("allow")
    return {k: v for k, v in data.items() if k != "permissions" or v}


def save(path: Path, data: dict, before: dict) -> None:
    if data != before:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def apply_settings(mode: str) -> None:
    shared, local = load(SHARED), load(LOCAL)  # read both before the first write
    new_shared, new_local = without_allowlist(json.loads(json.dumps(shared))), without_allowlist(json.loads(json.dumps(local)))
    perms = new_shared.get("permissions") or {}
    if perms.get("defaultMode") == "bypassPermissions":  # written by early Maestro versions
        perms.pop("defaultMode")
        if not perms:
            new_shared.pop("permissions")
    if mode == "fullaccess":
        allow = new_local.setdefault("permissions", {}).setdefault("allow", [])
        allow += [tool for tool in FULLACCESS_ALLOW if tool not in allow]
    save(SHARED, new_shared, shared)
    save(LOCAL, new_local, local)


def recorded_mode() -> str:
    try:
        m = re.search(r"^access_mode:[ \t]*[\"']?(\w+)", STATE.read_text(encoding="utf-8"), re.M)
    except OSError:
        return ""
    return m.group(1) if m else ""


def set_state(mode: str) -> None:
    if not STATE.is_file():
        return
    text = STATE.read_text(encoding="utf-8")
    if re.search(r"^access_mode:", text, re.M):
        text = re.sub(r"^(access_mode:[ \t]*)(?:\"[^\"]*\"|'[^']*'|\w+)?", rf'\g<1>"{mode}"', text, count=1, flags=re.M)
    elif re.search(r"^version:", text, re.M):
        text = re.sub(r"^(version:.*)$", rf'\1\naccess_mode: "{mode}"', text, count=1, flags=re.M)
    else:
        text = f'access_mode: "{mode}"\n' + text
    STATE.write_text(text, encoding="utf-8")


def status() -> None:
    shared, local = has_allowlist(load(SHARED)), has_allowlist(load(LOCAL))
    active = "fullaccess" if shared or local else "guarded"
    where = " and ".join(p.relative_to(ROOT).as_posix() for p, on in ((LOCAL, local), (SHARED, shared)) if on)
    print(f"access_mode: {active}" + (f" (allowlist in {where})" if where else ""))
    if shared:
        print("  settings.json is shared: everyone who uses this repository gets this allowlist."
              " Run --set full or --set guarded to take it out of there.")
    if recorded_mode() not in ("", active):
        print(f"  workflow-state.yaml says {recorded_mode()}; run --set {'full' if active == 'fullaccess' else 'guarded'} to record it.")
    print("  guarded = tools ask as normal · fullaccess = allowlist (workflow gates and hooks unchanged)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Switch your tool-permission posture in Claude Code (R-011-14).")
    ap.add_argument("--set", choices=["full", "fullaccess", "guarded"], help="switch the posture")
    ap.add_argument("--status", action="store_true", help="print the current posture")
    args = ap.parse_args()
    if args.status or not args.set:
        status()
        return 0

    mode = "fullaccess" if args.set in ("full", "fullaccess") else "guarded"
    apply_settings(mode)
    set_state(mode)
    print(f"access_mode -> {mode}")
    if mode == "fullaccess":
        print(f"  no prompt for: {', '.join(FULLACCESS_ALLOW)} (in .claude/settings.local.json, for you only)")
    else:
        print("  allowlist removed; tools ask as normal.")
    print("Workflow approval gates (R-011) and the scope/secret/destructive hooks are unchanged.")
    print("Claude Code reads the change in the running session; if yours still asks, start a new one.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
