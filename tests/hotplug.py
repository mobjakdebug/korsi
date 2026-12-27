"""Check Wayland layer migration using private Sway or Niri test outputs."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import socketserver
import subprocess as sp
import sys
import threading
import time


HOME = Path.home()
FIRST = 'HEADLESS-1'
SECOND = 'HEADLESS-2'


def run(*args, check=True):
    return sp.run(args, timeout=6, check=check, capture_output=True, text=True).stdout.strip()


def wait(check, label):
    until = time.monotonic() + 12
    while time.monotonic() < until:
        result = check()
        if result:
            return result
        time.sleep(0.08)
    raise AssertionError(label)


def outputs():
    rows = json.loads(run('swaymsg', '-rt', 'get_outputs'))
    return {d['name']: {'name': d['name'], 'logical': dict(d['rect'], scale=d['scale'])}
            for d in rows if d['active']}


class Snapshot(socketserver.StreamRequestHandler):
    # Niri's normal winit backend cannot hotplug. This fixture only supplies
    # read-only snapshots; screen events and input come from real Wayland.
    def handle(self):
        def send(frame):
            self.wfile.write((json.dumps(frame) + '\n').encode())
        request = json.loads(self.rfile.readline())
        if request == 'Outputs':
            send({'Ok': {'Outputs': outputs()}})
        elif request == 'EventStream':
            send({'Ok': 'Handled'})
            send({'WorkspacesChanged': {'workspaces': [
                {'id': 1, 'idx': 1, 'output': FIRST, 'is_active': True, 'is_focused': True}]}})
            self.rfile.read()
        else:
            send({'Err': 'read-only fixture'})


@contextmanager
def launch(*args, stdin=None):
    with (HOME / (Path(args[0]).name + '.log')).open('w+') as log:
        proc = sp.Popen(args, stdin=stdin, stdout=log, stderr=sp.STDOUT)
        try:
            yield proc
        except BaseException:
            log.seek(0)
            print(log.read()[-2200:], file=sys.stderr)
            raise
        finally:
            if proc.stdin:
                proc.stdin.close()
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=6)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)


def ipc(*args):
    return run(QS, '-p', 'session.qml', 'ipc', 'call', 'korsi', *args, check=False)


def keys(*names):
    run('wtype', '-d', '40', *(arg for name in names for arg in ('-k', name)))


def expect(**wanted):
    def matches():
        data = ipc('state')
        return data.startswith('{') and json.loads(data).items() >= wanted.items()
    try:
        wait(matches, str(wanted))
    except AssertionError:
        print('Last shell state:', ipc('state'), file=sys.stderr)
        raise


def pixel(name):
    # A patch in the panel's left margin, away from the bar and dock. The
    # overlay darkens it, so we can detect a stray duplicate on either screen.
    image = sp.check_output(['grim', '-o', name, '-s', '1', '-t', 'ppm', '-'], timeout=5)
    assert image.startswith(b'P6\n1280 800\n255\n')
    pixels = image.split(b'\n', 3)[3]
    offset = (1280 * 340 + 95) * 3
    return sum(pixels[offset:offset + 90])


def check_log():
    log = run(QS, '-p', 'session.qml', 'log')
    assert not re.search(r'(?:WARN|ERROR).*?(?:\.qml[:\[]|TypeError|ReferenceError|binding loop|dangling)', log, re.I), log[-2000:]


def test_sway():
    expect(connected=True, outputs=1)
    run('swaymsg', 'create_output')
    expect(outputs=2)
    assert [outputs()[k]['logical']['scale'] for k in (FIRST, SECOND)] == [1, 1.25]
    wait(lambda: min(pixel(FIRST), pixel(SECOND)) > 3600, 'initial wallpapers')
    light = {k: pixel(k) for k in (FIRST, SECOND)}
    ipc('toggle', 'launcher')
    expect(panel='launcher', interactive=True)
    wait(lambda: pixel(FIRST) < light[FIRST] * 0.88 and pixel(SECOND) > light[SECOND] * 0.95, 'one overlay')
    run('wtype', '-d', '40', 'not')
    run('swaymsg', 'output', FIRST, 'disable')
    expect(outputs=1, panel='launcher', interactive=True)
    wait(lambda: pixel(SECOND) < light[SECOND] * 0.88, 'overlay followed unplug')
    run('swaymsg', 'output', FIRST, 'enable')
    expect(outputs=2, panel='launcher', interactive=True)
    wait(lambda: pixel(SECOND) < light[SECOND] * 0.88 and pixel(FIRST) > light[FIRST] * 0.95,
         'reconnecting the display leaves the launcher on the second output')
    run('wtype', 'e')
    run('wtype', '-k', 'Return')
    expect(panel='notes', interactive=True)
    run('wtype', '-k', 'Escape')
    expect(panel='')
    ipc('toggle', 'displays')
    expect(panel='displays', outputs=2, displays=2, interactive=True)
    run('swaymsg', 'output', SECOND, 'disable')
    expect(panel='displays', outputs=1, displays=1, interactive=True)
    run('swaymsg', 'output', SECOND, 'enable')
    expect(panel='displays', outputs=2, displays=2, interactive=True)
    run('wtype', '-k', 'Escape')
    expect(panel='')

    # Keep the editor, its committed text and its focus across migration. A
    # reserved name split across the two displays must still be rejected.
    ipc('toggle', 'studio')
    expect(panel='studio', page='appearance', interactive=True)
    keys('End', 'Up', 'Up', 'Right', 'space')
    expect(page='profiles', dialog=True)
    run('wtype', '-d', '40', 'flo', '-s', '150')
    run('swaymsg', 'output', FIRST, 'disable')
    expect(outputs=1, panel='studio', page='profiles', dialog=True, interactive=True)
    run('wtype', 'w', '-k', 'Return')
    expect(dialog=True, designs=0, designError=True)
    run('swaymsg', 'output', FIRST, 'enable')
    expect(outputs=2, panel='studio', dialog=True, interactive=True)
    run('wtype', '-d', '40', ' desk', '-k', 'Return')
    expect(dialog=False, designs=1, designError=False)
    keys('Escape')
    expect(panel='')
    # Preserve both the active control and the originating page. Escape from
    # confirmation must still return to Settings on the surviving screen.
    ipc('toggle', 'settings')
    expect(panel='settings', page='system', interactive=True)
    keys('End', 'Up', 'Right', 'Tab', 'space')
    expect(page='access', dirty=True)
    run('swaymsg', 'output', FIRST, 'disable')
    expect(outputs=1, page='access', dirty=True, interactive=True)
    wait(lambda: pixel(SECOND) < light[SECOND] * 0.88, 'Settings followed unplug')
    keys('space')
    expect(dirty=False)
    keys('space', 'Escape')
    expect(panel='confirm', dirty=True, interactive=True)
    run('swaymsg', 'output', FIRST, 'enable')
    expect(outputs=2, panel='confirm', interactive=True)
    keys('Escape')
    expect(panel='settings', page='access', dirty=True, interactive=True)
    wait(lambda: pixel(SECOND) < light[SECOND] * 0.88 and pixel(FIRST) > light[FIRST] * 0.95, 'one Settings layer')
    keys('Right', 'Tab', 'space', 'Escape')
    expect(panel='', dirty=False)
    check_log()
    print('Sway: mixed 100/125% scale, unplug, reattach, single overlay, launcher, Studio and Settings continuity passed.')


def test_niri(compositor):
    # This backend deliberately does not draw pixels. Inspect Niri's own
    # layers, focus, workspaces and IPC output state instead of using Grim.
    core = os.environ['KORSI_BACKEND']
    first, second = 'headless-1', 'headless-2'

    def niri(query):
        return json.loads(run('niri', 'msg', '-j', query))

    def focus(name):
        run(core, 'niri', 'monitor', name)
        wait(lambda: niri('focused-output')['name'] == name, 'focus ' + name)

    def toggle(number, count):
        compositor.stdin.write(f'{number}\n'.encode())
        compositor.stdin.flush()
        wait(lambda: len(niri('outputs')) == count, 'Niri output count')
        expect(outputs=count)

    def overlay(output):
        def layers():
            return [(l['output'], l['keyboard_interactivity']) for l in niri('layers')
                    if l['namespace'] == 'korsi-panel']
        wait(lambda: layers() == ([(output, 'Exclusive')] if output else []), 'keyboard layer on ' + output)

    def scales():
        return {k: o['logical']['scale'] for k, o in niri('outputs').items()}

    def select_second(tabs):
        ipc('toggle', 'displays')
        expect(panel='displays', displays=2, interactive=True)
        overlay(first)
        # After the second thumbnail come two navigation arrows, five scale
        # choices (100% to 200%), Focus display and Move window here.
        keys('Right', *(['Tab'] * tabs), 'space')

    def try_second():
        select_second(5)
        expect(scaling=True, confirmingScale=True)
        assert scales() == {first: 1, second: 1.5}

    def window_output():
        app = next(w for w in niri('windows') if w['id'] == window)
        return next(w['output'] for w in niri('workspaces') if w['id'] == app['workspace_id'])

    expected = [(first, 0, 1), (second, 1280, 1.25)]
    rows = json.loads(run(core, 'niri', 'displays'))
    assert [(d['name'], d['x'], d['scale']) for d in rows] == expected, rows
    assert all((d['width'], d['height']) == (1280, 800) for d in rows)
    focus(first)
    with launch('foot', '--app-id=foot', '-o', 'csd.preferred=none', '/bin/cat'):
        window = wait(lambda: next(iter(niri('windows')), None), 'Foot window')['id']
        assert window_output() == first
        with launch(QS, '-p', 'session.qml'):
            expect(connected=True, outputs=2, windows=1, focused=str(window))
            select_second(8)
            expect(panel='')
            wait(lambda: niri('focused-output')['name'] == second, 'focus from Displays')
            assert window_output() == first
            focus(first)
            expect(focused=str(window))
            select_second(9)
            expect(panel='')
            wait(lambda: window_output() == second, 'move Foot from Displays')
            run(core, 'niri', 'move-to-monitor', str(window), first)
            wait(lambda: window_output() == first, 'move Foot back')
            focus(first)
            expect(focused=str(window))
            try_second()
            run('wtype', '-k', 'Escape')
            expect(scaling=False, panel='displays', displays=2)
            assert scales() == {first: 1, second: 1.25}
            run('wtype', '-k', 'Escape')
            expect(panel='', focused=str(window))
            # Niri retains the transient rule on reconnect. A brief absence
            # must cancel the trial and restore only the affected display.
            try_second()
            toggle(2, 1)
            expect(panel='displays', displays=1, interactive=True)
            overlay(first)
            toggle(2, 2)
            expect(panel='displays', displays=2, interactive=True, scaling=False)
            assert scales() == {first: 1, second: 1.25}
            overlay(first)
            run('wtype', '-k', 'Escape')
            expect(panel='', focused=str(window))
            overlay('')
            ipc('toggle', 'launcher')
            expect(panel='launcher', interactive=True)
            overlay(first)
            # Leave the virtual keyboard connected through the final commit
            # before requesting the unplug over Niri's separate event source.
            run('wtype', '-d', '40', 'not', '-s', '250')
            toggle(1, 1)
            expect(panel='launcher', interactive=True)
            overlay(second)
            toggle(1, 2)
            expect(panel='launcher', interactive=True)
            overlay(second)
            run('wtype', 'e')
            run('wtype', '-k', 'Return')
            expect(panel='notes', interactive=True)
            run('wtype', '-k', 'Escape')
            expect(panel='', windows=1)
            overlay('')
            assert scales() == {first: 1, second: 1.25}
            check_log()
    print('Headless Niri: monitor focus, moving Foot, per-output scale rollback, unplug and search continuity passed.')


def main():
    global QS
    if (os.getenv('KORSI_TEST_HEADLESS') != '1' or os.getenv('WLR_BACKENDS') != 'headless'
            or os.getenv('WAYLAND_DISPLAY') or str(HOME) != os.getenv('XDG_RUNTIME_DIR')):
        sys.exit('Use tools/hotplug-check.sh with Quickshell installed')
    doctor = run('env', 'KORSI_HOST=qs', './korsi', 'doctor')
    QS = re.search(r'^Preview host: (.+) \(qs\)$', doctor, re.M)[1]
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    Path(os.environ['KORSI_SESSION_DIR']).mkdir(mode=0o700)
    if sys.argv[1:2] == ['--niri']:
        with launch(sys.argv[2], stdin=sp.PIPE) as compositor:
            sock = wait(lambda: next(HOME.glob(f'niri.wayland-*.{compositor.pid}.sock'), None), 'private Niri socket')
            os.environ.update(NIRI_SOCKET=str(sock), WAYLAND_DISPLAY=sock.name.split('.')[1])
            test_niri(compositor)
        return
    config = HOME / 'sway.conf'
    config.write_text('xwayland disable\noutput HEADLESS-1 mode 1280x800 pos 0 0\n'
                      'output HEADLESS-2 mode 1600x1000 pos 1280 0 scale 1.25\n')
    with launch('sway', '-c', str(config)):
        sock = wait(lambda: next(HOME.glob('sway-ipc.*.sock'), None), 'private sway socket')
        display = wait(lambda: next((p for p in HOME.glob('wayland-*') if p.is_socket()), None), 'private Wayland display')
        os.environ.update(SWAYSOCK=str(sock), WAYLAND_DISPLAY=display.name, NIRI_SOCKET=str(HOME / 'fixture.sock'))
        with socketserver.ThreadingUnixStreamServer(os.environ['NIRI_SOCKET'], Snapshot) as server:
            server.daemon_threads = True
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                # A headless seat starts with no keyboard. Keep one virtual
                # keyboard attached between individual wtype invocations so
                # Qt receives focus events even when no keys are being sent.
                with launch('wtype', '-s', '120000'):
                    wait(lambda: any(s['capabilities'] & 2 for s in json.loads(run('swaymsg', '-rt', 'get_seats'))),
                         'virtual keyboard')
                    with launch(QS, '-p', 'session.qml'):
                        test_sway()
            finally:
                server.shutdown()


if __name__ == '__main__':
    main()
