#!/usr/bin/env bash
# Run a GNOME X11 test workload in a disposable, resource-limited session.
set -euo pipefail

if (( $# == 0 )); then
    printf 'Usage: %s COMMAND [ARGUMENT ...]\n' "${0##*/}" >&2
    exit 2
fi

for dependency in systemd-run dbus-run-session xvfb-run Xvfb xauth; do
    if ! command -v "$dependency" >/dev/null 2>&1; then
        printf 'Missing isolated GNOME test dependency: %s\n' "$dependency" >&2
        exit 1
    fi
done

read -r run_id </proc/sys/kernel/random/uuid
unit="awt-gnome-test-$run_id"
printf 'Unit journal: journalctl --user -u %s.service\n' "$unit"

# IBus creates its own process group. A transient service reaps the entire
# cgroup when its main process exits, even if a daemon outlives GNOME Shell.
exec systemd-run --user --wait --pipe --collect --unit="$unit" \
    --working-directory="$PWD" --setenv=PATH="$PATH" \
    --property=Type=exec --property=KillMode=control-group \
    --property=RuntimeDirectory="$unit" --property=RuntimeDirectoryMode=0700 \
    --property=RuntimeMaxSec=3min --property=TimeoutStopSec=5s \
    --property=MemoryMax=2G --property=MemorySwapMax=0 --property=OOMPolicy=kill \
    --property='UnsetEnvironment=DISPLAY WAYLAND_DISPLAY XAUTHORITY SESSION_MANAGER IBUS_ADDRESS' \
    -- /usr/bin/bash -c '
        set -euo pipefail
        export HOME="$RUNTIME_DIRECTORY/home"
        export XDG_RUNTIME_DIR="$RUNTIME_DIRECTORY/session"
        export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
        export XDG_CACHE_HOME="$HOME/.cache" XDG_STATE_HOME="$HOME/.local/state"
        mkdir -p -m 700 "$HOME" "$XDG_RUNTIME_DIR"
        export GSETTINGS_BACKEND=keyfile GIO_USE_VFS=local LIBGL_ALWAYS_SOFTWARE=1
        export GDK_BACKEND=x11 XDG_SESSION_TYPE=x11 XDG_CURRENT_DESKTOP=GNOME
        export GNOME_SHELL_SESSION_MODE=user
        xvfb_log="$RUNTIME_DIRECTORY/xvfb.log"
        status=0
        xvfb-run -a -e "$xvfb_log" \
            -s "-screen 0 1600x1000x24 -nolisten tcp" dbus-run-session -- "$@" || status=$?
        if (( status != 0 )) && [[ -s "$xvfb_log" ]]; then
            cat "$xvfb_log" >&2
        fi
        exit "$status"
    ' "$0" "$@"
