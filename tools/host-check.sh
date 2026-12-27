#!/usr/bin/env bash
# Always put synthetic input in a new X server. Wayland runs inside it too.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
mode=${1:-x11}
case $mode in
    x11|wayland) ;;
    *) echo 'Usage: ./tools/host-check.sh [x11|wayland]' >&2; exit 2 ;;
esac
for tool in python3 xdotool Xvfb xvfb-run xauth dbus-run-session; do
    command -v "$tool" >/dev/null || { echo "Missing test tool: $tool" >&2; exit 1; }
done
if [[ $mode == wayland ]] && ! command -v weston >/dev/null; then
    echo 'Wayland testing needs Weston with its X11 backend and kiosk shell.' >&2
    exit 1
fi
cargo build --locked
unset DISPLAY WAYLAND_DISPLAY WAYLAND_SOCKET AT_SPI_BUS_ADDRESS QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS QT_DEVICE_PIXEL_RATIO
unset QT_IM_MODULE QT_IM_MODULES GTK_IM_MODULE XMODIFIERS IBUS_ADDRESS FCITX_ADDRESS
exec dbus-run-session -- xvfb-run -a -s '-screen 0 1536x1000x24 -nolisten tcp' \
    env KORSI_TEST_XVFB=1 python3 -I tests/host.py "$mode"
