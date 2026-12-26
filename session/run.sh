#!/usr/bin/env bash
set -euo pipefail
# Only this private, short-lived copy is watched for appearance changes.
dir=$(mktemp -d "$XDG_RUNTIME_DIR/korsi.XXXXXXXX")
trap 'rm -rf -- "$dir"' EXIT
export KORSI_SESSION_DIR=$dir
cp -- "$KORSI_ROOT/session/niri.kdl" "$dir/config.kdl"
if [[ $KORSI_SAFE == 1 ]] || ! profile=$("$KORSI_BACKEND" profile export); then
    # Keep both shortcuts available even with a missing or damaged profile.
    profile=$("$KORSI_BACKEND" profile defaults)
fi
"$KORSI_BACKEND" niri style "$profile"
niri validate -c "$dir/config.kdl"
niri -c "$dir/config.kdl" -- bash "$KORSI_ROOT/session/start.sh"
if [[ -f $dir/shell-failed ]]; then
    echo 'Korsi shell failed to start repeatedly. Check the Wayland and Notifications modules.' >&2
    echo "Read the last log: $KORSI_QS -p \"$KORSI_ROOT/session.qml\" log" >&2
    exit 1
fi
