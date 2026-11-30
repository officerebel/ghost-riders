"""Kiro PreToolUse hook: enforce two steering rules before a shell command runs.

    python3 ci/kiro_guard.py contact-link   # before `git commit`: run check_contact_link
    python3 ci/kiro_guard.py git            # before `git push`: the git rules in tech.md

Kiro passes the tool call as JSON on stdin. Exit 2 blocks the command and shows the reason
(stderr) to the agent; exit 0 lets it run. Commands in other repositories are left alone.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _find(value, key: str):
    """The first value for `key` anywhere in the hook's JSON input."""
    if isinstance(value, dict):
        if isinstance(value.get(key), str):
            return value[key]
        for inner in value.values():
            found = _find(inner, key)
            if found is not None:
                return found
    elif isinstance(value, list):
        for inner in value:
            found = _find(inner, key)
            if found is not None:
                return found
    return None


def _in_this_repo(cwd: str | None, command: str) -> bool:
    if "git -C" in command and str(REPO) not in command and "ghost-riders" not in command:
        return False
    if not cwd:
        return True
    try:
        Path(cwd).resolve().relative_to(REPO)
    except ValueError:
        return False
    return True


def _git(*args: str) -> str:
    # Fixed git arguments, no shell: nothing from the hook input reaches the command line.
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(REPO), *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip()


def _unquoted(command: str) -> str:
    """The command without quoted text, so commit messages and echo arguments don't count."""
    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", "''", command)


def _block(reason: str) -> int:
    print(reason, file=sys.stderr)
    return 2


def check_contact_link(command: str) -> int:
    if not re.search(r"\bgit\b[^|;&]*\bcommit\b", command):
        return 0
    result = subprocess.run(  # noqa: S603 (fixed script path, no shell)
        [sys.executable, str(REPO / "ci" / "check_contact_link.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return 0
    return _block("Commit blocked by the contact-link hook.\n" + result.stderr)


def check_git(command: str) -> int:
    pushes = re.findall(r"\bgit\b[^|;&]*\bpush\b[^|;&]*", command)
    for push in pushes:
        if re.search(r"(\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+\S)", push):
            return _block("Force-push blocked: never force-push (tech.md).")
        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
        targets_main = re.search(r"\bmain\b", push) or (
            branch == "main" and not re.search(r"\bpush\s+\S+\s+\S+", push)
        )
        if not targets_main:
            continue
        changed = _git("diff", "--name-only", "origin/main..main").splitlines()
        if ".gitlab-ci.yml" in changed:
            return _block(
                "Push to main blocked: it changes .gitlab-ci.yml, which always goes through "
                "a merge request that the owner merges (tech.md). Push a branch instead."
            )
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    command = _find(payload, "command") or ""
    if not command or not _in_this_repo(_find(payload, "cwd"), command):
        return 0
    command = _unquoted(command)
    if mode == "contact-link":
        return check_contact_link(command)
    if mode == "git":
        return check_git(command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
