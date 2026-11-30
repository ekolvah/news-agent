"""`install.sh` names the installed chigwell commit only when it is the pin (D5)."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "deploy" / "installed_commit.py"
PIN = "a" * 40
OTHER = "b" * 40
URL = "https://github.com/chigwell/telegram-mcp"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("installed_commit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


installed_commit = _script()


def _record(commit: str) -> str:
    return json.dumps({"url": URL, "vcs_info": {"vcs": "git", "commit_id": commit}})


def test_the_pinned_commit_passes(capsys: pytest.CaptureFixture[str]) -> None:
    assert installed_commit.main([PIN], lambda: _record(PIN)) == 0
    assert capsys.readouterr() == (f"installed chigwell at {PIN}\n", "")


@pytest.mark.parametrize(
    ("record", "found"),
    [
        pytest.param(_record(OTHER), OTHER, id="a_different_commit"),
        pytest.param(None, "no direct_url.json", id="a_missing_record"),
        pytest.param("{not json", "unreadable direct_url.json", id="unreadable_json"),
        pytest.param(
            json.dumps({"url": URL, "dir_info": {}}),
            "no vcs_info.commit_id",
            id="a_record_without_commit",
        ),
    ],
)
def test_a_record_other_than_the_pin_fails(
    record: str | None, found: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert installed_commit.main([PIN], lambda: record) == 1
    error = f"ERROR: telegram-mcp pinned at {PIN}, installed: {found}\n"
    assert capsys.readouterr() == ("", error)
