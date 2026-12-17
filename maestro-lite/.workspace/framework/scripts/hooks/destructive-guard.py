#!/usr/bin/env python3
"""PreToolUse(Bash) hook: block destructive, irreversible, and outward shell commands (R-011-07, R-017-04).

The command is split into simple commands (quotes, &&, ;, |, newlines, heredocs respected), then:
  - recursive deletes (rm -r/-rf/--recursive, rimraf) are blocked unless every target is a regenerable
    build/cache folder inside the project (node_modules, dist, .next, __pycache__, ...) or sits in a
    system temp folder;
  - git: reset --hard, clean -f, checkout/restore of the whole tree, stash drop/clear, branch -D, history
    rewrites, and force pushes / deletes of a protected branch (main, master, develop, trunk, production,
    release/*) — also `git push -f` with no branch while ON a protected branch;
  - data: DROP/TRUNCATE, DELETE without WHERE, ORM/database resets (prisma migrate reset, rails db:drop,
    artisan migrate:fresh, manage.py flush, ...), Redis FLUSHALL, docker volume removal;
  - infra and outward: kubectl/helm/terraform/pulumi/cdk changes, cloud deletes, registry publishes,
    production deploys, PR merges and releases; disk wipes and fork bombs.
A git commit/tag message is text, not a command: its words never trigger a block.
Unparseable input falls back to plain pattern matching — a malformed payload never bypasses (R-017-12).

With `user_orders: "run"` in methodology.yaml (R-017-16) a blocked command runs when it starts with
MAESTRO_ORDER="<the user's own words that order it>" and the transcript shows that the user typed them. Wiping a disk,
a fork bomb, and deleting / or the home folder stay blocked.

Profiles: active in all profiles (minimal/standard/strict). Disable with MAESTRO_DISABLED_HOOKS=destructive-guard
(a user-approved exception, R-017-08).
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _lib  # noqa: E402

HOOK_ID = "destructive-guard"

REGENERABLE = {
    "node_modules", "dist", "build", "target", ".next", ".nuxt", ".svelte-kit", ".turbo", ".parcel-cache",
    ".vite", ".angular", ".expo", ".cache", "coverage", ".nyc_output", "htmlcov", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".hypothesis", ".tox", ".eggs", ".gradle", ".dart_tool",
    ".venv", "storybook-static", "playwright-report", "test-results", "DerivedData",
}


def temp_roots() -> tuple:
    """Disposable temp folders: /tmp and this session's temp dir, plus their real paths (macOS resolves
    /tmp under /private and TMPDIR under /var/folders). Computed, so no machine path is written here."""
    roots = {"/tmp", tempfile.gettempdir()}
    roots |= {os.path.realpath(r) for r in roots}
    return tuple(sorted(r.rstrip("/") + "/" for r in roots if r.strip("/"))) + ("$TMPDIR/", "${TMPDIR}/")


TEMP_ROOTS = temp_roots()
PROTECTED = re.compile(r"^(?:main|master|develop|trunk|production|prod|release/.+)$")
SEPARATORS = set(";&|\n()")

# Matched against one simple git command (its commit/tag message removed).
GIT_RULES = [
    ("git reset --hard (discards uncommitted work)", r"\breset\b.*\s--hard\b", re.I),
    ("git stash drop/clear (deletes stashed work)", r"\bstash\s+(?:drop|clear)\b", re.I),
    ("git branch -D (force-deletes a branch)", r"\bbranch\b.*\s(?:-D\b|--delete\s+--force\b|--force\s+--delete\b)", 0),
    ("git history rewrite (filter-branch / filter-repo)", r"\b(?:filter-branch|filter-repo)\b", re.I),
    ("git reflog expire / gc --prune=now (drops recoverable commits)", r"\b(?:reflog\s+expire|gc\b.*--prune=now)\b", re.I),
]
# Matched against the whole command text before it is split (patterns that span shell operators).
RAW_RULES = [
    ("fork bomb", r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", 0),
    ("raw disk write", r">\s*/dev/(?:sd|nvme|disk|hd|rdisk)", re.I),
]
# Programs whose arguments are text to read or search, never commands: `grep 'DROP TABLE' docs/` is a
# search. Their words are checked only when the output is piped into an interpreter (`echo ... | psql`).
TEXT_TOOLS = {
    "grep", "egrep", "fgrep", "rg", "ag", "ack", "echo", "printf", "cat", "bat", "less", "more", "head",
    "tail", "wc", "sort", "uniq", "cut", "tr", "jq", "yq", "sed", "awk", "diff", "cmp", "ls", "tree", "file",
    "stat", "which", "type", "man", "column", "tee",
}
# (label, pattern, flags) — matched against each other simple command.
RULES = [
    ("find -delete", r"\bfind\b.*\s-delete\b", re.I),
    ("shred", r"(?:^|\s)shred\s", re.I),
    ("disk format / raw disk write", r"(?:^|\s)(?:mkfs(?:\.\w+)?|diskutil\s+(?:erase\w*|zeroDisk|secureErase))\b|\bdd\b.*\bof=/dev/", re.I),
    ("SQL DROP", r"\bDROP\s+(?:TABLE|DATABASE|SCHEMA|OWNED)\b", re.I),
    ("SQL TRUNCATE", r"\bTRUNCATE\s+(?:TABLE\s+)?[A-Za-z_\"`\[]", re.I),
    ("SQL DELETE without WHERE", r"\bDELETE\s+FROM\s+[\w.\"`\[\]]+\s*(?:;|$)", re.I),
    ("database drop/reset command", r"\b(?:dropdb|dropuser)\b|\bprisma\s+migrate\s+reset\b|\bprisma\s+db\s+push\b.*--force-reset\b|"
     r"\b(?:rails|rake)\s+db:(?:drop|reset|purge)\b|\bartisan\s+(?:migrate:(?:fresh|reset)|db:wipe)\b|"
     r"\bmanage\.py\s+(?:flush|reset_db)\b|\bsupabase\s+db\s+reset\b|\bdrizzle-kit\s+drop\b|"
     r"\balembic\s+downgrade\s+base\b|\bflyway\b.*\bclean\b|\bliquibase\b.*\bdrop-?all\b|"
     r"\b(?:knex|sequelize(?:-cli)?)\b.*\b(?:db:drop|migrate:rollback\s+--all)\b", re.I),
    ("Redis FLUSHALL/FLUSHDB", r"\bredis-cli\b.*\bflush(?:all|db)\b", re.I),
    ("MongoDB dropDatabase", r"\bdropDatabase\s*\(", re.I),
    ("docker volume removal (deletes local data)", r"\bdocker(?:-compose|\s+compose)\b.*\bdown\b.*(?:\s-v\b|\s--volumes\b)|"
     r"\bdocker\s+(?:volume\s+(?:rm|prune)|system\s+prune)\b", re.I),
    ("docker push", r"\bdocker\s+push\b", re.I),
    ("cluster change (kubectl/helm)", r"\bkubectl\s+(?:apply|delete|replace|drain)\b|\bhelm\s+(?:install|upgrade|uninstall|delete|rollback)\b", re.I),
    ("infrastructure apply/destroy", r"\b(?:terraform|tofu)\s+(?:apply|destroy)\b|\bterragrunt\s+(?:run-all\s+)?(?:apply|destroy)\b|"
     r"\bpulumi\s+(?:up|destroy)\b|\bcdk\s+(?:deploy|destroy)\b|\b(?:serverless|sls)\s+(?:deploy|remove)\b", re.I),
    ("cloud resource deletion", r"\baws\s+s3\s+(?:rm|rb)\b.*(?:--recursive|--force)|\baws\s+[\w-]+\s+(?:delete|terminate)-[\w-]+|"
     r"\b(?:gcloud|az)\b.*\sdelete\b|\bgsutil\b.*\brm\b.*\s-[a-zA-Z]*r", re.I),
    ("package publish (irreversible)", r"\b(?:npm|pnpm)\s+publish\b|\byarn\s+(?:npm\s+)?publish\b|\bcargo\s+publish\b|"
     r"\btwine\s+upload\b|\bgem\s+push\b|\b(?:poetry|uv|hatch|flit)\s+publish\b|\bdotnet\s+nuget\s+push\b|\bmvn\b.*\sdeploy\b", re.I),
    ("production deploy", r"\bvercel\b.*\s--prod\b|\bnetlify\s+deploy\b.*\s--prod\b|\bfirebase\s+deploy\b|\bfly(?:ctl)?\s+deploy\b|"
     r"\bheroku\b.*\b(?:apps:destroy|pg:reset)\b|\beas\s+submit\b", re.I),
    ("PR merge / release / repo delete", r"\bgh\s+(?:pr\s+merge|release\s+create|repo\s+delete)\b", re.I),
]
RULES_C = [(label, re.compile(p, f)) for label, p, f in RULES]
GIT_RULES_C = [(label, re.compile(p, f)) for label, p, f in GIT_RULES]
RAW_RULES_C = [(label, re.compile(p, f)) for label, p, f in RAW_RULES]
# Extra words that are destructive only as input to an interpreter (`printf flushall | redis-cli`).
PIPED_RULES_C = [
    ("Redis FLUSHALL/FLUSHDB", re.compile(r"\bflush(?:all|db)\b", re.I)),
    ("recursive delete", re.compile(r"(?:^|[\s;&|])rm\s+(?:-\S*[rR]|--recursive)", re.I)),
]
INTERPRETER_PROGS = {"bash", "sh", "zsh", "dash", "ksh", "psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "mongosh",
                     "mongo", "redis-cli", "duckdb", "clickhouse-client", "cockroach", "python", "python3", "node",
                     "ruby", "perl", "php"}
FALLBACK_RM = re.compile(r"(?:^|[;&|\s])(?:rm\s+(?:-\S*[rR]|--recursive)|rimraf\s)", re.I)
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# an interpreter in command position (not a file name like deploy.sh being written)
INTERPRETER = re.compile(r"(?:^|[\s|;&(])(?:bash|sh|zsh|dash|psql|mysql|mariadb|sqlite3|sqlcmd|mongosh|mongo|redis-cli|duckdb|"
                         r"clickhouse-client|cockroach|python3?|node|ruby|perl|php)(?=\s|$)")
SUBST = re.compile(r"\$\(((?:[^()]|\([^()]*\))*)\)|`([^`]*)`")


def split_commands(cmd: str) -> list[tuple[list[str], str]]:
    """Simple commands with the operator that follows each: [(words, '|' / '&&' / ';' / '')]."""
    lx = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
    lx.whitespace = " \t\r"
    lx.whitespace_split = True
    segs: list[tuple[list[str], str]] = [([], "")]
    for tok in lx:
        if tok and set(tok) <= SEPARATORS:
            segs[-1] = (segs[-1][0], tok)
            segs.append(([], ""))
        else:
            segs[-1][0].append(tok)
    return [s for s in segs if s[0]]


def prog_of(seg: list[str]) -> str:
    words = strip_wrappers(seg)
    return os.path.basename(words[0]) if words else ""


def strip_wrappers(seg: list[str]) -> list[str]:
    """Drop leading sudo/env/command/nohup/time/xargs words and VAR=value assignments."""
    i = 0
    while i < len(seg):
        w = seg[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w) or w in ("sudo", "env", "command", "nohup", "time", "exec", "xargs", "builtin"):
            i += 1
            while i < len(seg) and seg[i].startswith("-") and seg[i - 1] in ("sudo", "xargs", "env"):
                i += 1  # their own flags (sudo -u x is rare enough to ignore its value)
            continue
        break
    return seg[i:]


def without_messages(seg: list[str]) -> list[str]:
    """A git commit/tag/notes/stash message is prose: drop it before pattern matching."""
    words = strip_wrappers(seg)
    if not words or os.path.basename(words[0]) != "git":
        return seg
    out, skip = [], False
    for w in seg:
        if skip:
            skip = False
            continue
        if re.fullmatch(r"-[A-Za-z]*[mF]", w) or w in ("--message", "--file"):  # -m, -am, -F
            skip = True
            continue
        if w.startswith(("--message=", "--file=")):
            continue
        out.append(w)
    return out


def flags_of(args: list[str]) -> tuple[set[str], list[str]]:
    """(short flag letters + long flags, positional args) — redirection targets are skipped."""
    flags: set[str] = set()
    pos: list[str] = []
    skip = False
    end_of_flags = False
    for a in args:
        if skip:
            skip = False
            continue
        if a and set(a) <= set("<>"):
            skip = True
            continue
        if a == "--" and not end_of_flags:
            end_of_flags = True
            continue
        if not end_of_flags and a.startswith("--"):
            flags.add(a.split("=", 1)[0])
        elif not end_of_flags and a.startswith("-") and len(a) > 1:
            flags.update(a[1:])
        else:
            pos.append(a)
    return flags, pos


def safe_delete_target(t: str, cwd: Path, root: Path) -> bool:
    if not t or any(c in t for c in "*?[]`~") or t in (".", "./", "..", "/"):
        return False
    if t.startswith(TEMP_ROOTS):
        rest = t.split("/", 3)[-1] if t.startswith("$") else t
        return bool(rest.strip("/")) and ".." not in Path(t).parts and t.rstrip("/") not in {x.rstrip("/") for x in TEMP_ROOTS}
    if "$" in t or t.startswith("/"):
        return False
    p = Path(t)
    if ".." in p.parts:
        return False
    rel = _lib.rel_path(t, root, str(cwd))
    return not rel.startswith("/") and p.name in REGENERABLE


def current_branch(cwd: Path) -> str:
    try:
        r = subprocess.run(["git", "-C", str(cwd), "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True, timeout=3)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def check_push(args: list[str], cwd: Path) -> str:
    """A reason to block this `git push`, or ''."""
    flags, pos = flags_of(args)
    force = bool(flags & {"--force", "--force-with-lease", "--force-if-includes", "--mirror", "f"})
    delete = bool(flags & {"--delete", "d"})
    refs = pos[1:]  # pos[0] is the remote
    if "--mirror" in flags:
        return "git push --mirror (overwrites and deletes remote refs)"
    if any(r.startswith("+") for r in refs):
        force = True
    if any(r.startswith(":") for r in refs):
        delete = True
    if not (force or delete):
        return ""
    targets = [r.lstrip("+").split(":")[-1].replace("refs/heads/", "") for r in refs]
    if "--all" in flags or "--branches" in flags:
        return "force push of all branches"
    if any(PROTECTED.match(t) for t in targets if t):
        return f"{'delete' if delete else 'force push'} of protected branch {', '.join(t for t in targets if PROTECTED.match(t))}"
    if not [t for t in targets if t]:
        branch = current_branch(cwd)
        if not branch or PROTECTED.match(branch):
            return f"force push of the current branch ({branch or 'unknown'})"
    return ""


def check_segment(seg: list[str], cwd: Path, root: Path, feeds_interpreter: bool = False) -> str:
    words = strip_wrappers(seg)
    if not words:
        return ""
    prog = os.path.basename(words[0])
    if prog in TEXT_TOOLS:
        if not feeds_interpreter:
            return ""  # reading/searching text is never destructive; its words are data
        payload = " ".join(words[1:])  # `echo 'DROP TABLE x' | psql`, `printf flushall | redis-cli`
        for label, pat in RULES_C + PIPED_RULES_C:
            if pat.search(payload):
                return f"{label} (piped into an interpreter)"
        return ""
    if prog == "git" and len(words) > 1:
        sub_i = 1
        while sub_i < len(words) and words[sub_i].startswith("-"):
            sub_i += 2 if words[sub_i] in ("-C", "-c") else 1
        sub, rest = (words[sub_i], words[sub_i + 1:]) if sub_i < len(words) else ("", [])
        flags, pos = flags_of(rest)
        if sub == "push":
            reason = check_push(rest, cwd)
            if reason:
                return reason
        if sub == "clean" and flags & {"f", "--force"} and not flags & {"n", "--dry-run"}:
            return "git clean -f (deletes untracked files)"
        if sub in ("checkout", "restore"):
            whole_tree = any(p in (".", ":/", "*") for p in pos)
            staged_only = sub == "restore" and flags & {"--staged", "S"} and not flags & {"--worktree", "W"}
            if whole_tree and not staged_only:
                return f"git {sub} of the whole tree (discards uncommitted changes)"
        if sub == "rm" and flags & {"f", "--force"} and "--cached" not in flags:
            return "git rm --force (deletes files with uncommitted changes)"
        text = " ".join(without_messages(seg))
        for label, pat in GIT_RULES_C:
            if pat.search(text):
                return label
        return ""  # a git command cannot run SQL, kubectl, or deploys: data rules do not apply
    else:
        # rm anywhere in the simple command: `timeout 5 rm -rf x`, `nice rm -r x`, `find . -exec rm -rf {} +`
        for i, w in enumerate(words):
            if os.path.basename(w) in ("rm", "rimraf"):
                flags, targets = flags_of(words[i + 1:])
                recursive = os.path.basename(w) == "rimraf" or bool(flags & {"r", "R", "--recursive"})
                if recursive:
                    bad = [t for t in targets if not safe_delete_target(t, cwd, root)]
                    if bad or not targets:
                        return f"recursive delete of {', '.join(bad) if bad else 'piped/unknown targets'}"
    text = " ".join(without_messages(seg))
    for label, pat in RULES_C:
        if pat.search(text):
            return label
    return ""


def cut_heredocs(cmd: str) -> tuple[str, list[str]]:
    """Remove heredoc bodies from the command text. A body is data (a note, a commit message) unless the
    line feeds it to a shell, database client, or interpreter — then it is returned as a script to check."""
    lines, out, scripts, i = cmd.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        for m in HEREDOC.finditer(line):
            body = []
            while i < len(lines) and lines[i].strip() != m.group(2):
                body.append(lines[i])
                i += 1
            if i < len(lines):
                out.append(lines[i])  # the delimiter line keeps quotes around $(cat <<EOF ...) balanced
                i += 1
            if INTERPRETER.search(line):
                scripts.append("\n".join(body))
    return "\n".join(out), scripts


def nested_scripts(seg: list[str]) -> list[str]:
    """Commands hidden inside one word: bash -c '...', eval ..., $(...) and `...` substitutions."""
    words = strip_wrappers(seg)
    found: list[str] = []
    if words and os.path.basename(words[0]) in SHELLS:
        found += [words[i + 1] for i, w in enumerate(words[:-1]) if re.fullmatch(r"-[a-z]*c[a-z]*", w)]
    if words and words[0] == "eval":
        found.append(" ".join(words[1:]))
    for w in seg:
        for m in SUBST.finditer(w):
            found.append(m.group(1) if m.group(1) is not None else m.group(2))
    return found


def find_reason(cmd: str, cwd: Path, root: Path, depth: int = 0) -> str:
    if depth > 4:
        return ""
    for label, pat in RAW_RULES_C:
        if pat.search(cmd):
            return label
    cmd, scripts = cut_heredocs(cmd)
    for script in scripts:
        reason = find_reason(script, cwd, root, depth + 1)
        if reason:
            return reason
    try:
        segments = split_commands(cmd)
    except ValueError:  # unbalanced quotes: never let a malformed command slip through (R-017-12)
        if FALLBACK_RM.search(cmd):
            return "recursive delete (unparseable command)"
        for label, pat in RULES_C + GIT_RULES_C:
            if pat.search(cmd):
                return label
        return ""
    for i, (seg, sep) in enumerate(segments):
        words = strip_wrappers(seg)
        if words and words[0] == "cd" and len(words) > 1:  # follow `cd x && ...` for relative targets
            cwd = Path(words[1]) if words[1].startswith("/") else cwd / words[1]
            continue
        piped = sep == "|" and i + 1 < len(segments) and prog_of(segments[i + 1][0]) in INTERPRETER_PROGS
        reason = check_segment(seg, cwd, root, feeds_interpreter=piped)
        if reason:
            return reason
        for inner in nested_scripts(without_messages(seg)):
            reason = find_reason(inner, cwd, root, depth + 1)
            if reason:
                return reason
    return ""


ORDER = re.compile(r"""^\s*MAESTRO_ORDER=(?:"([^"]*)"|'([^']*)')\s+(?=\S)""")
HOME = re.compile(r"""(?:^|[\s"'])(?:/|/\*|~/?|~/\*|\$\{?HOME\}?/?(?:\*)?)["']?(?=\s|$|[;&|])""")


