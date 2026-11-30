"""Checks that the venv's telegram-mcp was installed from the pinned commit (design D5).

Run by install.sh with the venv's python: `installed_commit.py <ref>`. Reads the PEP 610
record `direct_url.json`; prints `installed chigwell at <ref>` or an ERROR line and exits 1.
"""

import importlib.metadata
import json
import sys
from collections.abc import Callable

DISTRIBUTION = "telegram-mcp"


def read_record() -> str | None:
    """The installed distribution's `direct_url.json`, or None when it or the package is absent."""
    try:
        return importlib.metadata.distribution(DISTRIBUTION).read_text(
            "direct_url.json"
        )
    except importlib.metadata.PackageNotFoundError:
        return None


def _found(record: str | None) -> str:
    """The recorded commit, or a description of what was found instead."""
    if record is None:
        return "no direct_url.json"
    try:
        commit = json.loads(record).get("vcs_info", {}).get("commit_id")
    except (json.JSONDecodeError, AttributeError):
        return "unreadable direct_url.json"
    if not isinstance(commit, str) or not commit:
        return "no vcs_info.commit_id"
    return commit


def main(argv: list[str], read: Callable[[], str | None] = read_record) -> int:
    (pin,) = argv
    found = _found(read())
    if found != pin:
        print(
            f"ERROR: {DISTRIBUTION} pinned at {pin}, installed: {found}",
            file=sys.stderr,
        )
        return 1
    print(f"installed chigwell at {pin}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
