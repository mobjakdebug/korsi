"""Quickshell and Rust end-to-end checks. Run through tools/host-check.sh."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess as sp
import sys
import tempfile
import time


def run(*args):
    return sp.check_output(args, text=True, timeout=10).strip()


def xdo(*args):
    return run('xdotool', *map(str, args))


def profile():
    return json.loads(run('./korsi', 'profile', 'export'))


@contextmanager
def process(*args, cwd=None):
    with sp.Popen(args, cwd=cwd, stdout=sp.PIPE, stderr=sp.STDOUT) as child:
        startup = b''
        try:
            if args[0] == './korsi':
                # Quickshell can need a cold QML cache build on slower hosts.
                # Its load event is a better startup barrier than a fixed delay.
                deadline = time.monotonic() + 12
                with selectors.DefaultSelector() as ready:
                    ready.register(child.stdout, selectors.EVENT_READ)
                    while b'Configuration Loaded' not in startup:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not ready.select(remaining):
                            raise RuntimeError('Timed out loading the preview')
                        block = os.read(child.stdout.fileno(), 4096)
                        if not block:
                            raise RuntimeError('Preview closed during startup')
                        startup += block
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                output = (startup + child.communicate(timeout=5)[0]).decode(errors='replace')
            except sp.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            if args[0] == './korsi':
                if output.count('Configuration Loaded') != 1 or re.search(r'WARN|ERROR|TypeError', output):
                    raise RuntimeError(output)


@contextmanager
def preview(weston_window, command='customize', *, cwd=None):
    with process('./korsi', command, cwd=cwd) as child:
        time.sleep(0.55)  # First frame, profile read and opening transition.
        if child.poll() is not None:
            raise RuntimeError('Preview closed at startup')
        window = weston_window or xdo('search', '--sync', '--onlyvisible', '--name', 'Korsi Desktop').splitlines()[0]
        if '1440x900' not in xdo('getwindowgeometry', window):
            raise RuntimeError('Unexpected test surface size')
        xdo('windowfocus', window)
        yield window
        if child.poll() is not None:
            raise RuntimeError('Preview closed during test')


def click(window, x, y):
    xdo('mousemove', '--window', window, x, y, 'click', '1')
    time.sleep(0.12)


def key(sequence):
    xdo('key', '--clearmodifiers', sequence)
    time.sleep(0.3)


def check(host, home):
    config = home / 'korsi/preview'
    active = config / 'current.json'
    assert not active.exists()
    # Replace an entry point on a private copy, as an update would. A live
    # QML reload here would discard the two unsaved edits before Ctrl+S.
    copy = home / 'application'
    copy.mkdir()
    for name in ('korsi', 'shell.qml'):
        shutil.copy2(name, copy)
    for name in ('apps', 'assets', 'forma', 'lahaf', 'session', 'settings', 'shell', 'themes',
                 'build/qt', 'quickshell', 'korsi-core'):
        if Path(name).exists():
            (copy / name).parent.mkdir(exist_ok=True)
            (copy / name).symlink_to(Path(name).resolve())
    with preview(host, cwd=copy) as win:
        click(win, 984, 353)  # Tide
        click(win, 1075, 595)  # Depth
        changed = copy / 'shell.qml.new'
        changed.write_bytes((copy / 'shell.qml').read_bytes() + b'\n// Updated entry point.\n')
        changed.replace(copy / 'shell.qml')
        time.sleep(0.6)
        assert not active.exists()
        key('ctrl+s')
        first = profile()
        assert first['theme'] == 'tide' and first['wallpaper'] == 'depth', first
        click(win, 252, 540)  # Profiles
        click(win, 959, 286)  # Save a copy
        xdo('type', 'Night desk')
        key('Return')
        assert json.loads(run('./korsi', 'profile', 'export', 'Night desk')) == first
        click(win, 1139, 286)  # Export to the suggested path
        key('Return')
        exported = home / 'korsi-design.json'
        assert json.loads(exported.read_text()) == first
        # A second editor updates the library. A stale remove confirmation
        # must reload it and leave both copies (and the active design) intact.
        run('./korsi', 'profile', 'copy', 'Workday')
        click(win, 1240, 399)
        key('Tab')  # Cancel is focused before a destructive action.
        key('space')
        assert run('./korsi', 'profile', 'list').splitlines()[-2:] == ['Workday', 'Night desk']
        assert profile() == first
        for name in ['terminal', 'files', 'editor', 'settings', 'welcome']:
            key('ctrl+space')
            xdo('type', name)
            key('Return')
            key('ctrl+w')

    with preview(host) as win:
        click(win, 1075, 519)  # Orbit; the loaded theme must survive this change.
        key('ctrl+s')
        second = profile()
        assert second == dict(first, wallpaper='orbit'), second

        # A directory in place of the staging file simulates a failed write.
        blocked = config / '.current.json.tmp'
        blocked.mkdir()
        click(win, 1168, 293)  # Porcelain
        key('ctrl+s')
        assert profile() == second
        blocked.rmdir()
        key('ctrl+shift+z')  # Failed draft is recoverable
        key('ctrl+z')
        click(win, 1075, 595)
        key('ctrl+s')
        assert profile() == first, 'The failed theme edit was not rolled back'
        # A separate terminal changes the saved design during this edit.
        run('./korsi', 'profile', 'apply', 'canvas')
        click(win, 1075, 519)
        key('ctrl+s')
        assert profile()['layout'] == 'canvas', 'Stale editor overwrote another design'
        key('ctrl+shift+z')
        key('ctrl+s')
        assert profile() == second
        click(win, 252, 540)
        click(win, 1063, 286)  # Import the exported JSON as a draft
        key('Return')
        assert profile() == second
        key('ctrl+s')
        assert profile() == first

    with preview(host, 'safe-mode') as win:
        click(win, 1168, 293)
        key('ctrl+s')
        assert profile() == first

    active.write_text('{broken', encoding='utf-8')
    backup = config / 'previous.json'
    previous = backup.read_bytes()
    assert json.loads(previous) == second
    with preview(host) as win:
        click(win, 1168, 341)  # Notice above the inspector
        key('ctrl+s')
        assert active.read_text(encoding='utf-8') == '{broken'
        click(win, 252, 540)
        click(win, 1000, 340)  # Recover previous design
        backup.write_text(json.dumps(first), encoding='utf-8')
        key('Tab')
        key('space')  # Reject a different backup after opening the dialog.
        assert active.read_text(encoding='utf-8') == '{broken'
    backup.write_bytes(previous)
    with preview(host) as win:
        click(win, 252, 540)
        click(win, 1000, 340)
        key('space')  # Cancel by default.
        assert active.read_text(encoding='utf-8') == '{broken'
        click(win, 1000, 340)
        key('Tab')
        key('space')
    assert profile() == second

    # A broken library can be repaired without changing the active desktop.
    library = home / 'korsi/profiles/current.json'
    library.write_text('bad library', encoding='utf-8')
    with preview(host) as win:
        click(win, 252, 540)
        click(win, 1185, 393)  # Restore library
        key('Escape')
        assert library.read_text(encoding='utf-8') == 'bad library'
        click(win, 1185, 393)
        key('Tab')
        key('space')
        assert run('./korsi', 'profile', 'list').splitlines()[4:] == ['Night desk']
        assert json.loads(run('./korsi', 'profile', 'export', 'Night desk')) == first
        assert profile() == second

    # The Settings window shares Studio's saved base and recovery path.
    with preview(host, 'settings'):
        key('End')
        key('Up')  # Accessibility
        key('Right')
        key('space')
        run('./korsi', 'profile', 'apply', 'focus')
        key('Escape')
        key('Tab')
        key('Tab')
        key('space')  # Apply against a stale base
        assert profile()['layout'] == 'focus', 'Settings overwrote a newer design'
        key('ctrl+shift+z')
        key('ctrl+s')
        assert profile() == dict(second, theme='contrast')
        key('Escape')


def main():
    if not os.environ.get('DISPLAY') or os.environ.get('KORSI_TEST_XVFB') != '1':
        sys.exit('Run tools/host-check.sh to create an isolated display.')
    mode = sys.argv[1]
    with tempfile.TemporaryDirectory(prefix='korsi-host-') as temp, ExitStack() as stack:
        home = Path(temp)
        os.environ.update(HOME=temp, XDG_CONFIG_HOME=temp, XDG_RUNTIME_DIR=temp,
                          CARGO_TARGET_DIR=str(Path(os.environ.get('CARGO_TARGET_DIR') or 'target').resolve()),
                          XDG_CACHE_HOME=str(home / 'cache'), XDG_DATA_HOME=str(home / 'data'),
                          QT_QPA_PLATFORM='xcb', QT_QUICK_BACKEND='software', KORSI_HOST='qs', NO_COLOR='1')
        host = None
        if mode == 'wayland':
            log = home / 'weston.log'
            stack.enter_context(process('weston', '-B', 'x11', '--shell=kiosk', '--renderer=pixman',
                                        '--no-config', '-S', 'korsi-test', '--width=1440', '--height=900',
                                        '--log=' + str(log)))
            time.sleep(0.8)
            output = log.read_text(encoding='utf-8')
            match = re.search(r'output 1440x900, window id (\d+)', output)
            if not match:
                raise RuntimeError(output)
            host = match.group(1)
            os.environ.update(WAYLAND_DISPLAY='korsi-test', QT_QPA_PLATFORM='wayland')
        check(host, home)
        print(f'Quickshell ({mode}): draft across file replacement, Studio and Settings saves, library, file transfer, conflicts, rollback, safe mode and recovery passed.')


if __name__ == '__main__':
    main()
