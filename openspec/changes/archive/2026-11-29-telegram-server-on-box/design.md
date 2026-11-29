## Context

Box facts, read from `lampa-mediacenter` at `origin/main`:

- Debian 13 armhf chroot at `/data/debian` on a 4.9 armv7l kernel; only 32-bit builds run
  (`docs/jacred-on-ugoos.md:19,197-199`).
- No Python, cron, systemd or supervisor in the chroot (`tools/README.md:8-12`,
  `docs/jacred-on-ugoos.md:38-39`).
- Boot hooks are SuperSU `/system/su.d/` scripts (since replaced by one `99chroot` hook, D4); JacRed's `99jacred` waits for the chroot,
  then runs a start script through `/data/local/tmp/chroot-debian.sh`
  (`tools/jacred-boot.sh:21-35`). There is no crash restart.
- No inbound access: the router cannot forward single ports, DMZ was rejected
  (`docs/torrserver-tuning.md:127-139`). Deployment is `adb push` over the LAN.

This is the first of three changes; `telegram-probe` and `telegram-public-access` build on the
service layout, the token and the tool list decided here.

## Goals / Non-Goals

**Goals:** the requirements in `specs/telegram-access/spec.md` with the fewest moving parts
owned by this repository.

**Non-Goals:** code inside the MCP server; write tools; any access from outside the box (the
tunnel is `telegram-public-access`); the continuous probe (`telegram-probe`); protecting the
session from a root user on the LAN (adb on 5555); moving JacRed onto runit.

## Decisions

### D1. Use chigwell/telegram-mcp unchanged

