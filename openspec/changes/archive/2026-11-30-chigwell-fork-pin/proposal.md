## Why

When a chat is named by its title, chigwell does not find it: chigwell/telegram-mcp#431.

**Reproduction**, observed on the box on 2026-11-29: `tools/call get_history` to
`http://127.0.0.1:8765/mcp` for one allowlisted channel, by each of its references.

| `chat_id` | Answer |
| --- | --- |
| title with an underscore (`"Some_Title"`) | `restricted by privacy policy (TELEGRAM_ALLOWED_CHAT_IDS)` |
| title with a space (`"Some Title"`) | `unknown_contact`, an instruction to call `set_contact_alias` |
| username or marked id | messages |

The first answer is wrong, because the chat is in the allowlist. The second is a dead end in
`read-only` mode, which hides `set_contact_alias`. The README works around it with a hint
about `chat_id`.

**Root cause**, in `telegram_mcp/runtime.py` `validate_id` of the pinned commit `7a64029`:

- A string reference is taken only as a saved alias or as a handle. Dialog titles are never
  looked up.
- When a handle-like string does not resolve, the error is swallowed (`except Exception:
  pass`). The allowlist check then denies a chat that was never identified.

**A second defect, found while planning the reinstall:** `deploy/install.sh` cannot move the
pin between two commits that carry the same version. Observed on the box:

- the venv has pip 25.1.1;
- its `pip/_internal/resolution/resolvelib/resolver.py:139` reinstalls an installed
  distribution only when `installed_dist.version != candidate.version`, or when it is
  editable or a local file;
- `pip show telegram-mcp` prints `Version: 2.0.1`, and `direct_url.json` records
  `"commit_id": "7a64029bb775ba0dfc17dbbd2a40128c5588656d"`.

`8b02c62` leaves `pyproject.toml` unchanged, so it is 2.0.1 too. `install.sh` would keep the
old code and still print `installed chigwell at <new ref>`.

**The fix** is chigwell/telegram-mcp#432. Upstream merged it on 2026-11-29 as the merge
commit `48f58933363bb77d900430c575d2af17ca88defa`, whose parents are `7a64029` and the PR head
`8b02c62`. `git diff 8b02c62 48f5893` is empty. This change installs that upstream commit.

**One case remains**, found by live check 3.2 at `8b02c62`: an allowlisted title that looks
like a username, and that Telegram rejects as an invalid username, still ends in a raw tool
error (`Nobody is using this username or the username is unacceptable`). Telegram answers
`USERNAME_INVALID` there, Telethon converts only `USERNAME_NOT_OCCUPIED` to `ValueError`, and
the title fallback in `validate_id` catches neither `UsernameInvalidError` nor anything that
holds it. The fix is chigwell/telegram-mcp#437, awaiting the maintainer (design D4).

## What Changes

- The pin moves to `48f5893`, the upstream merge of #432, and stays a full commit SHA.
  `deploy/install.sh` keeps the source `chigwell/telegram-mcp`.
- `deploy/install.sh` always reinstalls chigwell itself from the pinned ref, so a pin change
  takes effect even when the version is the same. Its last line runs a new, unit-tested
  script, `deploy/installed_commit.py`. The script checks the installed commit against the
  pin and exits non-zero on a mismatch, instead of echoing the ref.
- The `# ref:` lines of `deploy/constraints.txt` and `deploy/read-only-tools.txt` move to that
  SHA. The captured dependencies and the reviewed tool list stay, because the fix commit changes
  neither; the box confirms both (design D2).
- The README drops the hint "Чат в вопросе лучше называть по `chat_id`…".
- The box is reinstalled from the new pin, and the reproduction is run again.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-access`, two new requirements:
  - "Chat named by its title": an allowlisted chat named by its exact dialog title is read. A
    title that names no chat, or several, gets an ask-the-user answer, not an allowlist
    refusal.
  - "Install follows the pin": an install leaves the server at the pinned commit, or fails
    with an error.

## Impact

- **Edited:**
  - `deploy/install.sh` (its header comment, the reinstall of chigwell, and the call of the
    commit check)
  - `deploy/constraints.txt` (the `# ref:` line)
  - `deploy/read-only-tools.txt` (the `# ref:` line)
  - `README.md` (the hint in the connector paragraph)
- **Added:**
  - `deploy/installed_commit.py` (the commit check)
  - `tests/test_installed_commit.py`
  - `openspec/changes/chigwell-fork-pin/` (this change)
  - the delta `specs/telegram-access/spec.md`
- **Removed:** none.
- **Outside the repository:**
  - chigwell/telegram-mcp#437, opened from the bot's fork;
  - a follow-up issue in this repository that pins the merge of #437;
  - the reinstall on the box. The env file, the token, the allowlist and Tailscale are not
    touched.
- **Ordering:** the change edits `README.md` and `deploy/install.sh` lines that PR #29
  (`telegram-public-access`) adds or changes. It starts from `origin/main` after #29 merges.
