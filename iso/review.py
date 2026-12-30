"""Optional Qt host for the disposable VM review. Run directly for sample data only."""
import os
from pathlib import Path
import sys


def show(account, record):
    if not any(os.environ.get(key) for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'WAYLAND_SOCKET', 'QT_QPA_PLATFORM')):
        raise RuntimeError('Use a graphical terminal or run check-writes without --forma')
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuick import QQuickWindow  # Register the window type before loading the scene.

    app = QGuiApplication([sys.argv[0]])
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({'account': account, 'preview': record is None})
    engine.load(str(Path(__file__).with_name('Review.qml').resolve()))
    if not engine.rootObjects():
        raise RuntimeError('Could not open the installation review')
    window: QQuickWindow = engine.rootObjects()[0]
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


if __name__ == '__main__':
    if len(sys.argv) != 1 or os.geteuid() == 0:
        sys.exit('Run python3 -IB iso/review.py as a regular user for a preview with sample disks.')
    try:
        sys.exit(0 if show('aurora', None) else 1)
    except (ImportError, RuntimeError) as error:
        sys.exit(f'Cannot open the installation preview: {error}')
