#!/bin/bash
# Installs or updates chigwell (telegram-mcp) and tailscaled in the box's Debian chroot (design D2, D4).
# Runs inside the chroot as root from a copy of deploy/; README "Install" has the adb steps.
# chigwell's ref is the `# ref:` line of read-only-tools.txt: there is no other setting for it.
# Temporary source: the fork ekolvah-agent/telegram-mcp, which carries chigwell/telegram-mcp#432
# (chats named by title). The news-agent issue "Return chigwell to upstream after
# chigwell/telegram-mcp#432" moves it back to https://github.com/chigwell/telegram-mcp.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
venv=/opt/telegram-mcp/venv
env_file=/etc/telegram-mcp/telegram-mcp.env
# Android's TMPDIR=/data/local/tmp leaks into the chroot, where no such directory exists.
export TMPDIR=/tmp

ref=$(sed -n '1s/^# ref: \([0-9a-f]\{40\}\)$/\1/p' "$here/read-only-tools.txt")
if [ -z "$ref" ]; then
	echo "ERROR: read-only-tools.txt must start with '# ref: <40-hex commit SHA>'"
	exit 1
fi
src="git+https://github.com/ekolvah-agent/telegram-mcp@$ref"

apt-get update
apt-get install -y python3 python3-venv git curl runit
# Tailscale's signed apt repository (design D2); bump the pin here, README "Tailscale".
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg \
	-o /usr/share/keyrings/tailscale-archive-keyring.gpg
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.tailscale-keyring.list \
	-o /etc/apt/sources.list.d/tailscale.list
apt-get update
apt-get install -y tailscale=1.104.7
[ -x "$venv/bin/pip" ] || python3 -m venv "$venv"
# piwheels has armv7 wheels, so native dependencies are not compiled on the box.
"$venv/bin/pip" install --extra-index-url https://www.piwheels.org/simple \
	-c "$here/constraints.txt" "$src"
# pip keeps an installed copy of the same version, so a pin move needs a forced reinstall
# of chigwell alone (design D5); installed_commit.py below proves which commit landed.
"$venv/bin/pip" install --no-deps --force-reinstall "$src"

install -d -m 700 /etc/telegram-mcp
if [ ! -e "$env_file" ]; then
	install -m 600 "$here/telegram-mcp.env.template" "$env_file"
	echo "created $env_file from the template: fill it in, then sv restart telegram-mcp"
fi

# Files are replaced in place: runsv keeps its state in /etc/sv/<name>/supervise.
services=$(cd "$here/sv" && echo *)
install -d /etc/service /var/lib/runsvdir
for name in $services; do
	install -D -m 755 "$here/sv/$name/run" "/etc/sv/$name/run"
	install -D -m 755 "$here/sv/$name/log/run" "/etc/sv/$name/log/run"
	ln -sfn "/etc/sv/$name" "/etc/service/$name"
done
install -m 755 "$here/start.d/runsvdir.sh" /root/start.d/runsvdir.sh

bash /root/start.d/runsvdir.sh
for name in $services; do
	if [ -p "/etc/sv/$name/supervise/control" ]; then
		sv restart "$name"
	fi
done
"$venv/bin/python" "$here/installed_commit.py" "$ref"
