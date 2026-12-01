## Why

The server reads only chats in `TELEGRAM_ALLOWED_CHAT_IDS`. Every new channel I subscribe to is
invisible to Claude until I reach the box over adb and edit the env file (README, «Эксплуатация
chigwell»; #34). Tracking issue #35: by default Claude should read every chat of the account,
except a blocklist.

Two chats must stay hidden even then, because the endpoint is public and one bearer token opens
it:

- Telegram's service chat `777000`, which receives the login codes. A leaked token plus a read of
  this chat lets an attacker sign in to the account.
- Saved Messages (the account's own user id), where I keep private notes.

Observed, not inferred: the pinned chigwell commit `48f58933363bb77d900430c575d2af17ca88defa`
already implements `TELEGRAM_BLOCKED_CHAT_IDS`. Its `telegram_mcp/runtime.py` has
`get_blocked_chat_ids`, `is_chat_blocked`, and `is_chat_allowed`, which returns False for a
blocked chat before it checks the allowlist. Its tools filter blocked chats out of `get_chats`,
`list_chats`, contacts, events, folders and `search_global` (`tools/messages.py`, the
`is_chat_allowed(chat_id, chat)` check in `search_global`). Its README, section "Global chat
blocklist": "Messages from blocked chats are filtered from results and events". Upstream
`tests/test_chat_blocklist.py` at that commit tests these paths, for example
`test_list_chats_hides_blocked_username_for_each_account` and
`test_resolved_target_is_checked_before_call`. So no chigwell change and no pin move is needed.

Also observed: `TELEGRAM_BLOCKED_CHAT_IDS` is parsed by the same `_parse_allowed_chat_ids` as the
allowlist (`runtime.py`, `get_blocked_chat_ids` returns `... or set()`), which reads values such
as `" "`, `,`, `@` as empty (design D5 of `telegram-server-on-box`). An empty or malformed
blocklist therefore turns the blocklist off silently, and the run script must refuse it.

## What Changes

- **BREAKING** `deploy/sv/telegram-mcp/run` always unsets `TELEGRAM_ALLOWED_CHAT_IDS`: the server
  serves every chat of the account except the blocklist. An allowlist in the env file has no
  effect.
- `run` refuses to start, with ERROR naming `TELEGRAM_BLOCKED_CHAT_IDS`, unless the env file sets
  it to a comma-separated list of numeric chat ids.
- `run` adds `777000` to the blocklist itself, so the env file cannot drop it.
- The env template, README and `docs/scenarios.md` describe the blocklist instead of the
  allowlist; the box's env file gets the account's own user id in the blocklist.

## Capabilities

### New Capabilities

none

### Modified Capabilities

- `telegram-access`: *Chat allowlist* is replaced by *Chat blocklist* (every chat readable except
  blocked ones, login codes never returned). *Safe start* requires a well-formed blocklist
  instead of an allowlist and forces the service chat into it. *Public HTTPS endpoint* and *Chat
  named by its title* drop the word "allowlisted"; the latter no longer covers a title that looks
  like a username (design D2, issue #36).

## Impact

- Edited: `deploy/sv/telegram-mcp/run`, `deploy/telegram-mcp.env.template`,
  `tests/test_run_guard.py`, `README.md`, `docs/scenarios.md`.
- Spec delta: `openspec/specs/telegram-access/spec.md` via
  `openspec/changes/telegram-blocklist/specs/telegram-access/spec.md`.
- Added, removed: none. No dependency, no pin change.
- On the box: the blocklist line with the own user id goes into
  `/etc/telegram-mcp/telegram-mcp.env` before the install (design, Migration Plan).
- The unmerged `telegram-probe` change (worktree `repo-action-plan-7071f9`); design, Risks.
