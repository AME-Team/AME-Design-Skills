"""Enumerate repository files without shelling out to git."""

from __future__ import annotations

from pathlib import Path

IGNORED_DIRS = frozenset({
    ".git",
    ".venv",
    "node_modules",
    "dist",
    "build",
    "target",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".pyright",
    ".cache",
    "coverage",
})


def iter_repo_files() -> list[str]:
    """Return repository-relative POSIX paths of files in the working tree."""
    root = Path.cwd()
    files: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in IGNORED_DIRS for part in relative.parts):
            continue
        files.append(relative.as_posix())
    return files
