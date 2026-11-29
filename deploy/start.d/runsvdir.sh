#!/bin/bash
# runit supervisor of the telegram-mcp services (design D4). install.sh puts it in
# /data/debian/root/start.d/; the box's 99chroot boot hook runs it, or by hand:
#
#   adb shell su -c '/system/bin/sh /data/local/tmp/chroot-debian.sh /root/start.d/runsvdir.sh'
#
# Android's TMPDIR=/data/local/tmp leaks into the chroot, where no such directory exists.
export TMPDIR=/tmp
exec bash /root/chroot-start.sh runsvdir /var/lib/runsvdir /usr/bin/runsvdir -P /etc/service
