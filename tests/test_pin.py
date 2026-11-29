"""The reviewed tool list and the captured dependencies share one commit SHA (D2)."""

import re
from pathlib import Path

DEPLOY = Path(__file__).resolve().parent.parent / "deploy"
REF = re.compile(r"^# ref: ([0-9a-f]{40})$")


def _ref(name: str) -> str:
    first = (DEPLOY / name).read_text(encoding="utf-8").splitlines()[0]
    match = REF.match(first)
    assert match is not None, f"{name}: first line {first!r} is not '# ref: <40 hex>'"
    return match.group(1)


def test_refs_match() -> None:
    assert _ref("read-only-tools.txt") == _ref("constraints.txt")


def test_constraints_have_no_git_line() -> None:
    lines = (DEPLOY / "constraints.txt").read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if "git+" in line] == []
