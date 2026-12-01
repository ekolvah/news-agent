## Context

`deploy/sv/telegram-mcp/run` sources the box's env file, forces the safety settings and refuses
to start unless `TELEGRAM_ALLOWED_CHAT_IDS` matches `^-?[0-9]+(,-?[0-9]+)*$` (design D5 of the
archived `telegram-server-on-box`). chigwell at the pin `48f5893` reads both its chat lists with
one parser that turns malformed values into "no list" (proposal, Why). Its blocklist is applied
inside chigwell's tools, so the run script only has to hand it a well-formed value.

## Standard approach

- chigwell README at the pin, section "Global chat blocklist":
  https://github.com/chigwell/telegram-mcp/blob/48f58933363bb77d900430c575d2af17ca88defa/README.md
  — `TELEGRAM_BLOCKED_CHAT_IDS`; what the pinned code does with it is observed in proposal, Why.
- Telegram login codes: https://core.telegram.org/api/auth — the code type `auth.sentCodeTypeApp`
  is "sent as a Telegram service notification to all other logged-in sessions".
  https://core.telegram.org/constructor/updateServiceNotification: such a notification "must also
  be stored locally as part of the message history with the user id 777000 (Telegram
  Notifications)". Live task 3.4 checks it on the account (D3).

## Goals / Non-Goals

**Goals:** every chat readable without editing the box; login codes and Saved Messages never
returned; a malformed blocklist stops the server.

**Non-Goals:** a chigwell change or pin move; hiding chats other than those the person lists;
the "Verification Codes" chat of other services (the person may add it to the blocklist).

## Decisions

### D1. Use chigwell's own blocklist

Rejected: a filtering proxy in front of chigwell, and a generated allowlist (all dialogs minus a
blocklist, refreshed on a timer). Both are own code for what the pinned server does, and the
second leaves new channels unreadable until the next refresh. chigwell checks the blocklist
after it resolves the target, and in listings and `search_global` (proposal, Why), which a
proxy would have to redo per tool.

### D2. The run script always unsets the allowlist

`run` adds `TELEGRAM_ALLOWED_CHAT_IDS` to the variables it unsets, like `MCP_ALLOWED_ORIGINS`.
Keeping an optional allowlist was rejected: a second mode to test and document that the person
does not want. Dropped guard: the allowlist format check. What stops proving: "only listed chats
are readable" — dropped on purpose (issue #35). A stale allowlist line in the env file has no
effect, which `test_env_cannot_override_safety` asserts.

Also stops holding: a chat named by a title that looks like a username (`Dev_News`). Observed
in `telegram_mcp/runtime.py` at `48f5893`: `validate_id` returns a handle-like value unchanged,
and its fallback to `match_dialog_title` sits only under `elif is_chat_allowlist_enabled() and
not is_chat_allowed(item)`; without the allowlist the value is looked up as a username. The
person chose to narrow *Chat named by its title* here and fix chigwell in issue #36; until
then the agent names such a chat by its id from `list_chats`.

### D3. Blocklist guard, service chat forced

`run` refuses to start with `ERROR: TELEGRAM_BLOCKED_CHAT_IDS must be a comma-separated list of
numeric chat ids` unless the value matches the regex the allowlist used, then exports
`TELEGRAM_BLOCKED_CHAT_IDS="777000,<value>"`. A duplicate `777000` is harmless: chigwell parses
the list into a set. Numeric only, as before: usernames change hands, ids do not.

The env file must name at least one chat so the person cannot forget Saved Messages by leaving
the line empty; the script cannot tell whether the id is the account's own. Failure modes and
their catchers:

| Failure | Catcher |
| --- | --- |
| Empty or malformed value | `run` refuses; `tests/test_run_guard.py::test_malformed_setting_refuses_start` |
| `777000` missing from the env file | `run` adds it; `test_valid_env_starts_server` |
| Wrong own user id | live task 3.3: `get_history` of `me` must answer with the blocklist refusal |
| `777000` is not the service chat | live task 3.4: `list_chats` must not list a chat titled "Telegram" |
| A later pin drops the blocklist | the README process «Смена версии chigwell» gains a last step, after the install on the box (only `run` adds `777000`): through the connector, `get_history` of `me` and of `777000` must answer with the refusal naming `TELEGRAM_BLOCKED_CHAT_IDS`; otherwise revert the pin PR and install again |

`777000` is named once, in `run`; a second service sender found later is one more id there.

### D4. The own user id stays on the box

The template carries the placeholder `<own user id>`; the value is written only into
`/etc/telegram-mcp/telegram-mcp.env`, like the other personal settings. The README names how to
find it: the connector's `get_me`.

## Risks / Trade-offs

- [A leaked token now reads every chat outside the blocklist, not only listed channels] →
  accepted by the person (issue #35); the bearer token stays the gate, login codes stay hidden.
  Enabling Telegram two-step verification would also stop a sign-in with a code; out of scope.
- [Messages from anyone who writes to me now reach Claude's context, including text aimed at
  the agent] → accepted; the tools stay read-only, and a scheduled task keeps the connector as
  its only connector (`telegram-public-access` D5).
- [Saved Messages rests on a per-box id the script cannot check] → rejected: resolving the own id
  in `run` (a Telegram call at every start) or in chigwell (a chigwell change, Non-Goals). One
  box, one account; live task 3.3 and the README check catch a wrong id.
- [The unmerged `telegram-probe` change matches the allowlist refusal text] → it must target a
  blocked chat and match `TELEGRAM_BLOCKED_CHAT_IDS` when it lands.

## Migration Plan

1. Before the install, on the box: add `TELEGRAM_BLOCKED_CHAT_IDS='<own user id>'` to the env
   file. The old `run` passes it to chigwell along with the allowlist, so nothing changes yet.
2. Install `deploy/` from the change's branch, before the merge (README, «Установка и
   обновление»); `install.sh` restarts the service. The new `run` drops the allowlist.
3. Live tasks 3.2–3.4. After the merge, install from `main` again.

Rollback: install `deploy/` from `main` (before the merge) or revert the PR and install again.
The allowlist line may stay in the env file until then; the new `run` ignores it.

## Spec note

OpenSpec cannot drop or rename a scenario of a MODIFIED requirement (`openspec validate`:
"omits scenario(s) the current spec still has"). The scenarios "Allowlist or token malformed"
and "Allowlisted chat by its title" keep their names; their bodies now speak of the blocklist.
