"""Fail when backend code uses `contact_link` outside the places that may (tech.md).

A rider's contact link may only be serialized by `OwnProfileSerializer` (their own profile)
and `CrewMemberSerializer` (accepted crews). The model field and the log redaction also
name it. Everything else, including notification payloads and log lines, must not.

    python ci/check_contact_link.py        # exit 1 and a list of places when it finds one

Tests and migrations are skipped: tests check for leaks, migrations define the field.
Only the standard library is used, so it runs anywhere.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
NAME = "contact_link"

# File -> classes inside which the name is allowed ("*" means anywhere in the file).
ALLOWED: dict[str, set[str]] = {
    "riders/models.py": {"RiderProfile"},
    "riders/serializers.py": {"OwnProfileSerializer"},
    "sessions_app/serializers.py": {"CrewMemberSerializer"},
    "config/logging.py": {"*"},
}


def _uses(tree: ast.AST):
    """Yield (line, enclosing classes) for every code use of the name, not docstrings."""

    def walk(node: ast.AST, classes: tuple[str, ...]):
        for child in ast.iter_child_nodes(node):
            inner = (*classes, child.name) if isinstance(child, ast.ClassDef) else classes
            hit = (
                (isinstance(child, ast.Constant) and child.value == NAME)
                or (isinstance(child, ast.Attribute) and child.attr == NAME)
                or (isinstance(child, ast.Name) and child.id == NAME)
                or (isinstance(child, ast.keyword) and child.arg == NAME)
            )
            if hit:
                yield getattr(child, "lineno", getattr(node, "lineno", 0)), classes
            yield from walk(child, inner)

    yield from walk(tree, ())


def problems() -> list[str]:
    found = []
    for path in sorted(BACKEND.rglob("*.py")):
        rel = path.relative_to(BACKEND).as_posix()
        if "/tests/" in f"/{rel}" or "/migrations/" in rel or rel == "conftest.py":
            continue
        if ".venv/" in rel or rel.startswith(".venv"):
            continue
        source = path.read_text(encoding="utf-8")
        if NAME not in source:
            continue
        allowed = ALLOWED.get(rel, set())
        for line, classes in _uses(ast.parse(source, filename=rel)):
            if "*" in allowed or allowed.intersection(classes):
                continue
            where = f"in class {'.'.join(classes)}" if classes else "outside any class"
            message = f"backend/{rel}:{line}: `{NAME}` used {where}"
            if message not in found:
                found.append(message)
    return found


def main() -> int:
    found = problems()
    if not found:
        return 0
    print(
        "contact_link may only be serialized by OwnProfileSerializer and "
        "CrewMemberSerializer (tech.md):",
        file=sys.stderr,
    )
    for line in found:
        print(f"  {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
