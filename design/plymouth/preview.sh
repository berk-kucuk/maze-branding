#!/bin/sh
# Show a Plymouth theme in a window, without rebooting and without root.
#
#   sh preview.sh [theme] [seconds]      e.g.  sh preview.sh maze-radar 15
#
# Runs plymouthd with its X11 renderer inside a private user + mount namespace
# where /etc/plymouth holds a throw-away plymouthd.conf naming the theme. Nothing
# on the system changes: not the configured theme, not the boot image. The
# window is the splash exactly as the boot draws it (same script, same frames),
# only the progress bar is plymouthd's own guess rather than a real boot.
# Without an argument, every installed Maze theme is shown in turn.
set -eu

SECS="${2:-10}"
if [ $# -ge 1 ]; then
    THEMES="$1"
else
    THEMES="$(ls /usr/share/plymouth/themes | grep '^maze')"
fi

for t in $THEMES; do
    if [ ! -f "/usr/share/plymouth/themes/$t/$t.plymouth" ]; then
        echo "preview: theme '$t' is not installed" >&2
        exit 1
    fi
    echo "preview: $t ($SECS s)"
    D="$(mktemp -d)"
    printf '[Daemon]\nTheme=%s\nShowDelay=0\n' "$t" > "$D/plymouthd.conf"
    mkdir -p "$D/run"
    unshare --user --map-root-user --mount sh -c "
        mount --bind '$D' /etc/plymouth
        mount --bind '$D/run' /run/plymouth 2>/dev/null || mount -t tmpfs tmpfs /run
        plymouthd --no-daemon --pid-file='$D/run/pid' --mode=boot >/dev/null 2>&1 &
        sleep 1
        plymouth show-splash
        sleep '$SECS'
        plymouth quit
        sleep 0.5
    " || true
    rm -rf "$D"
done
