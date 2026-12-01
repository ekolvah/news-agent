"""The runit `run` script of chigwell enforces its safety settings at every start (D5)."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RUN = Path(__file__).resolve().parent.parent / "deploy" / "sv" / "telegram-mcp" / "run"
TOKEN = "0123456789abcdef" * 4
BLOCKLIST = "-1001234567890,42"
API_ID = "123456"
PUBLIC_HOST = "box.tail1234.ts.net"
LOOPBACK_HOSTS = "127.0.0.1:*,localhost:*,[::1]:*"


def _posix(path: Path) -> str:
    """Git Bash on Windows takes `/c/...`; elsewhere the path is already POSIX."""
    text = str(path)
    match = re.match(r"^([A-Za-z]):[\\/](.*)$", text)
    if match is None:
        return text
    return "/" + match.group(1).lower() + "/" + match.group(2).replace("\\", "/")


def _run(
    tmp_path: Path, settings: dict[str, str]
) -> tuple[subprocess.CompletedProcess[str], dict[str, str] | None]:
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
    if not record.exists():
        return result, None
    lines = record.read_text(encoding="utf-8").splitlines()
    return result, dict(line.split("=", 1) for line in lines if "=" in line)


VALID = {
    "TELEGRAM_API_ID": API_ID,
    "TELEGRAM_BLOCKED_CHAT_IDS": BLOCKLIST,
    "TELEGRAM_MCP_HTTP_TOKEN": TOKEN,
    "TELEGRAM_MCP_PUBLIC_HOST": PUBLIC_HOST,
}


def test_valid_env_starts_server(tmp_path: Path) -> None:
    result, seen = _run(tmp_path, VALID)
    assert result.returncode == 0, result.stdout + result.stderr
    assert seen is not None
    assert set(seen["TELEGRAM_BLOCKED_CHAT_IDS"].split(",")) == {
        "777000",
        "-1001234567890",
        "42",
    }
    assert seen["TELEGRAM_MCP_HTTP_TOKEN"] == TOKEN
    assert seen["TELEGRAM_API_ID"] == API_ID
    assert seen["MCP_TRANSPORT"] == "http"
    assert seen["MCP_PORT"] == "8765"
    assert seen["MCP_ALLOWED_HOSTS"] == f"{LOOPBACK_HOSTS},{PUBLIC_HOST}"
    assert "MCP_ALLOWED_ORIGINS" not in seen


def test_env_cannot_override_safety(tmp_path: Path) -> None:
    settings = {
        **VALID,
        "TELEGRAM_EXPOSED_TOOLS": "all",
        "MCP_HOST": "0.0.0.0",
        "TELEGRAM_MCP_PUBLIC_HOST": "",
        "MCP_ALLOWED_HOSTS": "*",
        "MCP_ALLOWED_ORIGINS": "*",
        "TELEGRAM_ALLOWED_CHAT_IDS": "42",
    }
    result, seen = _run(tmp_path, settings)
    assert result.returncode == 0, result.stdout + result.stderr
    assert seen is not None
    assert seen["TELEGRAM_EXPOSED_TOOLS"] == "read-only"
    assert seen["MCP_HOST"] == "127.0.0.1"
    assert seen["MCP_ALLOWED_HOSTS"] == LOOPBACK_HOSTS
    assert "MCP_ALLOWED_ORIGINS" not in seen
    assert "TELEGRAM_ALLOWED_CHAT_IDS" not in seen


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        *(
            pytest.param("TELEGRAM_BLOCKED_CHAT_IDS", value, id=f"blocklist-{name}")
            for name, value in [
                ("empty", ""),
                ("space", " "),
                ("comma", ","),
                ("at", "@"),
                ("colon", ":5"),
                ("username", "@unwanted"),
                ("me", "me"),
            ]
        ),
        ("TELEGRAM_MCP_HTTP_TOKEN", ""),
        ("TELEGRAM_MCP_HTTP_TOKEN", "not-a-hex-token"),
        ("TELEGRAM_MCP_HTTP_TOKEN", TOKEN[:-1]),
        *(
            pytest.param("TELEGRAM_MCP_PUBLIC_HOST", value, id=f"public-host-{name}")
            for name, value in [
                ("scheme", f"https://{PUBLIC_HOST}"),
                ("port", f"{PUBLIC_HOST}:443"),
                ("wildcard", "*.tail1234.ts.net"),
                ("space", "box tail1234.ts.net"),
                ("comma", f"{PUBLIC_HOST},evil.example"),
                ("uppercase", "Box.tail1234.ts.net"),
                ("single-label", "box"),
            ]
        ),
    ],
)
def test_malformed_setting_refuses_start(
    tmp_path: Path, setting: str, value: str
) -> None:
    result, seen = _run(tmp_path, {**VALID, setting: value})
    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "ERROR" in output
    assert setting in output
    assert seen is None
