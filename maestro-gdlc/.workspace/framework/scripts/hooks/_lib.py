"""Shared helpers for the Maestro PreToolUse hooks (Claude Code and Codex CLI).

Hook contract (both adapters):
  - The hook receives a JSON object on stdin:
      {session_id, transcript_path, cwd, hook_event_name, tool_name, tool_input: {...}}
  - Exit 0  = allow.
  - Exit 2  = block; stderr is fed back to the model as the block reason.
  - Other   = non-blocking error (fail-open); stderr is surfaced as a warning.

Tool shapes handled by edit_targets():
  Claude  Write(file_path, content) · Edit(file_path, new_string) · MultiEdit(file_path, edits[].new_string)
          NotebookEdit(notebook_path, new_source)
  Codex   apply_patch — the patch body (a string in tool_input) names each file in
          `*** Add|Update|Delete File: <path>` / `*** Move to: <path>` headers; added text = its `+` lines.

Execution profiles (runtime controls, never code edits):
  MAESTRO_HOOK_PROFILE = minimal | standard (default) | strict
  MAESTRO_DISABLED_HOOKS = comma-separated hook ids to disable (e.g. "scope-guard,secret-guard")

No third-party dependencies (no jq, no PyYAML): runs anywhere Python 3.8+ is available.
This file is identical in every Maestro template — template differences live in data
(.workspace/registry/components.yaml, .workspace/methodology.yaml), not in hook code.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

VALID_PROFILES = {"minimal", "standard", "strict"}
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "apply_patch"}
# Claude names its shell tool Bash; Codex hook payloads may use Bash or its own shell tool names.
SHELL_TOOLS = {"Bash", "shell", "local_shell", "exec_command", "unified_exec"}
PATCH_HEADER = re.compile(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$")
PATCH_BODY = re.compile(r"(?m)^\*\*\* (?:Begin Patch|(?:Add|Update|Delete) File: )")


def read_payload() -> dict:
    """Read and parse the hook JSON payload from stdin. Fail-open on parse error."""
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def profile() -> str:
    p = (os.environ.get("MAESTRO_HOOK_PROFILE") or "standard").strip().lower()
    return p if p in VALID_PROFILES else "standard"


def hook_disabled(hook_id: str) -> bool:
    disabled = os.environ.get("MAESTRO_DISABLED_HOOKS", "")
    ids = {x.strip() for x in disabled.split(",") if x.strip()}
    return hook_id in ids


def tool_name(payload: dict) -> str:
    return str(payload.get("tool_name") or "")


def tool_input(payload: dict) -> dict:
    ti = payload.get("tool_input")
    return ti if isinstance(ti, dict) else {}


def field(payload: dict, key: str) -> str:
    """Return tool_input.<key> (then top-level <key>) as a string, else ''."""
    ti = tool_input(payload)
    if key in ti and ti[key] is not None:
        return str(ti[key])
    if key in payload and payload[key] is not None:
        return str(payload[key])
    return ""


def is_workspace(d: Path) -> bool:
    """A Maestro workspace root holds the state plane (.workspace/) and its adapter config."""
    return (d / ".workspace").is_dir() and ((d / ".claude").is_dir() or (d / ".codex").is_dir())


def project_dir(payload: dict) -> Path:
    """The workspace root — never simply the session's current directory.

    The payload `cwd` is where the session's shell is NOW; it drifts when a step runs `cd services/api`.
    A root taken from it reads the wrong workflow state and classifies paths against the wrong prefix
    (a false block in direct mode, an ungated write in governed mode). Most stable signal first:
      1. CLAUDE_PROJECT_DIR — set by Claude Code for every hook, also when hooks ship in a plugin;
      2. the workspace this hook file belongs to (<root>/.workspace/framework/scripts/hooks/_lib.py) — Codex, direct runs;
      3. the payload cwd, walked up to the nearest workspace root (the way git finds .git).
    """
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and is_workspace(Path(env)):
        return Path(env)
    own = Path(__file__).resolve().parents[4]
    if is_workspace(own):
        return own
    start = Path(payload.get("cwd") or os.getcwd())
    for d in (start, *start.parents):
        if is_workspace(d):
            return d
    return Path(env) if env else start


def _real(p: Path) -> Path:
    """realpath that also works for files that do not exist yet (macOS /tmp -> /private/tmp)."""
    return Path(os.path.realpath(str(p)))


def rel_path(file_path: str, root: Path, cwd: str | None = None) -> str:
    """file_path relative to the workspace root, '/'-separated.

    A relative file_path is resolved against the session cwd (where the tool ran), not the root.
    A path outside the workspace is returned absolute, so callers can tell it is out of scope.
    """
    p = Path(file_path)
    if not p.is_absolute():
        p = Path(cwd or root) / p
    real_p, real_root = _real(p), _real(root)
    try:
        return real_p.relative_to(real_root).as_posix()
    except ValueError:
        return real_p.as_posix()


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def _patch_targets(text: str) -> list[tuple[str, str]]:
    files: list[list] = []
    for line in text.splitlines():
        m = PATCH_HEADER.match(line)
        if m:
            files.append([m.group(1), []])
        elif files and line.startswith("+"):
            files[-1][1].append(line[1:])
    return [(path, "\n".join(added)) for path, added in files]


def edit_targets(payload: dict) -> list[tuple[str, str]]:
    """Every file an edit-tool call writes, with the text it adds: [(path, added_text)]."""
    ti = tool_input(payload)
    path = ti.get("file_path") or ti.get("notebook_path") or ti.get("path")
    if isinstance(path, str) and path:
        parts = [ti.get(k) for k in ("content", "new_string", "new_source")]
        edits = ti.get("edits")
        if isinstance(edits, list):
            parts += [e.get("new_string") for e in edits if isinstance(e, dict)]
        return [(path, "\n".join(x for x in parts if isinstance(x, str)))]
    # Codex apply_patch is a freeform tool and its hook input is any JSON: the patch body is a string
    # somewhere in tool_input (an object field, an argv list, or tool_input itself).
    for s in _strings(payload.get("tool_input")):
        if PATCH_BODY.search(s):
            return _patch_targets(s)
    return []


def shell_command(payload: dict) -> str:
    """The shell command as one string. Claude passes tool_input.command as a string; Codex may pass an
    argv list (['bash', '-lc', script]) or the command itself as tool_input."""
    raw = payload.get("tool_input")
    cmd = raw.get("command") if isinstance(raw, dict) else raw
    if isinstance(cmd, list):
        argv = [str(x) for x in cmd]
        if len(argv) >= 3 and argv[1] in ("-c", "-lc", "-ic") and os.path.basename(argv[0]) in ("bash", "sh", "zsh"):
            return argv[2]
        return " ".join(argv)
    return cmd if isinstance(cmd, str) else ""


def orders_run(root: Path) -> bool:
    """methodology.yaml defaults.user_orders: "run" (R-017-16). Missing or anything else means "confirm"."""
    try:
        text = (root / ".workspace/methodology.yaml").read_text(encoding="utf-8")
    except OSError:
        return False
    m = re.search(r"(?ms)^defaults:[ \t]*\n(.*?)(?=^\S|\Z)", text)
    return bool(m and re.search(r"""(?m)^[ \t]+user_orders:[ \t]*["']?run["']?[ \t]*(?:#.*)?$""", m.group(1)))


def _squeeze(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def user_messages(payload: dict) -> list[str]:
    """What the user typed in this conversation, from the transcript that the tool names in the payload. Tool results,
    notes of the tool itself, summaries, and what an agent wrote to a subagent are not the user's words."""
    try:
        lines = Path(str(payload.get("transcript_path") or "")).read_text(encoding="utf-8", errors="ignore").splitlines()
    except (OSError, ValueError):
        return []
    found = []
    for line in lines:
        if '"user"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict) or any(entry.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary")):
            continue
        message = entry.get("message") or entry.get("payload") or {}  # Claude Code | Codex
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        parts = [content] if isinstance(content, str) else [
            c.get("text") for c in content or [] if isinstance(c, dict) and c.get("type") in ("text", "input_text")]
        found += [p for p in parts if isinstance(p, str) and not p.lstrip().startswith("<")]  # <...>: added by the tool
    return found


def user_said(payload: dict, words: str) -> bool:
    """Did the user type these words? Case and spaces do not matter; fewer than 4 characters prove nothing."""
    words = _squeeze(words)
    return len(words) >= 4 and any(words in _squeeze(m) for m in user_messages(payload))


def allow() -> None:
    sys.exit(0)


def block(reason: str) -> None:
    sys.stderr.write(f"⛔ [maestro] {reason}\n")
    sys.exit(2)


def warn_fail_open(reason: str) -> None:
    """Non-blocking: surface a warning but let the tool proceed (exit 1)."""
    sys.stderr.write(f"⚠️ [maestro] {reason}\n")
    sys.exit(1)
