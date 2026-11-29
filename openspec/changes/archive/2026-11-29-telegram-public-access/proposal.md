## Why

chigwell runs on the box on `127.0.0.1:8765` with a bearer token (`telegram-server-on-box`),
but Claude cannot reach it: nothing forwards a public port to the box. The router answers neither UPnP nor
NAT-PMP. Its web interface can forward a port, but a forward would also need a dynamic-DNS
name, and a certificate and TLS terminator on the box (design.md, Context and D2). Claude connects to a custom connector from Anthropic's cloud
(`160.79.104.0/21`), so the server needs one stable public HTTPS address. It also needs an
authentication that a custom connector can send. This is the third of three changes. It
also takes over the tunnel half of #11, the tunnel's runit service. The
platform observations each decision rests on are recorded in design.md beside that decision.

## What Changes

- Run `tailscaled` in the box's chroot under runit and publish chigwell through Tailscale
  Funnel at `https://<node>.<tailnet>.ts.net/mcp`. TLS ends on the box.
- The `run` script reads an optional public host name, `TELEGRAM_MCP_PUBLIC_HOST`.
  - It forces chigwell's Host allowlist to the loopback names plus that name.
  - It unsets the Origin allowlist.
  - The env file cannot override either setting.
  - A malformed name refuses the start.
- Add the custom connector in claude.ai with "Без входа" and the static request header
  `Authorization: Bearer <token>`. Use it from the Claude phone app and from one Claude Code
  scheduled task.
- The agent does the one-time setup of Tailscale, the connector and the scheduled task, over
  adb and in a browser it drives. The person signs in, pastes the token into the connector,
  and says yes in chat before each account change.
- `README.md` gets the Tailscale setup, the connector setup, token rotation and rollback.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `telegram-access`:
  - Adds the requirement *Public HTTPS endpoint*.
  - Amends *Safe start* with the Host allowlist and the malformed public name.
  - *Authenticated endpoint* and *Autostart and restart* still hold as written. chigwell
    listens on loopback only, and `tailscaled` is one more service of the deployment.

## Impact

Added:

- `deploy/sv/tailscaled/run`, `deploy/sv/tailscaled/log/run` — runit service for
  `tailscaled` in userspace-networking mode, and its `svlogd` logger.

Edited:

- `deploy/sv/telegram-mcp/run` — validates the optional `TELEGRAM_MCP_PUBLIC_HOST`, forces
  `MCP_ALLOWED_HOSTS` and unsets `MCP_ALLOWED_ORIGINS`.
- `deploy/telegram-mcp.env.template` — `TELEGRAM_MCP_PUBLIC_HOST`, and the forced settings
  named in its header.
- `deploy/install.sh` — adds Tailscale's signed apt repository, installs the pinned
  `tailscale` package, and installs and links both services in one loop.
- `tests/test_run_guard.py` — tests for the public host and the forced allowlists.
- `README.md` — tunnel, connector, token rotation and rollback.

Systems:

- The Ugoos AM6 chroot gets Tailscale's apt repository, the `tailscale` package with
  `iptables`, `/var/lib/tailscale/` and `/etc/service/tailscaled`.
- The Tailscale account gets a tailnet with MagicDNS, and approving Funnel adds HTTPS
  certificates and the `funnel` node attribute. The box's node key expiry is disabled.
- claude.ai gets one custom connector, and one Claude Code scheduled task uses it.

New dependency: the Tailscale client, the `tailscale` package pinned at 1.104.7, from
Tailscale's signed apt repository for Debian trixie.

## Standard approach

- Claude custom connectors, adding one: https://claude.com/docs/connectors/custom/add-unlisted.md
- Connector authentication and the network reference:
  https://claude.com/docs/connectors/building/authentication.md
- MCP Tunnels (Enterprise only, rejected):
  https://support.claude.com/en/articles/14290952-mcp-tunnels
- Claude Code routines and their connectors: https://code.claude.com/docs/en/routines
- Tailscale Funnel: https://tailscale.com/kb/1223/funnel ; CLI:
  https://tailscale.com/docs/reference/tailscale-cli/funnel
- Userspace networking: https://tailscale.com/kb/1112/userspace-networking
- Tailscale's apt repository for Debian trixie: https://pkgs.tailscale.com/stable/#debian-trixie
- Key expiry: https://tailscale.com/kb/1028/key-expiry
- MCP transport security (Host and Origin checks), python-sdk v1.30.0:
  https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/src/mcp/server/transport_security.py
