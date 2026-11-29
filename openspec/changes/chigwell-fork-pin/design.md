## Context

The motivation, and both defects, are in proposal.md (Why).

- `deploy/install.sh` installs `git+https://github.com/chigwell/telegram-mcp@$ref`. The ref is
  the `# ref:` line of `deploy/read-only-tools.txt`, which `tests/test_pin.py` keeps equal to the
  one in `deploy/constraints.txt` (archived `telegram-server-on-box` design D2).
- Archived design D1 of `telegram-server-on-box` uses chigwell unchanged. `docs/scenarios.md`
  Р2 rules out a wrapper of our own over Telethon.
- The fork commit sits directly on the current pin. In the clone, `git log --oneline -1
  8b02c62^` prints `7a64029 Merge pull request #430 from lalalart/feat/channel-stats`.
  `git diff --stat 7a64029 8b02c62` lists only `telegram_mcp/runtime.py`,
  `tests/test_chat_allowlist.py` and `tests/test_get_participants.py`.

## Goals / Non-Goals

**Goals:** "Chat named by its title" on the box now, with no code of our own, and a tracked
way back to upstream.

**Non-Goals:**
- changes to chigwell beyond #432;
- a proxy in front of chigwell;
- any change to the allowlist, the token, the env file or Tailscale.

## Standard approach

- **A dependency fixed in a fork before upstream releases it:** install the fork from its VCS
  URL at a full commit hash, as `install.sh` already does for upstream. The pip docs,
  https://pip.pypa.io/en/stable/topics/vcs-support/, section "Git", say "specifying a full hash
  is preferable to a partial hash".
- **Keeping that commit fetchable:** a tag in the fork (D3).

## Decisions

### D1. Install from the fork, as a temporary exception to the "unchanged" rule

`install.sh` takes `https://github.com/ekolvah-agent/telegram-mcp`. A comment there names
chigwell/telegram-mcp#432 and the way back (D4). The code that runs is still chigwell's, plus
one commit that upstream is reviewing. This repository owns no Telegram code, so Р2 holds, and
D4 time-boxes the exception to the archived D1.

Alternatives:
- **Wait for the merge.** Rejected: the false refusals and the README hint stay for a time
  nobody controls.
- **A proxy that maps titles to ids before chigwell.** Rejected: code of our own over Telegram
  (Р2), a second service to run, and it outlives the upstream fix.
- **The fork's SHA through the upstream URL.** GitHub can serve objects across a fork network,
  but pip does not document this and GitHub does not promise it. The URL would also hide where
  the code comes from.

### D2. Same dependencies and tool list; only the ref lines move

The fix commit changes neither `pyproject.toml` nor any tool (Context). So the README steps
"clean venv without `-c`" and "freeze" do not apply: they are for a commit whose dependency
ranges may have moved. `install.sh` keeps `-c constraints.txt`. One live check confirms the
part that matters for safety: `tools/list` in `read-only` equals `read-only-tools.txt`. On a
difference, the full README process runs in this change.

### D3. A tag in the fork keeps the commit fetchable

Create the tag `news-agent-pin-8b02c62` on `8b02c62` in `ekolvah-agent/telegram-mcp`. This
uses the GitHub refs API, so no clone is needed. On record:
`git ls-remote fork fix/resolve-chat-by-dialog-title` printed
`8b02c62f8a5f199cf0074eb4bbc40bfcf039e479 refs/heads/fix/resolve-chat-by-dialog-title`.

Why a tag is enough, observed rather than inferred:

- pip clones the repository whole: `pip/_internal/vcs/git.py` runs
  `git clone --filter=blob:none <url> <dest>` with no `--single-branch` or `--no-tags`.
- `git clone -h` describes `--no-tags` as "don't clone any tags". So by default a clone
  brings the tags.
- For a full hash, pip fetches only when the commit is missing from the clone. In
  `_should_fetch` (same file), branches and tags "are assumed to be always available locally
  (which is a normal outcome of `git clone` and `git fetch --tags`)".
- So the tagged commit is in the clone, whatever happens to the PR branch. This was read in
  pip 24.3.1 on the workstation; the box runs 25.1.1. Live 3.1 runs while the branch still
  exists, so it cannot prove the tag alone carries the commit. Task 2.1 proves that with a
  clone that excludes the branch.

### D4. Return to upstream

A news-agent issue, opened at delivery, tracks the follow-up change. That change repoints the
URL to `chigwell/telegram-mcp` and moves both refs, through the README process, to whatever
merges upstream. A squash merge gives a new SHA.

### D5. `install.sh` installs exactly the pinned commit, or fails

This closes the second defect (proposal.md, Why). `$src` holds the fork URL at `$ref` and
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

Only the hint goes. The temporary source lives in the `install.sh` comment and the D4 issue,
not in a second copy in the README.

## Risks / Trade-offs

- **[The fork or its tag is deleted, or the bot account is renamed.]** The running venv is not
  affected. A reinstall fails at `pip install`, and `install.sh` exits non-zero. D4 keeps the
  fork's lifetime short.
- **[A title names the wrong chat.]** Only an exact title of exactly one dialog counts, and the
  allowlist still applies to the chat it names. Access cannot widen; the live check covers this
  with a dialog outside the allowlist.

## Migration Plan

**Rollback** is a forward change, never a revert. A revert would restore the old
`install.sh`, which has no forced reinstall. `7a64029` is also 2.0.1, so the box would keep
the fork's code and still print `installed chigwell at 7a64029`. That is the very defect D5
closes.

The rollback change:

- points the URL back to `chigwell/telegram-mcp`;
- sets both `# ref:` lines to `7a64029bb775ba0dfc17dbbd2a40128c5588656d`;
- restores the README hint;
- keeps D5 and `installed_commit.py`.

Running `install.sh` then reinstalls `7a64029`, and the commit check proves it.