def never(reason: str, cmd: str, cwd: Path, root: Path) -> bool:
    """What no order covers: the machine itself, not the project."""
    if reason.startswith(("fork bomb", "raw disk", "disk format")):
        return True
    if not re.search(r"\brm\b|\brimraf\b|\bfind\b|\bshred\b", cmd):
        return False
    home = str(Path.home())
    return bool(HOME.search(cmd)) or bool(re.search(rf"(?:^|[\s\"']){re.escape(home)}/?(?:\*)?[\"']?(?=\s|$|[;&|])", cmd))


def main() -> int:
    if _lib.hook_disabled(HOOK_ID):
        return 0
    payload = _lib.read_payload()
    if _lib.tool_name(payload) not in _lib.SHELL_TOOLS:
        return 0
    cmd = _lib.shell_command(payload)
    if not cmd.strip():
        return 0
    root = _lib.project_dir(payload)
    cwd = Path(payload.get("cwd") or root)
    reason = find_reason(cmd, cwd, root)
    if reason:
        ordered = _lib.orders_run(root)
        if ordered and never(reason, cmd, cwd, root):
            _lib.block(f"Blocked: {reason}. No order covers this: it reaches beyond the project (R-017-16).\n"
                       "⛔ Say so, and leave it to the user to run.")
        quote = ORDER.match(cmd)
        if ordered and quote and _lib.user_said(payload, quote.group(1) or quote.group(2) or ""):
            return 0
        if ordered:
            _lib.block(
                f"Held back: {reason} (R-017-16).\n"
                "⛔ Did the user order exactly this? Then run the same command again with their own words in front:\n"
                '⛔   MAESTRO_ORDER="<copied from their message>" <command>\n'
                "⛔ They did not? Then do not do it: reach the goal another way, or tell them what you need.")
        shown = cmd if len(cmd) <= 240 else cmd[:240] + " …"
        _lib.block(
            f"Destructive command blocked: {reason} (R-011-07).\n"
            f"⛔ Command: {shown}\n"
            "⛔ Tell the user exactly what would be lost or changed, offer a backup, and get an explicit yes\n"
            "⛔ to THIS action. With that yes the user runs it themselves (Claude Code: type ! <command>)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
