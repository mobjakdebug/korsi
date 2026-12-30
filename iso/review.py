"""Optional Qt host for the VM review, progress monitor and offline first-login guide."""
import os
from pathlib import Path
import sys


def open_window(scene, properties):
    if not any(os.environ.get(key) for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'QT_QPA_PLATFORM')):
        raise RuntimeError('Use a graphical terminal or omit --forma')
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # Register the window type before loading the scene.

    app = QGuiApplication([sys.argv[0]])
    engine = QQmlApplicationEngine()
    engine.setInitialProperties(properties)
    engine.load(str(Path(__file__).with_name(scene).resolve()))
    if not engine.rootObjects():
        raise RuntimeError(f'Could not open {scene}')
    window: QQuickWindow = engine.rootObjects()[0]
    return app, engine, window


def show(account, record):
    app, engine, window = open_window('Review.qml', {'account': account, 'preview': record is None})
    recorded = False

    def confirm():
        nonlocal recorded
        if record is None or recorded:
            return
        try:
            record()
        except (OSError, EOFError, ValueError) as error:
            print(f'Review failed: {error}', file=sys.stderr, flush=True)
            window.setProperty('outcome', 'failed')
        else:
            recorded = True
            window.setProperty('outcome', 'recorded')

    window.recordRequested.connect(confirm)
    return app.exec() == 0 and (recorded or record is None)


def follow(work, read):
    """Observe file changes only. The installer keeps running when this window closes."""
    from PySide6.QtCore import QFileSystemWatcher, QTimer

    app, engine, window = open_window('Progress.qml', {'progress': read()})
    watcher = QFileSystemWatcher(window)
    paths = [str(work), str(work / 'install.serial.log'), str(work / 'before-install.json')]
    if watcher.addPaths(paths):
        raise RuntimeError('Could not watch the reviewed installation')
    timer = QTimer(window)
    timer.setSingleShot(True)
    timer.setInterval(150)

    def update():
        try:
            if set(watcher.files()) != set(paths[1:]) or watcher.directories() != paths[:1]:
                raise ValueError('The reviewed log or evidence was removed')
            window.setProperty('progress', read())
        except (OSError, ValueError):
            window.setProperty('progress', {'phase': 'unavailable'})

    def schedule():
        if not timer.isActive():
            timer.start()

    timer.timeout.connect(update)
    watcher.fileChanged.connect(schedule)
    watcher.directoryChanged.connect(schedule)
    update()
    if app.exec() != 0:
        raise RuntimeError('Installation progress window closed unexpectedly')


def first_login():
    # A standalone guide uses no installation log, watcher or success state.
    app, engine, window = open_window('Progress.qml', {'progress': {'phase': 'guide'}})
    return app.exec() == 0


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--first-login']) or os.geteuid() == 0:
        sys.exit('Run python3 -IB iso/review.py [--first-login] as a regular user.')
    try:
        ok = first_login() if sys.argv[1:] else show('aurora', None)
        sys.exit(0 if ok else 1)
    except (ImportError, RuntimeError) as error:
        sys.exit(f'Cannot open the installation preview: {error}')
