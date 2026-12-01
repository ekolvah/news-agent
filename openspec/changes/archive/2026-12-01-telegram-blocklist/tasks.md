## 0. Delivery start

- [x] 0.1 Run `agent-process start_change telegram-blocklist --planner Claude --implementer Claude` (tracking issue 35); enter the printed worktree with `EnterWorktree`; verify the plan commit exists with `git log -1`

## 1. RED

- [x] 1.1 Edit `tests/test_run_guard.py`: rename `ALLOWLIST` to `BLOCKLIST` and its `VALID` key and parametrize rows to `TELEGRAM_BLOCKED_CHAT_IDS`, each row a `pytest.param` with id `blocklist-<name>`, like the `public-host-*` rows; add the rows `"@unwanted"` and `"me"` (numeric only, D3). `test_valid_env_starts_server` asserts the comma-split set of the stub's `TELEGRAM_BLOCKED_CHAT_IDS` is `{"777000", "-1001234567890", "42"}` (D3); `test_env_cannot_override_safety` also sets `TELEGRAM_ALLOWED_CHAT_IDS` and asserts it is absent from the stub's environment (D2).
- [x] 1.2 Run `agent-process check_red` with the node ids of `test_valid_env_starts_server`, `test_env_cannot_override_safety` and each `test_malformed_setting_refuses_start[blocklist-*]` row (the `public-host-*` rows stay green: `run` checks the public name first); verify they fail against the current `run`. Commit RED with the Group 1 ticks.

## 2. Run script, template, docs

- [x] 2.1 Edit `deploy/sv/telegram-mcp/run` per D2 and D3, header comment included. Verify `python -m pytest tests/test_run_guard.py` passes and `bash -n deploy/sv/telegram-mcp/run` exits 0.
- [x] 2.2 Edit `deploy/telegram-mcp.env.template` (D3, D4): replace the allowlist line with `TELEGRAM_BLOCKED_CHAT_IDS='<own user id>'`, its comment naming Saved Messages, that `777000` is added by `run`, and that the run script forces the allowlist off. Verify `grep -n ALLOWED_CHAT deploy/telegram-mcp.env.template` shows only the forced-settings comment.
- [x] 2.3 Edit `README.md`: the architecture line and «Эксплуатация chigwell» describe the blocklist (how to add a chat; own id from `get_me`); «Смена версии chigwell» gains the blocklist check of D3. Edit `docs/scenarios.md` lines naming the allowlist. Verify `grep -n -i "белый список\|белого списка\|ALLOWED_CHAT" README.md docs/scenarios.md` prints only the line saying the allowlist is forced off.
- [x] 2.4 Commit with the Group 2 ticks

## 3. Live verification on the box (no reboot)

Run as archived `chigwell-fork-pin` task 3.2 (scratchpad script over loopback, token per archived `telegram-public-access` D5). Record the results in the PR report, chat titles anonymized.

- [x] 3.1 Migration steps 1 and 2 (design): `get_me`, then the blocklist line with the own user id into the box's env file without printing the id; install per README. Verify the log has no `ERROR:` since the restart.
- [x] 3.2 `get_history` with `limit` 1 of a channel that was never in the allowlist, by its id and by its title (one with a space or Cyrillic, D2): messages ("Chat named in no setting", "Allowlisted chat by its title").
- [x] 3.3 The README blocklist check from 2.3, for `me` and for `777000`: the refusal naming `TELEGRAM_BLOCKED_CHAT_IDS` ("Blocked chat read"). Also `get_history` of the own user id: the same refusal.
- [x] 3.4 One `list_chats` with a page size above the account's dialog count: no chat titled "Telegram". One `search_global` for a word of the latest login-code message (seen in the phone's Telegram by the person): no message of chat `777000` ("Service chat in listings and search").

## 4. Verify

- [x] 4.1 Run `/simplify` and commit its edits
- [x] 4.2 Run `openspec validate --strict --all`; verify it passes
- [x] 4.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`; verify it passes

## 5. Deliver

- [x] 5.1 Run `agent-process archive_change telegram-blocklist`
- [ ] 5.2 Open the PR `feat: telegram-blocklist`. Its report names tracking issue 35 as a plain reference, carries the scenario-to-test map and group 3's results, and names the accepted risks (design, Risks). Run `gh pr merge <PR> --auto --squash`.
- [ ] 5.3 Run `agent-process wait_for_pr <PR>` after creation and after every corrective push, at most three rounds

## Scenario → test map

| Scenario | Test |
| --- | --- |
| Chat named in no setting | n/a: chigwell behaviour without an allowlist; live 3.2 |
| Blocked chat read | n/a: chigwell behaviour, upstream `tests/test_chat_blocklist.py::test_resolved_target_is_checked_before_call` at `48f5893`; live 3.3 |
| Service chat in listings and search | n/a: chigwell behaviour, upstream `tests/test_chat_blocklist.py::test_list_chats_hides_blocked_username_for_each_account` at `48f5893`; live 3.4 |
| Unsafe value in the env file | `tests/test_run_guard.py::test_env_cannot_override_safety` |
| Service chat left out of the env file | `tests/test_run_guard.py::test_valid_env_starts_server` |
| Allowlist or token malformed | `tests/test_run_guard.py::test_malformed_setting_refuses_start` |
| Public name malformed | `tests/test_run_guard.py::test_malformed_setting_refuses_start` (existing rows) |
| Phone app through the connector | n/a: wording only, behaviour unchanged since archived `telegram-public-access` live 4.2 |
| Scheduled task through the connector | n/a: wording only, behaviour unchanged since archived `telegram-public-access` live 4.3 |
| Allowlisted chat by its title | n/a: chigwell behaviour; live 3.2 |
| Title that names no chat | n/a: wording only, chigwell behaviour unchanged since archived `chigwell-fork-pin` live 3.2 |
