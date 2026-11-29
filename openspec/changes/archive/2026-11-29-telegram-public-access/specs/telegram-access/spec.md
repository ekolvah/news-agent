## ADDED Requirements

### Requirement: Public HTTPS endpoint

The server SHALL be reachable by Claude over HTTPS at one stable public address, through an
outbound tunnel from the box. The bearer token SHALL be checked there exactly as on the loopback
address.

#### Scenario: Phone app through the connector

- **WHEN** I ask the Claude phone app for the latest messages of an allowlisted chat
- **THEN** the answer is built from a chigwell tool call through the custom connector and
  contains those messages

#### Scenario: Scheduled task through the connector

- **WHEN** a Claude Code scheduled task with the connector runs a read of an allowlisted chat
- **THEN** the run's transcript shows the tool call answered with that chat's messages

## MODIFIED Requirements

### Requirement: Safe start

The server SHALL start only in read-only mode, over HTTP on the box's loopback address. It SHALL
accept only the loopback Host names, plus the public name when one is configured. It MUST NOT
start without a well-formed chat allowlist and bearer token, and MUST NOT start with a malformed
public name.

#### Scenario: Unsafe value in the env file

- **WHEN** the env file sets the tool set to all, the host to another address, or the Host
  allowlist
- **THEN** the server still starts read-only on the loopback address, and accepts only the
  loopback Host names plus the configured public name

#### Scenario: Allowlist or token malformed

- **WHEN** the server service starts with an empty or malformed chat allowlist or bearer token
- **THEN** it logs ERROR naming the setting and the server is not started

#### Scenario: Public name malformed

- **WHEN** the public name is set but is not a lowercase DNS name of two or more labels, for
  example it carries a scheme, a port, a wildcard, a comma or a space
- **THEN** it logs ERROR naming the setting and the server is not started
