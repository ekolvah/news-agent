## Context

The box layout, the run-guard pattern and the runit and svlogd conventions are described in
`archive/2026-11-29-telegram-server-on-box/design.md`: see its Context and decisions D3, D4
and D5. That archive's claim that the router cannot forward ports is corrected below.

Claude reaches a custom connector from Anthropic's cloud, not from my phone. The
authentication page says "Anthropic's outbound traffic to your server originates from
`160.79.104.0/21`" (https://claude.com/docs/connectors/building/authentication.md, "Network
reference"). The server therefore needs a public HTTPS address. D2 weighs a tunnel against a port
forward.

The router has no protocol through which the agent could open a port. Two observations,
both from this PC on 2026-11-29. An SSDP `M-SEARCH` for `ssdp:all` got no answer from the
router at `192.168.10.254`; the only replies came from `192.168.10.16`, a Samsung TV. A
NAT-PMP request to `192.168.10.254:5351` got no reply within 3 seconds.

Its web interface can forward a port, which corrects the archived design of
`telegram-server-on-box` ("the router cannot forward single ports"). Observed the same day,
after I signed in, read only and nothing saved. Forward Rules → IPv4 Port Mapping → New, type
"User-defined", then "Add" shows the fields `PortMappingProtocolId_1` (TCP, UDP, TCP/UDP),
`ExternalStartPortId_1`, `ExternalEndPortId_1`, `InnerStartPortId_1` and `InnerEndPortId_1`. It
also shows "External Source IP Address". The mapping list is empty. The WAN is
`1_INTERNET_R_VID_42`, a PPP connection. D2 weighs forwarding against the tunnel.

Two facts about my setup also shape the design. I have no domain whose DNS Cloudflare serves
("у меня все на github", in planning). The account is claude.ai Pro.

## Goals / Non-Goals

**Goals:** the *Public HTTPS endpoint* requirement and the amended *Safe start* requirement.
No code of our own sits in the request path, and chigwell's own token check is the only gate.

**Non-Goals:**

