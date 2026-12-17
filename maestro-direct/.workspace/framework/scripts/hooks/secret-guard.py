#!/usr/bin/env python3
"""PreToolUse hook: keep secret material out of files and shell commands (R-013).

Inspects what a tool call is about to write or run:
  edits  Write.content, Edit.new_string, MultiEdit.edits[].new_string, NotebookEdit.new_source,
         Codex apply_patch added lines (every file of the patch)
  shell  Bash.command — a pasted key in a command lands in shell history and logs, and `echo KEY >> file`
         would bypass the edit check; reference an environment variable instead.

With `user_orders: "run"` in methodology.yaml (R-017-16) an edit may put a key that the user pasted in the chat into a
.env file that Git ignores. Every other place stays blocked.

Profiles:
  minimal  : disabled (no secret gating)
  standard : block high-confidence patterns (private keys, provider tokens) — DEFAULT
  strict   : also block generic `password:`/`secret:`/`api_key=` assignments and credentialed DB URLs

Obvious placeholders (sk-xxxxxxxx…, <your-key>, ${ENV}, "example") are not secrets and pass.
Disable with MAESTRO_DISABLED_HOOKS=secret-guard.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _lib  # noqa: E402

HOOK_ID = "secret-guard"

# High-confidence: blocked in standard + strict. (label, pattern)
HIGH_CONFIDENCE = [
    ("private key", re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}", re.I)),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("OpenAI/Anthropic-style API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("Stripe live key", re.compile(r"\b[rs]k_live_[A-Za-z0-9]{20,}")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("AWS secret access key", re.compile(r"(?i)aws_secret_access_key[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9/+=]{40}(?![A-Za-z0-9/+=])")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("Slack webhook URL", re.compile(r"https://hooks\.slack\.com/services/T[A-Za-z0-9_]+/B[A-Za-z0-9_]+/[A-Za-z0-9_]{8,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("Google OAuth client secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("SendGrid key", re.compile(r"\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}")),
]

# Strict only (noisy; can match sample configs).
GENERIC = re.compile(
    r"\b(password|passwd|secret|api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret)\s*[:=]\s*"
    r"['\"]?[^\s'\"#${}<>]{8,}",
    re.I,
)
DB_URL = re.compile(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?)://[^\s:/@]+:([^\s@/]{6,})@", re.I)
PLACEHOLDER = re.compile(
    r"(\{\{|\$\{|\$[A-Z_]{3,}|<[^>\s]+>|example|placeholder|changeme|change[_-]?me|your[_-]?|dummy|sample|redacted|"
    r"xxxx|\*\*\*|\.\.\.)", re.I)


def looks_placeholder(value: str) -> bool:
    """A real key is random: no long run of one character, no placeholder words."""
    return bool(PLACEHOLDER.search(value) or re.search(r"(.)\1{5,}", value))


def collect(payload: dict) -> tuple[str, str]:
    """(text to scan, what it is) for the tool call; ('', '') when there is nothing to scan."""
    name = _lib.tool_name(payload)
    if name in _lib.SHELL_TOOLS:
        return _lib.shell_command(payload), "shell command"
    if name in _lib.EDIT_TOOLS:
        targets = _lib.edit_targets(payload)
        return "\n".join(text for _path, text in targets), "file content"
    return "", ""


def ordered_env_file(payload: dict, secret: str) -> bool:
    """The user pasted this key, and the edit writes only .env files that Git ignores."""
    if _lib.tool_name(payload) not in _lib.EDIT_TOOLS:
        return False
    root = _lib.project_dir(payload)
    paths = [path for path, text in _lib.edit_targets(payload) if secret in text]
    if not paths or not _lib.orders_run(root) or not any(secret in m for m in _lib.user_messages(payload)):
        return False
    for path in paths:
        rel = _lib.rel_path(path, root, payload.get("cwd"))
        if rel.startswith("/") or not re.fullmatch(r"\.env(?:\.(?!example|sample|template|dist)[\w.-]+)?", Path(rel).name):
            return False
        if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", rel], capture_output=True).returncode == 1:
            return False  # 1: Git would track it; 128: no repository here
    return True


def main() -> int:
    if _lib.hook_disabled(HOOK_ID):
        return 0
    prof = _lib.profile()
    if prof == "minimal":
        return 0
    payload = _lib.read_payload()
    text, kind = collect(payload)
    if not text:
        return 0

    if _lib.orders_run(_lib.project_dir(payload)):
        how = ("⛔ The user ordered it? Put the key with the edit tool into a .env file that Git ignores, and let the code\n"
               "⛔ read it from the environment. Tell the user where it is (R-017-16).")
    else:
        how = ("⛔ Reference it instead of pasting it: an environment variable ($NAME / process.env.NAME /\n"
               "⛔ os.environ['NAME']) that the user sets in their local .env (gitignored) or secret manager.\n"
               "⛔ Maestro never writes secret values itself — ask the user to add the value (R-013-02).")
    for label, pat in HIGH_CONFIDENCE:
        for m in pat.finditer(text):
            if not looks_placeholder(m.group(0)) and not ordered_env_file(payload, m.group(0)):
                _lib.block(f"{label} in the {kind} blocked (R-013).\n{how}")

    if prof == "strict":
        for m in GENERIC.finditer(text):
            if not looks_placeholder(m.group(0)):
                _lib.block(f"Possible secret assignment in the {kind} blocked in strict profile (R-013): "
                           f"{m.group(0)[:40]}…\n{how}\n⛔ A placeholder? Use the <PLACEHOLDER> or ${{ENV}} form.")
        for m in DB_URL.finditer(text):
            if not looks_placeholder(m.group(1)) and m.group(1).lower() not in {"password", "postgres", "root", "secret"}:
                _lib.block(f"Database URL with an inline password in the {kind} blocked in strict profile (R-013).\n{how}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
