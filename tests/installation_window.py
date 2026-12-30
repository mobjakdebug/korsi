"""Exercise the optional PySide6 review window with disposable QEMU replies."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from unittest.mock import patch

os.environ.update(QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software', LC_ALL='C.UTF-8')
from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QAccessible, QGuiApplication
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installer import PROGRESS, counters, install_drives, install_summary, installer, qemu_stats
import review


def exercise(mode, work):
    log = work / 'install.serial.log'
    proof = work / installer.PRECONFIRMATION
    raw = install_summary().replace(b'aurora', b'lab-guest')
    log.write_bytes(raw)
    probes = []
    errors = []

    @contextmanager
    def monitor(path):
        assert path == work

        def query(command):
            probes.append(command)
            if command == 'query-block':
                return install_drives()
            assert command == 'query-blockstats'
            return qemu_stats(counters())
        yield query

    def drive():
        try:
            window, = [w for w in QGuiApplication.topLevelWindows() if isinstance(w, QQuickWindow)]
            assert window.isVisible() and window.property('preview') == (mode == 'preview')
            assert window.property('account') == ('aurora' if mode == 'preview' else 'lab-guest')
            seat = window.activeFocusItem()
            assert seat.objectName() == 'review-target'
            control = QAccessible.queryAccessibleInterface(seat)
            assert control.role() == QAccessible.Role.CheckBox and not control.state().checked
            assert '/dev/vda' in control.text(QAccessible.Text.Description)
            QTest.keyClick(window, Qt.Key_Space)
            assert control.state().checked
            for key in (Qt.Key_Tab, Qt.Key_Tab, Qt.Key_Space, Qt.Key_Tab, Qt.Key_Tab):
                QTest.keyClick(window, key)
            assert window.activeFocusItem().objectName() == 'review-acknowledge'
            assert not proof.exists()
            if mode == 'cancel':
                QTest.keyClick(window, Qt.Key_Escape)
                QTest.keyClick(window, Qt.Key_Escape)
                return
            QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
            QTest.keyClick(window, Qt.Key_Space)
            for _ in range(3):
                QTest.keyClick(window, Qt.Key_Tab)
            assert window.activeFocusItem().objectName() == 'review-next'
            if mode == 'changed':
                log.write_bytes(raw + b'r')
            QTest.keyClick(window, Qt.Key_Space)
            expected = {'changed': 'failed', 'accept': 'recorded', 'preview': ''}[mode]
            assert window.property('outcome') == expected
            assert 'نصب' in window.title()
            assert window.findChild(QObject, 'review-next').property('text') == 'بستن'
            QTest.keyClick(window, Qt.Key_Space)
        except BaseException as error:
            errors.append(error)
            QGuiApplication.exit(1)

    class Host(QGuiApplication):
        def exec(self):
            QTimer.singleShot(100, drive)
            QTimer.singleShot(10000, lambda: self.exit(1))
            code = super().exec()
            if errors:
                raise errors[0]
            return code

    with patch.object(installer, 'qmp', monitor), patch('PySide6.QtGui.QGuiApplication', Host):
        if mode == 'preview':
            assert review.show('aurora', None)
        else:
            try:
                installer.check_before_confirmation(work, forma=True)
            except ValueError as error:
                assert 'cancelled or failed' in str(error) and mode in ('changed', 'cancel'), error
    assert probes == ['query-block', 'query-blockstats'] * {'preview': 0, 'accept': 2, 'changed': 1, 'cancel': 1}[mode]
    assert proof.exists() == (mode == 'accept')
    assert log.read_bytes() == raw + (b'r' if mode == 'changed' else b'')
    if mode == 'accept':
        installer.check_confirmation(json.loads(proof.read_text()), raw + PROGRESS)
    print(f'Installation window: {mode} passed')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run tests with assertions enabled')
    if len(sys.argv) == 1:
        for mode in ('preview', 'cancel', 'changed', 'accept'):
            sp.run([sys.executable, '-IB', __file__, mode], timeout=60, check=True)
    else:
        with tempfile.TemporaryDirectory() as directory:
            exercise(sys.argv[1], Path(directory))
