"""Prohibit error-suppression directives in source and configuration files.

Every suppression marker is an error: the underlying finding must be fixed
instead of hidden. Rust `#[expect(..., reason = "...")]` is allowed because the
reason is reviewable, while `#[allow(...)]` is forbidden outright.

Usage: ``python -m scripts.check_suppression_comments [files...]``. With no
arguments every repository file is scanned.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from scripts.repo_files import iter_repo_files

COMMENT_PREFIX = r"(?:#|//|/\*|<!--|--|;|REM\s)"
KEYWORDS = (
    r"pre-commit:\s*skip|noqa|type:\s*ignore|pyright:\s*ignore|pylint:\s*disable|mypy:\s*ignore|"
    r"fmt:\s*(?:off|skip)|pragma:\s*no\s*(?:cover|branch)|nosec|nosonar|"
    r"eslint-disable|prettier-ignore|istanbul\s+ignore|ts-ignore|ts-nocheck|"
    r"ts-expect-error|shellcheck\s+disable|yamllint\s+disable|"
    r"markdownlint-disable|textlint-disable|sqlfluff:\s*disable|"
    r"gitleaks:allow|codespell:ignore|cspell:disable|taplo:\s*ignore|"
    r"noinspection|disable-next-line|disable-line|stylelint-disable|"
    r"ruff:\s*noqa|vite-ignore|webpackIgnore"
)
SUPPRESSION_RE = re.compile(rf"{COMMENT_PREFIX}\s*(?:{KEYWORDS})", re.IGNORECASE)
RUST_ALLOW_RE = re.compile(r"#!?\[\s*allow\s*\(")
RUST_EXPECT_RE = re.compile(r"#!?\[\s*expect\s*\(")
RUST_SAFETY_RE = re.compile(r"\bunsafe\b\s*(?:\{|fn\b|impl\b|trait\b|extern\b)")
SELF_PATH = "scripts/check_suppression_comments.py"
IGNORED_NAMES = frozenset({"uv.lock", "Cargo.lock", "package-lock.json", "pnpm-lock.yaml"})


def ignored(path: Path) -> bool:
    """Whether the path is excluded from suppression scanning."""
    return path.as_posix() == SELF_PATH or path.name in IGNORED_NAMES


def expect_has_reason(content: str, start: int) -> bool:
    """Whether the Rust `#[expect(` attribute starting at `start` has a reason."""
    depth = 0
    for index in range(start, len(content)):
        char = content[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return re.search(r"\breason\s*=", content[start:index]) is not None
    return False


def check_rust(path: Path, lines: list[str], content: str) -> list[str]:
    """Check Rust-specific suppression attributes."""
    violations: list[str] = []
    for number, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if stripped.startswith("//"):
            continue
        if RUST_ALLOW_RE.search(line):
            violations.append(
                f"{path}:{number}: #[allow] is forbidden (use #[expect(..., reason = ...)])"
            )
        if RUST_SAFETY_RE.search(line) and number > 1:
            previous = lines[number - 2].strip()
            if "SAFETY:" not in line and "SAFETY:" not in previous:
                violations.append(f"{path}:{number}: unsafe without SAFETY comment")
    for match in RUST_EXPECT_RE.finditer(content):
        if not expect_has_reason(content, match.start()):
            number = content.count("\n", 0, match.start()) + 1
            violations.append(f"{path}:{number}: #[expect] without reason")
    return violations


def check_file(path: Path) -> list[str]:
    """Return all suppression violations in one file."""
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    lines = content.splitlines()
    violations = check_rust(path, lines, content) if path.suffix.lower() == ".rs" else []
    for number, line in enumerate(lines, 1):
        if SUPPRESSION_RE.search(line):
            violations.append(f"{path}:{number}: suppression directive: {line.strip()}")
    return violations


def main(argv: list[str]) -> int:
    """Scan the given files (or all repository files) and fail on any suppression."""
    targets = argv or iter_repo_files()
    all_violations: list[str] = []
    for raw in targets:
        path = Path(raw)
        if path.is_file() and not ignored(path):
            all_violations.extend(check_file(path))
    if all_violations:
        for violation in all_violations:
            print(violation, file=sys.stderr)
        print(
            "\nError-suppression directives are prohibited. Fix the underlying issue instead.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
