#!/usr/bin/env bash
# Synthetic input, IPC, and optional audio stay inside disposable test services.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export PATH="$PATH:$PWD/build/wayland/bin:$PWD/build/qt/bin"
tools=(python3 xdotool Xvfb xvfb-run xauth setsid dbus-run-session dbus-update-activation-environment niri foot grim notify-send gio gdbus)
for arg in "$@"; do
    case $arg in
        --audio|--services) tools+=(pipewire pw-metadata wpctl) ;;
        --ime) tools+=(fcitx5 fcitx5-remote) ;;
        --xwayland) tools+=(xwayland-satellite Xwayland xmessage) ;;
        --wayland) tools+=(weston) ;;
        --documents) tools+=(fusermount3) ;;
        --clipboard) bash tools/clipboard.sh ;;
    esac
done
for tool in "${tools[@]}"; do
    command -v "$tool" >/dev/null || { echo "Missing session test tool: $tool" >&2; exit 1; }
done
cargo build --locked
temp=$(mktemp -d "${TMPDIR:-/tmp}/ks.XXXXXXXX")
trap 'rm -rf --one-file-system -- "$temp"' EXIT
unset DISPLAY WAYLAND_DISPLAY WAYLAND_SOCKET NIRI_SOCKET DBUS_SESSION_BUS_ADDRESS DBUS_SYSTEM_BUS_ADDRESS AT_SPI_BUS_ADDRESS
unset QT_SCALE_FACTOR QT_SCREEN_SCALE_FACTORS QT_DEVICE_PIXEL_RATIO PIPEWIRE_REMOTE PIPEWIRE_CORE
unset PIPEWIRE_RUNTIME_DIR PULSE_RUNTIME_PATH PULSE_SERVER
unset QT_IM_MODULE QT_IM_MODULES GTK_IM_MODULE XMODIFIERS IBUS_ADDRESS FCITX_ADDRESS FCITX_CONFIG_HOME FCITX_DATA_HOME
export XDG_RUNTIME_DIR="$temp" XDG_CONFIG_HOME="$temp/config" XDG_DATA_HOME="$temp/data" HOME="$temp"
export XDG_CACHE_HOME="$temp/cache" XDG_STATE_HOME="$temp/state" XDG_DATA_DIRS="$temp/share"
export QT_QUICK_BACKEND=software KORSI_TEST_XVFB=1 NO_COLOR=1 LC_ALL=C.UTF-8
if [[ ${KORSI_TEST_RENDERER:-software} == opengl ]]; then
    unset QT_QUICK_BACKEND
    export QSG_RHI_BACKEND=opengl LIBGL_ALWAYS_SOFTWARE=1
fi
dbus-run-session -- xvfb-run -a -s '-screen 0 1600x1040x24 -nolisten tcp' python3 -I tests/session.py "$@"
