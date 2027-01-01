"""Exercise the optional PySide6 windows with disposable QEMU replies and logs."""
from contextlib import contextmanager, redirect_stdout
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from unittest.mock import patch

os.environ.update(QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software', LC_ALL='C.UTF-8')
from PySide6.QtCore import QEvent, QFileSystemWatcher, QObject, Qt, QTimer
from PySide6.QtGui import QAccessible, QGuiApplication, QKeyEvent
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QSignalSpy, QTest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installer import PROGRESS, counters, initial_summary, install_drives, install_summary, installer, qemu_stats
import guest
import review


def persian_key(window, letter, modifiers=Qt.ControlModifier, *, repeat=False):
    # With just the ir layout Qt delivers a Unicode key, outside QTest.keyClick's ASCII table.
    if modifiers & Qt.ControlModifier:
        QTest.keyPress(window, Qt.Key_Control)
    for kind in (QEvent.KeyPress, QEvent.KeyRelease):
        QGuiApplication.sendEvent(window, QKeyEvent(kind, ord(letter), modifiers, '', repeat))
    if modifiers & Qt.ControlModifier:
        QTest.keyRelease(window, Qt.Key_Control)


def exercise(mode, work):
    log = work / 'install.serial.log'
    proof = work / installer.PRECONFIRMATION
    raw = install_summary().replace(b'aurora', b'lab-guest')
    startup_prefix = initial_summary(True).split(installer.MEDIA_VERIFIED)[0]
    review_started = installer.MEDIA_VERIFIED + b'\n' + installer.PLANNER_STARTED + b'\n'
    review_stopped = b'KORSI_PLANNER_EXIT=69\r\n' + installer.PLANNER_STOPPED + b'\r\n'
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
            screen = window.screen().size()
            original = window.size()
            assert window.width() == int(screen.width() * .9)
            assert window.height() == min(screen.height() - 64, int(screen.height() * .9))
            if mode in ('planner', 'planner-cancel'):
                def part(name):
                    return window.findChild(QObject, name)

                assert window.title() == 'Korsi · Disk planner preview'
                assert window.activeFocusItem() == part('plan-next') and not part('review-target').isVisible()
                radio = QAccessible.queryAccessibleInterface(part('plan-persian'))
                assert radio.role() == QAccessible.Role.RadioButton and not radio.state().checked
                persian_key(window, 'م')
                assert radio.state().checked and 'پیش‌نمایش' in window.title()
                QTest.keyClick(window, Qt.Key_F11)
                QTest.qWait(60)
                assert window.visibility() == QQuickWindow.FullScreen and window.size() == screen
                assert 'F11' in part('install-fullscreen').property('hint')
                part('install-fullscreen').click()
                QTest.qWait(60)
                assert window.visibility() == QQuickWindow.Windowed and window.size() == original
                assert radio.state().checked
                part('plan-next').click()
                disk = part('review-target')
                assert disk.hasActiveFocus() and not disk.property('checked') and not part('plan-next').isEnabled()
                persian_key(window, 'ن')
                assert part('keyboard-exercise').hasActiveFocus()
                QTest.keyClick(window, Qt.Key_Escape)
                assert disk.hasActiveFocus() and not disk.property('checked')
                QTest.keyClick(window, Qt.Key_Space)
                part('plan-next').click()
                assert part('plan-layout').isVisible() and part('plan-back').hasActiveFocus()
                if mode == 'planner-cancel':
                    persian_key(window, 'ص')
                else:
                    QTest.keyClick(window, Qt.Key_Tab)
                    assert window.activeFocusItem() == part('plan-next')
                    QTest.keyClick(window, Qt.Key_Space)
                assert not window.isVisible()
                return
            if mode == 'boot':
                assert window.title() == 'Korsi · Boot report'
                assert not window.findChild(QFileSystemWatcher)
                assert window.activeFocusItem().objectName() == 'boot-close'
                heading = window.findChild(QObject, 'boot-heading')
                assert heading.property('text') == 'Emergency mode recorded'
                assert window.findChild(QObject, 'boot-prompt').property('text') == 'Login prompt: seen'
                assert 'private' not in heading.property('message')
                window.resize(380, 350)
                QGuiApplication.processEvents()
                for letter in 'ملص':
                    persian_key(window, letter, Qt.NoModifier)
                    persian_key(window, letter, repeat=True)
                assert window.isVisible() and window.title() == 'Korsi · Boot report'
                persian_key(window, 'م')
                assert heading.property('text') == 'حالت اضطراری ثبت شد'
                assert window.activeFocusItem().objectName() == 'boot-close'
                assert window.findChild(QObject, 'boot-timeouts').property('text').endswith('۱')
                pane = window.findChild(QObject, 'boot-content')
                assert pane.property('contentHeight') > pane.height()
                QTest.keyClick(window, Qt.Key_PageDown)
                assert pane.property('contentY') > 0
                QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                assert pane.property('contentY') == 0
                persian_key(window, 'ص')
                assert not window.isVisible()
                return
            if mode in ('guide', 'steps'):
                assert window.property('phase') == mode
                assert window.property('standaloneGuide') == (mode == 'guide')
                assert window.property('showSteps') == (mode == 'steps')
                assert window.title() == ('Korsi · First login' if mode == 'guide' else 'Korsi · Full install guide')
                assert window.activeFocusItem().objectName() == 'progress-close'
                window.resize(380, 350)
                QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                assert ('نخستین ورود' if mode == 'guide' else 'راهنمای نصب کامل') in window.title()
                QTest.keyClick(window, Qt.Key_G, Qt.ControlModifier)
                persian_key(window, 'ل')
                assert not window.property('stepsOpen')
                assert window.property('showSteps') == (mode == 'steps')
                QTest.keyClick(window, Qt.Key_PageDown)
                assert window.findChild(QObject, 'progress-content').property('contentY') > 0
                if mode == 'guide':
                    persian_key(window, 'ص')
                else:
                    QTest.keyClick(window, Qt.Key_W, Qt.ControlModifier)
                assert not window.isVisible()
                return
            if mode in ('startup', 'stopped', 'progress'):
                def expect(phase):
                    if window.property('phase') != phase:
                        assert QSignalSpy(window.phaseChanged).wait(2500), window.property('phase')
                    assert window.property('phase') == phase, window.property('phase')

                def append(data):
                    with log.open('ab') as stream:
                        stream.write(data)

                if mode in ('startup', 'stopped'):
                    assert window.property('startup') and window.title() == 'Korsi · Installer startup'
                    expect('startup')
                    page = window.findChild(QObject, 'progress-startup').property('item')
                    assert page.property('task') == 'linux' and not proof.exists()
                    watcher = window.findChild(QFileSystemWatcher)
                    assert watcher.files() == [str(log)]
                    window.resize(380, 350)
                    QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                    assert 'راه‌اندازی' in window.title()
                    append(review_started)
                    assert QSignalSpy(window.progressChanged).wait(2500)
                    assert page.property('task') == 'planner'
                    QTest.keyClick(window, Qt.Key_G, Qt.ControlModifier)
                    assert not window.property('showSteps')
                    title = window.findChild(QObject, 'startup-heading')
                    pane = window.findChild(QObject, 'progress-content')
                    assert 'فورما' in title.property('text')
                    # Finish the translated layout before measuring the scroll position.
                    assert not window.grabWindow().isNull()
                    QTest.keyClick(window, Qt.Key_PageDown)
                    offset = pane.property('contentY')
                    assert offset > 0
                    if mode == 'stopped':
                        append(review_stopped[:-1])
                        QTest.qWait(350)
                        assert page.property('task') == 'planner' and page.property('reason') == ''
                        assert abs(pane.property('contentY') - offset) < 1
                        assert watcher.files() == [str(log)]
                        append(review_stopped[-1:])
                        assert QSignalSpy(window.progressChanged).wait(2500)
                        assert page.property('task') == 'stopped' and page.property('reason') == 'writes'
                        assert pane.property('contentY') == 0
                        detail = window.findChild(QObject, 'startup-detail')
                        assert window.property('warning') and 'نوشتن' in detail.property('text')
                        QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                        assert 'unexpected writes or discards' in detail.property('text')
                    else:
                        rest = initial_summary(True).removeprefix(startup_prefix + review_started)
                        prompt, summary = rest.split(installer.PLANNER_REVIEWED + b'\n')
                        append(prompt + installer.PLANNER_REVIEWED)
                        QTest.qWait(350)
                        assert page.property('task') == 'planner' and abs(pane.property('contentY') - offset) < 1
                        append(b'\n')
                        assert QSignalSpy(window.progressChanged).wait(2500)
                        assert page.property('task') == 'reviewed' and 'کنسول سریال' in title.property('message')
                        assert pane.property('contentY') == 0 and watcher.files() == [str(log)]
                        assert window.activeFocusItem().objectName() == 'progress-close'
                        QTest.keyClick(window, Qt.Key_G, Qt.ControlModifier)
                        assert not window.property('showSteps')
                        QTest.keyClick(window, Qt.Key_PageDown)
                        assert pane.property('contentY') > 0
                        append(summary)
                        assert QSignalSpy(window.progressChanged).wait(2500)
                        assert page.property('task') == 'summary' and pane.property('contentY') == 0
                        old = log.read_bytes()
                        QTest.keyClick(window, Qt.Key_G, Qt.ControlModifier)
                        assert window.property('showSteps') and 'راهنمای نصب کامل' in window.title()
                        assert not watcher.files() and not watcher.directories()
                        QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                        assert window.findChild(QObject, 'steps-keep').property('example') == '[ ] DISK: 512 MiB (vdb)'
                        QTest.keyClick(window, Qt.Key_Escape)
                        assert window.isVisible() and not window.property('showSteps')
                        assert window.findChild(QObject, 'progress-startup').property('item').property('task') == 'summary'
                        persian_key(window, 'ل')
                        assert window.property('showSteps')
                        persian_key(window, 'م')
                        assert 'راهنمای نصب کامل' in window.title()
                        persian_key(window, 'ل')
                        assert not window.property('showSteps') and 'راه‌اندازی' in window.title()
                        assert window.activeFocusItem().objectName() == 'progress-close'
                        assert log.read_bytes() == old
                    assert not window.property('showGuide')
                    assert not watcher.files() and not watcher.directories()
                    assert not window.findChild(QObject, 'progress-bar').isVisible()
                    QTest.keyClick(window, Qt.Key_Escape)
                    return

                expect('preparing')
                assert window.activeFocusItem().objectName() == 'progress-close'
                append(b'Downloading packages\r\n')
                expect('reading')
                note = window.findChild(QObject, 'progress-note')
                assert 'No internet is needed' in note.property('text')
                # Both messages produce the same reading state. Wait for the
                # file observation, even if Qt elides the identical assignment.
                observed = QSignalSpy(window.findChild(QTimer).timeout)
                append(b'Preparing transaction from installation source\r\nConfiguring xkeyboard-config.noarch\r\n')
                assert observed.wait(2500)
                assert window.property('phase') == 'reading' and 'Downloading' in note.property('text')
                assert not window.findChild(QObject, 'progress-bar').isVisible()
                append(b'Installing foo.noarch (1/3)\r\n')
                expect('installing')
                assert 'Downloading' not in note.property('text')
                bar = window.findChild(QObject, 'progress-bar')
                count = window.findChild(QObject, 'progress-count')
                assert bar.property('value') == 1 and count.property('text') == 'Package 1 of 3'
                assert QAccessible.queryAccessibleInterface(bar).role() == QAccessible.Role.ProgressBar
                window.resize(380, 350)
                QTest.keyClick(window, Qt.Key_L, Qt.ControlModifier)
                assert 'نصب' in window.title() and count.property('text') == 'بستهٔ ۱ از ۳'
                append(b'Installing app.x86_64 (2/3)\r\nInstalling z.noarch (3/3)\r\n')
                assert QSignalSpy(window.progressChanged).wait(2500)
                assert bar.property('value') == 3
                assert window.property('phase') == 'installing'
                pane = window.findChild(QObject, 'progress-content')
                assert pane.property('contentHeight') > pane.height()
                QTest.keyClick(window, Qt.Key_PageDown)
                assert pane.property('contentY') > 0
                QTest.keyClick(window, Qt.Key_PageUp)
                assert pane.property('contentY') == 0
                append(b'Configuring grub2-common.noarch\r\n')
                expect('configuring')
                package = window.findChild(QObject, 'progress-configuring')
                assert not bar.isVisible() and package.isVisible()
                assert package.property('text') == '\u2066grub2-common.noarch\u2069'
                append(b'Installing boot loader\r\nGenerating initramfs\r')
                assert QSignalSpy(window.progressChanged).wait(2500)
                heading = window.findChild(QObject, 'progress-heading')
                assert not package.isVisible() and heading.property('text') == 'نصب راه‌انداز سیستم'
                append(b'\n')
                assert QSignalSpy(window.progressChanged).wait(2500)
                assert heading.property('text') == 'ساخت تصویر راه‌اندازی'
                assert not bar.isVisible() and window.property('phase') == 'configuring'
                append(installer.INSTALLATION_VERIFIED + b'\r\n')
                expect('verified')
                assert not bar.isVisible() and not package.isVisible()
                append(b'Installation complete. Press ENTER to quit\r\n')
                expect('finish')
                append(b'reboot: Power down\r\n')
                expect('poweroff')
                assert not window.property('showGuide')
                assert not (work / 'install.passed').exists()
                (work / 'install.passed').touch()
                expect('passed')
                assert window.property('showGuide') and not window.property('standaloneGuide')
                log.write_bytes(b'other guest')
                expect('unavailable')
                assert not window.property('showGuide')
                QTest.keyClick(window, Qt.Key_Escape)
                return
            assert window.isVisible() and window.property('preview') == (mode == 'preview')
            assert window.property('account') == ('aurora' if mode == 'preview' else 'lab-guest')
            seat = window.activeFocusItem()
            assert seat.objectName() == 'review-target'
            control = QAccessible.queryAccessibleInterface(seat)
            assert control.role() == QAccessible.Role.CheckBox and not control.state().checked
            assert '/dev/vda' in control.text(QAccessible.Text.Description)
            persian_key(window, 'م')
            assert 'بازبینی نصب' in window.title() and window.activeFocusItem() == seat
            assert not control.state().checked and not proof.exists()
            persian_key(window, 'م')
            assert window.title() == 'Korsi · Installation review'
            QTest.keyClick(window, Qt.Key_Space)
            assert control.state().checked
            for key in (Qt.Key_Tab, Qt.Key_Tab, Qt.Key_Space, Qt.Key_Tab, Qt.Key_Tab, Qt.Key_Tab):
                QTest.keyClick(window, key)
            assert window.activeFocusItem().objectName() == 'review-acknowledge'
            assert not proof.exists()
            if mode == 'cancel':
                QTest.keyClick(window, Qt.Key_Escape)
                assert window.isVisible() and window.activeFocusItem() == seat
                persian_key(window, 'ص')
                assert not window.isVisible()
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
            QTimer.singleShot(30000, lambda: self.exit(1))
            code = super().exec()
            if errors:
                raise errors[0]
            return code

    with patch.object(installer, 'qmp', monitor), patch('PySide6.QtGui.QGuiApplication', Host):
        if mode in ('planner', 'planner-cancel'):
            with patch.object(guest, 'inspect', side_effect=AssertionError('Unexpected disk inspection')), \
                    patch.object(installer, 'console', side_effect=AssertionError('Unexpected console')), \
                    redirect_stdout(StringIO()) as output:
                assert review.planner_preview()
            expected = json.dumps(guest.draft(True), sort_keys=True) + '\n' if mode == 'planner' else ''
            assert output.getvalue() == expected
            assert not probes and list(work.iterdir()) == [log] and log.read_bytes() == raw
            print(f'Installation window: {mode} passed')
            return
        if mode == 'boot':
            snapshot = (b'[ TIME ] Timed out waiting for device private.\r\nYou are in emergency mode.\r\n'
                        b'private-host login: private-user\r\nKernel panic - not syncing: private session\n')
            log.write_bytes(snapshot)
            with patch('PySide6.QtCore.QFileSystemWatcher', side_effect=AssertionError('Unexpected watcher')), \
                    patch.object(installer, 'console', side_effect=AssertionError('Unexpected console')):
                assert review.show_boot(log)
            assert not probes and log.read_bytes() == snapshot and list(work.iterdir()) == [log]
            print('Installation window: boot report passed')
            return
        if mode in ('guide', 'steps'):
            with patch('PySide6.QtCore.QFileSystemWatcher', side_effect=AssertionError('Unexpected watcher')), \
                    patch.object(installer, 'console', side_effect=AssertionError('Unexpected console')):
                assert review.offline_guide(installation=mode == 'steps')
            assert not probes and not proof.exists() and log.read_bytes() == raw
            print(f'Installation window: offline {mode} passed')
            return
        if mode in ('startup', 'stopped'):
            log.write_bytes(startup_prefix)
            with patch('sys.argv', ['vm_test.py', 'startup', '--forma', str(work)]):
                installer.main()
            expected = startup_prefix + review_started + review_stopped if mode == 'stopped' else initial_summary(True)
            assert not probes and not proof.exists() and log.read_bytes() == expected
            assert not (work / 'install.passed').exists()
            print(f'Installation window: {mode} passed')
            return
        if mode == 'progress':
            record = json.dumps({'disks': counters(), 'serial_bytes': len(raw),
                                 'serial_sha256': hashlib.sha256(raw).hexdigest()})
            proof.write_text(record)
            log.write_bytes(raw + PROGRESS)
            with patch('sys.argv', ['vm_test.py', 'progress', '--forma', str(work)]):
                installer.main()
            assert not probes and proof.read_text() == record and log.read_bytes() == b'other guest'
            print('Installation window: progress passed')
            return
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
        for mode in ('planner', 'planner-cancel', 'preview', 'cancel', 'changed', 'accept', 'startup', 'stopped',
                     'progress', 'guide', 'steps', 'boot'):
            sp.run([sys.executable, '-IB', __file__, mode], timeout=60, check=True)
    else:
        with tempfile.TemporaryDirectory() as directory:
            exercise(sys.argv[1], Path(directory))