- OAuth.
- An Anthropic-IP filter.
- The continuous probe and alerting, which belong to `telegram-probe` (#13).
- Write tools.
- Other services behind the tunnel.

## Decisions

### D1. Authentication: chigwell's bearer token as a static connector header

The connector is added with authentication set to "Без входа" and the request header
`Authorization` set to `Bearer <token>`, over Streamable HTTP. No proxy runs in front of
chigwell.

Observed:

- Step 2 of claude.ai's "Добавить пользовательский коннектор" dialog, on my Pro account on
  2026-11-29, offers "Без входа" for servers "которые используют ключ API вместо OAuth". The
  same step offers "Заголовки запроса" ("Можно добавить до четырех").
- https://claude.com/docs/connectors/custom/add-unlisted.md: "You can't change authentication
  settings after you add a connector. That covers OAuth credentials and request headers." The
  header value is sent exactly as entered, so it includes `Bearer `.
- chigwell answers 401 to a missing or a wrong token (archive D3, live 5.2).

Alternatives:

- OAuth through Cloudflare Access needs a Cloudflare domain and a JWT-checking proxy.
- A secret URL path would show up in logs, and chigwell cannot check it.
- MCP Tunnels are Enterprise only (https://support.claude.com/en/articles/14290952-mcp-tunnels).

### D2. Tunnel: Tailscale Funnel from the chroot

The tunnel is `tailscaled` 1.104.7, installed from Tailscale's signed apt repository for
Debian trixie (https://pkgs.tailscale.com/stable/#debian-trixie) as `tailscale=1.104.7`.
`install.sh` already installs with apt, so apt's signature check replaces a sha256 check of our
own.

Observed (2026-11-29): the index at
https://pkgs.tailscale.com/stable/debian/dists/trixie/main/binary-armhf/Packages lists
`Version: 1.104.7`, `Architecture: armhf`, `Depends: iptables` and
`Filename: pool/tailscale_1.104.7_armhf.deb`. `iptables` is pulled in but goes unused under
userspace networking.

runit runs `tailscaled` in the chroot with
`/usr/sbin/tailscaled --tun=userspace-networking --state=/var/lib/tailscale/tailscaled.state`.
The package's systemd unit stays unused, because the chroot has no systemd.

Observed (2026-11-29) in the control files of `tailscale_1.104.7_armhf.deb`, extracted with
`ar x` and `tar xf control.tar.gz`. There is no `preinst`. In `postinst`, each
`deb-systemd-helper` call ends in `|| true`. `systemctl daemon-reload` and
`deb-systemd-invoke restart 'tailscaled.service'` run only inside
`if [ -d /run/systemd/system ]`, and the chroot has no such directory. `prerm` and `postrm`
guard their systemd calls the same way. `postrm purge` runs `rm -rf /var/lib/tailscale`, which
would delete the node key, so the rollback removes the service and does not purge the package.

- `deploy/sv/tailscaled/run` holds that command.
- `log/run` is the same two lines as chigwell's, with the directory
  `/var/log/telegram-mcp/tailscaled`.
- `install.sh` installs and links both services in one loop.

The publication is set once with `tailscale funnel --bg http://127.0.0.1:8765` and is meant to
persist in the state file. The public address is `https://<node>.<tailnet>.ts.net/mcp` on 443.

Observed on https://tailscale.com/kb/1223/funnel:

- "Tailscale Funnel is available for all plans."
- Funnel requires MagicDNS, "HTTPS enabled and valid HTTPS certificates for your tailnet." and
  "A funnel node attribute in your tailnet policy file."
- Only ports 443, 8443 and 10000 are allowed.
- TLS ends on the node, so Tailscale's relays carry ciphertext only.

Open until the first install, task 3.2, which records the answer here:

- Whether Funnel works under userspace networking on kernel 4.9. Neither
  https://tailscale.com/kb/1112/userspace-networking nor the Funnel page says.
- Whether streamed responses arrive whole.

Observed in task 3.2 (2026-11-29), from a host outside the tailnet: a POST of `initialize`
to `https://news-box.taild058b9.ts.net/mcp` with the token got 200 and the whole
`event: message` SSE frame with chigwell's `serverInfo`. Funnel works under userspace
networking on the box's kernel 4.9.113, and the streamed response arrived whole. Minutes after
the certificate was issued, scanners from the internet hit `/version`, `/api` and similar
paths; chigwell answered 404 or 401.

Observed in task 4.2 (2026-11-29): when the connector was added, claude.ai's seven `POST /mcp`
requests all got 200 in chigwell's log, none 403, and the connector page listed 70 read-only
tools. Claude's connector requests pass chigwell's Origin check. The dialog's probe without the
header got 401 and marked "Войти сейчас" as detected; "Без входа" with the header works.

Observed in task 4.4 (2026-11-29): after `pkill -9 -x tailscaled` runit started a new
process, `BackendState` was `Running` within 5 seconds, `tailscale funnel status` still showed
`/ proxy http://127.0.0.1:8765`, and the token request of task 4.1 got 200. The `--bg`
publication survives a restart of `tailscaled`.

A negative answer to any open point stops the change and goes back to me. This PR takes no
workaround and no switch to another tunnel.

The `tailscaled` run script carries no logic, so it gets no guard test (§VII).

Alternatives:

- The static `arm` tarball from https://pkgs.tailscale.com/stable/#static, with the sha256
  pinned in `install.sh`. It works, but it is a hand-written check that the signed apt
  repository already does.
- Cloudflare Tunnel. A named tunnel needs a domain on Cloudflare, and a quick tunnel changes
  its host name on every run. Cloudflare's edge also sees plaintext.
- ngrok's free static domain. It needs another vendor account, and ngrok's edge sees plaintext.
- A VPS with a reverse SSH tunnel. It adds a machine to run.
- A port mapping on the router (Context), optionally limited to Anthropic's
  `160.79.104.0/21`. It needs what Funnel gives for free:
  - a stable host name, which for a PPP address that may change means a dynamic-DNS account;
  - a certificate for that name, obtained and renewed on the box, and a TLS terminator in
    front of chigwell, which puts code of ours in the request path.

  Whether the PPP address is public at all, not behind carrier-grade NAT, was not checked.

### D3. Tailscale setup, done by the agent

The agent does the one-time setup over adb and in a browser it drives: Claude in Chrome, or
the app's browser pane. I do only what the agent may not do: I sign in to Tailscale with my
GitHub identity, and I say yes in chat before each change to the Tailscale account.

Observed in this planning session on 2026-11-29: the Claude desktop app's browser pane opened
the router's page at `http://192.168.10.254/`, and the session's skill list includes
`schedule`. If the session that runs task 3.2, 4.2 or 4.3 has no browser tool or no
`/schedule`, I do that step myself, as in the first alternative below.

1. The agent runs `tailscale up` in the chroot and opens the printed login URL in the browser.
   I sign in there. No auth key is created, so no Tailscale secret passes through the agent.
2. The agent checks the DNS page, because Funnel needs MagicDNS (kb/1223 below). After my
   yes, it enables MagicDNS only if it is off.
3. The agent runs `tailscale funnel --bg http://127.0.0.1:8765`. After my yes, it approves
   the prompt that the command opens.
4. After my yes, it opens the box's row on the Machines page of the admin console, selects
   **Disable Key Expiry**, and verifies that the row shows "Expiry disabled".

Observed:

- https://tailscale.com/kb/1223/funnel: "The command triggers a web interface that prompts
  you to approve enabling Funnel." "After you approve it, Tailscale will create valid HTTPS
  certificates for your tailnet" and "add a funnel node attribute to your tailnet policy
  file." So no console step is needed for HTTPS or the attribute.
- https://tailscale.com/kb/1081/magicdns: "Tailnets created on or after October 20, 2022 have
  MagicDNS enabled by default." Hence step 2 only checks it.
- https://tailscale.com/kb/1028/key-expiry: "Select the menu at the far right and select the
  Disable Key Expiry option", and "Disabling key expiry is available for all plans."

Done in task 3.2 (2026-11-29):

- I signed in with my Google identity, not GitHub; the tailnet is `taild058b9.ts.net` on
  that account.
- The approval page showed the device's hostname as `localhost`, the chroot's. After
  connecting, the agent ran `tailscale set --hostname=news-box`, so the public name is
  `news-box.taild058b9.ts.net`.
- MagicDNS was already on (`tailscale status --json`: `MagicDNSEnabled: true`); nothing
  changed on the DNS page.
- `tailscale funnel --bg` printed "Funnel is not enabled on your tailnet" and an approval
  URL. The page listed "HTTPS certificates" and "Funnel access control policy"; after
  "Enable Funnel" the command printed "Funnel started and running in the background".
- The admin console first showed a mandatory onboarding survey; with my yes the agent
  answered "Personal or at-home use" and "Personal user" and left the optional question
  blank. Then **Disable key expiry** on `news-box`: the row shows "Expiry disabled" and
  `tailscale status --json` no longer carries a `KeyExpiry`.

If the expiry is missed, the public address goes down after the default 180 days, and nothing
alerts before `telegram-probe`. Hence the check in step 4. The node key exists only in
`/var/lib/tailscale/` on the box.

Alternatives:

- I click through the console myself. That gives the same result with more work on my side.
- A tagged auth key. The key-expiry page says a newly tagged and authenticated device "will
  have key expiry disabled by default". Rejected for two reasons. The tag first needs a
  `tagOwners` entry in the policy file. The key is also a secret that I would have to paste
  on the box.
- The Tailscale API with an access token. It has the same secret problem, and the HTTPS
  setting is enabled in the console
  (https://tailscale.com/kb/1153/enabling-https: "Under HTTPS Certificates, select Enable
  HTTPS").

### D4. Host allowlist forced by the run script

`deploy/sv/telegram-mcp/run` reads the optional `TELEGRAM_MCP_PUBLIC_HOST`.

- An empty value means unset. The template carries it as `''`, so the first install, which
  runs before the login, starts chigwell on loopback.
- A non-empty value must be a lowercase DNS name of two or more labels: letters, digits and
  hyphens, separated by dots. Anything else refuses the start with ERROR, including a scheme,
  a port, a wildcard, a comma, a space, an uppercase letter or a single label. A comma matters
  because the name is appended to a comma-separated list.
- After sourcing the env file, the script forces
  `MCP_ALLOWED_HOSTS="127.0.0.1:*,localhost:*,[::1]:*"`, with `,$TELEGRAM_MCP_PUBLIC_HOST`
  appended when the name is set.
- It also unsets `MCP_ALLOWED_ORIGINS`.

Observed:

- Funnel forwards the public Host. In tailscale v1.104.7, `ipn/ipnlocal/serve.go:1010` sets
  `r.Out.Host = r.In.Host`.
- MCP python-sdk v1.30.0 (`deploy/constraints.txt:19`), in
  `src/mcp/server/transport_security.py`:
  - It answers a Host that is not allowed with 421 "Invalid Host header".
  - `base:*` matches only `base:<port>`, never a bare `base`, so the public name is listed bare.
  - It answers an Origin that is not allowed with 403, and a request with no Origin passes.
- chigwell `7a64029`, `telegram_mcp/runner.py`, `_configure_transport_security()`: when the
  hosts are set and the origins are not, the origins list is empty. Every request that carries
  an Origin is then refused. That is stricter than chigwell's loopback default, and no client
  of ours sends an Origin.

The name is optional, so `install.sh` can run before the login (D3), when the name is not yet
known. Without the name, the server serves loopback only. The cost: a public request without
the name gets 421. Live 4.1 shows that error, and later `telegram-probe` will too.

Alternatives:

- Reading the name from `tailscale status --json`. That ties chigwell's start to `tailscaled`.
- Making the name required. `install.sh` would then crash-loop the loopback server until the
  login is done.
- Turning off the Host check. chigwell does not expose that setting, and the check is wanted.

### D5. Connector use: phone app and one scheduled task

The connector is added once in claude.ai with D1's settings and the URL
`https://<TELEGRAM_MCP_PUBLIC_HOST>/mcp`. The phone app uses the account's connectors.

A Claude Code scheduled task includes the account's connectors by default, and each can be
removed per task (https://code.claude.com/docs/en/routines). Our task keeps this connector
only. Chat content is untrusted input, and it could steer the model toward another connector.

The agent sets both up, asking for my yes in chat before each one:

- **The connector.** The agent opens claude.ai's "Добавить пользовательский коннектор" dialog
  in the browser it drives. It fills in the name, the URL, "Без входа" and the header name
  `Authorization`. I paste the header value `Bearer <token>`, because the agent never types a
  token into a field. The token stays on the box and in the connector.
- **The token's route.** I generated the token and wrote it into the box's env file when
  installing `telegram-server-on-box` (README). I read it there from my own terminal. The
  agent never prints the env file or the token line: it edits only the
  `TELEGRAM_MCP_PUBLIC_HOST` line, and in live checks it passes the token from the box to
  `curl` inside one shell command, without printing it.
- **The task.** The agent creates it with Claude Code's `/schedule` and removes every other
  connector from it. The routines page says a routine includes the connected connectors by
  default and each can be removed; to change them later, "use `/schedule update` in the
  CLI".

## Risks / Trade-offs

- **The token is the only gate on a public address.** This is accepted. The token is 256 bits,
  the tools are read-only and allowlisted, and the token exists only on the box and in the
  connector.
  - To rotate the token:
    1. I generate a new one, write it into the env file from my own terminal, and run
       `sv restart telegram-mcp`.
    2. The agent removes the connector and adds it again as in D5, after my yes; I paste the
       new header value.
    3. After my yes, the agent selects the connector again in the scheduled task and runs the
       task once.
- **Static request headers are a beta.** If they are withdrawn, the connector fails with 401.
  An OAuth layer would then be a change of its own.
- **Funnel is a beta with undocumented bandwidth limits.** Our traffic is a few requests a day.
- **Claude's requests may carry an `Origin`.** chigwell would then answer 403 (D4). Live 4.2
  would show it. A 403 there is an open point under D2's stop rule: the change stops and goes
  back to me, and forcing an origin is a change of its own.
- **Nothing alerts on an outage until `telegram-probe` lands.** Until then, the connector's
  error in Claude is the signal.

## Migration Plan

Deploy: tasks 3.2 to 4.3, then README's steps.

Rollback:

1. Run `tailscale funnel reset` and `sv down tailscaled`.
2. Remove `/etc/service/tailscaled`.
3. After my yes, the agent removes the machine in the Tailscale admin console, the connector
   in claude.ai and the scheduled task.
4. Unset `TELEGRAM_MCP_PUBLIC_HOST` and run `sv restart telegram-mcp`.

chigwell keeps serving on loopback throughout.
