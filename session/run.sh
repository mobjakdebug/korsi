#!/usr/bin/env bash
set -euo pipefail
# Only this private, short-lived copy is watched for appearance changes.
dir=$(mktemp -d "$XDG_RUNTIME_DIR/korsi.XXXXXXXX")
trap 'rm -rf -- "$dir"' EXIT
export KORSI_SESSION_DIR=$dir
cp -- "$KORSI_ROOT/session/niri.kdl" "$dir/config.kdl"
if profile=$("$KORSI_BACKEND" profile export); then
    "$KORSI_BACKEND" niri style "$profile"
else
    # A corrupt profile is left untouched. The shell will offer recovery.
    touch "$dir/appearance.kdl"
fi
niri validate -c "$dir/config.kdl"
niri -c "$dir/config.kdl" -- bash "$KORSI_ROOT/session/start.sh"
if [[ -f $dir/shell-failed ]]; then
    echo 'Korsi shell failed to start repeatedly. Check the Wayland and Notifications modules.' >&2
    echo "Read the last log: $KORSI_QS -p \"$KORSI_ROOT/session.qml\" log" >&2
    exit 1
fi
