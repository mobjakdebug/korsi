"""Optional Qt host for the VM review, progress monitor and offline guides."""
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


def follow(work, read, *, startup=False):
    """Observe file changes only. The installer keeps running when this window closes."""
    from PySide6.QtCore import QFileSystemWatcher, QTimer

    app, engine, window = open_window('Progress.qml', {'progress': read(), 'startup': startup})
    watcher = QFileSystemWatcher(window)
    paths = [str(work), str(work / 'install.serial.log')]
    if not startup:
        paths.append(str(work / 'before-install.json'))
    if watcher.addPaths(paths):
        raise RuntimeError('Could not watch the installer files')
    timer = QTimer(window)
    timer.setSingleShot(True)
    timer.setInterval(150)
    finished = False

    def update():
        nonlocal finished
        try:
            if set(watcher.files()) != set(paths[1:]) or watcher.directories() != paths[:1]:
                raise ValueError('An installer file was removed')
            state = read()
        except (OSError, ValueError):
            state = {'phase': 'unavailable'}
        # Account entry and the later installation have their own review and
        # monitoring requirements. Stop observing at the first summary.
        if startup and (state.get('task') in ('summary', 'stopped') or state['phase'] == 'attention'):
            finished = True
            watcher.removePaths(paths)
        window.setProperty('progress', state)

    def schedule():
        if not finished and not timer.isActive():
            timer.start()

    timer.timeout.connect(update)
    watcher.fileChanged.connect(schedule)
    watcher.directoryChanged.connect(schedule)
    update()
    if app.exec() != 0:
        raise RuntimeError('Installation progress window closed unexpectedly')


def offline_guide(*, installation=False):
    # A standalone guide uses no installation log, watcher or success state.
    phase = 'steps' if installation else 'guide'
    app, engine, window = open_window('Progress.qml', {'progress': {'phase': phase}})
    return app.exec() == 0


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--first-login'], ['--install-guide']) or os.geteuid() == 0:
        sys.exit('Run python3 -IB iso/review.py [--first-login | --install-guide] as a regular user.')
    try:
        ok = offline_guide(installation=sys.argv[1] == '--install-guide') if sys.argv[1:] else show('aurora', None)
        sys.exit(0 if ok else 1)
    except (ImportError, RuntimeError) as error:
        sys.exit(f'Cannot open the installation preview: {error}')
