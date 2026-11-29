"""`install.sh` names the installed chigwell commit only when it is the pin (D5)."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "deploy" / "installed_commit.py"
PIN = "8b02c62f8a5f199cf0074eb4bbc40bfcf039e479"  # pragma: allowlist secret
OTHER = "7a64029bb775ba0dfc17dbbd2a40128c5588656d"  # pragma: allowlist secret
URL = "https://github.com/ekolvah-agent/telegram-mcp"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("installed_commit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _record(commit: str) -> str:
    return json.dumps({"url": URL, "vcs_info": {"vcs": "git", "commit_id": commit}})


def _run(
    record: str | None, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str, str]:
    code = _script().main([PIN], lambda: record)
    out, err = capsys.readouterr()
    return code, out, err


def _assert_error(code: int, out: str, err: str, found: str) -> None:
    assert code == 1
    assert out == ""
    lines = err.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("ERROR:")
    assert PIN in lines[0]
    assert found in lines[0]


def test_the_pinned_commit_passes(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = _run(_record(PIN), capsys)
    assert code == 0
    assert out == f"installed chigwell at {PIN}\n"
    assert err == ""


def test_a_different_commit_fails(capsys: pytest.CaptureFixture[str]) -> None:
    _assert_error(*_run(_record(OTHER), capsys), found=OTHER)


def test_a_missing_record_fails(capsys: pytest.CaptureFixture[str]) -> None:
    _assert_error(*_run(None, capsys), found="no direct_url.json")


def test_unreadable_json_fails(capsys: pytest.CaptureFixture[str]) -> None:
    _assert_error(*_run("{not json", capsys), found="unreadable direct_url.json")


def test_a_record_without_commit_fails(capsys: pytest.CaptureFixture[str]) -> None:
    record = json.dumps({"url": URL, "dir_info": {}})
    _assert_error(*_run(record, capsys), found="no vcs_info.commit_id")
