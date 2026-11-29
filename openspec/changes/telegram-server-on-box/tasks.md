## 0. Delivery start

- [x] 0.1 Run `agent-process start_change telegram-server-on-box --planner Claude --implementer Claude` (tracking issue 14); enter the printed worktree with `EnterWorktree`; verify the plan commit exists with `git log -1`

## 1. RED

- [x] 1.1 Write `tests/test_run_guard.py` (D5): run `deploy/sv/telegram-mcp/run` with the bash `shutil.which('bash')` finds and POSIX paths, a fixture env file in `tmp_path` and a stub chigwell that records its environment; `test_valid_env_starts_server` asserts the stub saw the fixture's allowlist, token and API id, `MCP_TRANSPORT=http` and `MCP_PORT=8765`; `test_env_cannot_override_safety` sets `TELEGRAM_EXPOSED_TOOLS=all` and `MCP_HOST=0.0.0.0` and asserts the stub saw `read-only` and `127.0.0.1`; `test_malformed_setting_refuses_start`, parametrized over an allowlist of `""`, `" "`, `,`, `@`, `:5` and a token that is empty or not 64 hex, asserts a non-zero exit, output with ERROR naming the setting and no stub run
- [x] 1.2 Write `tests/test_pin.py` (D2): `test_refs_match` asserts the first lines of `deploy/read-only-tools.txt` and `deploy/constraints.txt` are `# ref: <40 hex>` and equal; `test_constraints_have_no_git_line` asserts `deploy/constraints.txt` has no `git+` line
- [x] 1.3 Add the `test` command to `.github/agent-process-quality.json` if absent; run `agent-process check_red tests/test_run_guard.py tests/test_pin.py`; verify every test fails
- [x] 1.4 Commit RED with the Group 1 ticks

## 2. Spike on the box (record each outcome in design.md beside its decision)

- [x] 2.1 Install the packages and chigwell at a commit SHA in the chroot (D2); save `pip freeze` without chigwell's own line as `deploy/constraints.txt` under a `# ref:` line, recording in D2 the versions that differ from `uv.lock`; start it with `read-only`, a one-chat allowlist and a token on `127.0.0.1:8765`; capture `tools/list` into `deploy/read-only-tools.txt` with the same `# ref:` line and review that no name sends, edits, deletes, joins or marks read (D5); record in D3 the status for a missing and a wrong token, and in D2 any dependency built from source; verify `python -m pytest tests/test_pin.py` passes
- [x] 2.2 Commit the design amendments, the constraints and the tool list with the Group 2 ticks

## 3. Run guard (GREEN)

- [x] 3.1 Write `deploy/sv/telegram-mcp/run` (D4, D5), `deploy/sv/telegram-mcp/log/run` and `.gitattributes` with `deploy/** text eol=lf`; verify `git ls-files --eol deploy` shows `attr/text eol=lf` for every file and `python -m pytest tests/test_run_guard.py` passes
- [x] 3.2 Commit GREEN with the Group 3 ticks

## 4. Deployment

- [x] 4.1 Write `deploy/telegram-mcp.env.template` with every variable read by chigwell, `install.sh` and the run script, placeholder values only; verify the secret scan passes on it and, in a scratch copy named `telegram-mcp.env.template` outside the repository, flags a fake base64 session string, a fake 32-hex API hash and a fake `openssl rand -hex 32` token (D6)
- [x] 4.2 Write `deploy/install.sh` (ref from the tool list's `# ref:` line) and `deploy/start.d/runsvdir.sh` (D2, D4); verify after a full install `sv status /etc/service/telegram-mcp` shows it running and `/var/log/telegram-mcp/telegram-mcp/current` has its start lines
- [x] 4.3 Commit with the Group 4 ticks

## 5. Live verification

- [x] 5.1 From a LAN host, `curl http://192.168.10.5:8765/mcp`; verify the connection is refused
- [x] 5.2 On the box, against the supervised service, POST to `/mcp` without a token and with a wrong one; verify both get 401
- [x] 5.3 On the box, with the token, call `send_message` and a read of a chat outside the allowlist; verify `send_message` is refused as an unknown tool, the read answers with the allowlist refusal (D5), nothing is sent and no messages are returned
- [x] 5.4 Empty the allowlist in the box's env file and `sv restart telegram-mcp`; verify the log names it and the server is not running; restore it
- [x] 5.5 Kill the chigwell process; verify `sv status` shows it running again within one minute
- [ ] 5.6 Reboot the box; verify `sv status /etc/service/*` shows every service running within 15 minutes

## 6. Documentation

- [x] 6.1 Carry the drafted `README.md` and `docs/scenarios.md` from the planning worktree `.claude/worktrees/repo-action-plan-7071f9` (uncommitted there), then add to README: install, where the logs are, the pin bump steps, session re-issue and rollback; verify the links in README resolve
- [x] 6.2 Commit with the Group 6 ticks

## 7. Verify

- [ ] 7.1 Run `/simplify` and commit its edits
- [ ] 7.2 Run `openspec validate --strict --all`; verify it passes
- [ ] 7.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`; verify it passes

## 8. Deliver

- [ ] 8.1 Run `agent-process archive_change telegram-server-on-box`
- [ ] 8.2 Open the PR `feat: telegram-server-on-box` with a report naming the tracking issue as a plain reference, the scenario-to-test map, deferrals and the principles touched; run `gh pr merge <PR> --auto --squash`
- [ ] 8.3 Run `agent-process wait_for_pr <PR>` after creation and after every corrective push, at most three rounds

## Scenario → test map

| Scenario | Test |
| --- | --- |
| Write tool called by name | n/a: chigwell behaviour, live 5.3; the continuous check is `telegram-probe` |
| Chat outside the allowlist | n/a: chigwell behaviour, live 5.3; the continuous check is `telegram-probe` |
| Request without a valid token | n/a: chigwell behaviour, live 5.2 on the supervised service |
| Server port from the LAN | n/a: network binding, live 5.1 |
| Pin out of step | `tests/test_pin.py::test_refs_match`, `tests/test_pin.py::test_constraints_have_no_git_line` |
| Unsafe value in the env file | `tests/test_run_guard.py::test_env_cannot_override_safety` |
| Allowlist or token malformed | `tests/test_run_guard.py::test_malformed_setting_refuses_start`; live 5.4 |
| Box power-on | n/a: box boot, live 5.6 |
| Server crash | n/a: runit supervision, live 5.5 |
| Secret committed | n/a: the repository's detect-secrets hook, verified on fake values in 4.1 |
