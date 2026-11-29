"""The runit `run` script of chigwell enforces its safety settings at every start (D5)."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RUN = Path(__file__).resolve().parent.parent / "deploy" / "sv" / "telegram-mcp" / "run"
TOKEN = "0123456789abcdef" * 4
ALLOWLIST = "-1001234567890,42"
API_ID = "123456"


def _posix(path: Path) -> str:
    """Git Bash on Windows takes `/c/...`; elsewhere the path is already POSIX."""
    text = str(path)
    match = re.match(r"^([A-Za-z]):[\\/](.*)$", text)
    if match is None:
        return text
    return "/" + match.group(1).lower() + "/" + match.group(2).replace("\\", "/")


def _run(
    tmp_path: Path, settings: dict[str, str]
) -> tuple[subprocess.CompletedProcess[str], Path]:
    bash = shutil.which("bash")
    assert bash is not None
    env_file = tmp_path / "telegram-mcp.env"
    env_file.write_text(
        "".join(f"{key}='{value}'\n" for key, value in settings.items()),
        encoding="utf-8",
    )
    record = tmp_path / "stub-env.txt"
    stub = tmp_path / "telegram-mcp"
    stub.write_text(
        f'#!/bin/sh\nenv > "{_posix(record)}"\n', encoding="utf-8", newline="\n"
    )
    stub.chmod(0o755)
    env = {
        **os.environ,
        "TELEGRAM_MCP_ENV_FILE": _posix(env_file),
        "TELEGRAM_MCP_BIN": _posix(stub),
    }
    result = subprocess.run(
        [bash, _posix(RUN)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    return result, record


def _seen(record: Path) -> dict[str, str]:
    lines = record.read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line)


def _valid() -> dict[str, str]:
    return {
        "TELEGRAM_API_ID": API_ID,
        "TELEGRAM_ALLOWED_CHAT_IDS": ALLOWLIST,
        "TELEGRAM_MCP_HTTP_TOKEN": TOKEN,
    }


def test_valid_env_starts_server(tmp_path: Path) -> None:
    result, record = _run(tmp_path, _valid())
    assert result.returncode == 0, result.stdout + result.stderr
    seen = _seen(record)
    assert seen["TELEGRAM_ALLOWED_CHAT_IDS"] == ALLOWLIST
    assert seen["TELEGRAM_MCP_HTTP_TOKEN"] == TOKEN
    assert seen["TELEGRAM_API_ID"] == API_ID
    assert seen["MCP_TRANSPORT"] == "http"
    assert seen["MCP_PORT"] == "8765"


def test_env_cannot_override_safety(tmp_path: Path) -> None:
    settings = {**_valid(), "TELEGRAM_EXPOSED_TOOLS": "all", "MCP_HOST": "0.0.0.0"}
    result, record = _run(tmp_path, settings)
    assert result.returncode == 0, result.stdout + result.stderr
    seen = _seen(record)
    assert seen["TELEGRAM_EXPOSED_TOOLS"] == "read-only"
    assert seen["MCP_HOST"] == "127.0.0.1"


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("TELEGRAM_ALLOWED_CHAT_IDS", ""),
        ("TELEGRAM_ALLOWED_CHAT_IDS", " "),
        ("TELEGRAM_ALLOWED_CHAT_IDS", ","),
        ("TELEGRAM_ALLOWED_CHAT_IDS", "@"),
        ("TELEGRAM_ALLOWED_CHAT_IDS", ":5"),
        ("TELEGRAM_MCP_HTTP_TOKEN", ""),
        ("TELEGRAM_MCP_HTTP_TOKEN", "not-a-hex-token"),
        ("TELEGRAM_MCP_HTTP_TOKEN", TOKEN[:-1]),
    ],
)
def test_malformed_setting_refuses_start(
    tmp_path: Path, setting: str, value: str
) -> None:
    result, record = _run(tmp_path, {**_valid(), setting: value})
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "ERROR" in output
    assert setting in output
    assert not record.exists()
