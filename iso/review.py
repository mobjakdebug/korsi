"""Optional Qt host for the sample planner, VM review, progress, offline guides and boot report."""
import json
import os
from pathlib import Path
import stat
import sys


def open_window(scene, properties):
    if not any(os.environ.get(key) for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'QT_QPA_PLATFORM')):
        if scene == 'BootReport.qml':
            raise RuntimeError('Use a graphical terminal or run python3 -B iso/vm_test.py boot-report LOG')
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


def planner_preview():
    from guest import draft

    app, engine, window = open_window('PlannerPreview.qml', {})
    window.printSample.connect(lambda: print(json.dumps(draft(True), sort_keys=True), flush=True))
    return app.exec() == 0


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


def boot_snapshot(path):
    """Read one regular log through the first prompt. Only the CLI summary reaches Qt."""
    from vm_test import boot_report

    def lines(stream):
        # A saved log can also contain a long session after login. Bound the
        # startup input without requiring the rest of the file to fit in memory.
        remaining = 1024 * 1024
        while remaining and (line := stream.readline(remaining)):
            remaining -= len(line)
            yield line
        # The prompt may end at the limit, with console input on that same
        # line. Only check for overflow if the parser still needs more input.
        if not remaining and stream.read(1):
            raise ValueError('Boot log exceeds 1 MiB before the first serial login prompt')

    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError('Choose a regular boot log file')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), 'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('Choose a regular boot log file')
        return boot_report(lines(stream))


def show_boot(path):
    app, engine, window = open_window('BootReport.qml', {'report': boot_snapshot(path)})
    return app.exec() == 0


if __name__ == '__main__':
    boot = len(sys.argv) == 3 and sys.argv[1] == '--boot-report'
    if os.geteuid() == 0 or (not boot and sys.argv[1:] not in ([], ['--planner'], ['--first-login'], ['--install-guide'])):
        sys.exit('Run python3 -IB iso/review.py [--planner | --first-login | --install-guide | --boot-report LOG] as a regular user.')
    try:
        if boot or sys.argv[1:] == ['--planner']:
            sys.path.insert(0, str(Path(__file__).resolve().parent))  # Isolated Python omits the script directory.
            ok = show_boot(Path(sys.argv[2])) if boot else planner_preview()
        else:
            ok = offline_guide(installation=sys.argv[1] == '--install-guide') if sys.argv[1:] else show('aurora', None)
        sys.exit(0 if ok else 1)
    except OSError:
        sys.exit('Could not read the selected file. Check that it exists and is readable.')
    except (ImportError, RuntimeError, ValueError) as error:
        subject = 'boot report' if boot else 'installation preview'
        sys.exit(f'Cannot open the {subject}: {error}')
