## Context

The motivation, and both defects, are in proposal.md (Why).

- `deploy/install.sh` installs `git+https://github.com/chigwell/telegram-mcp@$ref`. The ref is
  the `# ref:` line of `deploy/read-only-tools.txt`, which `tests/test_pin.py` keeps equal to the
  one in `deploy/constraints.txt` (archived `telegram-server-on-box` design D2).
- Archived design D1 of `telegram-server-on-box` uses chigwell unchanged. `docs/scenarios.md`
  Р2 rules out a wrapper of our own over Telethon.
- The new pin sits directly on the current one. `git log -1 --format=%P 48f5893` prints
  `7a64029… 8b02c62…`, and `git diff 8b02c62 48f5893` is empty. `git diff --stat 7a64029
  8b02c62` lists only `telegram_mcp/runtime.py`, `tests/test_chat_allowlist.py` and
  `tests/test_get_participants.py`.

## Goals / Non-Goals

**Goals:** "Chat named by its title" on the box now, with no code of our own, and a tracked
pin of the one case #432 misses (D4).

**Non-Goals:**
- changes to chigwell beyond #432 and #437;
- a proxy in front of chigwell;
- any change to the allowlist, the token, the env file or Tailscale.

## Standard approach

- **A dependency fixed upstream before a release:** install it from its VCS URL at a full
  commit hash, as `install.sh` already does. The pip docs,
  https://pip.pypa.io/en/stable/topics/vcs-support/, section "Git", say "specifying a full hash
  is preferable to a partial hash".

## Decisions

### D1. Pin the upstream merge of #432

Both `# ref:` lines move to `48f58933363bb77d900430c575d2af17ca88defa`, and `install.sh` keeps
`https://github.com/chigwell/telegram-mcp`. Chigwell runs unchanged (archived D1, Р2).

Alternatives:
- **The fork at `8b02c62`.** The first plan, made while #432 awaited review. Rejected once #432
  merged: the same tree, but an exception to the archived D1 and a fork to keep alive.
- **The head of upstream main.** Rejected: it adds #422 and #435, so D2 no longer holds and the
  full README process "Смена версии chigwell" would run for changes this one does not need.
- **Wait for #437.** Rejected: every other title case works now, and the remaining case fails
  visibly (D4).
- **A proxy that maps titles to ids before chigwell.** Rejected: code of our own over Telegram
  (Р2), a second service to run, and it outlives the upstream fix.

### D2. Same dependencies and tool list; only the ref lines move

The fix commit changes neither `pyproject.toml` nor any tool (Context). So the README steps
"clean venv without `-c`" and "freeze" do not apply: they are for a commit whose dependency
ranges may have moved. `install.sh` keeps `-c constraints.txt`. One live check confirms the
part that matters for safety: `tools/list` in `read-only` equals `read-only-tools.txt`. On a
difference, the full README process runs in this change.

### D3. Withdrawn: the fork tag

The first plan kept `8b02c62` fetchable with the fork tag `news-agent-pin-8b02c62` (task 2.1).
D1 no longer installs from the fork, so the tag serves no install. It stays until the person
decides to delete it.

### D4. The remaining case: chigwell/telegram-mcp#437

#437 adds `UsernameInvalidError` to the errors the title fallback catches, with an upstream
test that raises it from `resolve_entity`. A news-agent issue, opened at delivery, tracks the
follow-up change: it moves both refs to the merge of #437 through the README process, since
upstream main has moved past `48f5893`. Until then the case answers with a visible tool error,
not a false allowlist refusal, and live 3.2 records it as not met.

### D5. `install.sh` installs exactly the pinned commit, or fails

This closes the second defect (proposal.md, Why). `$src` holds the upstream URL at `$ref` and
feeds both calls:

1. The existing `"$venv/bin/pip" install --extra-index-url … -c constraints.txt "$src"`, for
   the dependencies.
2. `"$venv/bin/pip" install --no-deps --force-reinstall "$src"`. It rebuilds only chigwell,
   which is pure Python, so a pin move takes effect even at an equal version. `pip install
   --help` (pip 24.3.1) says `--force-reinstall` will "Reinstall all packages even if they
   are already up-to-date", and `--no-deps` "Don't install package dependencies". Together
   they reinstall only the named requirement.
3. The final line no longer echoes `$ref`. It runs
   `"$venv/bin/python" "$here/installed_commit.py" "$ref"`.

`deploy/installed_commit.py` is the new script. It closes the second defect (proposal.md,
Why): `install.sh` printed a ref it never checked.

- It reads the record of the installed `telegram-mcp` through
  `importlib.metadata.distribution(...).read_text("direct_url.json")`. That file is the
  standard record of a VCS install: PEP 610,
  https://packaging.python.org/en/latest/specifications/direct-url/. The venv's
  site-packages path is not hard-coded.
- It compares `vcs_info.commit_id` with `$ref`. On a match it prints
  `installed chigwell at <commit>`.
- Otherwise it prints an `ERROR:` line naming both and exits 1. That covers a different
  commit, a missing file, unreadable JSON and a missing `commit_id`. A chigwell that is not
  installed at all (`importlib.metadata.PackageNotFoundError`) counts as a missing file and
  prints that `ERROR:` line, never a traceback. So no later pin move
  can claim a commit it did not install (§III, §IV).
- The standard for this job is `pip inspect`, which prints the same record as JSON. It
  would still need a parser for a 45-package report, so reading the one distribution is
  smaller.
- The comparison is a pure function with unit tests (tasks group 1). The script takes the
  record reader as a parameter, so tests pass text and need no venv (§II).

Alternatives:
- **`--force-reinstall` on the first call.** Rejected: it reinstalls all 45 constrained
  packages on every run.
- **Force-reinstall first, then install the dependencies by name `telegram-mcp`.** Rejected:
  it saves one clone and build, but it puts the name in front of PyPI, where `telegram-mcp` is
  another project (archived design D2).
- **`pip uninstall` before the install.** Rejected: a failed build then leaves the venv without
  chigwell, whereas a forced reinstall keeps the old copy.

### D6. README

Only the hint goes. The remaining case is tracked by the D4 issue, not in the README.

## Risks / Trade-offs

- **[A handle-like title that Telegram rejects as an invalid username.]** It still fails with
  a raw tool error until #437 merges and is pinned (D4). The error is visible and names no
  wrong chat.
- **[A title names the wrong chat.]** Only an exact title of exactly one dialog counts, and the
  allowlist still applies to the chat it names. Access cannot widen; the live check covers this
  with a dialog outside the allowlist.

## Migration Plan

**Rollback** is a forward change, never a revert. A revert would restore the old
`install.sh`, which has no forced reinstall. `7a64029` is also 2.0.1, so the box would keep
the new code and still print `installed chigwell at 7a64029`. That is the very defect D5
closes.

The rollback change:

- sets both `# ref:` lines to `7a64029bb775ba0dfc17dbbd2a40128c5588656d`;
- restores the README hint;
- keeps D5 and `installed_commit.py`.

Running `install.sh` then reinstalls `7a64029`, and the commit check proves it.
