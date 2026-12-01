# telegram-access Specification

## Purpose
Gives Claude, in the phone app and in Claude Code routines, read-only access to my Telegram
channels, groups and chats through a pinned chigwell/telegram-mcp server on the Ugoos AM6 box,
and makes any loss of that access visible.

## Requirements

### Requirement: Read-only tool set

The server SHALL expose only tools named in the reviewed read-only list of the pinned server
version, and MUST refuse a call to any other tool.

#### Scenario: Write tool called by name

- **WHEN** a client calls a write tool that is not listed, for example `send_message`
- **THEN** the server refuses the call and nothing is sent

### Requirement: Authenticated endpoint

The server SHALL answer MCP requests only when they carry the configured bearer token, and MUST
listen only on the box's loopback address.

#### Scenario: Request without a valid token

- **WHEN** a request reaches the server without the bearer token or with a wrong one
- **THEN** it is rejected with HTTP 401 and no tool is run

#### Scenario: Server port from the LAN

- **WHEN** a host on the LAN connects to the box's address on the server's port
- **THEN** the connection is refused

### Requirement: Pinned server version

The repository SHALL pin the server to one commit SHA, shared by the reviewed tool list and the
captured dependency versions.

#### Scenario: Pin out of step

- **WHEN** the tool list or the dependency versions carry a ref that is not a 40-character
  commit SHA, or the two refs differ
- **THEN** the repository's test fails

### Requirement: Safe start

The server SHALL start only in read-only mode, over HTTP on the box's loopback address. It SHALL
accept only the loopback Host names, plus the public name when one is configured. It SHALL start
without a chat allowlist, and with the service chat `777000` in the blocklist, whatever the env
file sets. It MUST NOT start without a well-formed chat blocklist and bearer token, and MUST NOT
start with a malformed public name.

#### Scenario: Unsafe value in the env file

- **WHEN** the env file sets the tool set to all, the host to another address, the Host
  allowlist, or a chat allowlist
- **THEN** the server still starts read-only on the loopback address without a chat allowlist,
  and accepts only the loopback Host names plus the configured public name

#### Scenario: Service chat left out of the env file

- **WHEN** the env file's blocklist does not name the service chat
- **THEN** the server starts with the service chat and every chat the env file names in the
  blocklist

#### Scenario: Allowlist or token malformed

- **WHEN** the server service starts with an empty or malformed chat blocklist or bearer token
- **THEN** it logs ERROR naming the setting and the server is not started

#### Scenario: Public name malformed

- **WHEN** the public name is set but is not a lowercase DNS name of two or more labels, for
  example it carries a scheme, a port, a wildcard, a comma or a space
- **THEN** it logs ERROR naming the setting and the server is not started

### Requirement: Autostart and restart

Every service of the deployment SHALL start after a box reboot and restart after a crash
without manual steps.

#### Scenario: Box power-on

- **WHEN** the box powers on
- **THEN** within 15 minutes every service of the deployment is running

#### Scenario: Server crash

- **WHEN** the server process is killed
- **THEN** it is running again within one minute

### Requirement: Secrets stay out of the repository

The Telegram session, the API credentials and the bearer token SHALL exist only on the box and
in the claude.ai connector settings; committed files SHALL carry placeholders only.

#### Scenario: Secret committed

- **WHEN** a change adds a file containing a value of one of these kinds
- **THEN** the repository's quality check fails on its secret scan

### Requirement: Public HTTPS endpoint

The server SHALL be reachable by Claude over HTTPS at one stable public address, through an
outbound tunnel from the box. The bearer token SHALL be checked there exactly as on the loopback
address.

#### Scenario: Phone app through the connector

- **WHEN** I ask the Claude phone app for the latest messages of a chat outside the blocklist
- **THEN** the answer is built from a chigwell tool call through the custom connector and
  contains those messages

#### Scenario: Scheduled task through the connector

- **WHEN** a Claude Code scheduled task with the connector runs a read of a chat outside the
  blocklist
- **THEN** the run's transcript shows the tool call answered with that chat's messages

### Requirement: Chat named by its title

The server SHALL read a chat outside the blocklist named by its exact dialog title, compared
without regard to case or runs of whitespace, unless the title looks like a username. A title
that does not look like a username and names no chat, or more than one, MUST get an answer that
asks the user which chat is meant, not an access refusal.

#### Scenario: Allowlisted chat by its title

- **WHEN** a client asks for the history of a chat outside the blocklist by its exact dialog
  title that does not look like a username, as written or in another case or spacing
- **THEN** the answer contains that chat's messages

#### Scenario: Title that names no chat

- **WHEN** a client names a chat by a title that does not look like a username and matches no
  dialog, or several
- **THEN** the answer asks the user which chat is meant and does not report an access refusal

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

### Requirement: Chat blocklist

The server SHALL return messages of every chat of the account except chats in the configured
blocklist. It MUST NOT return a message of a blocked chat, or list a blocked chat, in any tool
answer. The blocklist MUST always contain Telegram's service chat `777000`.

#### Scenario: Chat named in no setting

- **WHEN** a client asks the server for messages of a chat the account has joined and that no
  setting names
- **THEN** the answer contains that chat's messages

#### Scenario: Blocked chat read

- **WHEN** a client asks the server for messages of a blocked chat, by its id or, for Saved
  Messages, as `me`
- **THEN** the server answers with a refusal naming the blocklist and no messages of that chat

#### Scenario: Service chat in listings and search

- **WHEN** a client lists the account's chats, or searches all chats for text of a message in
  the service chat
- **THEN** the answer neither lists the service chat nor contains its messages
