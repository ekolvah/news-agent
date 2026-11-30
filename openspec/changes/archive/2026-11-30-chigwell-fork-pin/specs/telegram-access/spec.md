## ADDED Requirements

### Requirement: Chat named by its title

The server SHALL read an allowlisted chat named by its exact dialog title, compared without
regard to case or runs of whitespace. A title that names no chat, or more than one, MUST get an
answer that asks the user which chat is meant, not an allowlist refusal.

#### Scenario: Allowlisted chat by its title

- **WHEN** a client asks for the history of an allowlisted chat by its exact dialog title, as
  written or in another case or spacing, including a title that looks like a username
- **THEN** the answer contains that chat's messages

#### Scenario: Title that names no chat

- **WHEN** a client names a chat by a title that matches no dialog, or several
- **THEN** the answer asks the user which chat is meant and does not report the allowlist

### Requirement: Install follows the pin

An install on the box SHALL leave the server at the pinned commit, or fail with an error.

#### Scenario: Pin moved to a commit of the same version

- **WHEN** the pin moves to another commit whose package version is unchanged, and the install
  runs on the box
- **THEN** the installed server records the new commit, and the install names that commit

#### Scenario: Installed commit differs from the pin

- **WHEN** the install finishes and the installed server records another commit than the pin,
  or no commit at all
- **THEN** the install prints an error naming both and exits non-zero
