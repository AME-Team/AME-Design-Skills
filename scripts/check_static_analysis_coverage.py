"""Verify that every file extension in the repository is covered by a hook.

`.static-analysis.json` maps each extension (or extensionless file name) to the
pre-commit hook IDs that analyse it. The check fails when:

* a repository file uses an extension missing from the mapping;
* a mapped hook ID does not exist in `.pre-commit-config.yaml`;
* a mapping has no hook assigned.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from scripts.repo_files import iter_repo_files

CONFIG_PATH = Path(".static-analysis.json")
PRECOMMIT_PATH = Path(".pre-commit-config.yaml")
HOOK_RE = re.compile(r"^\s*-\s*id:\s*([A-Za-z0-9_-]+)\s*$", re.MULTILINE)


def file_key(path: str) -> str:
    """Return the extension key, or the file name when there is no extension."""
    suffix = Path(path).suffix.lower()
    return suffix or Path(path).name


def mapping_errors(extensions: dict[str, list[str]], hook_ids: set[str]) -> list[str]:
    """Return errors in the mapping itself."""
    errors: list[str] = []
    for key, hooks in sorted(extensions.items()):
        if not hooks:
            errors.append(f"mapping for {key!r} lists no hooks")
        errors.extend(
            f"mapping for {key!r} references unknown hook {hook!r}"
            for hook in hooks
            if hook not in hook_ids
        )
    return errors


def main() -> int:
    """Validate extension coverage and hook references."""
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    extensions: dict[str, list[str]] = config["extensions"]
    hook_ids = set(HOOK_RE.findall(PRECOMMIT_PATH.read_text(encoding="utf-8")))

    used: dict[str, list[str]] = {}
    for path in iter_repo_files():
        used.setdefault(file_key(path), []).append(path)
    errors = [
        f"unmapped file extension {key!r} used by: {', '.join(paths)}"
        for key, paths in sorted(used.items())
        if key not in extensions
    ]
    errors.extend(mapping_errors(extensions, hook_ids))

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"All {len(used)} file kinds are covered by {len(hook_ids)} pre-commit hooks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
