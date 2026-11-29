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

### Requirement: Chat allowlist

The server MUST return messages only from chats in the configured allowlist.

#### Scenario: Chat outside the allowlist

- **WHEN** a client asks the server for messages of a chat that is not in the allowlist
- **THEN** the server answers with a refusal naming the allowlist and no messages of that chat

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

The server SHALL start only in read-only mode, over HTTP on the box's loopback address, and
MUST NOT start without a well-formed chat allowlist and bearer token.

#### Scenario: Unsafe value in the env file

- **WHEN** the env file sets the tool set to all, or the host to another address
- **THEN** the server still starts read-only on the loopback address

#### Scenario: Allowlist or token malformed

- **WHEN** the server service starts with an empty or malformed chat allowlist or bearer token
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