Its README (read at `7a64029`) documents `TELEGRAM_EXPOSED_TOOLS=read-only`,
`TELEGRAM_ALLOWED_CHAT_IDS`, `MCP_TRANSPORT=http` with `MCP_HOST` and `MCP_PORT`, and
`TELEGRAM_MCP_HTTP_TOKEN` checked as `Authorization: Bearer`. These cover the tool and access
requirements. Every one of them fails open: the tool set defaults to `all`, "HTTP
authentication is optional", and an unset allowlist is "unrestricted mode", so D5 enforces
them where the server starts. Alternatives: an own server over Telethon (rejected: closed
issues #8, #10, #12; code to maintain for the same reads) and `t.me/s` scraping (no groups or
chats; Telegram's ToS forbids scraping). Cost: the process holds the full account session;
`telegram-probe` proves continuously that write tools stay refused.

### D2. Python from Debian, chigwell from GitHub at a pinned SHA

`apt install python3 python3-venv git curl runit`, then
`pip install --extra-index-url https://www.piwheels.org/simple -c deploy/constraints.txt git+https://github.com/chigwell/telegram-mcp@<sha>`
into `/opt/telegram-mcp/venv`, `<sha>` read by `install.sh` from the `# ref:` line of
`deploy/read-only-tools.txt`; there is no ref setting. The ref is a 40-character commit SHA: a
branch or tag can move under the reviewed tool list. `deploy/constraints.txt` is `pip freeze`
of the venv captured in spike 2.1 under the same `# ref: <sha>` first line, so a reinstall gets
the same dependencies; chigwell's own `@ git+...` line is dropped from it, so the SHA has two
copies, not three. `tests/test_pin.py` checks over the committed files that both `# ref:`
lines are 40 hex characters and equal and that `constraints.txt` has no `git+` line, so a pin bump that forgets one fails in the PR's quality
check, not on the box. piwheels supplies armv7 wheels so dependencies with native code are not
compiled on the box. Alternatives: `uv` (one more binary on armhf, no gain); PyPI by name
(rejected: `telegram-mcp` on PyPI is another project). Standard for the job: a lock file. chigwell ships
`poetry.lock`, `uv.lock` and `requirements.txt` at `7a64029` (its file tree, `gh api`); they are
resolved on upstream's platforms, while the freeze records what installed and ran on armhf from
piwheels, and none ties a tool review to the ref, so the freeze and the check are ours.

Observed in spike 2.1 (Debian 13 armhf, Python 3.13.5, pip with no constraints, venv 91 MB): 25 of
the 45 frozen packages are newer than `uv.lock`, because pip takes the newest release inside
chigwell's ranges. Among them are pypdf 7.2.0 (lock: 6.21.4), starlette 1.10.0 (1.6.0),
httpx 0.29.0 (0.28.1), pydantic 2.14.4 (2.13.4), uvicorn 0.55.0 (0.52.2) and Telethon 1.46.0 (1.45.0).
mcp 1.30.0 is the same in both. The live checks of group 5 run on these versions. Only
`telegram-mcp` itself was built from source. cffi, cryptography and pillow came as
`linux_armv7l` wheels from piwheels, and pydantic_core and rpds-py as `manylinux_2_17_armv7l`
wheels from PyPI.

### D3. Bearer token on a loopback listener

`TELEGRAM_MCP_HTTP_TOKEN` is `openssl rand -hex 32`, a form the secret scan flags (D6), kept in
the box's env file. chigwell listens on `127.0.0.1:8765` (D5), so nothing on the LAN reaches
it; its default Host check accepts only loopback names, and `telegram-public-access` adds the
tunnel hostname. Spike 2.1 records the status for a missing and for a wrong token; if it
differs from 401, the spec is amended in the same PR; live 5.2 repeats it on the supervised
service. Observed in spike 2.1 (`POST /mcp` with `initialize`, server started through the run
guard): no `Authorization` header gives 401, `Bearer` with 64 zeros gives 401, and the real token
gives 200. The listener is `127.0.0.1:8765` only (`ss -ltnp`). Alternative: OAuth (rejected: an authorization server, one more component, for one
user).

### D4. Supervision: Debian runit, started from the box's start.d

`runsvdir /etc/service` (the Debian runit layout, not as PID 1) supervises `telegram-mcp` and
restarts it when its `run` exits; the later changes add `probe` and `tunnel` to the same
directory. Each `run` starts with `exec 2>&1`, since runit pipes only stdout to the logger, and
each service has a `log/run` that runs `svlogd -tt /var/log/telegram-mcp/<service>`, so its
output lands in a rotated file read with `tail`. `runsvdir` itself is started at boot by
`/root/start.d/runsvdir.sh` in the chroot, which hands it to the box's
`/root/chroot-start.sh` (start-stop-daemon, idempotent). Observed on the box during
implementation (`adb shell su -c 'ls -la /system/su.d'`, `cat /system/su.d/99chroot`):
lampa-mediacenter replaced the per-service `99jacred` hook with one `99chroot` that runs every
`/root/start.d/*.sh` through `chroot-debian.sh` and logs `<name> rc=<n>` to
`/data/local/tmp/chroot-boot.log`; `start.d` held `hermes.sh`, `jacred.sh` and
`trailer-search.sh`. So the deployment writes nothing to `/system`, where the planned
`/system/su.d/98telegram-mcp` would have been a second wait-for-chroot copy. Problem closed:
the chigwell half of #11 (no autostart, no crash restart). Alternatives: hand-written
`while true` loops (a supervisor of our own, no `sv status`), `chroot-start.sh` for chigwell
directly (start-stop-daemon starts but never restarts), extending `jacred-start.sh` (couples
two projects), Termux:Boot (rejected by lampa-mediacenter). Because `/etc/service` is
chroot-wide, JacRed can later join it without changing this design. Observed after
`apt install runit` in spike 2.1: `/etc/service` is the package's link to
`/etc/runit/runsvdir/current` → `default`, and `default` already holds the package's
`default-syslog`, whose `run` is `exec sleep 6000`. It is harmless and stays: `sv status
/etc/service/*` lists it next to `telegram-mcp`. Observed in live 5.6: 69 s after `reboot` every
`/etc/service` entry runs and `chroot-boot.log` has `runsvdir rc=0`; chigwell's first start
exits with `Connection to Telegram failed 5 time(s)` (`Network is unreachable`) because the
network comes up after the hook, and runit's restart 4 s later connects, so no wait-for-network
step is added.

### D5. Safety settings enforced at start

`deploy/sv/telegram-mcp/run` sources the env file under `set -a`, so every setting in it is
exported to chigwell, then exports `TELEGRAM_EXPOSED_TOOLS=read-only`, `MCP_TRANSPORT=http`,
`MCP_HOST=127.0.0.1` and `MCP_PORT=8765`, so the file cannot override them. Before chigwell
starts it exits 1 with ERROR naming the setting unless `TELEGRAM_ALLOWED_CHAT_IDS` is a
comma-separated list of numeric chat ids (each entry `-?[0-9]+`) and `TELEGRAM_MCP_HTTP_TOKEN`
is 64 hex characters (D3). The format check, not an emptiness check, is needed because
chigwell's `_parse_allowed_chat_ids` (`runtime.py:1444-1471` at `7a64029`) reads values such as
`" "`, `,`, `@` and `:5` as no allowlist and serves unrestricted, and its `auth.py` serves
without authentication when the token is unset (`if token is None: return app`). The check sits on every start
because the env file is edited on the box after install; runit's restart then logs the refusal
on each try. The env file and the venv paths default to the box layout and are read from the
environment, so `tests/test_run_guard.py` runs the script with a fixture env file and a stub
chigwell that records its environment. The tests call `bash` by the path `shutil.which` gives
with POSIX paths: on this Windows host a bare `subprocess.run(['bash', ...])` was observed to
start WSL2 bash (`uname` printed `microsoft-standard-WSL2`) while `shutil.which` finds Git Bash.
The repository has `core.autocrlf=true` here and no `.gitattributes`, so a fresh checkout would
give CRLF scripts that break on the box while Git Bash runs them; `.gitattributes` gets
`deploy/** text eol=lf`. `deploy/read-only-tools.txt` lists the tool names the
pinned version exposes in `read-only` mode, captured in spike 2.1 and reviewed by name: none
sends, edits, deletes, joins or marks read. Observed in spike 2.1: `tools/list` returns 70
tools, each with `readOnlyHint`. Every Telegram write call in the package (`send_*`, `edit_*`,
`delete_*`, `send_read_acknowledge`, and the `Join`, `Import`, `ReadDiscussion`, `SetTyping`,
`GetBotCallbackAnswer`, `SaveDraft`, `SendVote` and `SendReaction` requests) sits in a tool that
is not listed, such as `mark_as_read`, `press_inline_button` and `add_contact`. In the bodies of
the 70 listed tools those names appear only in docstrings. `resolve_phone` uses the read-only
`contacts.ResolvePhoneRequest`, not `ImportContacts`. Observed in live 5.3 on the supervised
service: `send_message` returns `isError: true` with `Unknown tool: send_message`; `get_history`
of a chat outside the allowlist returns `isError: false` with the text `Access to chat '<id>' is
restricted by privacy policy (TELEGRAM_ALLOWED_CHAT_IDS).` and no messages, so the spec's
scenario names that refusal rather than an MCP error, and `telegram-probe` matches on its text.
Problem closed: chigwell's fail-open defaults (D1).
Standard for the job: the server's own settings; they exist but default open, so only the
enforcement is ours.

### D6. Secrets in the repository

detect-secrets 1.5.0 runs in three places (`.pre-commit-config.yaml`): at edit time through
the plugin's lint (`pre-commit` stage), at push through the installed `quality` hook, which runs
the declared `test` (`manual` stage, all files), and in the PR's quality check. The scan is
entropy-based: a Telethon session string is long base64, the API hash and the bearer token
(D3) are hex. Observed in review: detect-secrets 1.5.0 flagged fake values of all three in
`.env`, `.txt`, `.template`, `.sample`, `.dist` and extensionless files, and returned `{}` with
exit 0 for a file ending in `.example`. So the template is `deploy/telegram-mcp.env.template`,
and task 4.1 verifies each fake value is flagged in a scratch copy under that name. Settings that
grant no read access stay out of the repository through its placeholders, not through the scan.

## Risks / Trade-offs

- [Full session on the box; root over LAN adb can read it] → env file mode 600; accepted for a
  home LAN; README holds the re-issue procedure (terminate the session in Telegram Settings →
  Devices, generate a new one).
- [Account limits or ban] → own `api_id`/`api_hash` as Telethon's FAQ requires; reads only on
  demand; a `FloodWaitError` surfaces as a tool error.
- [A pin bump renames tools or env variables] → D2's test and the tool-list review in the bump
  PR; `telegram-probe` adds the deploy probe.
- [Until `telegram-probe` lands, nothing alerts on a stopped server] → nothing depends on it
  yet: it is reachable only from the box.

## Migration Plan

Deploy: tasks 2–4 over adb. Rollback: delete `/root/start.d/runsvdir.sh`, `sv down
telegram-mcp`, terminate the session in Telegram. JacRed is not touched.
