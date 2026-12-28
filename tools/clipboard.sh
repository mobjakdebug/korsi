#!/usr/bin/env bash
# Build against the same Wayland and Qt libraries as the desktop. The preview
# and core CLI still build on systems without the desktop development headers.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
if ! pkg-config --exists Qt6Gui 2>/dev/null; then
    for paths in qtpaths6 qtpaths; do
        if qtlib=$("$paths" --query QT_INSTALL_LIBS 2>/dev/null); then
            export PKG_CONFIG_PATH="$qtlib/pkgconfig:${PKG_CONFIG_PATH:-}"
            break
        fi
    done
fi
xml=$(pkg-config --variable=pkgdatadir wayland-protocols 2>/dev/null || :)/staging/ext-data-control/ext-data-control-v1.xml
if ! command -v wayland-scanner "${CC:-cc}" "${CXX:-c++}" >/dev/null || [[ ! -f $xml ]] ||
    ! pkg-config --exists 'Qt6Gui >= 6.8' wayland-client; then
    echo 'Clipboard history needs Qt 6.8+ Gui, wayland-client, wayland-scanner, wayland-protocols 1.39+, pkg-config and C++17.' >&2
    if [[ ${1:-} == --if-available ]]; then exit 0; fi
    exit 1
fi
out=${CARGO_TARGET_DIR:-target}/release
mkdir -p "$out"
tmp=$(mktemp -d "$out/.clipboard.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
wayland-scanner client-header "$xml" "$tmp/control.h"
wayland-scanner private-code "$xml" "$tmp/control.c"
read -ra ccflags <<< "${CFLAGS:--O2}"
read -ra cxxflags <<< "${CXXFLAGS:--O2}"
read -ra ldflags <<< "${LDFLAGS:-}"
read -ra wayland <<< "$(pkg-config --cflags wayland-client)"
read -ra qt <<< "$(pkg-config --define-prefix --libs --cflags Qt6Gui)"
if [[ ${1:-} == --test ]]; then
    "${CXX:-c++}" "${cxxflags[@]}" -UNDEBUG -fPIC -std=c++17 -Wall -Wextra tests/clipboard_history.cpp \
        "${qt[@]}" "${ldflags[@]}" -o "$tmp/history-test"
    "$tmp/history-test"
    exit 0
fi
# Keep the randomly named protocol directory out of debug paths and build IDs.
map="-ffile-prefix-map=$tmp=clipboard/protocol"
"${CC:-cc}" "${ccflags[@]}" "$map" -fPIC "${wayland[@]}" -c "$tmp/control.c" -o "$tmp/control.o"
"${CXX:-c++}" "${cxxflags[@]}" "$map" -fPIC -std=c++17 -Wall -Wextra -I"$tmp" "${wayland[@]}" \
    clipboard/main.cpp "$tmp/control.o" "${qt[@]}" -lwayland-client "${ldflags[@]}" -o "$tmp/korsi-clipboard"
mv -f -- "$tmp/korsi-clipboard" "$out/korsi-clipboard"
