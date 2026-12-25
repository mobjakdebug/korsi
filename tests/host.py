"""Quickshell and Rust end-to-end checks. Run through tools/host-check.sh."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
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
def process(*args):
    with sp.Popen(args, text=True, stdout=sp.PIPE, stderr=sp.STDOUT) as child:
        try:
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                output = child.communicate(timeout=5)[0]
            except sp.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            if args[0] == './korsi':
                if 'Configuration Loaded' not in output or re.search(r'WARN|ERROR|TypeError', output):
                    raise RuntimeError(output)


@contextmanager
def preview(weston_window, command='customize'):
    with process('./korsi', command) as child:
        time.sleep(1)
        if child.poll() is not None:
            raise RuntimeError('Preview closed at startup')
        window = weston_window or xdo('search', '--onlyvisible', '--name', 'Korsi Desktop').splitlines()[0]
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
    with preview(host) as win:
        click(win, 900, 351)  # Tide
        click(win, 816, 630)  # Depth
        key('ctrl+s')
        first = profile()
        assert first['theme'] == 'tide' and first['wallpaper'] == 'depth', first
        for name in ['terminal', 'files', 'editor', 'settings', 'welcome']:
            key('ctrl+space')
            xdo('type', name)
            key('Return')
            key('ctrl+w')

    with preview(host) as win:
        click(win, 816, 508)  # Orbit; the loaded theme must survive this change.
        key('ctrl+s')
        second = profile()
        assert second == dict(first, wallpaper='orbit'), second

        # A directory in place of the staging file simulates a failed write.
        blocked = config / '.current.json.tmp'
        blocked.mkdir()
        click(win, 732, 351)  # Porcelain
        key('ctrl+s')
        assert profile() == second
        blocked.rmdir()
        click(win, 816, 630)
        key('ctrl+s')
        assert profile() == first, 'The failed theme edit was not rolled back'

    with preview(host, 'safe-mode') as win:
        click(win, 732, 351)
        key('ctrl+s')
        assert profile() == first

    active.write_text('{broken', encoding='utf-8')
    with preview(host) as win:
        click(win, 732, 351)
        key('ctrl+s')
        assert active.read_text(encoding='utf-8') == '{broken'
    run('./korsi', 'profile', 'restore')
    assert profile() == second


def main():
    if not os.environ.get('DISPLAY') or os.environ.get('KORSI_TEST_XVFB') != '1':
        sys.exit('Run tools/host-check.sh to create an isolated display.')
    mode = sys.argv[1]
    with tempfile.TemporaryDirectory(prefix='korsi-host-') as temp, ExitStack() as stack:
        home = Path(temp)
        os.environ.update(HOME=temp, XDG_CONFIG_HOME=temp, XDG_RUNTIME_DIR=temp,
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
        print(f'Quickshell ({mode}): apply, reopen, failed write, safe mode and recovery passed.')


if __name__ == '__main__':
    main()
