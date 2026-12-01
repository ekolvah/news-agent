## ADDED Requirements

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: Chat allowlist

**Reason**: Every chat of the account is readable by default; the blocklist (*Chat blocklist*)
hides the chats that must stay private.

**Migration**: Move nothing. Chats of the old allowlist stay readable. Put the account's own user
id (Saved Messages) and any other private chat into `TELEGRAM_BLOCKED_CHAT_IDS`.
