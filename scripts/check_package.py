"""Validate package metadata and build integrity for this repository.

Runs without third-party dependencies so it can be used as a pre-commit hook.
Checks:

* `pyproject.toml` parses, exposes the required PEP 621 fields, and keeps the
  project name/version aligned with `uv.lock`.
* `uv.lock` belongs to the same project with the same Python requirement and
  locks every declared dev tool.
* `package.json` and `package-lock.json` describe the same package and the
  lockfile pins every declared dev dependency.
* Every repository Python file compiles (`py_compile`).
"""

from __future__ import annotations

import json
import py_compile
import sys
import tomllib
from pathlib import Path
from typing import Any, NoReturn

from scripts.repo_files import iter_repo_files

REQUIRED_PROJECT_FIELDS = ("name", "version", "description", "requires-python")
PROJECT_NAME = "ame-design-skills-tools"
LOCKFILE_VERSION = 3
REQUIRED_DEV_TOOLS = (
    "actionlint-py",
    "bandit",
    "codespell",
    "defusedxml",
    "mypy",
    "pip-audit",
    "pyright",
    "ruff",
    "shfmt-py",
    "shellcheck-py",
    "taplo",
    "yamllint",
)


def fail(message: str) -> NoReturn:
    """Print an error and exit with a failure status."""
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def check_pyproject(data: dict[str, Any]) -> tuple[str, str]:
    """Validate pyproject metadata and return (name, requires-python)."""
    project = data.get("project")
    if not isinstance(project, dict):
        fail("pyproject.toml must contain a [project] table")
    values: dict[str, str] = {}
    for field in REQUIRED_PROJECT_FIELDS:
        value = project.get(field)
        if not isinstance(value, str) or not value:
            fail(f"pyproject.toml [project].{field} must be a non-empty string")
        values[field] = value
    if values["name"] != PROJECT_NAME:
        fail(f"unexpected project name: {values['name']}")
    return values["name"], values["requires-python"]


def check_lock(lock: dict[str, Any], name: str, requires_python: str) -> None:
    """Verify uv.lock matches the project manifest."""
    package = lock.get("package")
    if not isinstance(package, list):
        fail("uv.lock has no [[package]] entries")
    entries: list[dict[str, Any]] = [entry for entry in package if isinstance(entry, dict)]
    roots = [entry for entry in entries if entry.get("name") == name]
    if not roots:
        fail(f"uv.lock does not contain project {name}")
    if not any(entry.get("source") == {"virtual": "."} for entry in roots):
        fail(f"uv.lock does not mark {name} as the workspace project")
    metadata = lock.get("requires-python")
    if metadata != requires_python:
        fail(f"uv.lock requires-python ({metadata}) != pyproject ({requires_python})")
    names = {entry.get("name") for entry in entries}
    missing = [tool for tool in REQUIRED_DEV_TOOLS if tool not in names]
    if missing:
        fail(f"uv.lock does not lock required dev tools: {', '.join(missing)}")


def mapping(value: object) -> dict[str, Any]:
    """Return a JSON object value as a string-keyed mapping, or fail."""
    if not isinstance(value, dict):
        fail("expected a JSON object")
    result: dict[str, Any] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            fail("expected string JSON object keys")
        result[key] = item
    return result


def check_npm(package: dict[str, Any], lock: dict[str, Any]) -> None:
    """Verify package.json and package-lock.json agree."""
    if lock.get("lockfileVersion") != LOCKFILE_VERSION:
        fail("package-lock.json must use lockfileVersion 3")
    windows = mapping(lock.get("packages"))
    root = mapping(windows.get(""))
    if root.get("name") != package.get("name"):
        fail("package-lock.json name != package.json name")
    if root.get("version") != package.get("version"):
        fail("package-lock.json version != package.json version")
    dev_dependencies = mapping(package.get("devDependencies"))
    locked_root_dev = root.get("devDependencies")
    locked_root: dict[str, Any] = {}
    if isinstance(locked_root_dev, dict):
        locked_root = mapping(locked_root_dev)
    drift = sorted(
        name
        for name, version in dev_dependencies.items()
        if name not in locked_root or locked_root[name] != version
    )
    if drift:
        fail(f"package-lock.json is out of date; run npm install: {', '.join(drift)}")
    for name in dev_dependencies:
        if f"node_modules/{name}" not in windows:
            fail(f"package-lock.json does not pin node_modules/{name}")


def compile_error(path: str) -> str | None:
    """Compile one Python file and return the error message, if any."""
    try:
        py_compile.compile(path, doraise=True)
    except py_compile.PyCompileError as exc:
        return str(exc)
    return None


def check_compile() -> None:
    """Compile every repository Python file to catch syntax errors."""
    tracked = [path for path in iter_repo_files() if path.endswith(".py")]
    if not tracked:
        fail("no Python files are present")
    errors = [error for path in tracked if (error := compile_error(path)) is not None]
    if errors:
        fail("\n".join(errors))


def main() -> int:
    """Run every package integrity check."""
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    name, requires_python = check_pyproject(pyproject)
    lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
    check_lock(lock, name, requires_python)
    package: dict[str, Any] = json.loads(Path("package.json").read_text(encoding="utf-8"))
    npm_lock: dict[str, Any] = json.loads(Path("package-lock.json").read_text(encoding="utf-8"))
    check_npm(package, npm_lock)
    check_compile()
    print(f"package checks passed for {name} ({requires_python})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
