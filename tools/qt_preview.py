#!/usr/bin/env python3
"""Host the same QML scene when only the PySide6 Essentials runtime is installed."""
import os
import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QLibrary
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine


def check_x11():
    # The wheel supplies the Qt plugin, but its XCB libraries come from Linux.
    # Explain a missing dependency before QGuiApplication aborts the process.
    platform = os.environ.get('QT_QPA_PLATFORM', '')
    x11_only = os.getenv('DISPLAY') and not (os.getenv('WAYLAND_DISPLAY') or os.getenv('WAYLAND_SOCKET'))
    if platform != 'xcb' and (platform or not x11_only):
        return
    error = 'Missing the Qt XCB platform plugin.'
    for folder in QCoreApplication.libraryPaths():
        path = Path(folder) / 'platforms/libqxcb.so'
        if path.is_file():
            plugin = QLibrary(str(path))
            if plugin.load():
                return
            error = plugin.errorString()
    sys.exit(f'Korsi: X11 is unavailable. {error}\nSee the X11 dependencies in README.md.')


if __name__ == '__main__':
    check_x11()
    if sys.argv[1:] == ['doctor']:
        sys.exit(0)
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()
    engine.load(str(Path(__file__).resolve().parents[1] / 'Preview.qml'))
    sys.exit(app.exec() if engine.rootObjects() else 1)
