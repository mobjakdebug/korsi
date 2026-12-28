#!/usr/bin/env bash
# Launched by the nested compositor after it has published both sockets.
set -euo pipefail
[[ -S ${NIRI_SOCKET:-} && -n ${WAYLAND_DISPLAY:-} && -n ${DBUS_SESSION_BUS_ADDRESS:-} ]] || exit 1
export XDG_CURRENT_DESKTOP=Korsi:niri XDG_SESSION_TYPE=wayland QT_QPA_PLATFORM=wayland
# This bus was created before Niri. Replace its inherited host display, even
# when Xwayland is unavailable. Never import into the user's service manager.
if ! dbus-update-activation-environment "DISPLAY=${DISPLAY:-}" WAYLAND_DISPLAY NIRI_SOCKET XDG_CURRENT_DESKTOP XDG_SESSION_TYPE QT_QPA_PLATFORM; then
    touch "$KORSI_SESSION_DIR/activation-failed"
    niri msg action quit
    exit 1
fi
if [[ $KORSI_DEVICES == 1 ]]; then
    for tool in brightnessctl powerprofilesctl gdbus; do
        if path=$(command -v "$tool"); then export "KORSI_${tool^^}=$path"; fi
    done
fi

# Keep real application windows alive if the shell crashes. Limit consecutive
# failures so an incompatible installation never produces a restart loop.
failures=0
while [[ -S $NIRI_SOCKET ]]; do
    started=$SECONDS
    # Until the user has enabled history, start the reader only on demand.
    unset KORSI_CLIPBOARD_START
    if [[ -n ${KORSI_CLIPBOARD:-} && -f ${XDG_STATE_HOME:-$HOME/.local/state}/korsi/clipboard/state.json ]]; then
        export KORSI_CLIPBOARD_START=1
    fi
    # A clean Qt.quit() requests a restart, too. Only the compositor ending
    # should end this supervision loop. Bound repeated clean exits as well.
    QS_PIPEWIRE_IMMEDIATE_RECONNECT=${QS_PIPEWIRE_IMMEDIATE_RECONNECT:-1} "$KORSI_QS" -p "$KORSI_ROOT/session.qml" || :
    [[ -S $NIRI_SOCKET ]] || exit 0
    if (( SECONDS - started > 30 )); then failures=0; fi
    failures=$((failures + 1))
    if (( failures >= 4 )); then
        touch "$KORSI_SESSION_DIR/shell-failed"
        # Niri detaches child output. Show the compositor's exit prompt so a
        # missing shell plugin cannot leave a blank, unexplained desktop.
        niri msg action quit
        exit 1
    fi
    echo "Restarting Korsi shell ($failures/3)…" >&2
    sleep 1
done
