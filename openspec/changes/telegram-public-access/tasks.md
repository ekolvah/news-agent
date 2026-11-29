## 0. Delivery start

- [x] 0.1 Run `agent-process start_change telegram-public-access --planner Claude --implementer Claude` (tracking issue 7); enter the printed worktree with `EnterWorktree`; verify the plan commit exists with `git log -1`

## 1. RED

- [x] 1.1 Extend `tests/test_run_guard.py` (D4):
  - Add `TELEGRAM_MCP_PUBLIC_HOST=box.tail1234.ts.net` to `VALID`.
  - `test_valid_env_starts_server` also asserts that the stub saw `MCP_ALLOWED_HOSTS=127.0.0.1:*,localhost:*,[::1]:*,box.tail1234.ts.net` and no `MCP_ALLOWED_ORIGINS`.
  - `test_env_cannot_override_safety` sets the public name to `''` and both allowlists to `*`. It asserts loopback-only hosts and no origins.
  - Add seven `pytest.param` rows for `TELEGRAM_MCP_PUBLIC_HOST` to `test_malformed_setting_refuses_start`:

    | id | value |
    | --- | --- |
    | `public-host-scheme` | `https://box.tail1234.ts.net` |
    | `public-host-port` | `box.tail1234.ts.net:443` |
    | `public-host-wildcard` | `*.tail1234.ts.net` |
    | `public-host-space` | `box tail1234.ts.net` |
    | `public-host-comma` | `box.tail1234.ts.net,evil.example` |
    | `public-host-uppercase` | `Box.tail1234.ts.net` |
    | `public-host-single-label` | `box` |
- [x] 1.2 Run `agent-process check_red` with `test_valid_env_starts_server`, `test_env_cannot_override_safety` and the seven new `test_malformed_setting_refuses_start[public-host-*]` node ids of `tests/test_run_guard.py`. Verify every one of them fails.
- [x] 1.3 Commit RED with the Group 1 ticks

## 2. Run guard (GREEN)

- [x] 2.1 Edit `deploy/sv/telegram-mcp/run` (D4) and `deploy/telegram-mcp.env.template`:
  - In the template, add `TELEGRAM_MCP_PUBLIC_HOST=''` with a comment that empty means loopback only, and name the forced host allowlist in its header.
  - Verify `python -m pytest tests/test_run_guard.py` passes.
- [x] 2.2 Commit GREEN with the Group 2 ticks

## 3. Deployment (record each open point in design.md beside its decision)

- [ ] 3.1 Write `deploy/sv/tailscaled/run` and `deploy/sv/tailscaled/log/run` (D2). In `deploy/install.sh`:
  - Add Tailscale's signed apt repository for trixie (keyring and list from pkgs.tailscale.com).
  - Install `tailscale=1.104.7`.
  - Install and link both services in one loop.

  Verify `git ls-files --eol deploy` shows `attr/text eol=lf` for the new files.
- [ ] 3.2 Run a full install over adb, then do the one-time setup (D3), asking the person for a yes in chat before each Tailscale account change:
  - Run `tailscale up` and open the printed login URL in the browser; the person signs in.
  - On the DNS page, verify MagicDNS is on; enable it only if it is off.
  - Run `tailscale funnel --bg http://127.0.0.1:8765` and approve the prompt it opens.
  - On the Machines page, select Disable Key Expiry for the box. Verify its row shows "Expiry disabled".
  - Set the `TELEGRAM_MCP_PUBLIC_HOST` line in the box's env file without printing the file, and run `sv restart telegram-mcp`.

  Verify:
  - `sv status /etc/service/*` shows `telegram-mcp` and `tailscaled` running.
  - `tailscale funnel status` shows the publication.
  - With the token, POST `initialize` from a host outside the tailnet; record in D2 whether Funnel works under userspace networking and the streamed response arrives whole. On a negative answer, stop and report to the person (D2).
- [ ] 3.3 Commit with the Group 3 ticks and the design amendments

## 4. Live verification

- [ ] 4.1 From a host outside the tailnet, POST to `https://<name>/mcp`:
  - without a token, and with a wrong one; verify both get 401;
  - with the token, passed as D5 says and never printed; verify `initialize` gets 200.
- [ ] 4.2 After the person's yes, add the connector (D1, D5): fill in the dialog's non-secret fields, and the person pastes `Bearer <token>`, read from the box in their own terminal (D5). The person then asks the phone app for the latest messages of an allowlisted chat. Verify the answer comes from a chigwell tool call and holds those messages. Record in D2 whether the connector's requests passed the Origin check; on a 403, stop and report to the person (D2, design Risks).
- [ ] 4.3 After the person's yes, create a Claude Code scheduled task with `/schedule` that reads an allowlisted chat, remove every other connector from it (D5), and run it once. Verify its transcript shows the tool call answered with the chat's messages.
- [ ] 4.4 Kill the `tailscaled` process. Verify:
  - `sv status` shows it running again within one minute;
  - `tailscale funnel status` still shows the publication, recorded in D2; on a negative answer, stop and report to the person (D2);
  - 4.1's request with the token gets 200.
- [ ] 4.5 Reboot the box; verify `sv status /etc/service/*` shows every service running and 4.1's request with the token gets 200 within 15 minutes
- [ ] 4.6 Commit with the Group 4 ticks and the design amendments

## 5. Documentation

- [ ] 5.1 Add to `README.md`:
  - the one-time Tailscale setup and who does each step (D3);
  - the public name and the Funnel (D2, D4);
  - the connector settings and the task's connector list (D1, D5);
  - token rotation, ending with the task's connector selected again and one run (design Risks);
  - the Tailscale pin bump (the version in `install.sh`);
  - rollback (Migration Plan).

  Verify the links in README resolve.
- [ ] 5.2 Commit with the Group 5 ticks

## 6. Verify

- [ ] 6.1 Run `/simplify` and commit its edits
- [ ] 6.2 Run `openspec validate --strict --all`; verify it passes
- [ ] 6.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`; verify it passes

## 7. Deliver

- [ ] 7.1 Run `agent-process archive_change telegram-public-access`
- [ ] 7.2 Open the PR `feat: telegram-public-access`. Its report names the tracking issue as a plain reference and carries the scenario-to-test map, the deferrals and the principles touched. Run `gh pr merge <PR> --auto --squash`.
- [ ] 7.3 Run `agent-process wait_for_pr <PR>` after creation and after every corrective push, at most three rounds

## Scenario → test map

| Scenario | Test |
| --- | --- |
| Phone app through the connector | n/a: claude.ai and chigwell behaviour, live 4.2 |
| Scheduled task through the connector | n/a: Claude Code routine behaviour, live 4.3 |
| Unsafe value in the env file | `tests/test_run_guard.py::test_env_cannot_override_safety`, `tests/test_run_guard.py::test_valid_env_starts_server` |
| Allowlist or token malformed | `tests/test_run_guard.py::test_malformed_setting_refuses_start` (existing rows) |
| Public name malformed | `tests/test_run_guard.py::test_malformed_setting_refuses_start` (`public-host-*` rows) |
