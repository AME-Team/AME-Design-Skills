"""Enforce repository-wide text file policy.

Rules (every violation is an error):

* UTF-8 without BOM, no NUL bytes.
* Line endings: `*.bat`, `*.cmd`, `*.ps1` must be CRLF; all other text is LF.
* Files end with a newline and contain no trailing whitespace (Markdown may
  keep intentional hard-break whitespace).
* No tab characters outside Makefiles and Go files.
* `.editorconfig` is parseable and declares `root = true`.
* `.env.example` lines are blank, comments, or `KEY=value` assignments.
* `.python-version` is a single version line.
"""

from __future__ import annotations

import configparser
import re
import sys
from pathlib import Path

CRLF_SUFFIXES = frozenset({".bat", ".cmd", ".ps1"})
TAB_SUFFIXES = frozenset({".go", ".mod", ".sum"})
TAB_NAMES = frozenset({"Makefile", "makefile", "GNUmakefile"})
ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")
VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")


def encoding_errors(path: Path, raw: bytes) -> tuple[list[str], str | None]:
    """Validate BOM, NUL bytes and UTF-8 decoding."""
    errors: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{path}: UTF-8 BOM is forbidden")
    if b"\x00" in raw:
        errors.append(f"{path}: NUL byte in text file")
    try:
        return errors, raw.decode("utf-8")
    except UnicodeDecodeError:
        errors.append(f"{path}: not valid UTF-8")
        return errors, None


def newline_errors(path: Path, raw: bytes, text: str) -> tuple[list[str], list[str]]:
    """Validate line endings, final newline and trailing whitespace."""
    errors: list[str] = []
    suffix = path.suffix.lower()
    bare_cr = re.search(rb"\r(?!\n)", raw) is not None
    if suffix in CRLF_SUFFIXES:
        if bare_cr or b"\r\n" not in raw:
            errors.append(f"{path}: must use CRLF line endings")
        lines = text.split("\r\n")
    else:
        if b"\r" in raw:
            errors.append(f"{path}: must use LF line endings")
        lines = text.split("\n")
    if text and not text.endswith("\n"):
        errors.append(f"{path}: missing final newline")
    if suffix != ".md":
        errors.extend(
            f"{path}:{number}: trailing whitespace"
            for number, line in enumerate(lines, 1)
            if line.endswith((" ", "\t"))
        )
    return errors, lines


def dotfile_errors(path: Path, text: str, lines: list[str]) -> list[str]:
    """Validate well-known dotfiles and metadata files."""
    errors: list[str] = []
    if path.name == ".editorconfig":
        root_match = re.search(r"(?m)^\s*root\s*=\s*true\s*$", text)
        if root_match is None:
            errors.append(f"{path}: must declare root = true before the first section")
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read_string(text[root_match.end() :] if root_match else text)
        except configparser.Error as exc:
            errors.append(f"{path}: invalid editorconfig: {exc}")
    if path.name.endswith(".example"):
        errors.extend(
            f"{path}:{number}: expected KEY=value"
            for number, line in enumerate(lines, 1)
            if line.strip() and not line.strip().startswith("#") and not ENV_RE.match(line.strip())
        )
    if path.name == ".python-version":
        entries = [line for line in lines if line.strip()]
        if len(entries) != 1 or not VERSION_RE.match(entries[0].strip()):
            errors.append(f"{path}: must contain exactly one version such as 3.12")
    return errors


def check_file(path: Path) -> list[str]:
    """Return text-policy violations for one file."""
    raw = path.read_bytes()
    errors, text = encoding_errors(path, raw)
    if text is None:
        return errors
    newline_issues, lines = newline_errors(path, raw, text)
    errors.extend(newline_issues)
    suffix = path.suffix.lower()
    if suffix not in TAB_SUFFIXES and path.name not in TAB_NAMES and "\t" in text:
        errors.append(f"{path}: tab character is forbidden")
    errors.extend(dotfile_errors(path, text, lines))
    return errors


def main(argv: list[str]) -> int:
    """Check every given file and fail on violations."""
    errors: list[str] = []
    for raw in argv:
        path = Path(raw)
        if path.is_file():
            errors.extend(check_file(path))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
