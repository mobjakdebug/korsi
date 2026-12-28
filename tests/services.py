"""Test the optional GIO helper against real messages on a disposable D-Bus."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import select
import socket
import subprocess as sp
import sys
import time


HOME = Path.home()
LOGIN = 'org.freedesktop.login1'
PORTAL = 'org.freedesktop.portal.Desktop'
HELPER = [sys.executable, '-I', 'session/services.py']


@contextmanager
def fixture(kind, address=None):
    env = dict(os.environ, DBUS_SESSION_BUS_ADDRESS=address) if address else None
    proc = sp.Popen([os.getenv('KORSI_DBUS_PYTHON', sys.executable), 'tests/desktop_bus.py', kind], env=env)
    try:
        name = {'login': LOGIN, 'portal': PORTAL, 'accessibility': 'org.a11y.Bus', 'registry': 'org.a11y.atspi.Registry'}[kind]
        sp.run(['gdbus', 'wait', '--session', '--timeout', '5', name], env=env, check=True)
        yield proc
    finally:
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=4)


def set_host(mode):
    sp.run(['gdbus', 'call', '--session', '--dest', LOGIN, '--object-path', '/org/freedesktop/login1',
            '--method', 'org.korsi.Test.Set', mode], check=True, stdout=sp.DEVNULL, timeout=5)


def helper(action, ok, **changes):
    result = sp.run([*HELPER, action], env={**os.environ, **changes}, capture_output=True, timeout=6)
    assert (result.returncode == 0) == ok and not result.stdout and not result.stderr, (action, result)


def check_accessibility():
    helper('accessibility', False)
    host = os.environ['DBUS_SESSION_BUS_ADDRESS']
    with fixture('accessibility'):
        address = HOME / 'accessibility-address'
        for invalid in ('', 'tcp:host=localhost,port=55', 'unix:path=/bus;unix:path=/fallback',
                        'unix:path=/a\nb', 'unix:path=/a%00b', 'unix:abstract=', host, host.split(',')[0]):
            address.write_text(invalid)
            helper('accessibility', False)
            helper('accessibility', False, AT_SPI_BUS_ADDRESS=invalid)
        # Neither an abandoned socket nor a responsive bus without an AT-SPI
        # registry is enough. Exercise both forms of local Unix address.
        with socket.socket(socket.AF_UNIX) as stalled:
            stalled.bind(str(HOME / 'stalled'))
            stalled.listen()
            helper('accessibility', False, AT_SPI_BUS_ADDRESS=f'unix:path={HOME}/stalled')
        for target in (f'unix:path={HOME}/registry', f'unix:abstract={HOME}/registry'):
            with sp.Popen(['dbus-daemon', '--session', '--address=' + target, '--nofork', '--print-address=1'],
                          stdout=sp.PIPE, text=True) as bus:
                try:
                    valid = bus.stdout.readline().strip()
                    assert valid.split(',')[0] == target
                    address.write_text(valid)
                    helper('accessibility', False)
                    with fixture('registry', valid):
                        result = sp.check_output([*HELPER, 'accessibility'], text=True, timeout=6,
                                                 env=dict(os.environ, KORSI_SAFE='1', KORSI_DEVICES='0'))
                        assert result.strip() == valid
                        address.write_text('invalid')
                        result = sp.check_output([*HELPER, 'accessibility'], text=True, timeout=6,
                                                 env=dict(os.environ, AT_SPI_BUS_ADDRESS=target))
                        assert result.strip() == target
                finally:
                    bus.terminate()
            helper('accessibility', False, AT_SPI_BUS_ADDRESS=valid)
    print('Opt-in AT-SPI registry discovery, explicit addresses, stalled and missing services passed.')


def check_login():
    with sp.Popen([*HELPER, 'watch'], stdin=sp.PIPE, stdout=sp.PIPE, bufsize=0) as watcher:
        def expect(**state):
            deadline = time.monotonic() + 6
            while select.select([watcher.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                row = watcher.stdout.readline()
                assert row, 'login watcher stopped unexpectedly'
                if json.loads(row).items() >= state.items():
                    return
            raise AssertionError(state)

        try:
            expect(available=False)
            with fixture('login'):
                expect(available=True, locked=False)
                helper('lock', False, KORSI_DEVICES='0')
                helper('watch', False, KORSI_DEVICES='0')
                helper('lock', False, KORSI_SAFE='1')
                for mode in ('inactive', 'remote', 'other-user', 'tty', 'greeter', 'locked'):
                    set_host(mode)
                    helper('lock', False)
                assert not (HOME / 'locks').exists()
                set_host('denied')
                helper('lock', False)
                set_host('ignore')
                helper('lock', True)
                set_host('active')
                helper('lock', True, XDG_SESSION_ID='unrelated')
                expect(locked=True)
                assert (HOME / 'locks').read_text().splitlines() == ['denied', 'ignore', 'active']
                set_host('sleep')
                expect(sleeping=True)
                set_host('resume')
                expect(sleeping=False)
                set_host('active')
                expect(available=True, locked=False)
            expect(available=False, locked=False, sleeping=False)
            with fixture('login'):
                expect(available=True)
        finally:
            watcher.stdin.close()
            watcher.wait(timeout=4)
        assert watcher.returncode == 0
    print('Local login checks, rejected requests, lock hints, sleep and service replacement passed.')


def check_portal():
    helper('open', False, KORSI_SAFE='1')
    helper('rpm', False, KORSI_SAFE='1')
    helper('installer', False, KORSI_SAFE='1')
    helper('open', False)  # No portal available.
    with fixture('portal'):
        selected = HOME / 'My طرح #1.json'
        rpm = HOME / 'My بسته‌های کرسی #1.rpm'
        for action, mode, expected in [
            ('rpm', rpm.as_uri(), {'path': str(rpm)}),
            ('installer', rpm.with_suffix('.AppImage').as_uri(), {'path': str(rpm.with_suffix('.AppImage'))}),
            ('installer', 'file:///tmp/Setup.EXE', {'path': '/tmp/Setup.EXE'}),
            ('installer', 'file:///tmp/sample.deb', {'path': '/tmp/sample.deb'}),
            ('installer', selected.as_uri(), {'path': None}),
            ('installer', 'file://remote/setup.msi', {'path': None}),
            ('installer', 'cancel', {'cancelled': True}),
            ('rpm', selected.as_uri(), {'path': None}),
            ('rpm', 'file://remote/package.rpm', {'path': None}),
            ('rpm', 'file:///tmp/hidden%E2%80%AE.rpm', {'path': None}),
            ('rpm', 'cancel', {'cancelled': True}),
            ('open', rpm.as_uri(), {'path': None}),
            ('open', selected.as_uri(), {'path': str(selected)}),
            ('save', selected.as_uri(), {'path': str(selected)}),
            ('open', 'cancel', {'cancelled': True}),
            ('save', 'escape', {'cancelled': True}),
            ('open', 'error', {}),
            ('open', 'file:///tmp/test.json\nfile:///bad.json', {'path': None}),
            ('open', 'file://remote/example.json', {'path': None}),
            ('save', 'file:////remote/example.json', {'path': None}),
            ('open', 'file:///x%00.json', {'path': None}),
            ('open', 'file:///bad%ff.json', {'path': None}),
            ('open', 'file:///bad%xx.json', {'path': None}),
            ('save', 'file:///name.txt', {'path': None}),
            ('open', 'https://example.org/theme.json', {'path': None}),
            ('open', 'wait', {'cancelled': True}),
            ('open', 'exit', {})
        ]:
            (HOME / 'portal-open').unlink(missing_ok=True)
            (HOME / 'portal-mode').write_text(mode)
            with sp.Popen([*HELPER, action], stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE) as proc:
                if mode == 'wait':
                    deadline = time.monotonic() + 5
                    while not (HOME / 'portal-open').exists():
                        assert time.monotonic() < deadline and proc.poll() is None
                        time.sleep(0.02)
                    proc.stdin.write(b'cancel\n')
                    proc.stdin.flush()
                try:
                    proc.wait(timeout=6)
                except sp.TimeoutExpired:
                    proc.kill()
                    raise
                stdout, stderr = proc.communicate()
                assert not proc.returncode and not stderr, (mode, proc.returncode, stderr)
                assert json.loads(stdout) == expected, (mode, stdout)
                if mode == 'wait':
                    assert (HOME / 'portal-closed').exists()
        assert not selected.exists(), 'The chooser must never create the destination itself'
    print('Portal open, save, cancellation, service loss and local URI validation passed.')


@contextmanager
def service(binary, name):
    prefix = Path(os.environ.get('KORSI_TEST_PORTAL_DIR', '/usr/libexec'))
    with (HOME / (binary + '.log')).open('w+') as log:
        process = sp.Popen([str(prefix / binary)], stdout=log, stderr=sp.STDOUT)
        try:
            sp.run(['gdbus', 'wait', '--session', '--timeout', '10', name], check=True)
            yield
        except BaseException:
            log.seek(0)
            print(log.read()[-800:], file=sys.stderr)
            raise
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=5)


def check_gtk():
    # Use the real front and back ends. The ordinary test above uses a mock
    # portal on a different bus so it can also exercise invalid responses.
    config = Path(os.environ['XDG_CONFIG_HOME']) / 'xdg-desktop-portal'
    config.mkdir(parents=True)
    (config / 'portals.conf').write_text('[preferred]\ndefault=gtk\n')
    os.environ['XDG_DATA_DIRS'] = '/usr/local/share:/usr/share'
    target = HOME / 'studio test.json'
    new = HOME / 'new.json'
    rpm = HOME / 'test package.rpm'
    installer = HOME / 'test program.AppImage'
    installer.write_bytes(b'installer fixture')
    target.write_text('{}')
    rpm.write_bytes(b'chooser fixture')
    with ExitStack() as stack:
        stack.enter_context(service('xdg-permission-store', 'org.freedesktop.impl.portal.PermissionStore'))
        stack.enter_context(service('xdg-desktop-portal-gtk', 'org.freedesktop.impl.portal.desktop.gtk'))
        stack.enter_context(service('xdg-desktop-portal', PORTAL))
        for action, title, cancel in [('open', 'Import Korsi design', False), ('save', 'Export Korsi design', True),
                                      ('save', 'Export Korsi design', False), ('rpm', 'Open RPM', False),
                                      ('installer', 'Korsi Software', False)]:
            with sp.Popen([*HELPER, action], stdin=sp.PIPE, stdout=sp.PIPE) as proc:
                try:
                    window = sp.check_output(['xdotool', 'search', '--sync', '--onlyvisible', '--name',
                                              title], text=True, timeout=7).splitlines()[0]
                    path = {'open': target, 'save': new, 'rpm': rpm, 'installer': installer}[action]
                    events = [('windowfocus', window)]
                    if cancel:
                        events.append(('key', 'Escape'))
                    else:
                        events.extend([('key', 'ctrl+a' if action == 'save' else 'ctrl+l'),
                                       ('type', str(path)), ('key', 'Return')])
                    for event in events:
                        sp.run(['xdotool', *event], check=True, timeout=5)
                        time.sleep(0.3)
                    proc.wait(timeout=6)
                    expected = {'cancelled': True} if cancel else {'path': str(path)}
                    result = proc.stdout.read()
                    assert proc.returncode == 0 and json.loads(result) == expected, (action, proc.returncode, result)
                finally:
                    if proc.poll() is None:
                        proc.kill()
        assert target.read_text() == '{}' and not new.exists() and rpm.read_bytes() == b'chooser fixture'
        assert installer.read_bytes() == b'installer fixture'
    print('Real GTK JSON, RPM and AppImage file selection, SaveFile and Escape cancellation passed on a private X server.')


if __name__ == '__main__':
    if os.environ.get('KORSI_TEST_BUS') != '1' or str(HOME) != os.getenv('XDG_RUNTIME_DIR'):
        sys.exit('Use tools/services-check.sh')
    os.environ.update(DBUS_SYSTEM_BUS_ADDRESS=os.environ['DBUS_SESSION_BUS_ADDRESS'], KORSI_DEVICES='1', KORSI_SAFE='0')
    if sys.argv[1:] == ['--gtk']:
        check_gtk()
    else:
        check_accessibility()
        check_login()
        check_portal()
