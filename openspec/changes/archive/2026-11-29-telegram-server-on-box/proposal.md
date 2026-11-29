## Why

Claude (the phone app and Claude Code routines) has no access to my Telegram channels, groups
and chats. The ready-made [chigwell/telegram-mcp](https://github.com/chigwell/telegram-mcp)
server already reads Telegram over MTProto, so this repository only has to run it safely on the
Ugoos AM6 box. This is the first of three changes: this one runs chigwell on the box, reachable
only from the box itself; `telegram-probe` (#13) adds the continuous read-only proof and outage
alerts; `telegram-public-access` (#7) adds the tunnel and the connector. The platform
observations each decision rests on are recorded beside that decision in design.md. Folds in
#6 (chroot spike) and the chigwell half of #11 (autostart); Steam, digests, priorities and an
own MCP server are out of scope.

## What Changes

- Deploy chigwell, pinned to a commit SHA with the dependency versions captured at it, in the
  box's Debian chroot as a read-only, allowlisted HTTP server on `127.0.0.1` with a bearer
  token, supervised by runit and started at boot.
- The runit `run` script forces the read-only, loopback settings and refuses to start without
  an allowlist or token, since chigwell's defaults are open; a test keeps the pin's two refs
  in step.
- `README.md` and `docs/scenarios.md` narrowed to read access.

## Capabilities

### New Capabilities

- `telegram-access`: read-only access of Claude to my Telegram through chigwell on the box.
  This change adds the tool set, allowlist, authentication, pin, safe start, autostart and
  secrets requirements; the two later changes add the probe, alerting and connector.

### Modified Capabilities

None.

## Impact

Added:

- `deploy/telegram-mcp.env.template` — configuration template, no secrets.
- `deploy/install.sh` — packages, pinned chigwell, the service and the boot hook.
- `deploy/constraints.txt` — dependency versions captured at the pinned SHA.
- `deploy/read-only-tools.txt` — reviewed tool names, keyed to the pinned SHA.
- `deploy/sv/telegram-mcp/run`, `deploy/sv/telegram-mcp/log/run` — runit service, enforcing
  the safety settings, and its `svlogd` logger.
- `deploy/start.d/runsvdir.sh` — boot entry for the box's `/root/start.d/`, starting
  `runsvdir` in the chroot.
- `tests/test_run_guard.py` — runs the `run` script with fixture env files and a stub server.
- `tests/test_pin.py` — checks the two committed `# ref:` lines.
- `.gitattributes` — `deploy/** text eol=lf`, so scripts pushed to the box keep LF endings.

Edited:

- `README.md`, `docs/scenarios.md` — scope narrowed to read access (drafted in the planning
  worktree, carried over by the implementation).
- `.pre-commit-config.yaml` — `pytest` in mypy's `additional_dependencies`, for the tests'
  import.

Systems: the Ugoos AM6 chroot (adds `python3`, `python3-venv`, `git`, `curl`, `runit` and one
file in `/root/start.d/`). `lampa-mediacenter` is unchanged: its `99chroot` hook and
`chroot-start.sh` run the entry.

## Standard approach

- chigwell/telegram-mcp README — https://github.com/chigwell/telegram-mcp
- detect-secrets — https://github.com/Yelp/detect-secrets
- Telegram ToS — https://telegram.org/tos ; Telethon FAQ — https://docs.telethon.dev/en/v2/developing/faq.html
- piwheels — https://www.piwheels.org/
- runit — https://smarden.org/runit/ ; svlogd — https://smarden.org/runit/svlogd.8
