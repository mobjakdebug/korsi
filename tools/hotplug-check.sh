#!/usr/bin/env bash
# Niri's nested backend exposes one output. Use a private headless Wayland
# compositor to exercise Qt screen removal and real layer-shell hotplug.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export PATH="$PATH:$PWD/build/qt/bin"
tools=(python3 dbus-run-session wtype)
if (( $# == 0 )); then
    tools+=(sway swaymsg grim)
elif [[ $# == 2 && $1 == --niri ]]; then
    tools+=(niri foot "$2")
else
    echo 'Usage: ./tools/hotplug-check.sh [--niri /path/to/korsi-headless]' >&2; exit 2
fi
for tool in "${tools[@]}"; do
    command -v "$tool" >/dev/null || { echo "Missing hotplug tool: $tool" >&2; exit 1; }
done
cargo build --locked
export KORSI_BACKEND
KORSI_BACKEND=$(realpath "${CARGO_TARGET_DIR:-target}/debug/korsi-core")
temp=$(mktemp -d "${TMPDIR:-/tmp}/korsi-hp.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
unset DISPLAY WAYLAND_DISPLAY WAYLAND_SOCKET NIRI_SOCKET SWAYSOCK I3SOCK QS_CONFIG_PATH
unset DBUS_SESSION_BUS_ADDRESS DBUS_SYSTEM_BUS_ADDRESS AT_SPI_BUS_ADDRESS QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS QT_DEVICE_PIXEL_RATIO
unset QT_IM_MODULE QT_IM_MODULES GTK_IM_MODULE XMODIFIERS IBUS_ADDRESS FCITX_ADDRESS KORSI_GIO_PYTHON
export HOME="$temp" XDG_RUNTIME_DIR="$temp" XDG_CONFIG_HOME="$temp/config" XDG_STATE_HOME="$temp/state"
export XDG_DATA_HOME="$temp/data" XDG_DATA_DIRS="$temp/share" XDG_CACHE_HOME="$temp/cache"
export WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=1 WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1
export KORSI_ROOT="$PWD" KORSI_SESSION_DIR="$temp/korsi.hotplug" KORSI_SAFE=1 KORSI_DEVICES=0
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=wayland KORSI_TEST_HEADLESS=1 NO_COLOR=1
dbus-run-session -- python3 -I tests/hotplug.py "$@"
