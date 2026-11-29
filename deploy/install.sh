#!/bin/bash
# Installs or updates chigwell/telegram-mcp in the box's Debian chroot (design D2, D4).
# Runs inside the chroot as root from a copy of deploy/; README "Install" has the adb steps.
# The ref is the `# ref:` line of read-only-tools.txt: there is no other pin setting.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
venv=/opt/telegram-mcp/venv
env_file=/etc/telegram-mcp/telegram-mcp.env
service=/etc/sv/telegram-mcp
# Android's TMPDIR=/data/local/tmp leaks into the chroot, where no such directory exists.
export TMPDIR=/tmp

ref=$(sed -n '1s/^# ref: \([0-9a-f]\{40\}\)$/\1/p' "$here/read-only-tools.txt")
if [ -z "$ref" ]; then
	echo "ERROR: read-only-tools.txt must start with '# ref: <40-hex commit SHA>'"
	exit 1
fi

apt-get update
apt-get install -y python3 python3-venv git curl runit
[ -x "$venv/bin/pip" ] || python3 -m venv "$venv"
# piwheels has armv7 wheels, so native dependencies are not compiled on the box.
"$venv/bin/pip" install --extra-index-url https://www.piwheels.org/simple \
	-c "$here/constraints.txt" "git+https://github.com/chigwell/telegram-mcp@$ref"

install -d -m 700 /etc/telegram-mcp
if [ ! -e "$env_file" ]; then
	install -m 600 "$here/telegram-mcp.env.template" "$env_file"
	echo "created $env_file from the template: fill it in, then sv restart telegram-mcp"
fi

# Files are replaced in place: runsv keeps its state in $service/supervise.
install -D -m 755 "$here/sv/telegram-mcp/run" "$service/run"
install -D -m 755 "$here/sv/telegram-mcp/log/run" "$service/log/run"
install -d /etc/service /var/lib/runsvdir
ln -sfn "$service" /etc/service/telegram-mcp
install -m 755 "$here/start.d/runsvdir.sh" /root/start.d/runsvdir.sh

bash /root/start.d/runsvdir.sh
if [ -p "$service/supervise/control" ]; then
	sv restart /etc/service/telegram-mcp
fi
echo "installed chigwell at $ref"
