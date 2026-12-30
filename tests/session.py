"""Nested Niri integration and optional screenshot capture. Use tools/session-check.sh."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess as sp
import sys
import time

NM = 'org.freedesktop.NetworkManager'
MANAGER = '/org/freedesktop/NetworkManager'
BLUEZ = 'org.bluez'
UPOWER = 'org.freedesktop.UPower'
LOGIN = 'org.freedesktop.login1'
MOCK = 'org.freedesktop.DBus.Mock.'
WIFI = MANAGER + '/Devices/wifi'
HEADPHONES = '01:23:45:67:89:AB'


def run(*args, check=True, env=None):
    result = sp.run(args, text=True, capture_output=True, timeout=8, env=env)
    if check and result.returncode:
        raise RuntimeError(f'{args}: {result.stderr or result.stdout}')
    return result.stdout.strip()


def wait(check, label, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if value := check():
            return value
        time.sleep(0.08)
    raise AssertionError('Timed out: ' + label)


def niri(*args):
    return json.loads(run('niri', 'msg', '-j', *args))


def action(*args):
    run('niri', 'msg', 'action', *args)


def ipc(*args):
    return run(QS, '-p', 'session.qml', 'ipc', 'call', 'korsi', *args, check=False)


def state():
    result = ipc('state')
    return json.loads(result) if result.startswith('{') else {}


def expect(**fields):
    def matches():
        data = state()
        return data if data.items() >= fields.items() else None
    return wait(matches, str(fields))


def xdo(*args):
    return run('xdotool', *map(str, args))


def key(sequence):
    xdo('key', '--clearmodifiers', sequence)
    time.sleep(0.12)


def click(x, y, button=1):
    xdo('mousemove', '--window', WINDOW, x, y, 'click', button)
    time.sleep(0.14)


def drag(x, y, dx, dy):
    xdo('mousemove', '--window', WINDOW, x, y, 'mousedown', 1)
    try:
        for step in range(1, 7):
            xdo('mousemove', '--window', WINDOW, x + dx * step // 6, y + dy * step // 6)
            time.sleep(0.04)
    finally:
        xdo('mouseup', 1)


def capture(name):
    if CAPTURE:
        # Avoid both tooltips and Niri's upper-left hot corner at fractional scale.
        xdo('mousemove', '--window', WINDOW, 6, 6)
        time.sleep(0.5)
        run('grim', str(CAPTURE / (name + '.png')))


def sample(x, y, size=8):
    region = f'{x},{y} {size}x{size}'
    ppm = sp.check_output(['grim', '-s', '1', '-g', region, '-t', 'ppm', '-'], timeout=5)
    assert ppm.startswith(b'P6')
    pixels = size * size
    rgb = ppm[-pixels * 3:]
    return tuple(sum(rgb[c::3]) // pixels for c in range(3))


def wallpaper_pixel():
    # Compare the same patch near the bottom of Depth before and after scaling.
    # A stale raster buffer can leave the lower fifth of the display blank.
    logical = niri('outputs')['winit']['logical']
    return sample(logical['width'] // 3, logical['height'] * 9 // 10)


def set_scale(scale):
    run('niri', 'msg', 'output', 'winit', 'scale', str(scale))
    wait(lambda: niri('outputs')['winit']['logical']['scale'] == scale, f'{scale * 100:g}% scaling')


def shell_log():
    return run(QS, '-p', 'session.qml', 'log', check=False)


def check_log():
    log = shell_log()
    if re.search(r'(?:WARN|ERROR).*?(?:\.qml[:\[]|TypeError|ReferenceError|binding loop)', log, re.I):
        raise AssertionError(log[-4000:])


@contextmanager
def process(args, name, env=None):
    with (HOME / (name + '.log')).open('w+') as log:
        child = sp.Popen(args, stdout=log, stderr=sp.STDOUT, start_new_session=True, env=env)
        try:
            yield child
        except BaseException:
            log.seek(0)
            if name == 'session' or name.startswith('failed-') or child.poll() is not None:
                print(log.read()[-1400:], file=sys.stderr)
            raise
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=6)


def application():
    # Include one real Wayland terminal and one hidden entry. No system apps
    # are visible in this isolated XDG directory.
    apps = Path(os.environ['XDG_DATA_HOME']) / 'applications'
    apps.mkdir(parents=True)
    entry = '''[Desktop Entry]
Type=Application
Name=Foot
GenericName=Terminal
Keywords=console;shell;
Icon=utilities-terminal
StartupWMClass=foot
Exec=foot --app-id=foot --title="Foot · Terminal" -o csd.preferred=none -o colors.background=171820 -o colors.foreground=f3f5fa -o pad=26x24 -o font="JetBrains Mono:size=12" /bin/bash --noprofile
'''
    (apps / 'org.codeberg.dnkl.foot.desktop').write_text(entry, encoding='utf-8')
    # A hidden, local MIME handler lets GIO open a real document without ever
    # handing it to a default application from the user's own session.
    (apps / 'hidden.desktop').write_text('''[Desktop Entry]
Type=Application
Name=Test viewer
Exec=foot --app-id=korsi-viewer --hold /bin/cat %f
NoDisplay=true
MimeType=text/plain;
''', encoding='utf-8')
    (apps / 'mimeapps.list').write_text('[Default Applications]\ntext/plain=hidden.desktop;\n', encoding='utf-8')
    mime = Path('/usr/share/mime')
    if mime.is_dir():
        (apps.parent / 'mime').symlink_to(mime, target_is_directory=True)
    os.environ['SHELL'] = '/bin/bash'
    (HOME / '.bashrc').write_text(r'''unset NO_COLOR
PS1='\[\e[38;2;180;172;255m\]korsi  ❯  \[\e[0m\]'
''', encoding='utf-8')
    fonts = Path(os.environ['XDG_DATA_HOME']) / 'fonts'
    fonts.mkdir()
    shutil.copyfile('assets/fonts/JetBrainsMono.ttf', fonts / 'JetBrainsMono.ttf')
    document = HOME / 'Studio notes.txt'
    document.write_text('Temporary notes for the integration test.', encoding='utf-8')
    (apps.parent / 'recently-used.xbel').write_text(
        f'<xbel><bookmark href="{document.as_uri()}"/></xbel>', encoding='utf-8')


def start_sink(stack):
    proc = stack.enter_context(process(['pipewire', '-c', str(HOME / 'test.conf')], 'audio'))
    wait((HOME / 'pipewire-0').is_socket, 'PipeWire socket')
    run('pw-metadata', '-n', 'default', '0', 'default.audio.sink', '{"name":"korsi-test"}', 'Spa:String:JSON')
    run('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', '0.64')
    return proc


def virtual_audio(stack):
    # A private server with only null sinks. No session manager, device
    # discovery, microphone or connection to the user's audio server.
    os.environ.update(PIPEWIRE_RUNTIME_DIR=str(HOME))
    conf = HOME / 'test.conf'
    conf.write_text('''context.properties = { core.daemon = true core.name = pipewire-0 }
context.spa-libs = { support.* = support/libspa-support audio.convert.* = audioconvert/libspa-audioconvert }
context.modules = [
    { name = libpipewire-module-protocol-native }
    { name = libpipewire-module-metadata }
    { name = libpipewire-module-spa-node-factory }
    { name = libpipewire-module-client-node }
    { name = libpipewire-module-adapter }
    { name = libpipewire-module-access }
]
context.objects = [
    { factory = metadata args = { metadata.name = default } }
    { factory = adapter args = { factory.name = support.null-audio-sink node.name = korsi-test
        node.description = "Korsi Speakers" media.class = Audio/Sink audio.position = [ FL FR ] } }
    { factory = adapter args = { factory.name = support.null-audio-sink node.name = korsi-phones
        node.description = "Korsi Headphones" media.class = Audio/Sink audio.position = [ FL FR ] } }
]
''', encoding='utf-8')
    # Do not use a host backlight or power profile even if installed.
    bin_dir = HOME / 'bin'
    bin_dir.mkdir()
    for name, script in {
        'brightnessctl': '''case "$*" in
  '-c backlight -m info') light=80%; if test -f "$HOME/light"; then light=$(cat "$HOME/light"); fi
                          echo "test,backlight,${light%?},$light,100";;
  '-c backlight set '*) if test -e "$HOME/deny"; then touch "$HOME/light-denied"; exit 1; fi
                        echo "$4" > "$HOME/light";;
  *) exit 1;;
esac''',
        'powerprofilesctl': '''case "$1" in
  get) if test -f "$HOME/stall"; then exec sleep 20; fi
       if test -f "$HOME/power"; then cat "$HOME/power"; else echo balanced; fi;;
  set) if test -e "$HOME/deny"; then touch "$HOME/power-denied"; exit 1; fi
       echo "$2" > "$HOME/power";;
  *) exit 1;;
esac'''
    }.items():
        path = bin_dir / name
        path.write_text('#!/bin/sh\n' + script + '\n', encoding='utf-8')
        path.chmod(0o700)
    os.environ['PATH'] = str(bin_dir) + ':' + os.environ['PATH']
    return start_sink(stack)


def bus(service, path, method, *args):
    return run('gdbus', 'call', '--session', '--dest', service, '--object-path', path,
               '--method', method, *args)


def virtual_devices(stack):
    # The outer bus is disposable. The nested shell gets a second, private
    # notification bus, and sees this one in place of a physical system bus.
    python = os.environ.get('KORSI_DBUS_PYTHON', sys.executable)
    services = Path(os.environ['XDG_DATA_HOME']) / 'dbus-1/services'
    services.mkdir(parents=True)
    command = shlex.join([python, str(Path('tests/desktop_bus.py').resolve()), 'activation'])
    (services / 'org.korsi.Test.Activation.service').write_text(
        f'[D-BUS Service]\nName=org.korsi.Test.Activation\nExec={command}\n')
    stack.enter_context(process([python, 'tests/desktop_bus.py', 'login'], 'login'))
    run('gdbus', 'wait', '--session', '--timeout', '5', LOGIN)
    devices = start_devices(stack)
    if os.access('/usr/bin/nmcli', os.X_OK):
        check_connection()
    return devices


def check_connection():
    # Exercise the installed nmcli with the same private bus as Quick settings.
    # Reading current state must never trigger a connectivity check or a scan.
    assert os.environ['DBUS_SYSTEM_BUS_ADDRESS'] == os.environ['DBUS_SESSION_BUS_ADDRESS']

    def status():
        return json.loads(run('./korsi', 'network', 'status'))

    base = dict(known=True, connected=True, connectivity='full', enabled=True, wifi=True, metered=False)
    assert status() == base
    bus(NM, WIFI, MOCK + 'AddProperty', NM + '.Device', 'Metered', '<uint32 1>')
    bus(NM, '/org/freedesktop', MOCK + 'SetConnectivity', '2')
    assert status() == dict(base, metered=True, connectivity='portal')
    bus(NM, '/org/freedesktop', MOCK + 'SetGlobalConnectionState', '20')
    bus(NM, '/org/freedesktop', MOCK + 'SetConnectivity', '1')
    assert status() == dict(base, connected=False, metered=True, connectivity='none')
    bus(NM, WIFI, MOCK + 'UpdateProperties', NM + '.Device', "{'Metered': <uint32 2>}")
    bus(NM, '/org/freedesktop', MOCK + 'SetGlobalConnectionState', '70')
    bus(NM, '/org/freedesktop', MOCK + 'SetConnectivity', '4')
    assert status() == base
    for obj, method in ((MANAGER, 'CheckConnectivity'), (WIFI, 'RequestScan')):
        assert '[]' in bus(NM, obj, MOCK + 'GetMethodCalls', method)
    print('Essentials nmcli: full access, metered portal and disconnection without active probes passed.', flush=True)


def start_devices(stack):
    python = os.environ.get('KORSI_DBUS_PYTHON', sys.executable)
    devices = []
    for service, template in [(NM, 'networkmanager'), (BLUEZ, 'bluez5'), (UPOWER, 'upower')]:
        devices.append(stack.enter_context(process([python, '-m', 'dbusmock', '--session', '-t', template], template)))
        run('gdbus', 'wait', '--session', '--timeout', '5', service)
    bus(NM, '/org/freedesktop', MOCK + 'AddWiFiDevice', 'wifi', 'wlan0', '30')
    bus(NM, '/org/freedesktop', MOCK + 'AddAccessPoint', WIFI, 'studio', 'Studio',
        '02:00:00:00:00:01', '2', '5200', '54000', '88', '0')
    bus(NM, '/org/freedesktop', MOCK + 'AddWiFiConnection', WIFI, 'studio', 'Studio', 'none')
    bus(NM, '/org/freedesktop', MOCK + 'AddActiveConnection', f"['{WIFI}']", MANAGER + '/Settings/studio',
        MANAGER + '/AccessPoint/studio', 'studio', '2')
    # Older dbusmock releases implement GetDevices but omit GetAllDevices.
    if 'GetAllDevices' not in bus(NM, MANAGER, 'org.freedesktop.DBus.Introspectable.Introspect'):
        bus(NM, MANAGER, MOCK + 'AddMethod', NM, 'GetAllDevices', '', 'ao',
            'ret = [k for k in objects.keys() if "/Devices/" in k]')
    bus(BLUEZ, '/', 'org.bluez.Mock.AddAdapter', 'hci0', 'Korsi test')
    bus(BLUEZ, '/', 'org.bluez.Mock.AddDevice', 'hci0', HEADPHONES, 'Headphones')
    bus(BLUEZ, '/', 'org.bluez.Mock.PairDevice', 'hci0', HEADPHONES)
    bus(BLUEZ, '/', 'org.bluez.Mock.ConnectDevice', 'hci0', HEADPHONES)
    bus(UPOWER, '/org/freedesktop/UPower', MOCK + 'SetupDisplayDevice',
        '2', '2', '83.0', '41.5', '50.0', '5.0', '29880', '0', 'true', 'battery-good', '1')
    return devices


def check_radios():
    def read(service, path, interface, prop):
        return 'true' in bus(service, path, 'org.freedesktop.DBus.Properties.Get', interface, prop)
    radios = [(960, (NM, MANAGER, NM, 'WirelessEnabled')),
              (1160, (BLUEZ, '/org/bluez/hci0', 'org.bluez.Adapter1', 'Powered'))]
    for x, props in radios:
        assert read(*props)
        click(x, 160)
        wait(lambda: not read(*props), 'toggle off ' + props[-1])
        expect(changingRadio=False)
        click(x, 160)
        wait(lambda: read(*props), 'toggle on ' + props[-1])
        expect(changingRadio=False)
    # Reject one request, then acknowledge another without changing state.
    # Neither switch should display a successful change on the client's word.
    denied = "raise dbus.exceptions.DBusException('Denied', name='org.freedesktop.DBus.Error.AccessDenied')"
    for (x, props), code in zip(radios, [denied, '']):
        bus(*props[:2], MOCK + 'AddMethod', 'org.freedesktop.DBus.Properties', 'Set', 'ssv', '', code)
        expect(status=False)
        click(x, 160)
        if not code:
            expect(changingRadio=True, connections=1, status=False)
        expect(changingRadio=False, wifiConnected=True, connections=1, status=True)
        assert read(*props)
    # Simulate a hardware switch and a removable battery. Capability changes
    # must reach the live controls even while Quick settings stays open.
    for enabled in (False, True):
        for service, path, iface, prop in [
                (NM, MANAGER, NM, 'WirelessHardwareEnabled'),
                (UPOWER, '/org/freedesktop/UPower/devices/DisplayDevice', UPOWER + '.Device', 'IsPresent')]:
            bus(service, path, MOCK + 'UpdateProperties', iface, f"{{'{prop}': <{str(enabled).lower()}>}}")
        expect(wifi=enabled, battery=enabled)
    bus(BLUEZ, '/', 'org.bluez.Mock.DisconnectDevice', 'hci0', HEADPHONES)
    bus(NM, '/org/freedesktop', MOCK + 'SetDeviceDisconnected', WIFI)
    bus(UPOWER, '/org/freedesktop/UPower/devices/DisplayDevice', 'org.freedesktop.DBus.Properties.Set',
        UPOWER + '.Device', 'State', '<uint32 1>')
    expect(wifiConnected=False, connections=0, charging=True)
    print('Virtual radio writes, rejection, unconfirmed changes, network loss and UPower state changes passed.', flush=True)


def check_tools():
    files = [HOME / 'light', HOME / 'power']
    saved = [f.read_bytes() for f in files]
    (HOME / 'deny').touch()
    click(1050, 346)
    wait((HOME / 'light-denied').exists, 'backlight permission failure')
    click(1148, 247)
    wait((HOME / 'power-denied').exists, 'power permission failure')
    expect(brightness=True, power=True, refreshing=False, status=True, audio=True)
    assert [f.read_bytes() for f in files] == saved
    (HOME / 'deny').unlink()
    files[0].write_text('999%')
    (HOME / 'stall').touch()
    click(1200, 95)  # Refresh brightness and power profile
    expect(brightness=False, power=False, refreshing=False, audio=True, panel='quick')
    (HOME / 'stall').unlink()
    files[0].write_bytes(saved[0])
    click(1200, 95)
    expect(brightness=True, power=True, audio=True, panel='quick')
    print('Device permission failures, malformed brightness, power timeout and manual refresh passed.', flush=True)


def check_lifecycle():
    def mode(value):
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', value)

    action('spawn', '--', 'gdbus', 'call', '--session', '--dest', 'org.korsi.Test.Activation',
           '--object-path', '/', '--method', 'org.freedesktop.DBus.Peer.Ping')
    activation = HOME / 'activated.json'
    wait(lambda: activation.exists() and activation.stat().st_size, 'private D-Bus activation')
    data = json.loads(activation.read_text())
    assert data['NIRI_SOCKET'] == os.environ['NIRI_SOCKET']
    assert Path(data['WAYLAND_DISPLAY']) == HOME / os.environ['WAYLAND_DISPLAY']
    assert Path(data['XDG_RUNTIME_DIR']) == next(HOME.glob('korsi.*'))
    assert data['PIPEWIRE_RUNTIME_DIR'] == str(HOME)
    assert data['PULSE_RUNTIME_PATH'] == os.environ.get('PULSE_RUNTIME_PATH', str(HOME / 'pulse'))
    assert data['AT_SPI_BUS_ADDRESS'] is None
    assert data['DISPLAY'] != os.environ['DISPLAY'] and data['XDG_CURRENT_DESKTOP'] == 'Korsi:niri'
    assert data['XDG_SESSION_TYPE'] == data['QT_QPA_PLATFORM'] == 'wayland'
    mode('inactive')
    expect(hostAvailable=False)
    mode('ignore')
    expect(hostAvailable=True)
    panel('alt+shift+s', 'session')
    key('Tab')  # From Displays to Ask host to lock
    key('space')
    expect(requestingLock=True, asleep=False)
    expect(requestingLock=False, asleep=False, panel='session', lockFailed=True)
    mode('active')
    key('space')
    expect(requestingLock=False, asleep=True, panel='', lockFailed=False)
    assert (HOME / 'locks').read_text().splitlines() == ['ignore', 'active']
    notify('Calendar', 'While locked', 'No popup', 500)
    expect(popup=False, notifications=1)
    mode('sleep')
    mode('active')
    expect(asleep=True, hostAvailable=True)
    mode('resume')
    expect(asleep=False, activeNotifications=0, popup=False)
    panel('alt+comma', 'studio')
    click(904, 337)  # Tide
    expect(dirty=True)
    mode('sleep')
    expect(asleep=True, panel='studio', dirty=True)
    wait(lambda: not any(layer['namespace'] == 'korsi-panel' for layer in niri('layers')), 'sleep released keyboard')
    mode('resume')
    panel_ready('studio')
    key('ctrl+z')
    expect(dirty=False)
    close_panel()
    panel('alt+n', 'notifications')
    click(1205, 94)
    expect(notifications=0)
    close_panel()
    print('Host lock timeout, lock hint, sleep, resume and draft preservation passed on private login1.', flush=True)


def check_portal():
    path = HOME / 'Portal draft.json'
    mode = HOME / 'portal-mode'
    mode.write_text('wait')
    action('spawn', '--', os.environ.get('KORSI_DBUS_PYTHON', sys.executable),
           str(Path('tests/desktop_bus.py').resolve()), 'portal')
    wait((HOME / 'portal-ready').exists, 'nested portal fixture')
    panel('alt+comma', 'studio')
    studio_page('profiles')
    click(1059, 270)  # Export
    expect(dialog=True, canBrowse=True)
    key('Tab')
    key('space')
    expect(browsing=True)
    wait((HOME / 'portal-open').exists, 'file chooser opened')
    wait(lambda: not any(layer['namespace'] == 'korsi-panel' for layer in niri('layers')), 'chooser released keyboard')
    key('alt+comma')  # Cancel the external dialog without losing the draft.
    wait((HOME / 'portal-closed').exists, 'portal Request.Close')
    panel_ready('studio')
    expect(browsing=False, dialog=True)
    mode.write_text(path.as_uri())
    (HOME / 'portal-open').unlink()
    key('Tab')
    key('space')
    wait((HOME / 'portal-open').exists, 'second file chooser')
    expect(browsing=False, dialog=True)
    panel_ready('studio')
    assert not path.exists()
    key('Return')
    expect(dialog=False)
    assert json.loads(path.read_bytes()) == json.loads(run('./korsi', 'profile', 'export'))
    studio_page('appearance')
    close_panel()
    print('Nested portal cancellation, keyboard handoff and explicit JSON export passed.', flush=True)


def try_scale():
    panel('alt+d', 'displays')
    expect(displays=1, scaling=False)
    click(640, 530)  # Middle of 100%, 125%, 150% on a 1280 × 800 window.
    expect(scaling=True, confirmingScale=True, panel='displays', interactive=True)
    assert niri('outputs')['winit']['logical']['scale'] == 1.25


def check_displays(timeout):
    panel('alt+shift+s', 'session')
    capture('session')
    key('space')  # Displays is the initial focus in Session.
    panel_ready('displays')
    expect(displays=1)
    capture('displays')
    close_panel()
    try_scale()
    capture('try-scale')
    key('Escape')
    expect(scaling=False, panel='displays', dirty=False, uiScale=100)
    assert niri('outputs')['winit']['logical']['scale'] == 1
    close_panel()
    if timeout:
        try_scale()
        wait(lambda: niri('outputs')['winit']['logical']['scale'] == 1, 'unconfirmed scale restored', 20)
        expect(scaling=False)
        close_panel()
        try_scale()
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'sleep')
        expect(asleep=True, scaling=False, panel='')
        assert niri('outputs')['winit']['logical']['scale'] == 1
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'resume')
        expect(asleep=False, scaling=False, panel='')
    try_scale()
    key('Tab')  # The default focused answer is always Revert.
    key('space')
    expect(scaling=False, panel='displays', dirty=False, uiScale=100)
    assert niri('outputs')['winit']['logical']['scale'] == 1.25
    close_panel()
    set_scale(1)
    print('Session menu, logical geometry, scale confirmation and rollback passed.', flush=True)


def shell_pid():
    instances = run(QS, '-p', 'session.qml', 'list', '-j', check=False)
    rows = json.loads(instances) if instances.startswith('[') else []
    assert len(rows) <= 1, rows
    return rows[0]['pid'] if rows else None


def check_restart(window, *, from_settings=False):
    old = shell_pid()
    assert old
    if from_settings:
        click(1024, 489)  # Restart shell to reconnect devices
        panel_ready('session')
    else:
        panel('alt+shift+s', 'session')
    key('Tab')
    if state()['hostAvailable']:
        key('Tab')
    key('space')  # Restart shell…
    capture('restart')
    key('Tab')  # From Cancel to Restart shell
    key('space')
    wait(lambda: shell_pid() not in (old, None), 'supervised shell restart')
    expect(connected=True, panel='', windows=1, focused=str(window), pins=1, notifications=0)
    print('Confirmed shell restart preserved the application and restored keyboard focus.', flush=True)


def check_reconnect(stack, sink, devices, window):
    pid = shell_pid()
    # Leave the Sound page open with a route request pending. Removing the
    # server must remove stale rows and cancel the request before reconnection.
    panel('alt+p', 'settings')
    key('Home')
    key('Down')
    key('Down')
    expect(page='sound', audioOutputs=2, changingOutput=False)
    key('Right')
    for _ in range(2):  # Volume, first output
        key('Tab')
    key('space')
    preference = ('pw-metadata', '-n', 'default', '0', 'default.configured.audio.sink')
    wait(lambda: 'korsi-' in run(*preference), 'first preference')
    if 'korsi-test' in run(*preference):
        expect(changingOutput=False)
        key('Tab')
        key('space')
    wait(lambda: 'korsi-phones' in run(*preference), 'headphone preference')
    expect(changingOutput=True)
    sink.terminate()
    sink.wait(timeout=5)
    expect(panel='settings', page='sound', changingOutput=False, audioOutputs=0, audio=False,
           wifi=True, bluetooth=True, battery=True)
    start_sink(stack)
    expect(panel='settings', page='sound', audio=True, audioOutputs=2, changingOutput=False)
    assert 'korsi-' not in run(*preference)
    key('Down')  # Focus returned to the page tab after the unplug.
    expect(page='connections')
    panel('alt+s', 'quick')
    for feature, proc in zip(('wifi', 'bluetooth', 'battery'), devices):
        proc.terminate()
        proc.wait(timeout=5)
        expect(panel='quick', audio=True, **{feature: False})
    expect(wifi=False, bluetooth=False, battery=False, needsRestart=False)
    start_devices(stack)
    # The new services use the same object paths but different state. Never
    # allow a stale binding to be used as a toggle for a replacement daemon.
    expect(wifi=False, bluetooth=False, battery=False, audio=True, needsRestart=True)
    assert pid == shell_pid()
    check_log()
    check_restart(window, from_settings=True)
    expect(audio=True, wifi=True, wifiConnected=True, bluetooth=True, connections=1,
           battery=True, charging=False, needsRestart=False, power=True, brightness=True)
    print('Private PipeWire reconnection and device daemon replacement with explicit recovery passed.', flush=True)


def panel_ready(name):
    expect(panel=name)
    # The model changes first. Wait for the compositor to give the actual
    # Wayland surface its keyboard grab before sending another key.
    wait(lambda: any(layer['namespace'] == 'korsi-panel' and layer['keyboard_interactivity'] == 'Exclusive'
                     for layer in niri('layers')), 'keyboard grab for ' + name)
    expect(panel=name, interactive=True)


def panel(sequence, name):
    key(sequence)
    panel_ready(name)


def close_panel():
    key('Escape')
    expect(panel='', interactive=False)
    wait(lambda: not any(layer['namespace'] == 'korsi-panel' for layer in niri('layers')), 'release grab')


def test_settings(audio):
    original = run('./korsi', 'profile', 'export')
    panel('alt+p', 'settings')
    expect(page='system', quiet=False, audioOutputs=2 if audio else 0, refreshing=False)
    capture('preferences')
    key('Right')
    key('space')
    panel_ready('displays')
    expect(displays=1)
    close_panel()

    panel('alt+s', 'quick')
    click(1168 if audio else 1200, 95)  # Open Korsi Settings
    panel_ready('settings')
    key('Right')
    key('Tab')
    key('Tab')
    key('space')
    expect(quiet=True, dirty=False)
    key('space')
    expect(quiet=False)
    key('F6')
    for page in ('desktop', 'sound', 'connections', 'keyboard'):
        key('Down')
        expect(page=page)
        capture('preferences-' + page)
    key('Right')
    key('Tab')
    key('space')
    expect(keyboard=1, panel='settings', dirty=False)
    key('shift+Tab')
    key('space')
    expect(keyboard=0, panel='settings', dirty=False)
    key('F6')
    key('Down')
    expect(page='access')
    key('Right')
    key('space')  # High contrast
    expect(dirty=True)
    appearance = next(HOME.glob('korsi.*/appearance.kdl'))
    wait(lambda: '#FFE453' in appearance.read_text(), 'high contrast in the live Niri include')
    key('Tab')
    key('space')  # Reduce motion
    wait(lambda: 'animations { off;' in appearance.read_text(), 'reduced motion')
    capture('preferences-access')
    key('Escape')
    panel_ready('confirm')
    key('space')  # Keep editing
    panel_ready('settings')
    expect(page='access', dirty=True)
    key('ctrl+z')
    key('ctrl+z')
    expect(dirty=False)
    wait(lambda: '#FFE453' not in appearance.read_text(), 'restored accent')
    close_panel()

    panel('alt+space', 'launcher')
    xdo('type', 'korsi settings')
    key('Return')
    panel_ready('settings')
    expect(page='access')
    key('Home')
    key('Down')
    expect(page='desktop')
    key('Right')
    key('space')
    panel_ready('studio')
    expect(page='appearance', dirty=False)
    close_panel()
    assert run('./korsi', 'profile', 'export') == original

    # Save from Settings, then restore the original design via the confirmation.
    panel('alt+space', 'launcher')
    xdo('type', 'reduce motion')
    key('Return')
    panel_ready('settings')
    expect(page='access')
    key('Right')
    key('Tab')
    key('space')
    key('ctrl+s')
    expect(panel='settings', page='access', dirty=False, saving=False)
    assert json.loads(run('./korsi', 'profile', 'export')) == dict(json.loads(original), reduceMotion=True)
    key('space')
    expect(dirty=True)
    # Another editor commits before the confirmation. The attempted draft
    # must survive in Redo, with the conflict visible in Studio.
    run('./korsi', 'profile', 'apply', 'canvas')
    newer = run('./korsi', 'profile', 'export')
    assert json.loads(newer)['layout'] == 'canvas'
    key('Escape')
    panel_ready('confirm')
    key('Tab')
    key('Tab')
    key('space')
    panel_ready('studio')
    expect(layout='canvas', saving=False, dirty=False)
    assert run('./korsi', 'profile', 'export') == newer
    key('ctrl+shift+z')
    expect(layout='flow', dirty=True)
    panel('alt+p', 'settings')
    expect(page='access', dirty=True)
    key('Escape')
    panel_ready('confirm')
    key('Tab')
    key('Tab')
    key('space')
    expect(panel='', dirty=False, saving=False)
    assert run('./korsi', 'profile', 'export') == original
    wait(lambda: 'animations { off;' not in appearance.read_text(), 'restore motion after Apply')
    expect(status=False)
    print('Settings, layout choice, display and Studio links, contrast, motion, Undo, Apply and conflict recovery passed.', flush=True)


def studio_page(name, *, bottom=False):
    # At 1280x800 Studio moves up 48 px when the bar is at the bottom.
    pages = ['appearance', 'layout', 'bar', 'dock', 'widgets', 'windows',
             'motion', 'shortcuts', 'profiles', 'history', 'performance']
    click(172, 188 + 42 * pages.index(name) - (48 if bottom else 0))
    expect(panel='studio', page=name)


def test_live_controls(first, second):
    # Start on the wallpaper so there is always a route back to Studio,
    # including when the host desktop claims the user's chosen shortcuts.
    click(450, 330, 3)
    panel_ready('context')
    capture('context')
    click(552, 358)
    panel_ready('studio')
    expect(page='appearance')
    appearance = next(HOME.glob('korsi.*/appearance.kdl'))
    original = appearance.read_text()
    click(1120, 394)  # Rose
    wait(lambda: '#FFADC8' in appearance.read_text(), 'custom focus ring')
    click(1160, 706)  # Increase only Korsi's scale
    expect(uiScale=105)
    assert niri('outputs')['winit']['logical']['scale'] == 1
    capture('scaled-studio')
    key('ctrl+z')
    expect(uiScale=100)
    studio_page('shortcuts')
    click(1013, 277)  # Alt+K
    click(1114, 365)  # Alt+U
    click(1082, 434)  # Workspace swipe
    wait(lambda: all(f'Mod+{key} ' in appearance.read_text() for key in ('K', 'U')), 'changed shortcuts')
    capture('shortcuts')
    click(172, 702)  # View desktop
    expect(panel='', dirty=True)
    drag(452, 32, -135, 0)
    expect(workspace=second)
    drag(318, 32, 135, 0)
    expect(workspace=first)
    panel('alt+k', 'launcher')
    close_panel()
    panel('alt+u', 'studio')
    for _ in range(4):
        key('ctrl+z')
    expect(dirty=False)
    wait(lambda: appearance.read_text() == original, 'undo the accent and both shortcuts')
    studio_page('performance')
    click(1100, 339)  # Explicit frame test, before the power saver test
    expect(timed=True, measuring=False)
    capture('timing')
    studio_page('appearance')
    close_panel()
    print('Wallpaper menu, custom accent, interface scale, shortcuts, workspace swipe and frame timing passed.', flush=True)


def test_dock_edges():
    # Preview each position while a tiled app covers the work area. Walk
    # through the real layer-shell input masks, including a shared bottom edge.
    for side, choice, x, y, button_x, button_y in [
            ('left', 968, 0, 425, 47, 365), ('right', 1047, 1279, 425, 1233, 365),
            ('bottom', 889, 640, 799, 573, 701)]:
        panel('alt+comma', 'studio')
        studio_page('dock')
        click(choice, 277)
        if side == 'bottom':
            studio_page('bar')
            click(1126, 249)  # Bottom
        expect(dirty=True)
        click(172, 654 if side == 'bottom' else 702)  # View desktop
        expect(panel='')
        time.sleep(0.35)
        xdo('mousemove', '--window', WINDOW, x, y)
        time.sleep(0.4)
        if CAPTURE:
            run('grim', str(CAPTURE / f'dock-{side}.png'))
        click(button_x, button_y)
        panel_ready('launcher')
        close_panel()
    panel('alt+comma', 'studio')
    key('ctrl+z')  # Restore the top bar; the dock is already back at the bottom.
    expect(dirty=False)
    studio_page('appearance')
    close_panel()
    print('Tiled-window dock reveal at both sides and above the bottom bar passed.', flush=True)


def test_tray(access=None):
    # Spawn the client via Niri to use the shell's private session bus.
    expect(tray=0)
    if access:
        role = access.Atspi.Role
        panel('alt+t', 'tray')
        access.expect('Close', role.PUSH_BUTTON, 'No apps in the system tray')
        close_panel()
    action('spawn', '--', os.environ.get('KORSI_DBUS_PYTHON', sys.executable), str(Path('tests/tray.py').resolve()))
    expect(tray=1)
    panel('alt+t', 'tray')
    if access:
        access.invoke(access.expect('Studio helper', role.MENU_ITEM, 'Right opens the app menu.'), 'Press')
    else:
        click(1024, 151)
    wait((HOME / 'tray-open').exists, 'tray item activation')
    expect(panel='')
    panel('alt+t', 'tray')
    click(1024, 151, 3)
    wait((HOME / 'tray-menu-0').exists, 'tray menu')
    time.sleep(0.22)
    if access:
        def designs():
            access.expect('Designs', role.MENU_ITEM, 'Right opens the submenu.')

        designs()
        for direction in ('Down', 'Up', 'End'):
            key(direction)
            option = access.expect('Show previews', role.MENU_ITEM)
            assert option.get_state_set().contains(access.Atspi.StateType.CHECKED)
            key('Home')
            designs()
        key('Left')
        access.expect('Studio helper', role.MENU_ITEM, 'Right opens the app menu.')
        key('Right')
        designs()
    click(1024, 151)
    wait((HOME / 'tray-menu-1').exists, 'tray submenu')
    time.sleep(0.22)
    capture('tray')
    key('BackSpace')
    if access:
        designs()
    key('Right')
    if access:
        access.expect('Open saved design', role.MENU_ITEM)
    else:
        time.sleep(0.25)
    key('Return')
    wait((HOME / 'tray-action').exists, 'tray submenu action')
    expect(panel='', tray=0)
    print('System tray registration, activation, submenu keyboard navigation and removal passed.', flush=True)


def notify(app, title, detail, timeout=0):
    action('spawn', '--', 'notify-send', '-a', app, '-t', str(timeout), title, detail)


def notification_actions():
    # A device warning has priority over application banners. Let it finish
    # before testing replacement and clicking the notification's action.
    expect(status=False)
    # Niri spawns on the nested bus, and sends normal command output to /dev/null.
    def send(name, *args):
        path = HOME / name
        action('spawn', '--', 'sh', '-c', 'file=$1; shift; exec notify-send "$@" > "$file"',
               'korsi-test', str(path), '-a', 'Studio', '-t', '0', *args)
        return lambda: path.exists() and path.read_text().strip()

    first = wait(send('first', '-p', 'Saving'), 'notification ID')
    expect(notifications=1, activeNotifications=1)
    replacement = wait(send('second', '-p', '-r', first, 'Saved'), 'replacement ID')
    assert first == replacement
    expect(notifications=1, groups=1, popup=True)
    pressed = send('action', '-r', first, '-A', 'default=Open', 'Open the design')
    time.sleep(0.35)
    click(1040, 102)
    assert wait(pressed, 'notification default action') == 'default'
    expect(notifications=0, popup=False)
    pressed = send('button', '-A', 'view=View', 'Design', 'Review this copy')
    expect(notifications=1, popup=True)
    panel('alt+n', 'notifications')
    capture('actions')
    click(914, 306)
    assert wait(pressed, 'notification center action') == 'view'
    expect(notifications=0, panel='')
    action('spawn', '--', 'notify-send', '-a', 'Studio', '-e', '-t', '600', 'Transient')
    expect(notifications=1, popup=True)
    expect(notifications=0, popup=False)


def test_studio():
    panel('alt+comma', 'studio')
    capture('studio')
    appearance = next(HOME.glob('korsi.*/appearance.kdl'))
    saved = appearance.read_text()
    click(904, 337)  # Tide
    expect(dirty=True)
    wait(lambda: '#71DFCE' in appearance.read_text(), 'Tide focus ring')
    key('ctrl+z')
    expect(dirty=False)
    wait(lambda: appearance.read_text() == saved, 'restore KDL')
    key('ctrl+shift+z')
    click(995, 579)  # Depth
    studio_page('layout')
    click(1091, 485)  # Canvas
    expect(layout='canvas', dirty=True)
    studio_page('widgets')
    drag(338, 280, 76, 62)
    expect(dirty=True)
    key('ctrl+z')  # One drag is one edit.
    capture('widgets')
    studio_page('profiles')
    click(879, 270)  # Save a copy
    xdo('type', 'Evening')
    key('Return')
    expect(designs=1, dirty=True)
    copy = json.loads(run('./korsi', 'profile', 'export', 'Evening'))
    assert (copy['layout'], copy['theme'], copy['wallpaper']) == ('canvas', 'tide', 'depth'), copy
    assert copy['clockX'] == copy['clockY'] == 0
    assert json.loads(run('./korsi', 'profile', 'export'))['layout'] == 'flow'
    studio_page('history')
    capture('history')
    studio_page('performance')
    click(994, 260)
    expect(measuring=True)
    expect(measured=True)
    click(856, 493)  # Set baseline
    expect(baseline=True)
    # Retain the reference but exclude all samples from the old draft. Return
    # to the same page for the comparison, then undo before applying the copy.
    studio_page('widgets')
    click(1148, 472)  # Hide Notes
    expect(measured=False, measuring=True, baseline=True)
    studio_page('performance')
    expect(measured=True, baseline=True)
    capture('performance')
    key('ctrl+z')
    expect(measured=False, measuring=True, baseline=True)
    key('Escape')
    expect(panel='confirm', measuring=False, measured=False, baseline=False)
    key('Escape')
    expect(panel='studio')
    key('ctrl+s')
    expect(dirty=False, saving=False)
    data = json.loads(run('./korsi', 'profile', 'export'))
    assert data == copy, data
    close_panel()
    wait(lambda: all(layer['namespace'] != 'korsi-dock' for layer in niri('layers')), 'hidden dock')
    key('alt+1')
    time.sleep(0.6)
    click(1060, 164)
    xdo('type', 'Studio notes')
    key('Return')
    key('Return')
    xdo('type', 'Try Mist with Porcelain.')
    key('Return')
    xdo('type', 'Keep the clock on the left.')
    click(494, 390)
    wait(lambda: all(l['namespace'] != 'korsi-banner' for l in niri('layers')), 'save message')
    capture('canvas')
    click(112, 145)
    panel_ready('calendar')
    close_panel()
    panel('alt+comma', 'studio')
    studio_page('appearance')
    click(1088, 277)  # Porcelain
    click(1117, 503)  # Mist
    studio_page('layout')
    click(1091, 341)  # Edge
    expect(layout='edge', dirty=True)
    capture('edge')
    studio_page('appearance', bottom=True)
    click(1088, 289)  # Contrast
    click(1117, 531)  # Prism
    studio_page('layout', bottom=True)
    click(902, 437)  # Focus
    expect(layout='focus', dirty=True)
    wait(lambda: '#FFE453' in appearance.read_text(), 'Contrast focus ring')
    click(172, 698)  # View desktop
    expect(panel='', dirty=True)
    panel('alt+space', 'launcher')
    wait(lambda: all(l['namespace'] != 'korsi-banner' for l in niri('layers')), 'preview message')
    if CAPTURE:
        expect(status=False, panel='launcher', layout='focus', dirty=True)
    capture('focus')
    close_panel()
    panel('alt+comma', 'studio')
    key('Escape')
    expect(panel='confirm')
    time.sleep(0.28)
    click(730, 444)  # Discard
    expect(panel='', layout='canvas', dirty=False)
    wait(lambda: '#71DFCE' in appearance.read_text(), 'restore Tide after discard')
    # Exercise a real I/O failure without modifying anything outside the fixture.
    blocked = Path(os.environ['XDG_CONFIG_HOME']) / 'korsi/preview/.current.json.tmp'
    blocked.mkdir()
    panel('alt+comma', 'studio')
    click(341, 610)  # Flow in the live preview
    expect(layout='flow', dirty=True)
    key('ctrl+s')
    expect(panel='studio', layout='canvas', dirty=False, saving=False)
    assert json.loads(run('./korsi', 'profile', 'export')) == data
    blocked.rmdir()
    key('ctrl+shift+z')
    expect(layout='flow', dirty=True)
    key('ctrl+z')
    expect(layout='canvas', dirty=False)
    close_panel()
    key('alt+2')
    expect(windows=1)
    print('Studio, layouts, generated KDL, library, measurement, undo/redo, save, discard and rollback passed.', flush=True)


def verify(args, stack, sink, devices):
    audio = args.audio or args.services
    initial = expect(connected=True, windows=0, apps=1, pins=1, dock=1, devices=audio, audio=audio,
                     wifi=args.services, bluetooth=args.services, battery=args.services, persistent=True,
                     wifiConnected=args.services, connections=int(args.services))
    required = {'korsi-wallpaper', 'korsi-bar', 'korsi-dock'}
    wait(lambda: required <= {layer['namespace'] for layer in niri('layers')}, 'initial shell layers')
    assert initial['outputs'] == 1 and initial['keyboard'] == 0
    # The IPC snapshot and layer registration can both precede the first
    # OpenGL frame. Wait for the active workspace's violet indicator.
    wait(lambda: sample(161, 30, 3)[2] > 215, 'rendered workspace indicator')
    capture('desktop')
    # Switch by clicking the second dot, then use a compositor shortcut.
    second = next(w for w in niri('workspaces') if w['idx'] == 2)
    click(190, 32)
    xdo('mousemove', '--window', WINDOW, 6, 6)
    expect(workspace=str(second['id']))
    key('alt+1')
    expect(workspace=initial['workspace'])
    key('alt+shift+space')
    expect(keyboard=1)
    key('alt+shift+space')
    expect(keyboard=0)
    click(132, 32)
    wait(lambda: niri('overview-state')['is_open'], 'overview button')
    key('alt+o')
    wait(lambda: not niri('overview-state')['is_open'], 'close overview')
    print('Bar, workspace IPC and English/Persian switching passed.', flush=True)
    test_settings(audio)
    check_displays(args.services)
    if args.services:
        check_lifecycle()
        check_portal()
    test_live_controls(initial['workspace'], str(second['id']))

    panel('alt+space', 'launcher')
    xdo('type', 'Korsi Storage')
    key('Return')
    expect(panel='', windows=1)
    def utility(title):
        return any(w['app_id'] == 'org.korsi.Essentials' and w['is_focused'] and w['title'] == title
                   for w in niri('windows'))
    wait(lambda: utility('Korsi Essentials · Storage'), 'Storage launched on the nested display')
    key('ctrl+4')
    wait(lambda: utility('Korsi Essentials · Apps'), 'on-demand Apps window')
    key('ctrl+w')
    expect(windows=0)
    print('Essentials launched from the nested menu and closed normally.', flush=True)

    panel('alt+space', 'launcher')
    capture('launcher')
    expect(recent=False, documents=0)
    key('ctrl+r')
    expect(recent=True, documents=1)
    xdo('type', 'studio notes')
    key('Return')
    expect(panel='', recent=False, documents=0, windows=1)
    assert niri('windows')[0]['app_id'] == 'korsi-viewer'
    key('alt+q')
    expect(windows=0)
    panel('alt+space', 'launcher')
    xdo('type', 'console')
    key('ctrl+p')
    expect(pins=0, dock=0)
    key('Return')
    active = expect(panel='', windows=1, dock=1)
    win = wait(lambda: next((w for w in niri('windows') if w['app_id'] == 'foot'), None), 'Foot window')
    expect(focused=str(win['id']))
    assert active['apps'] == 1
    key('ctrl+l')
    xdo('type', './korsi info')
    key('Return')
    time.sleep(0.22)
    capture('terminal')
    action('move-window-to-workspace', '2')
    expect(workspace=str(second['id']))
    key('alt+1')
    expect(workspace=initial['workspace'], focused='')
    time.sleep(0.5)
    # The running, unpinned terminal is the middle icon in the empty workspace.
    click(648, 752, 3)
    expect(pins=1)
    click(648, 752)
    expect(workspace=str(second['id']), focused=str(win['id']))
    # A tiled window hides the dock. Reveal it from the bottom edge and use
    # its launcher, then float the terminal to keep the dock visible.
    time.sleep(0.75)
    xdo('mousemove', '--window', WINDOW, 635, 799)
    time.sleep(0.4)
    click(573, 752)
    panel_ready('launcher')
    close_panel()
    test_dock_edges()
    key('alt+v')
    wait(lambda: niri('windows')[0]['is_floating'], 'floating Foot')
    action('set-window-width', '620')
    action('set-window-height', '345')
    action('move-floating-window', '-x', '135', '-y', '203')
    time.sleep(0.35)
    panel('alt+space', 'launcher')
    xdo('type', 'foot')
    key('Return')
    expect(panel='', windows=2, dock=1)
    other = next(w for w in niri('windows') if w['id'] != win['id'])
    expect(focused=str(other['id']))
    key('alt+v')
    wait(lambda: all(w['is_floating'] for w in niri('windows')), 'two floating terminals')
    time.sleep(0.45)
    click(648, 752)
    expect(focused=str(win['id']))
    click(648, 752)
    expect(focused=str(other['id']))
    key('alt+q')
    expect(windows=1, focused=str(win['id']))
    print('GIO app and document launch, pinning, reveal, grouping and cross-workspace focus passed.', flush=True)
    check_restart(win['id'])

    notify('Files', 'Transfer complete', 'The wallpaper collection is ready.')
    expect(notifications=1, popup=True, unread=1)
    capture('banner')
    notify('Files', 'Folder created', 'Pictures / Aurora')
    expect(notifications=2, groups=1)
    notify('Calendar', 'Design review', 'Tomorrow at 14:00')
    expect(notifications=3, groups=2)
    panel('alt+n', 'notifications')
    expect(unread=0, popup=False)
    capture('notifications')
    click(1220, 142)
    expect(quiet=True)
    close_panel()
    notify('Calendar', 'Quiet hours', 'Keep this in history.', 250)
    expect(notifications=4, popup=False, unread=1)
    expect(activeNotifications=3)
    panel('alt+n', 'notifications')
    expect(notifications=4, unread=0)
    click(1205, 94)
    expect(notifications=0)
    close_panel()
    print('D-Bus delivery, grouping, expiry, quiet mode and dismissal passed.', flush=True)

    panel('alt+s', 'quick')
    capture('settings')
    click(951, 255)
    expect(quiet=False)
    if args.services:
        check_radios()
    if audio:
        click(906, 297)
        wait(lambda: 'MUTED' in run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@'), 'mute')
        click(1012, 297)
        wait(lambda: 'MUTED' not in run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@')
             and '0.64' not in run('wpctl', 'get-volume', '@DEFAULT_AUDIO_SINK@'), 'volume')
        click(1012, 346)
        wait((HOME / 'light').is_file, 'backlight request')
        assert 1 <= int((HOME / 'light').read_text().strip().rstrip('%')) < 80
        click(1148, 247)
        wait((HOME / 'power').is_file, 'power profile request')
        assert (HOME / 'power').read_text().strip() == 'power-saver'
        check_tools()
    if args.services:
        check_reconnect(stack, sink, devices, win['id'])
    else:
        close_panel()
    print('Quick settings passed' + (' with private PipeWire outputs.' if audio else ' with devices off.'), flush=True)

    notification_actions()
    print('Replacement, banner and center actions, and transient expiry passed.', flush=True)
    if args.services and not args.atspi:
        test_tray()
    if args.xwayland:
        action('spawn', '--', 'xmessage', '-title', 'Korsi X11', 'Xwayland Satellite')
        expect(windows=2)
        wait(lambda: any(w['title'] == 'Korsi X11' for w in niri('windows')), 'X11 window')
        assert not run('xdotool', 'search', '--name', '^Korsi X11$', check=False)
        capture('xwayland')
        key('alt+q')
        expect(windows=1, focused=str(win['id']))
        print('On-demand Xwayland Satellite window passed.', flush=True)
    test_studio()
    check_log()
    # Kill only the Quickshell child selected in this private XDG runtime.
    try_scale()
    pid = shell_pid()
    assert pid
    os.kill(pid, signal.SIGKILL)
    wait(lambda: niri('outputs')['winit']['logical']['scale'] == 1, 'rollback after shell loss')
    expect(connected=True, windows=1, pins=1, layout='canvas', notifications=0, designs=1, measuring=False)
    assert shell_pid() != pid
    wait(lambda: any(layer['namespace'] == 'korsi-wallpaper' and layer['keyboard_interactivity'] == 'OnDemand'
                     for layer in niri('layers')), 'Canvas notes ready after restart')
    expect(focused=str(win['id']))
    xdo('type', 'touch "$HOME/recovered"')
    key('Return')
    wait((HOME / 'recovered').is_file, 'terminal receives keys after shell restart')
    key('alt+q')
    expect(windows=0)
    time.sleep(0.5)
    before = wallpaper_pixel()
    set_scale(1.25)
    panel('alt+s', 'quick')
    capture('fractional')
    assert not niri('overview-state')['is_open']
    logical = niri('outputs')['winit']['logical']
    assert (logical['width'], logical['height']) == (1024, 640)
    wait(lambda: all(abs(a - b) <= 5 for a, b in zip(before, wallpaper_pixel())), 'full wallpaper at 125%')
    set_scale(1)
    expect(panel='quick')
    close_panel()
    wait(lambda: all(abs(a - b) <= 5 for a, b in zip(before, wallpaper_pixel())), 'restore 100% wallpaper')
    # Keep the keyboard grab and partially typed search while changing scale.
    # 'not' selects Notifications, 'e' matches Foot's generic name, and only
    # the complete query 'note' selects Notes.
    panel('alt+space', 'launcher')
    xdo('type', 'not')
    set_scale(1.25)
    xdo('type', 'e')
    key('Return')
    panel_ready('notes')
    set_scale(1)
    close_panel()
    if not args.wayland:
        xdo('windowsize', WINDOW, 1024, 690)
        wait(lambda: niri('outputs')['winit']['logical']['width'] == 1024, 'resize')
        time.sleep(0.45)
    panel('alt+space', 'launcher')
    capture('compact')
    close_panel()
    check_log()
    print('Shell restart, terminal input, 125% scaling and panel dismissal passed.', flush=True)


def wayland_host(stack):
    log = HOME / 'weston-output.log'
    stack.enter_context(process(['weston', '-B', 'x11', '--shell=kiosk', '--renderer=pixman',
                                 '--no-config', '-S', 'test-host', '--width=1280', '--height=800',
                                 '--log=' + str(log)], 'weston'))
    wait((HOME / 'test-host').is_socket, 'Weston socket')
    match = wait(lambda: re.search(r'output 1280x800, window id (\d+)', log.read_text()), 'Weston window')
    return match.group(1)


def focus_session(env):
    global WINDOW
    sock = wait(lambda: next(HOME.glob('niri.*.sock'), None), 'Niri IPC socket')
    os.environ.update(NIRI_SOCKET=str(sock), WAYLAND_DISPLAY=sock.name.split('.')[1], QT_QPA_PLATFORM='wayland')
    if 'DISPLAY' in env:
        WINDOW = wait(lambda: run('xdotool', 'search', '--onlyvisible', '--name', '^niri$', check=False), 'nested display').splitlines()[0]
    assert '1280x800' in xdo('getwindowgeometry', WINDOW)
    xdo('windowfocus', WINDOW)
    xdo('mousemove', '--window', WINDOW, 6, 6)
    return sock


def test_startup(env):
    # Exercise startup before a working shell is available. Only the test
    # processes see these stand-ins. Niri and the private bus are real.
    for flags in [('--unknown',), ('--devices', '--safe-mode'), ('--devices', '--devices'),
                  ('--safe-mode', '--accessibility', '--devices'), ('--accessibility', '--accessibility')]:
        bad = sp.run(['./korsi', 'session', *flags], env=env, capture_output=True, timeout=5)
        assert bad.returncode == 2 and b'Usage:' in bad.stderr, flags
    stale = dict(env, AT_SPI_BUS_ADDRESS=f'unix:path={HOME}/missing-registry')
    bad = sp.run(['./korsi', 'session', '--safe-mode', '--accessibility'], env=stale, capture_output=True, timeout=6)
    expected = b'Quickshell 0.3.2+' if run(QS, '--version').lower().startswith('quickshell 0.3.1 ') else b'Host accessibility bus unavailable'
    assert bad.returncode == 1 and expected in bad.stderr, bad
    assert not list(HOME.glob('korsi.*')) and not list(HOME.glob('niri.*.sock'))
    for failure, message in [('activation', 'Could not configure the private D-Bus session'),
                             ('shell', 'Korsi shell failed to start repeatedly')]:
        tools = HOME / failure
        tools.mkdir()
        if failure == 'activation':
            update = tools / 'dbus-update-activation-environment'
            update.write_text('#!/bin/sh\nexit 1\n')
            update.chmod(0o700)
        # Use a private test launcher so that even a packaged copy uses the
        # failing shell for this check. Leave all real runtimes untouched.
        shutil.copy('korsi', tools)
        (tools / 'session').symlink_to(Path('session').resolve(), target_is_directory=True)
        (tools / 'korsi-core').symlink_to(CORE)
        shell = tools / 'quickshell/bin/quickshell'
        shell.parent.mkdir(parents=True)
        shell.write_text('''#!/bin/sh
if [ "$1" = --version ]; then echo 'Quickshell 0.3.2 (test)'; exit 0; fi
echo "${AT_SPI_BUS_ADDRESS-unset}" >> "$HOME/attempts"
exit 1
''')
        shell.chmod(0o700)
        startup = dict(env, PATH=str(tools) + ':' + env['PATH'], AT_SPI_BUS_ADDRESS='unix:path=/unused')
        log = 'failed-' + failure
        with process([str(tools / 'korsi'), 'session', '--safe-mode'], log, startup) as child:
            sock = focus_session(env)
            wait(lambda: next(HOME.glob('korsi.*/' + failure + '-failed'), None), failure + ' marker')
            # The marker precedes the IPC request. Allow the compositor to
            # finish its first software frame and put up its quit dialog.
            wait(lambda: niri('outputs').get('winit', {}).get('logical'), 'active output for exit prompt')
            time.sleep(0.6)
            assert child.poll() is None
            xdo('windowfocus', '--sync', WINDOW)
            key('Return')
            try:
                assert child.wait(timeout=8) == 1
            except sp.TimeoutExpired:
                capture(failure + '-timeout')
                raise
            assert message in (HOME / (log + '.log')).read_text()
            assert not sock.exists() and not list(HOME.glob('korsi.*'))
            attempts = HOME / 'attempts'
            if failure == 'activation':
                assert not attempts.exists()
            else:
                assert attempts.read_text().splitlines() == ['unset'] * 4
    print('Startup options, private activation failure, restart limit, Niri exit prompt and cleanup passed.', flush=True)


@contextmanager
def nested(env, *options):
    with process(['./korsi', 'session', *options], 'session', env) as session:
        focus_session(env)
        try:
            yield
            check_log()
        except BaseException:
            print('Last state:', state(), '\n', shell_log()[-2400:], file=sys.stderr)
            capture('failure')
            raise
        finally:
            run('niri', 'msg', 'action', 'quit', '-s', check=False)
            session.wait(timeout=8)
        assert session.returncode == 0 and not list(HOME.glob('korsi.*'))


def test_sound(access, announced):
    # Limit policy updates to this test's private PipeWire server. A preferred
    # output is a request; only the simulated policy manager changes the default.
    role = access.Atspi.Role
    preferred = 'default.configured.audio.sink'
    active = 'default.audio.sink'

    def metadata(key):
        return run('pw-metadata', '-n', 'default', '0', key)

    def route(name):
        run('pw-metadata', '-n', 'default', '0', active, json.dumps({'name': name}), 'Spa:String:JSON')

    panel('alt+p', 'settings')
    expect(page='system', audioOutputs=2, audio=True, changingOutput=False)
    key('Down')
    key('Down')
    expect(page='sound')
    access.expect('Korsi Speakers', role.RADIO_BUTTON, 'In use', focused=False)
    key('Right')
    access.expect('Mute', role.PUSH_BUTTON)
    key('Tab')
    slider = access.expect('Volume', role.SLIDER).get_value_iface()
    assert slider.get_current_value() == 64
    phones = access.expect('Korsi Headphones', role.RADIO_BUTTON, focused=False)
    access.invoke(phones, 'Toggle')
    expect(changingOutput=True)
    wait(lambda: 'korsi-phones' in metadata(preferred), 'PipeWire preference')
    assert 'korsi-test' in metadata(active)
    assert slider.get_current_value() == 64
    # With no policy response a preference can succeed while audio stays put.
    expect(changingOutput=False, status=True)
    announced('Preference saved. Your audio service is using another output.')
    phones = access.expect('Korsi Headphones', role.RADIO_BUTTON, 'Preferred')
    assert phones.get_state_set().contains(access.Atspi.StateType.CHECKED)
    route('korsi-phones')
    access.expect('Korsi Headphones', role.RADIO_BUTTON, 'In use')
    run('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', '0.37')
    wait(lambda: slider.get_current_value() == 37, 'volume followed switched output')
    expect(status=False, audio=True)
    capture('preferred-sound')
    speakers = access.expect('Korsi Speakers', role.RADIO_BUTTON, focused=False)
    access.invoke(speakers, 'Toggle')
    wait(lambda: 'korsi-test' in metadata(preferred), 'new preference')
    expect(changingOutput=True)
    route('korsi-test')
    expect(changingOutput=False, status=False, dirty=False)
    wait(lambda: slider.get_current_value() == 64, 'original output volume untouched')
    reset = access.expect('Clear preference', role.PUSH_BUTTON, 'Let your audio service choose the output.', focused=False)
    access.invoke(reset, 'Press')
    wait(lambda: 'korsi-test' not in metadata(preferred), 'cleared audio preference')
    expect(changingOutput=False, status=False, dirty=False)
    assert 'korsi-test' in metadata(active)
    # Policy can withdraw a pending preference without routing anything.
    access.invoke(phones, 'Toggle')
    expect(changingOutput=True)
    wait(lambda: 'korsi-phones' in metadata(preferred), 'pending preference')
    run('pw-metadata', '-n', 'default', '-d', '0', preferred)
    expect(changingOutput=False, status=True, dirty=False)
    announced('Audio preference unconfirmed. Check your host sound settings.')
    phones = access.expect('Korsi Headphones', role.RADIO_BUTTON)
    assert not phones.get_state_set().contains(access.Atspi.StateType.CHECKED)
    assert 'korsi-test' in metadata(active)
    assert slider.get_current_value() == 64
    bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'sleep')
    expect(asleep=True, panel='settings', interactive=False, status=False)
    assert not phones.get_state_set().contains(access.Atspi.StateType.ENABLED)
    access.invoke(phones, 'Toggle')
    assert 'korsi-' not in metadata(preferred)
    bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'resume')
    panel_ready('settings')
    access.expect('Korsi Headphones', role.RADIO_BUTTON)
    key('F6')
    key('Down')
    key('Right')
    access.expect('Wi-Fi', role.CHECK_BOX, 'Studio')
    key('Tab')
    radio = access.expect('Bluetooth', role.CHECK_BOX, '1 connected')
    access.invoke(radio, 'Toggle')
    expect(changingRadio=False, connections=0)
    access.expect('Bluetooth', role.CHECK_BOX, 'Off')
    key('space')
    expect(changingRadio=False, connections=1)
    key('F6')
    key('Down')
    key('Right')
    english = access.expect('English (US)', role.RADIO_BUTTON)
    persian = access.expect('Persian', role.RADIO_BUTTON, focused=False)
    for target, layout in ((persian, 1), (english, 0)):
        access.invoke(target, 'Toggle')
        expect(keyboard=layout, panel='settings', dirty=False)
        access.drain()
        assert target.get_state_set().contains(access.Atspi.StateType.CHECKED)
    close_panel()
    check_log()
    print('Settings AT-SPI: PipeWire routing and withdrawal, volume tracking, reset, sleep, radio and layout choice passed.', flush=True)


def test_accessible_devices(env, access, announced):
    # Only called with the private device services and backlight stand-in.
    role = access.Atspi.Role
    with nested(env, '--devices', '--accessibility'):
        expect(connected=True, audio=True, wifiConnected=True, connections=1, brightness=True, power=True)
        test_sound(access, announced)
        panel('alt+s', 'quick')
        expect(refreshing=False)
        access.expect('Do not disturb', role.CHECK_BOX, 'Off')
        key('shift+Tab')
        radio = access.expect('Bluetooth', role.CHECK_BOX, '1 connected')
        assert radio.get_state_set().contains(access.Atspi.StateType.CHECKED)
        access.invoke(radio, 'Toggle')
        expect(changingRadio=False, connections=0)
        radio = access.expect('Bluetooth', role.CHECK_BOX, 'Off')
        assert not radio.get_state_set().contains(access.Atspi.StateType.CHECKED)
        key('space')
        expect(changingRadio=False, connections=1)
        access.expect('Bluetooth', role.CHECK_BOX, '1 connected')
        key('shift+Tab')
        access.expect('Wi-Fi', role.CHECK_BOX, 'Studio')
        for enabled in ('false', 'true'):
            bus(NM, MANAGER, MOCK + 'UpdateProperties', NM, "{'WirelessHardwareEnabled': <" + enabled + ">}")
            expect(wifi=enabled == 'true')
            access.expect('Do not disturb', role.CHECK_BOX, 'Off')

        # A failed command must restore the accessible slider value as well
        # as the percentage label, even when the reading itself hasn't changed.
        for _ in range(4):
            key('Tab')  # Power saver, Mute, Volume, Brightness
        slider = access.expect('Brightness', role.SLIDER)
        value = slider.get_value_iface()
        assert value.get_current_value() == 80
        (HOME / 'deny').touch()
        access.invoke(slider, 'Decrease')
        wait((HOME / 'light-denied').exists, 'backlight action on the private fixture')
        announced("Couldn't change the backlight. Check device permissions.")
        wait(lambda: value.get_current_value() == 80, 'rejected backlight change reverted')
        access.expect('Brightness', role.SLIDER)
        assert not (HOME / 'light').exists()
        (HOME / 'deny').unlink()
        (HOME / 'light-denied').unlink()
        light = HOME / 'light'
        assert value.set_current_value(63)
        wait(lambda: light.exists() and light.read_text().strip() == '63%', 'AT-SPI backlight value applied')
        assert value.get_current_value() == 63
        close_panel()
        # A user can return to an app before the lock deadline. The warning
        # must still reach the reader, without opening a panel over the app.
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'ignore')
        expect(hostAvailable=True)
        panel('alt+shift+s', 'session')
        key('Tab')
        access.expect('Ask host to lock', role.PUSH_BUTTON, 'This login')
        key('space')
        expect(requestingLock=True)
        close_panel()
        expect(lockFailed=True, panel='', asleep=False)
        announced('Host lock unconfirmed. Use your desktop’s own lock shortcut.')
        assert (HOME / 'locks').read_text().splitlines() == ['ignore']
        (HOME / 'locks').unlink()
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'active')
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'sleep')
        expect(asleep=True, panel='', status=False)
        notify('Files', 'During sleep', 'Review this after waking.')
        expect(notifications=1, popup=False)
        announced('Files: During sleep', absent=True)
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'resume')
        expect(asleep=False, unread=1, popup=False)
        announced('Files: During sleep', absent=True)

        # Keep the actual editor alive. Its old accessible references must be
        # harmless until the overlay returns to the same focused control.
        panel('alt+comma', 'studio')
        key('Right')
        access.expect('Eclipse', role.RADIO_BUTTON)
        tide = access.expect('Tide', role.RADIO_BUTTON, focused=False)
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'sleep')
        expect(asleep=True, panel='studio', interactive=False, status=False)
        assert not tide.get_state_set().contains(access.Atspi.StateType.ENABLED)
        access.invoke(tide, 'Toggle')
        expect(dirty=False)
        overview = access.expect('Overview · Alt+O', role.PUSH_BUTTON, focused=False)
        assert not overview.get_state_set().contains(access.Atspi.StateType.ENABLED)
        bus(LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', 'resume')
        expect(asleep=False, dirty=False, interactive=True)
        access.expect('Eclipse', role.RADIO_BUTTON)
        close_panel()
    light.unlink()
    print('AT-SPI radio changes, focus after removal, brightness writes, delayed lock warning and silent sleep passed.', flush=True)


def test_essentials_input(access, announced, ime):
    role = access.Atspi.Role

    def launch(name):
        panel('alt+space', 'launcher')
        if ime:
            wait_for_input('fcitx-catalog')
        xdo('type', name)
        # Wait for the compositor and input method to deliver the full query
        # before accepting it. Each utility then starts its own Qt process.
        access.expect('Search the desktop', role.TEXT, f'{name}, 1 of 1')
        key('Return')
        wait(lambda: len(niri('windows')) == 1, name + ' window', timeout=25)
        expect(windows=1, panel='')

    launch('Korsi Apps')
    access.expect('Apps', role.PAGE_TAB, access.navigation)
    key('ctrl+l')
    announced('برای نرم‌افزارها و ابزارهای کرسی ذخیره شد.')
    access.expect('برنامه‌ها', role.PAGE_TAB, 'با بالا و پایین صفحه را عوض کنید. با کلید چپ وارد صفحه شوید و با F6 برگردید.')
    key('Left')
    key('Tab')
    key('Tab')
    name = 'جست‌وجوی برنامه، زبان و بسته'
    access.expect(name, role.TEXT, 'انتخاب‌های روزمره')
    if ime:
        wait_for_input('fcitx-catalog')
        key('ctrl+space')
        wait(lambda: run('fcitx5-remote', '-n') == 'm17n_fa_isiri', 'Persian catalog input')
        access.expect(name, role.TEXT, 'انتخاب‌های روزمره')
        for symbol in 'thdg':  # فایل on the ISIRI keyboard
            key(symbol)
        wait_for_input('fcitx-catalog', 'فایل')
        key('ctrl+space')
        wait(lambda: run('fcitx5-remote', '-n') == 'keyboard-us', 'Latin input restored')
        field = access.expect(name, role.TEXT, 'نتیجهٔ جست‌وجو  ·  \u2066۳\u2069')
        assert access.Atspi.Text.get_text(field, 0, -1) == 'فایل'
        capture('essentials-persian')
    key('ctrl+w')
    expect(windows=0)
    print('Wayland Essentials AT-SPI, RTL navigation' + (' and Persian Fcitx search' if ime else '') + ' passed.', flush=True)

    launch('Korsi Software')
    access.expect('صفحه‌های نرم‌افزارهای کرسی', role.PAGE_TAB_LIST, focused=False)
    access.expect('فهرست', role.PAGE_TAB, 'با بالا و پایین صفحه را عوض کنید. با کلید چپ وارد صفحه شوید و با F6 برگردید.')
    key('ctrl+f')
    access.expect(name, role.TEXT, 'انتخاب‌های روزمره')
    key('ctrl+w')
    expect(windows=0)
    print('Wayland Software launcher, shared Persian preference and catalog focus passed.', flush=True)


def test_accessibility(env, services=False, ime=False):
    # Python -I omits the script directory. Load the sibling client only for
    # this option so other checks don't depend on the AT-SPI introspection data.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import accessibility as a
    role = a.Atspi.Role
    name = 'Search the desktop'
    python = os.environ.get('KORSI_DBUS_PYTHON', sys.executable)
    with a.registry() as announced, process([python, 'tests/desktop_bus.py', 'accessibility'], 'accessibility'):
        run('gdbus', 'wait', '--session', '--timeout', '5', 'org.a11y.Bus')
        (HOME / 'accessibility-address').write_text(os.environ['AT_SPI_BUS_ADDRESS'])
        assert 'AT_SPI_BUS_ADDRESS' not in env
        env = dict(env, XDG_CONFIG_HOME=str(HOME / 'atspi-config'))
        with nested(env, '--accessibility'):
            data = expect(connected=True, apps=1, persistent=True)
            assert (HOME / 'accessibility-requested').exists()
            # Foot plus 17 built-in actions (including Clipboard) and the optional tray.
            count = 1 + 17 + int(data['tray'] >= 0)
            panel('alt+space', 'launcher')
            field = a.expect(name, role.TEXT, f'Foot, 1 of {count}')
            assert field.get_state_set().contains(a.Atspi.StateType.EDITABLE)
            key('Down')
            a.expect(name, role.TEXT, f'Lahaf Studio, 2 of {count}')
            announced(f'Lahaf Studio, 2 of {count}')
            row = a.expect('Lahaf Studio', role.LIST_ITEM, focused=False)
            assert row.get_state_set().contains(a.Atspi.StateType.SELECTED)
            xdo('type', 'not')
            a.expect(name, role.TEXT, 'Notifications, 1 of 2')
            announced('Notifications, 1 of 2')
            key('ctrl+a')
            xdo('type', 'clipboard')
            a.expect(name, role.TEXT, 'Clipboard and emoji, 1 of 1')
            key('Tab')
            a.expect('Clear search', role.PUSH_BUTTON)
            close_panel()

            with ExitStack() as stack:
                if ime:
                    stack.enter_context(input_engine('fcitx-catalog'))
                test_essentials_input(a, announced, ime)

            panel('alt+s', 'quick')
            a.expect('Quick settings', role.DIALOG, focused=False)
            a.invoke(a.expect('Do not disturb', role.CHECK_BOX, 'Off'), 'Toggle')
            quiet = a.expect('Do not disturb', role.CHECK_BOX, 'Quiet')
            assert quiet.get_state_set().contains(a.Atspi.StateType.CHECKED)
            key('Tab')
            a.expect('English (US)', role.PUSH_BUTTON, 'Switch layout')
            close_panel()
            notify('Files', 'Transfer complete', 'Ready to view.')
            expect(notifications=1, quiet=True, popup=False)
            announced('Files: Transfer complete', absent=True)
            panel('alt+n', 'notifications')
            a.expect('Notifications', role.DIALOG, focused=False)
            quiet = a.expect('Do not disturb', role.CHECK_BOX)
            assert quiet.get_state_set().contains(a.Atspi.StateType.CHECKED)
            key('Tab')
            a.expect('Dismiss Transfer complete', role.PUSH_BUTTON, 'Files: Ready to view.')
            notify('Calendar', 'Reminder', 'In five minutes.')
            expect(notifications=2, groups=2)
            a.expect('Dismiss Transfer complete', role.PUSH_BUTTON, 'Files: Ready to view.')
            key('space')
            expect(notifications=1)
            a.expect('Do not disturb', role.CHECK_BOX)
            key('space')
            expect(quiet=False)
            key('Tab')
            a.expect('Dismiss Reminder', role.PUSH_BUTTON, 'Calendar: In five minutes.')
            key('space')
            expect(notifications=0)
            close_panel()
            notify('Files', 'Saved locally', 'Open the folder to view your file.')
            expect(notifications=1, popup=True)
            announced('Files: Saved locally')
            panel('alt+n', 'notifications')
            notify('Mail', 'While reading', 'No banner over an open panel.')
            expect(notifications=2, unread=0, popup=False)
            announced('Mail: While reading', absent=True)
            key('Tab')
            a.expect('Dismiss While reading', role.PUSH_BUTTON, 'Mail: No banner over an open panel.')
            key('space')
            expect(notifications=1)
            a.expect('Do not disturb', role.CHECK_BOX)
            key('Tab')
            a.expect('Dismiss Saved locally', role.PUSH_BUTTON, 'Files: Open the folder to view your file.')
            key('space')
            expect(notifications=0)
            close_panel()
            panel('alt+p', 'settings')
            a.expect('Korsi Settings', role.DIALOG, focused=False)
            a.settings(key)
            expect(panel='', dirty=False)
            panel('alt+p', 'settings')
            a.invoke(a.expect('Accessibility', role.PAGE_TAB, a.navigation, focused=False), 'Press')
            key('Right')
            key('Tab')
            key('space')
            expect(page='access', dirty=True)
            # A separate bar surface is reachable through AT-SPI. It must
            # respect the same confirmation as the editor's close button.
            overview = a.expect('Overview · Alt+O', role.PUSH_BUTTON, focused=False)
            a.invoke(overview, 'Press')
            panel_ready('confirm')
            a.expect('Keep editing', role.PUSH_BUTTON, a.draft_warning(True))
            key('space')
            panel_ready('settings')
            a.expect('Accessibility', role.PAGE_TAB, a.navigation)
            key('ctrl+z')
            expect(dirty=False)
            close_panel()
            if services or data['tray'] >= 0:
                test_tray(a)

            panel('alt+shift+s', 'session')
            a.expect('Displays', role.PUSH_BUTTON, 'Alt+D')
            key('Tab')
            a.expect('Restart shell…', role.PUSH_BUTTON, 'Keep apps open')
            key('space')
            warning = 'Restart the shell? Your apps stay open. Notes, notifications and temporary designs will be lost.'
            a.expect('Restart the shell?', role.DIALOG, warning, focused=False)
            a.expect('Cancel', role.PUSH_BUTTON, warning)
            # The bar and dock have their own Wayland surfaces. A client can
            # still address their controls behind an exclusive overlay.
            overview = a.expect('Overview · Alt+O', role.PUSH_BUTTON, focused=False)
            assert not overview.get_state_set().contains(a.Atspi.StateType.ENABLED)
            a.invoke(overview, 'Press')
            a.expect('Cancel', role.PUSH_BUTTON, warning)
            key('Tab')
            a.expect('Restart shell', role.PUSH_BUTTON, warning)
            key('shift+Tab')
            key('space')
            a.expect('Restart shell…', role.PUSH_BUTTON, 'Keep apps open')
            close_panel()
            assert a.expect('Overview · Alt+O', role.PUSH_BUTTON, focused=False).get_state_set().contains(a.Atspi.StateType.ENABLED)

            panel('alt+d', 'displays')
            monitor = 'winit, 1280 by 800, 100%'
            a.expect(monitor, role.RADIO_BUTTON)
            key('Tab')
            current = a.expect('Try display scale 100%', role.RADIO_BUTTON)
            assert current.get_state_set().contains(a.Atspi.StateType.CHECKED)
            key('Tab')
            a.expect('Try display scale 125%', role.RADIO_BUTTON)
            key('space')
            expect(scaling=True, confirmingScale=True)
            a.expect('Revert', role.PUSH_BUTTON, 'Restore 100% on winit.')
            announced('Keep 125% on winit? Reverting in 15 seconds.')
            key('Tab')
            a.expect('Keep scale', role.PUSH_BUTTON, 'Keep 125% on winit until this session ends.')
            key('Escape')
            expect(scaling=False, panel='displays')
            assert niri('outputs')['winit']['logical']['scale'] == 1
            a.expect(monitor, role.RADIO_BUTTON)
            close_panel()

            panel('alt+comma', 'studio')
            a.studio(key, announced, persistent=True)
            expect(page='appearance', dirty=False, dialog=False)
            close_panel()
        if services:
            test_accessible_devices(env, a, announced)
    print('Wayland AT-SPI launcher, Quick settings, notifications, restart warning, scale rollback and Studio focus passed.', flush=True)


def test_document_portals(env):
    # Mount only in the wrapper's empty, disposable runtime. Keep the outer
    # process and mount alive while starting a real portal on the inner bus.
    assert HOME == Path.home() == Path(env['XDG_RUNTIME_DIR']) and not os.path.lexists(HOME / 'doc')
    assert env['DBUS_SESSION_BUS_ADDRESS'] == env['DBUS_SYSTEM_BUS_ADDRESS']
    prefix = Path(os.getenv('KORSI_TEST_PORTAL_DIR', '/usr/libexec'))
    store = 'org.freedesktop.impl.portal.PermissionStore'
    documents = 'org.freedesktop.portal.Documents'
    request = ['gdbus', 'call', '--session', '--dest', documents, '--object-path',
               '/org/freedesktop/portal/documents', '--method', documents + '.GetMountPoint']
    services = Path(env['XDG_DATA_HOME']) / 'dbus-1/services'
    assert services.parent.parent == HOME / 'data'
    services.mkdir(parents=True)
    for name, binary in [(store, 'xdg-permission-store'), (documents, 'xdg-document-portal')]:
        command = shlex.quote(str(prefix / binary))
        (services / (name + '.service')).write_text(f'[D-BUS Service]\nName={name}\nExec={command}\n')

    def mount(path):
        # Read the ID and device; a mount can be replaced at the same path.
        for line in Path('/proc/self/mountinfo').read_text().splitlines():
            fields = line.split()
            if fields[4].replace('\\040', ' ') == str(path) and ' - fuse.portal ' in line:
                return fields[0], fields[2]
        return None

    with ExitStack() as stack:
        stack.enter_context(process([prefix / 'xdg-permission-store'], 'permission-store', env))
        run('gdbus', 'wait', '--session', '--timeout', '5', store)
        parent = stack.enter_context(process([prefix / 'xdg-document-portal'], 'document-portal', env))
        run('gdbus', 'wait', '--session', '--timeout', '5', documents)
        response = run(*request)
        original = wait(lambda: mount(HOME / 'doc'), 'outer document mount')
        # Exercise an existing, non-persistent export. A replacement portal
        # could reuse a mount ID but would lose this temporary document.
        source = HOME / 'outer.txt'
        content = b'Korsi document portal check\n'
        source.write_bytes(content)
        fd = os.open(source, os.O_PATH)
        try:
            result = sp.check_output([*request[:-1], documents + '.Add', str(fd), 'false', 'false'],
                                     pass_fds=(fd,), text=True, timeout=8)
        finally:
            os.close(fd)
        # The document ID is opaque. Accept one path component, including
        # the longer IDs from newer portal versions.
        match = re.fullmatch(r"\('([^/'\n]+)',\)", result.strip())
        assert match and match[1] not in ('.', '..'), result
        exported = HOME / 'doc' / match[1] / source.name

        def preserved():
            assert parent.poll() is None and mount(HOME / 'doc') == original
            assert run(*request) == response
            assert exported.read_bytes() == content == source.read_bytes()

        preserved()
        with nested(env):
            expect(connected=True)
            inner = next(HOME.glob('korsi.*')) / 'doc'
            action('spawn', '--', *request)
            other = wait(lambda: mount(inner), 'nested document mount')
            assert other != original
            assert not (inner / match[1] / source.name).exists()
            preserved()
        assert not mount(inner)
        preserved()
    wait(lambda: not mount(HOME / 'doc'), 'outer document portal shutdown')
    assert source.read_bytes() == content
    print('Private FUSE mounts, original portal, temporary export and cleanup passed.', flush=True)


def test_gtk_portal(env):
    # Exercise D-Bus activation on Niri's own bus. Give the portal a separate
    # data home so GTK's recent list stays out of the document fixtures.
    config = HOME / 'gtk-config'
    data = HOME / 'gtk-data'
    env = dict(env, XDG_CONFIG_HOME=str(config), XDG_DATA_HOME=str(data))
    portals = config / 'xdg-desktop-portal'
    portals.mkdir(parents=True)
    (portals / 'portals.conf').write_text('[preferred]\ndefault=gtk\n')
    services = data / 'dbus-1/services'
    services.mkdir(parents=True)
    prefix = Path(os.getenv('KORSI_TEST_PORTAL_DIR', '/usr/libexec'))
    for name, binary in [('org.freedesktop.impl.portal.PermissionStore', 'xdg-permission-store'),
                         ('org.freedesktop.impl.portal.desktop.gtk', 'xdg-desktop-portal-gtk'),
                         ('org.freedesktop.portal.Desktop', 'xdg-desktop-portal')]:
        assert (prefix / binary).is_file(), prefix / binary
        command = shlex.join(['/usr/bin/env', 'XDG_DATA_DIRS=/usr/local/share:/usr/share', 'GSETTINGS_BACKEND=memory',
                              'GIO_USE_VFS=local', 'NO_AT_BRIDGE=1', 'GDK_BACKEND=wayland', str(prefix / binary)])
        (services / (name + '.service')).write_text(f'[D-BUS Service]\nName={name}\nExec={command}\n')

    def browse(title):
        expect(dialog=True, canBrowse=True)
        key('Tab')
        key('space')
        expect(browsing=True, interactive=False, windows=1)
        wait(lambda: any(w['is_focused'] and w['title'] == title + ' Korsi design' for w in niri('windows')),
             'focused GTK ' + title + ' dialog')
        assert not any(layer['namespace'] == 'korsi-panel' for layer in niri('layers'))
        time.sleep(0.4)  # Wait for GTK's location entry and the opening transition.

    def returned():
        panel_ready('studio')
        expect(browsing=False, windows=0, dialog=True, dirty=False, uiScale=100)

    path = HOME / 'Saved copy.json'
    with nested(env):
        expect(connected=True, persistent=True, canBrowse=True)
        panel('alt+comma', 'studio')
        studio_page('profiles')
        click(1059, 270)  # Export
        browse('Export')
        key('ctrl+a')
        xdo('type', str(path))
        key('Return')
        returned()
        assert not path.exists()
        key('Return')
        expect(dialog=False)
        exported = json.loads(path.read_bytes())
        assert exported == json.loads(run('./korsi', 'profile', 'export', env=env))
        path.write_text(json.dumps(dict(exported, uiScale=110)))
        original = path.read_bytes()
        for cancel in (True, False):
            click(996, 270)  # Import
            expect(dialog=True)
            if cancel:
                xdo('type', str(path))
            browse('Import')
            if cancel:
                key('Escape')  # Returning must preserve the path typed in Studio.
            else:
                key('ctrl+l')
                xdo('type', str(path))
                time.sleep(0.5)  # Allow the chooser to complete its location lookup.
                key('Return')
            returned()
            key('Return')
            expect(dialog=False, dirty=True, uiScale=110)
            key('ctrl+z')
            expect(dirty=False, uiScale=100)
        close_panel()
        assert path.read_bytes() == original and not (config / 'korsi/preview/current.json').exists()
    print('Wayland GTK portal activation, cancellation, keyboard handoff, export and import preview passed.', flush=True)


@contextmanager
def input_engine(label):
    # Only trace the test engine on the disposable display. The wrapper
    # deletes the trace along with its synthetic typing and private profile.
    engine = dict(os.environ, XDG_CONFIG_HOME=str(HOME / 'ime-config'), XDG_SESSION_TYPE='wayland',
                  WAYLAND_DEBUG='client')
    engine.pop('DISPLAY', None)
    engine.pop('XDG_DATA_DIRS', None)  # Fcitx needs its installed add-on metadata.
    with process(['fcitx5', '--disable', 'all', '--enable', 'keyboard,dbus,wayland,waylandim,m17n,unicode'],
                 label, engine) as fcitx:
        run('gdbus', 'wait', '--session', '--timeout', '5', 'org.fcitx.Fcitx5')
        # Owning the bus name can precede registration of the controller.
        wait(lambda: run('fcitx5-remote', '-q', check=False) == 'Korsi', 'Fcitx input profile')
        yield
        run('fcitx5-remote', '-e')
        assert fcitx.wait(timeout=6) == 0


def wait_for_input(label, text=None):
    # The controller can name the selected engine before its Wayland grab
    # receives a keymap. Wait for that grab and for Qt's committed text before
    # starting another composition. No editor contents travel over shell IPC.
    def ready():
        log = (HOME / (label + '.log')).read_text(errors='replace')
        context = log.rpartition('.activate()')[2]
        return ('.grab_keyboard(' in context and '.keymap(' in context and '.deactivate()' not in context
                and (text is None or f'.surrounding_text("{text}",' in context))
    wait(ready, 'Wayland input context' if text is None else 'Wayland text commit')


def test_input_method(env):
    # Use a separate design library, input method profile and Wayland display.
    # The outer private bus controls Fcitx; Qt receives native Wayland events.
    config = HOME / 'ime-config'
    env = dict(env, XDG_CONFIG_HOME=str(config))
    (config / 'fcitx5').mkdir(parents=True)
    (config / 'fcitx5/profile').write_text('''[Groups/0]
Name=Korsi
Default Layout=us
DefaultIM=m17n_fa_isiri

[Groups/0/Items/0]
Name=keyboard-us

[Groups/0/Items/1]
Name=m17n_fa_isiri

[GroupOrder]
0=Korsi
''', encoding='utf-8')

    def compose(code, finish):
        key('ctrl+shift+u')
        for symbol in code:
            key(symbol)
        wait(lambda: f'.set_preedit_string("U+{code}",' in (HOME / 'fcitx.log').read_text(errors='replace'),
             'Fcitx Unicode preedit')
        key(finish)
        if finish == 'Return':
            # A commit need not cause a new surrounding-text event. Check
            # delivery here and verify the actual result in the app below.
            commit = f'.commit_string("{chr(int(code, 16))}")'
            wait(lambda: commit in (HOME / 'fcitx.log').read_text(errors='replace'), 'Fcitx Unicode commit')

    def wait_for_keyboard():
        wait_for_input('fcitx')
        wait(lambda: run('fcitx5-remote', '-n') == 'keyboard-us', 'Fcitx keyboard context')

    with nested(env):
        expect(connected=True, persistent=True, designs=0)
        with input_engine('fcitx'):
            panel('alt+comma', 'studio')
            studio_page('profiles')
            click(879, 270)
            expect(dialog=True)
            wait_for_keyboard()
            key('BackSpace')
            wait_for_input('fcitx', '')
            # Keep input method changes in the same event stream as typing.
            # A D-Bus switch can overtake the last key through nested Weston.
            key('ctrl+space')
            wait(lambda: run('fcitx5-remote', '-n') == 'm17n_fa_isiri', 'Persian m17n input method')
            # The controller can report the new engine before the nested
            # Wayland client processes the switch. Round-trip through Qt too.
            expect(panel='studio', dialog=True, designs=0)
            for symbol in ['semicolon', 'v', 's', 'd']:
                key(symbol)
            wait_for_input('fcitx', 'کرسی')
            key('ctrl+space')
            wait_for_keyboard()
            expect(panel='studio', dialog=True, designs=0)
            compose('06f1', 'Return')  # Persian digit one. Enter commits only the digit.
            expect(dialog=True, designs=0)
            capture('persian')
            key('Return')
            expect(dialog=False, designs=1)
            saved = run('./korsi', 'profile', 'list', env=env).splitlines()
            assert 'کرسی۱' in saved, saved
            # Saving closes the editor before the Wayland input context has
            # finished switching. Let the save message clear and check focus
            # again before sending Escape through Fcitx's new keyboard grab.
            expect(panel='studio', interactive=True, dialog=False, status=False, designs=1)
            wait_for_keyboard()
            close_panel()
            panel('alt+space', 'launcher')
            wait_for_keyboard()
            xdo('type', 'not')
            wait_for_input('fcitx', 'not')
            compose('61', 'Escape')  # Cancel a pending 'a' without dismissing the launcher.
            expect(panel='launcher', interactive=True)
            compose('65', 'Return')  # 'e' changes the first match from Notifications to Notes.
            expect(panel='launcher', interactive=True)
            key('Return')
            expect(panel='notes', interactive=True)
            wait_for_keyboard()
            close_panel()
    print('Wayland Fcitx 5, Persian design round trip, launcher preedit, cancel and commit passed.', flush=True)


def test_recovery(env):
    config = Path(os.environ['XDG_CONFIG_HOME']) / 'korsi'
    active = config / 'preview/current.json'
    saved = json.loads(active.read_bytes())

    def contents():
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in config.rglob('*') if p.is_file()}

    before = contents()
    with nested(env, '--safe-mode'):
        expect(connected=True, apps=1, layout='flow', designs=0, persistent=False, safe=True,
               devices=False, pins=0, damaged=False, canBrowse=False, hostAvailable=False)
        panel('alt+space', 'launcher')
        xdo('type', 'foot')
        key('ctrl+p')
        expect(pins=1)
        close_panel()
        panel('alt+comma', 'studio')
        click(586, 604)  # Focus in the live preview
        expect(dirty=True, layout='focus')
        studio_page('profiles')
        click(879, 270)
        xdo('type', 'Temporary')
        key('Return')
        expect(designs=1)
        key('ctrl+s')
        expect(dirty=False, persistent=False)
        close_panel()
    assert contents() == before, 'Safe mode changed a persistent store'

    # Prepare a known recovery point, then damage the disposable active file.
    run('./korsi', 'profile', 'apply', 'edge')
    active.write_bytes(b'{broken')
    before = contents()
    with nested(env):
        expect(connected=True, apps=1, layout='flow', designs=1, persistent=False, safe=False,
               pins=1, damaged=True)
        panel('alt+comma', 'studio')
        studio_page('profiles')
        capture('recovery')
        assert contents() == before, 'Startup silently changed a damaged profile'
        click(922, 325)  # Recover previous design
        expect(dialog=True)
        key('space')  # Cancel must be the safe default.
        expect(dialog=False, damaged=True)
        assert contents() == before, 'Cancellation changed the damaged profile'
        click(922, 325)
        expect(dialog=True)
        key('Tab')
        key('space')  # Confirm only after moving focus to Recover.
        expect(damaged=False, layout='canvas', persistent=True, dirty=False)
        assert json.loads(active.read_bytes()) == saved
        wait(lambda: '#71DFCE' in next(HOME.glob('korsi.*/appearance.kdl')).read_text(), 'recovered focus ring')
        close_panel()
    print('Nested safe mode, temporary pins and copies, damaged startup and confirmed recovery passed.', flush=True)


def main(args):
    global WINDOW
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    application()
    manual = Path(os.environ['XDG_CONFIG_HOME']) / 'niri/config.kdl'
    manual.parent.mkdir(parents=True)
    manual.write_text('// Manually maintained host configuration.\n')
    unchanged = manual.stat().st_mtime_ns, manual.read_bytes()
    with ExitStack() as stack:
        devices = virtual_devices(stack) if args.services else None
        sink = virtual_audio(stack) if args.audio or args.services else None
        env = os.environ.copy()
        if args.wayland:
            WINDOW = wayland_host(stack)
            env.pop('DISPLAY')
            env['WAYLAND_DISPLAY'] = 'test-host'
        if args.documents:
            test_document_portals(env)
            assert (manual.stat().st_mtime_ns, manual.read_bytes()) == unchanged
            return
        if args.clipboard:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import clipboard_session
            clipboard_session.check(sys.modules[__name__], env, args.services)
            assert (manual.stat().st_mtime_ns, manual.read_bytes()) == unchanged
            return
        test_startup(env)
        if args.ime:
            test_input_method(env)
        if args.gtk:
            test_gtk_portal(env)
        if args.atspi:
            test_accessibility(env, args.services, args.ime)
        with nested(env, *(['--devices'] if args.audio or args.services else [])):
            verify(args, stack, sink, devices)
        test_recovery(env)
        with process(['./korsi', 'session', '--safe-mode'], 'signal', env) as session:
            sock = wait(lambda: next(HOME.glob('niri.*.sock'), None), 'signal test display')
            os.environ.update(NIRI_SOCKET=str(sock), WAYLAND_DISPLAY=sock.name.split('.')[1])
            expect(connected=True, safe=True)
            session.terminate()  # Signal only the launcher, never the desktop running the test.
            assert session.wait(timeout=8) == 143
            wait(lambda: not sock.exists() and not list(HOME.glob('korsi.*')), 'compositor and runtime cleanup')
        print('Launcher termination cleaned up the nested compositor and private config.', flush=True)
        assert (manual.stat().st_mtime_ns, manual.read_bytes()) == unchanged


if __name__ == '__main__':
    if os.environ.get('KORSI_TEST_XVFB') != '1' or not os.environ.get('DISPLAY'):
        sys.exit('Run tools/session-check.sh to isolate the test.')
    parser = argparse.ArgumentParser()
    parser.add_argument('--audio', action='store_true')
    parser.add_argument('--atspi', action='store_true', help='Check the live shell on a private accessibility bus (Quickshell 0.3.2+)')
    parser.add_argument('--gtk', action='store_true', help='Exercise a real GTK file portal on nested Wayland')
    parser.add_argument('--documents', action='store_true', help='Only check two real document portals (needs FUSE)')
    parser.add_argument('--ime', action='store_true', help='Exercise Wayland input methods using Fcitx 5 and m17n')
    parser.add_argument('--services', action='store_true', help='Also test audio, Wi-Fi, Bluetooth and battery using private services')
    parser.add_argument('--xwayland', action='store_true', help='Verify X11 client integration via Xwayland Satellite')
    parser.add_argument('--wayland', action='store_true', help='Run Niri inside a private Weston display')
    parser.add_argument('--clipboard', action='store_true', help='Only check Super+V with a private PySide6 Wayland client')
    parser.add_argument('--capture', type=Path, help='Save PNGs of the disposable Niri output here')
    options = parser.parse_args()
    if options.documents and any((options.services, options.atspi, options.gtk, options.clipboard,
                                  options.ime, options.xwayland, options.audio)):
        parser.error('Run --documents separately, optionally with --wayland')
    HOME = Path(os.environ['XDG_RUNTIME_DIR'])
    CAPTURE = options.capture
    if CAPTURE:
        CAPTURE.mkdir(parents=True, exist_ok=True)
    # Use the same runtime for IPC, log lookup and launch on mixed installs.
    doctor = run('./korsi', 'doctor', env=dict(os.environ, KORSI_HOST='qs'))
    QS = re.search(r'^Preview host: (.+) \(qs\)$', doctor, re.M)[1]
    CORE = re.search(r'^Rust backend: (.+)$', doctor, re.M)[1]
    main(options)
