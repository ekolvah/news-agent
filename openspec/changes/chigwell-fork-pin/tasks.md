## 0. Delivery start

- [x] 0.1 Run `agent-process start_change chigwell-fork-pin --planner Claude --implementer Claude` (tracking issue 30); enter the printed worktree with `EnterWorktree`; verify the plan commit exists with `git log -1`

## 1. RED

- [x] 1.1 Write `tests/test_installed_commit.py` (D5), loading `deploy/installed_commit.py` by path as `tests/test_pin.py` reads `deploy/`. Pass the record as text through the reader parameter, with no venv. Tests:
  - `test_the_pinned_commit_passes`: prints `installed chigwell at <commit>`, exits 0;
  - `test_a_different_commit_fails`;
  - `test_a_missing_record_fails`;
  - `test_unreadable_json_fails`;
  - `test_a_record_without_commit_fails`.

  Each failing case exits 1 with an `ERROR:` line naming the pin and what was found.
- [x] 1.2 Run `agent-process check_red tests/test_installed_commit.py`; verify all five fail because the script does not exist. Commit RED with the Group 1 ticks. The title scenarios have no RED here: they are chigwell's behaviour, tested upstream (map below).

## 2. Pin, install script, README

- [ ] 2.1 Create the fork tag (D3) with `gh api repos/ekolvah-agent/telegram-mcp/git/refs -f ref=refs/tags/news-agent-pin-8b02c62 -f sha=8b02c62f8a5f199cf0074eb4bbc40bfcf039e479`, as the bot. Verify that `git ls-remote https://github.com/ekolvah-agent/telegram-mcp refs/tags/news-agent-pin-8b02c62` prints the SHA. Then clone only the tag into the scratchpad with `git clone --single-branch --branch news-agent-pin-8b02c62`, and check that `git cat-file -e 8b02c62f8a5f199cf0074eb4bbc40bfcf039e479` exits 0 there.
- [ ] 2.2 Set both `# ref:` lines to `8b02c62f8a5f199cf0074eb4bbc40bfcf039e479` (D2). Verify `python -m pytest tests/test_pin.py` passes.
- [ ] 2.3 Write `deploy/installed_commit.py` (D5). Verify `python -m pytest tests/test_installed_commit.py` passes.
- [ ] 2.4 Edit `deploy/install.sh` per D1 and D5, including its header comment, which names the source; its last line runs `installed_commit.py`. Verify `bash -n deploy/install.sh` passes.
- [ ] 2.5 Delete the README hint "Чат в вопросе лучше называть по `chat_id`…" (D6). Verify `grep -n "chat_id" README.md` no longer shows it.
- [ ] 2.6 Commit with the Group 2 ticks

## 3. Live verification on the box (no reboot)

Record the results in the PR report, with chat titles anonymized.

- [ ] 3.1 Push `deploy/` and run `install.sh` as the README's "Установка и обновление" says. Verify it exits 0 and its last line, printed by `installed_commit.py`, names `8b02c62f8a5f199cf0074eb4bbc40bfcf039e479` (D5).
- [ ] 3.2 Run one check script over loopback. It lives in the scratchpad, never in the repository, because it holds real titles. It passes the token as archived `telegram-public-access` design D5 says, never printed, and prints one OK or FAIL line per check:
  - `tools/list` names equal the body of `deploy/read-only-tools.txt` (D2). On FAIL, stop and run the full README process "Смена версии chigwell" in this change;
  - `get_history` with `limit` 1 for the allowlisted channel, by its title as written, which looks like a username: messages;
  - the same title in another case and with doubled whitespace: messages;
  - the same title with a space for the underscore, which names no dialog: the ask-the-user answer, not the allowlist refusal;
  - a dialog outside the allowlist, by its title: the allowlist refusal.

## 4. Verify

- [ ] 4.1 Run `/simplify` and commit its edits
- [ ] 4.2 Run `openspec validate --strict --all`; verify it passes
- [ ] 4.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`; verify it passes

## 5. Deliver

- [ ] 5.1 Open the news-agent issue "Return chigwell to upstream after chigwell/telegram-mcp#432" with D4's steps
- [ ] 5.2 Run `agent-process archive_change chigwell-fork-pin`
- [ ] 5.3 Open the PR `fix: chigwell-fork-pin`. Its report:
  - names the tracking issue and 5.1's issue as plain references;
  - carries the scenario-to-test map and group 3's results;
  - carries the exception to the archived design D1 and Р2 (D1).

  Run `gh pr merge <PR> --auto --squash`.
- [ ] 5.4 Run `agent-process wait_for_pr <PR>` after creation and after every corrective push, at most three rounds

## Scenario → test map

| Scenario | Test |
| --- | --- |
| Allowlisted chat by its title | n/a: chigwell behaviour, upstream `tests/test_chat_allowlist.py::test_validate_id_resolves_an_allowlisted_chat_by_its_title` at `8b02c62`; live 3.2 (as written; other case and spacing) |
| Title that names no chat | n/a: chigwell behaviour, upstream `tests/test_chat_allowlist.py::test_validate_id_asks_the_user_when_a_title_is_ambiguous` and `::test_validate_id_asks_the_user_about_an_unidentified_reference` at `8b02c62`; live 3.2 (space for the underscore) |
| Pin moved to a commit of the same version | `tests/test_installed_commit.py::test_the_pinned_commit_passes`; pip's reinstall itself is live 3.1 |
| Installed commit differs from the pin | `tests/test_installed_commit.py::test_a_different_commit_fails`, `::test_a_missing_record_fails`, `::test_unreadable_json_fails`, `::test_a_record_without_commit_fails` |
