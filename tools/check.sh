#!/usr/bin/env bash
# Keep the same checks usable with an upstream Qt SDK or a PySide-only preview.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
mode=${1:-all}
case $mode in
    all|qml|rust) ;;
    *) echo 'Usage: ./tools/check.sh [all|qml|rust]' >&2; exit 2 ;;
esac

./tools/catalog.sh --check
for script in korsi tools/*.sh; do bash -n "$script"; done
if command -v shellcheck &>/dev/null; then shellcheck korsi tools/*.sh; fi

if [[ $mode != qml ]]; then
    cargo fmt --all --check
    cargo clippy --locked --all-targets -- -D warnings
    cargo test --locked
fi
if [[ $mode == rust ]]; then exit 0; fi

export QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-offscreen}
export QT_QUICK_BACKEND=${QT_QUICK_BACKEND:-software}
export PATH="$PATH:$PWD/build/qt/bin:/usr/lib64/qt6/bin:/usr/lib/qt6/bin"
if command -v qmllint &>/dev/null; then
    qmllint -W 0 Preview.qml {apps,forma,lahaf,settings,shell,shell/components,shell/models,shell/panels,tests}/*.qml
    qs_import=${QS_QML_IMPORT_PATH:-$PWD/build/qt/qml}
    if [[ -f $qs_import/Quickshell/qmldir ]]; then
        qmllint -W 0 -I "$qs_import" shell.qml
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
