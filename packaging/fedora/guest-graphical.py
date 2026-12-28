"""Verify that the regular guest user can still use Sway and launch both runtimes."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import signal
import subprocess as sp
import sys
import tempfile
import time


PRIVATE = '/usr/libexec/korsi/quickshell/bin/quickshell'
SHELL = '/usr/libexec/korsi/session.qml'
APPID = 'org.korsi.Preview'


def run(*args, check=True):
    result = sp.run(args, text=True, capture_output=True, timeout=20)
    if check and result.returncode:
        raise RuntimeError(f'{args}: exit {result.returncode}\n{result.stdout}{result.stderr}')
    return result


def wait(label, predicate, process=None):
    end = time.monotonic() + 45
    while time.monotonic() < end:
        if process and process.poll() is not None:
            raise RuntimeError(f'{label}: process exited with {process.returncode}')
        result = predicate()
        if result:
            return result
        time.sleep(0.15)
    raise TimeoutError(label)


@contextmanager
def launch(work, label, *args):
    path = work / f'{label}.log'
    with path.open('w') as log:
        with sp.Popen(args, stdin=sp.DEVNULL, stdout=log, stderr=sp.STDOUT, start_new_session=True) as proc:
            try:
                yield proc
            except BaseException:
                print(f'{label} log:\n{path.read_text(errors="replace")[-8000:]}', file=sys.stderr)
                raise
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=12)
                except sp.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=5)


@contextmanager
def runtime_dir():
    with tempfile.TemporaryDirectory(prefix='korsi-graphical-', dir='/tmp') as work:
        path = Path(work)
        try:
            yield path
        finally:
            # The test D-Bus can activate the document portal on this runtime
            # directory. Detach its FUSE mount even if the server has exited.
            documents = str(path / 'doc')

            def mounted():
                return any(row.split()[4] == documents for row in
                           Path('/proc/self/mountinfo').read_text().splitlines())

            if mounted():
                result = run('fusermount3', '-uz', '--', documents, check=False)
                assert not mounted(), result.stderr


def tree():
    def walk(node):
        yield node
        for child in node.get('nodes', []) + node.get('floating_nodes', []):
            yield from walk(child)
    data = run('swaymsg', '-rt', 'get_tree', check=False)
    return list(walk(json.loads(data.stdout))) if data.returncode == 0 else []


def window(**fields):
    return next((node for node in tree() if all(node.get(name) == val for name, val in fields.items())), None)


def close_window(node):
    run('swaymsg', f'[con_id={node["id"]}] kill')
    wait('Sway destroyed the window', lambda: not window(id=node['id']))


def screenshot():
    ppm = sp.check_output(['grim', '-o', 'HEADLESS-1', '-t', 'ppm', '-'], timeout=12)
    header, size, depth, pixels = ppm.split(b'\n', 3)
    assert (header, size, depth) == (b'P6', b'1280 900', b'255'), (header, size, depth)
    assert len(pixels) == 1280 * 900 * 3
    return pixels


def preview(work):
    info = run('korsi', 'doctor').stdout
    assert f'Preview host: {PRIVATE} (qs)' in info and 'Quickshell 0.3.2 ' in info, info
    assert 'Rust backend: /usr/libexec/korsi/korsi-core' in info, info
    baseline = screenshot()
    with launch(work, 'gio', 'gio', 'launch', '/usr/share/applications/org.korsi.Preview.desktop') as launcher:
        node = wait('Lahaf Studio Wayland window launched from the installed desktop entry',
                    lambda: window(app_id=APPID, name='Korsi Desktop · Aurora preview'))
        assert node['rect']['width'] >= 720 and node['rect']['height'] >= 500, node
        assert launcher.wait(timeout=12) == 0

        def rendered():
            pixels = screenshot()
            samples = [pixels[i:i + 3] for i in range(0, len(pixels), 303)]
            return len(set(samples)) > 100 and sum(rgb != baseline[i * 303:i * 303 + 3]
                                                  for i, rgb in enumerate(samples)) > len(samples) // 4

        wait('Wayland preview painted its desktop', rendered)
        close_window(node)
    print('KORSI_GRAPHICAL_PASS desktop entry, private runtime, Wayland window and rendered pixels', flush=True)
    with launch(work, 'essentials', 'gio', 'launch', '/usr/share/applications/org.korsi.Essentials.desktop') as launcher:
        node = wait('Essentials from its desktop entry', lambda: window(app_id='org.korsi.Essentials'))
        wait('Essentials painted a window', lambda: screenshot() != baseline)
        assert launcher.wait(timeout=15) == 0
        close_window(node)
    print('KORSI_GRAPHICAL_PASS Essentials desktop entry and Wayland window', flush=True)
    with launch(work, 'software', 'gio', 'launch', '/usr/share/applications/org.korsi.Software.desktop') as launcher:
        node = wait('Software from its desktop entry', lambda: window(app_id='org.korsi.Software'))
        wait('Software painted a window', lambda: screenshot() != baseline)
        assert launcher.wait(timeout=15) == 0
        close_window(node)
    print('KORSI_GRAPHICAL_PASS Software desktop entry and Wayland window', flush=True)


def nested(work):
    with launch(work, 'niri', 'korsi', 'session') as process:
        def socket():
            return next((path for path in work.glob('niri.wayland-*.sock') if path.is_socket()), None)

        # Quickshell filters IPC clients by Wayland display. Match the display
        # in niri.<display>.<pid>.sock, even when the outer display is active.
        sock = wait('private Niri IPC socket', socket, process)
        outer = os.environ['WAYLAND_DISPLAY']
        os.environ.update(NIRI_SOCKET=str(sock), WAYLAND_DISPLAY=sock.name.split('.')[1])
        try:
            def state():
                result = run(PRIVATE, '-p', SHELL, 'ipc', 'call', 'korsi', 'state', check=False)
                return json.loads(result.stdout) if result.returncode == 0 and result.stdout.startswith('{') else {}

            def active():
                row = state()
                if row.get('connected') and row.get('persistent') and row.get('outputs') == 1 and row.get('designs'):
                    return row
                return None

            ready = wait('active Korsi session inside Niri', active, process)
            assert ready['layout'] == 'edge' and ready['designs'] == 1 and not ready['devices'], ready
            run(PRIVATE, '-p', SHELL, 'ipc', 'call', 'korsi', 'toggle', 'settings')
            wait('nested Settings panel', lambda: state().get('panel') == 'settings', process)
            run('niri', 'msg', 'action', 'spawn', '--', 'foot', '--app-id=org.korsi.GuestTest')

            def app():
                windows = json.loads(run('niri', 'msg', '--json', 'windows').stdout)
                return any(row['app_id'] == 'org.korsi.GuestTest' for row in windows)

            wait('native Wayland application inside Niri', app, process)
            # Niri can close the IPC connection before sending its quit reply.
            quit_reply = run('niri', 'msg', 'action', 'quit', '--skip-confirmation', check=False)
            assert process.wait(timeout=18) == 0
            assert not sock.exists(), quit_reply.stderr
            assert not list(work.glob('korsi.*')), 'Korsi left a private configuration'
            assert tree(), 'outer Sway stopped'
        finally:
            os.environ.pop('NIRI_SOCKET', None)
            os.environ['WAYLAND_DISPLAY'] = outer
    print('KORSI_GRAPHICAL_PASS explicit Niri session, Settings, Wayland app and cleanup', flush=True)


def main():
    assert os.getuid() and Path.home() == Path('/home/fedora') and Path('/sys/firmware/efi').is_dir()
    assert len(sys.argv) == 2 and sys.argv[1] in ('existing', 'preview', 'nested')
    with runtime_dir() as work:
        config = work / 'sway.conf'
        config.write_text('xwayland disable\noutput HEADLESS-1 mode 1280x900\n'
                          'include /home/fedora/.config/sway/config\n')
        for name in ('WAYLAND_DISPLAY', 'DISPLAY', 'SWAYSOCK', 'NIRI_SOCKET', 'WAYLAND_SOCKET', 'QT_QPA_PLATFORM'):
            os.environ.pop(name, None)
        os.environ.update(XDG_RUNTIME_DIR=str(work), XDG_SESSION_TYPE='wayland', XDG_CURRENT_DESKTOP='sway',
                          WLR_BACKENDS='headless', WLR_HEADLESS_OUTPUTS='1', WLR_LIBINPUT_NO_DEVICES='1',
                          WLR_RENDERER='pixman', LIBGL_ALWAYS_SOFTWARE='1', QT_QUICK_BACKEND='software', NO_COLOR='1')
        with launch(work, 'sway', 'sway', '-c', str(config)) as sway:
            def find(pattern):
                return next((path for path in work.glob(pattern) if path.is_socket()), None)

            os.environ.update(SWAYSOCK=str(wait('Sway IPC', lambda: find('sway-ipc.*.sock'), sway)),
                              WAYLAND_DISPLAY=wait('Sway display', lambda: find('wayland-*'), sway).name,
                              QT_QPA_PLATFORM='wayland')
            run('dbus-update-activation-environment', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR',
                'XDG_SESSION_TYPE', 'XDG_CURRENT_DESKTOP', 'QT_QPA_PLATFORM')
            expected = run('/usr/bin/qs', '--version').stdout.strip()
            assert re.match(r'Quickshell 0\.2\.1\b', expected, re.I), expected
            if sys.argv[1] == 'existing':
                with launch(work, 'system-quickshell', '/usr/bin/qs') as shell:
                    node = wait('existing Quickshell configuration', lambda: window(name='Existing Quickshell fixture'), shell)
                    close_window(node)
                print('KORSI_GRAPHICAL_PASS Fedora Sway and Quickshell with the manual configuration', flush=True)
            elif sys.argv[1] == 'preview':
                preview(work)
            else:
                nested(work)


if __name__ == '__main__':
    main()
