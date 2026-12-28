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


def recovered():
    status = json.loads(run('korsi', 'software', 'status').stdout)
    expected = {'language': 'fa', 'offline': True, 'mirror': 'iut', 'finished': True}
    assert status['fedora'] and status['prefs'] == expected, status
    assert json.loads(run('korsi', 'apps', 'pins').stdout) == ['example', 'org.korsi.Preview']
    assert json.loads(run('korsi', 'profile', 'export', 'کرسی۱').stdout)['layout'] == 'canvas'
    assert json.loads(run('korsi', 'profile', 'export').stdout)['layout'] == 'edge'
    local = json.loads(run('korsi', 'software', 'inspect', '/run/lab/fedora/app1.rpm').stdout)
    assert local['package']['name'] == 'korsi' and local['installed'] == [local['package']['version']]
    assert local['change'] == 'installed', local
    for file, change in [('previous.rpm', 'older'), ('updates/app2.rpm', 'upgrade')]:
        review = json.loads(run('korsi', 'software', 'inspect', '/run/lab/' + file).stdout)
        assert review['change'] == change and review['installed'] == local['installed'], review
    library = json.loads(run('korsi', 'software', 'list').stdout)
    item, = library['items']
    assert not library['skipped'] and item['kind'] == 'appimage'
    original = Path.home() / 'Downloads' / item['name']
    assert json.loads(run('korsi', 'software', 'inspect', original).stdout)['file']['sha256'] == item['sha256']
    shortcut = Path.home() / '.local/share/applications' / f'org.korsi.AppImage.{item["sha256"]}.desktop'
    run('desktop-file-validate', shortcut)
    assert shortcut.stem in {app['id'] for app in json.loads(run('korsi', 'apps', 'list').stdout)}


def handoff(work):
    # Confine synthetic input to the disconnected Cloud guest's private Sway.
    # Use Cloud's existing sudo policy. Never supply a password or change it.
    assert os.uname().nodename == 'korsi-lab' and Path('/sys/firmware/efi').is_dir()
    assert Path('/run/korsi-lab/guest-handoff.lock').is_file()
    assert {p.name for p in Path('/sys/class/net').iterdir()} == {'lo'}
    assert os.environ['WLR_BACKENDS'] == 'headless' and Path(os.environ['SWAYSOCK']).parent == work
    assert os.environ['WAYLAND_DISPLAY'].startswith('wayland-') and os.environ['XDG_RUNTIME_DIR'] == str(work)
    path = Path(__file__).with_name('app2.rpm')
    bridge = '/usr/libexec/korsi/essentials/bridge.py'
    state = json.loads(run('korsi', 'software', 'status').stdout)
    assert state['canApply'] and state['prefs']['offline'] and state['prefs']['language'] == 'en'
    review = json.loads(run('korsi', 'software', 'inspect', path).stdout)
    pkg = review['package']
    assert pkg['name'] == 'korsi' and pkg['version'].endswith('-2.fc45') and pkg['repo'] == 'local'
    assert review['installed'] == [pkg['version'].removesuffix('-2.fc45') + '-1.fc45']
    assert review['change'] == 'upgrade'

    def running(name):
        for p in Path('/proc').glob('[0-9]*/comm'):
            try:
                if p.read_text().strip() == name:
                    return True
            except (FileNotFoundError, ProcessLookupError):
                pass
        return False

    def inventory():
        return sorted(run('rpm', '-qa').stdout.splitlines())

    def page(title):
        return window(app_id='org.korsi.Software', name='Korsi Software · ' + title)

    def keys(*args):
        assert window(app_id='org.korsi.Software', focused=True)
        run('wtype', '-s', '300', *args)

    def catalog():
        # The window can appear before the initial preferences read finishes.
        # Navigation is harmless while waiting and works only when ready.
        if page('Catalog'):
            return True
        if page('Install'):
            keys('-M', 'ctrl', '-k', '2', '-m', 'ctrl')
        return False

    before = inventory()
    with launch(work, 'software-update', 'korsi', 'software', path) as process:
        wait('Software controls enabled', catalog, process)
        keys('-M', 'ctrl', '-k', '1', '-m', 'ctrl')
        first = wait('Install page', lambda: page('Install'), process)
        for answer in ('n', 'y'):
            assert not running('dnf5') and not window(app_id='foot')
            keys('-k', 'F6', '-s', '250', '-k', 'Right', '-s', '250', '-k', 'Return')
            wait('Local package review', lambda: page('Review'), process)
            assert not window(app_id='foot')
            keys('-k', 'Tab', '-s', '300', '-k', 'space')
            node = wait('Foot for signed local RPM', lambda: window(app_id='foot', name='Korsi · DNF5'), process)
            wait('DNF5 launched by sudo', lambda: running('sudo') and running('dnf5'), process)
            assert window(id=node['id'], focused=True)
            run('wtype', '-s', '600', '-k', answer, '-k', 'Return')
            wait('interactive DNF5 completed', lambda: not running('dnf5') and not running('sudo'), process)
            # Updating Korsi must leave the original review and worker alive
            # until the terminal closes, even when the RPM replaces the UI.
            assert page('Review')['id'] == first['id']
            close_window(node)
            again = wait('Software returned from Foot', lambda: page('Install'), process)
            assert again['id'] == first['id'] and not list(Path('/tmp').glob('korsi-rpm-*'))
            if answer == 'n':
                assert inventory() == before
                print('KORSI_HANDOFF_CANCEL_PASS unchanged package inventory', flush=True)
            else:
                result = json.loads(run('korsi', 'software', 'inspect', path).stdout)
                assert result['installed'] == [pkg['version']] and result['change'] == 'installed'
        close_window(again)
        assert process.wait(timeout=15) == 0
    assert (work / 'software-update.log').read_text().count('Configuration Loaded') == 1
    older = path.with_name('app1.rpm')
    review = json.loads(run('korsi', 'software', 'inspect', older).stdout)
    assert review['change'] == 'older' and review['installed'] == [pkg['version']]
    request = dict(review, kind='local', prefs=state['prefs'], path=str(older), approved=True, software=True)
    upgraded = inventory()
    rejected = json.loads(run('python3', '-IB', bridge, 'apply', json.dumps(request)).stdout)
    assert rejected == {'error': 'downgrade'} and not window(app_id='foot') and inventory() == upgraded
    print('KORSI_HANDOFF_DOWNGRADE_BLOCKED installed Software bridge', flush=True)
    print('KORSI_HANDOFF_PASS Foot, Cloud sudo, DNF5 cancellation and signed upgrade', flush=True)


def main():
    assert __debug__ and os.getuid() and Path.home() == Path('/home/fedora')
    isolated = __file__ == '/run/guest-graphical.py'
    if isolated:
        assert os.uname().nodename == 'korsi-dnf-test' and os.statvfs('/').f_flag & os.ST_RDONLY
        assert not Path('/run/essentials').exists()
        recovered()
    else:
        assert Path('/sys/firmware/efi').is_dir()
    assert len(sys.argv) == 2 and sys.argv[1] in ('existing', 'preview', 'nested', 'handoff')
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
            elif sys.argv[1] == 'handoff':
                handoff(work)
            else:
                nested(work)
    if isolated:
        recovered()


if __name__ == '__main__':
    main()
