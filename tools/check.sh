#!/usr/bin/env bash
# Keep the same checks usable with an upstream Qt SDK or a PySide-only preview.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
mode=${1:-all}
case $mode in
    installer)
        shift
        export PATH="$PATH:$PWD/build/qt/bin:/usr/lib64/qt6/bin:/usr/lib/qt6/bin"
        exec timeout --kill-after=3s 60s python3 -IB tests/quick_install.py "$@" ;;
    all|qml|rust) ;;
    *) echo 'Usage: ./tools/check.sh [all|qml|rust|installer]' >&2; exit 2 ;;
esac

./tools/catalog.sh --check
python3 -I tests/launcher.py
python3 -IB tests/installer.py
python3 -IB tests/essentials.py
python3 -IB tests/catalog.py
python3 -IB tests/software.py
scripts=(korsi tools/*.sh session/*.sh session/bin/korsi-panel packaging/fedora/*.sh)
for script in "${scripts[@]}"; do bash -n "$script"; done
if command -v shellcheck &>/dev/null; then shellcheck "${scripts[@]}"; fi

if [[ $mode != qml ]]; then
    cargo fmt --all --check
    rustfmt --edition 2021 --check tests/niri-headless.rs
    cargo clippy --locked --all-targets -- -D warnings
    cargo test --locked
fi
if [[ $mode == rust ]]; then exit 0; fi

export QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-offscreen}
export QT_QUICK_BACKEND=${QT_QUICK_BACKEND:-software}
export PATH="$PATH:$PWD/build/qt/bin:/usr/lib64/qt6/bin:/usr/lib/qt6/bin"
if command -v qmllint &>/dev/null; then
    qmllint -W 0 Preview.qml {apps,essentials,forma,iso,lahaf,session,settings,shell,shell/components,shell/models,shell/panels,tests}/*.qml
    qs_import=${QS_QML_IMPORT_PATH:-$PWD/build/qt/qml}
    if [[ -z ${QS_QML_IMPORT_PATH:-} && -f quickshell/share/qt6/qml/Quickshell/qmldir ]]; then
        qs_import=$PWD/quickshell/share/qt6/qml
    fi
    if [[ -f $qs_import/Quickshell/qmldir ]]; then
        # A distro Quickshell in Qt's implicit import path can shadow an
        # explicit -I, even if the runtime loads its own embedded modules.
        imports=(-I "$qs_import")
        for query in qtpaths6 qtpaths; do
            if qt_import=$("$query" --query QT_INSTALL_QML 2>/dev/null) && [[ -f $qt_import/QtQuick/qmldir ]]; then
                imports=(--bare -I "$qs_import" -I "$qt_import")
                break
            fi
        done
        qmllint -W 0 "${imports[@]}" shell.qml essentials.qml software.qml UtilityHost.qml shell/host/*.qml planner.qml
        if [[ -f $qs_import/Quickshell/Services/Notifications/qmldir ]]; then
            qmllint -W 0 "${imports[@]}" session.qml session/host/{Backend,Output,Devices,SessionBridge,ClipboardBridge}.qml
            for pair in Services/Pipewire:Audio Services/UPower:Battery Services/SystemTray:Tray Networking:Network Bluetooth:BluetoothRadio; do
                if [[ -f $qs_import/Quickshell/${pair%:*}/qmldir ]]; then
                    qmllint -W 0 "${imports[@]}" "session/host/${pair#*:}.qml"
                fi
            done
        fi
    else
        echo 'Quickshell metadata unavailable. Set QS_QML_IMPORT_PATH to also lint shell.qml.'
    fi
else
    echo 'No qmllint installed; running the interactive QML tests only.'
fi
if command -v qmltestrunner &>/dev/null; then
    exec qmltestrunner -input tests
fi
python=python3
if [[ -x .venv/bin/python ]]; then python=.venv/bin/python; fi
exec "$python" -c 'import sys
from PySide6.QtQuickTest import QUICK_TEST_MAIN
sys.exit(QUICK_TEST_MAIN("korsi", sys.argv, "tests"))' -input tests
