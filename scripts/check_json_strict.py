"""Strictly validate JSON files.

Rejects duplicate object keys, NaN/Infinity constants, BOMs, invalid UTF-8,
empty documents, and a missing final newline. JSONC files (`*.jsonc`) are
skipped because they allow comments and are handled by Prettier.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, NoReturn


class DuplicateKeyError(ValueError):
    """Raised when a JSON object repeats a key."""


def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a dict from JSON pairs while rejecting duplicate keys."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(key)
        result[key] = value
    return result


def reject_constant(value: str) -> NoReturn:
    """Reject non-standard JSON constants such as NaN and Infinity."""
    message = f"non-standard JSON constant: {value}"
    raise ValueError(message)


def check_file(path: Path) -> list[str]:
    """Return strict JSON violations for one file."""
    if path.suffix.lower() == ".jsonc":
        return []
    raw = path.read_bytes()
    errors: list[str] = []
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{path}: BOM is forbidden")
    if not raw.strip():
        return [*errors, f"{path}: empty JSON document"]
    if not raw.endswith(b"\n"):
        errors.append(f"{path}: missing final newline")
    try:
        json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, DuplicateKeyError, ValueError) as exc:
        errors.append(f"{path}: invalid strict JSON: {exc}")
    return errors


def main(argv: list[str]) -> int:
    """Validate every given JSON file and fail on violations."""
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
