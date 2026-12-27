#!/usr/bin/env bash
set -euo pipefail
# Only this private, short-lived copy is watched for appearance changes.
dir=$(mktemp -d "$XDG_RUNTIME_DIR/korsi.XXXXXXXX")
trap 'rm -rf -- "$dir"' EXIT
group=''
# Signal handlers are invoked indirectly by Bash's traps below.
# shellcheck disable=SC2317
stop_session() {
    trap '' INT TERM HUP
    if [[ -n $group ]]; then
        # Only the group we created. This also handles termination of the
        # launcher alone, where dbus-run-session cannot forward the signal.
        kill -TERM -- "-$group" 2>/dev/null || kill -TERM "$group" 2>/dev/null || :
        wait "$group" || :
    fi
    exit "$1"
}
trap 'stop_session 130' INT
trap 'stop_session 143' TERM
trap 'stop_session 129' HUP
export KORSI_SESSION_DIR=$dir
cp -- "$KORSI_ROOT/session/niri.kdl" "$dir/config.kdl"
if [[ $KORSI_SAFE == 1 ]] || ! profile=$("$KORSI_BACKEND" profile export); then
    # Keep both shortcuts available even with a missing or damaged profile.
    profile=$("$KORSI_BACKEND" profile defaults)
fi
"$KORSI_BACKEND" niri style "$profile"
niri validate -c "$dir/config.kdl"
setsid dbus-run-session -- niri -c "$dir/config.kdl" -- bash "$KORSI_ROOT/session/start.sh" &
group=$!
status=0
wait "$group" || status=$?
group=''
if [[ -f $dir/activation-failed ]]; then
    echo 'Could not configure the private D-Bus session for the nested display.' >&2
    exit 1
fi
if [[ -f $dir/shell-failed ]]; then
    echo 'Korsi shell failed to start repeatedly. Check the Wayland and Notifications modules.' >&2
    echo "Read the last log: $KORSI_QS -p \"$KORSI_ROOT/session.qml\" log" >&2
    exit 1
fi
exit "$status"
