#!/usr/bin/env bash
# Neither a real login manager nor the user's portal is contacted.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
temp=$(mktemp -d "${TMPDIR:-/tmp}/korsi-bus.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
unset DISPLAY WAYLAND_DISPLAY WAYLAND_SOCKET DBUS_SESSION_BUS_ADDRESS DBUS_SYSTEM_BUS_ADDRESS AT_SPI_BUS_ADDRESS
unset QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS QT_DEVICE_PIXEL_RATIO
unset QT_IM_MODULE QT_IM_MODULES GTK_IM_MODULE XMODIFIERS IBUS_ADDRESS FCITX_ADDRESS
export HOME="$temp" XDG_RUNTIME_DIR="$temp" XDG_CONFIG_HOME="$temp/config"
export XDG_DATA_HOME="$temp/data" XDG_DATA_DIRS="$temp/share" XDG_CACHE_HOME="$temp/cache" XDG_STATE_HOME="$temp/state"
export KORSI_TEST_BUS=1 LC_ALL=C.UTF-8
case ${1:-} in
    '') dbus-run-session -- python3 -I tests/services.py ;;
    --gtk)
        export GSETTINGS_BACKEND=memory GIO_USE_VFS=local NO_AT_BRIDGE=1 GDK_BACKEND=x11
        export XDG_CURRENT_DESKTOP=Korsi:niri
        dbus-run-session -- xvfb-run -a -s '-screen 0 1440x900x24 -nolisten tcp' python3 -I tests/services.py --gtk ;;
    --atspi|--installer-atspi)
        # Exercise the in-memory editor on both hosts, even after a local build.
        export KORSI_TEST_TARGET="${CARGO_TARGET_DIR:-$PWD/target}"
        export CARGO_TARGET_DIR="$temp/no-backend"
        export QT_LINUX_ACCESSIBILITY_ALWAYS_ON=1 QT_QPA_PLATFORM=xcb QT_QUICK_BACKEND=software KORSI_HOST=${KORSI_HOST:-qt}
        test=(python3 -IB tests/accessibility.py)
        server='-screen 0 1536x1000x24 -nolisten tcp'
        if [[ $1 == --installer-atspi ]]; then
            test=(python3 -IB tests/installation_atspi.py)
            if (( $# > 1 )); then
                case "$2" in
                    us|ir|us,ir|ir,us) ;;
                    *) echo 'Use us, ir, us,ir or ir,us on the private display.' >&2; exit 2 ;;
                esac
                server+=' -noreset'  # Keep the private X server's map between clients.
                # Only the shell inside xvfb-run should expand these arguments.
                # shellcheck disable=SC2016
                test=(bash -euc 'setxkbmap -option -layout "$1"; shift; exec "$@"' xkb "$2" "${test[@]}")
            fi
        fi
        dbus-run-session -- xvfb-run -a -s "$server" "${test[@]}" ;;
    *) echo 'Usage: ./tools/services-check.sh [--gtk|--atspi|--installer-atspi [LAYOUT]]' >&2; exit 2 ;;
esac
