"""Nested Niri integration and optional screenshot capture. Use tools/session-check.sh."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess as sp
import sys
import time

NM = 'org.freedesktop.NetworkManager'
MANAGER = '/org/freedesktop/NetworkManager'
BLUEZ = 'org.bluez'
UPOWER = 'org.freedesktop.UPower'
MOCK = 'org.freedesktop.DBus.Mock.'
WIFI = MANAGER + '/Devices/wifi'
HEADPHONES = '01:23:45:67:89:AB'


def run(*args, check=True):
    result = sp.run(args, text=True, capture_output=True, timeout=8)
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
    if re.search(r'(?:WARN|ERROR).*?(?:\.qml:|TypeError|ReferenceError|binding loop)', log, re.I):
        raise AssertionError(log[-4000:])


@contextmanager
def process(args, name, env=None):
    with (HOME / (name + '.log')).open('w+') as log:
        child = sp.Popen(args, stdout=log, stderr=sp.STDOUT, start_new_session=True, env=env)
        try:
            yield child
        except BaseException:
            log.seek(0)
            if name == 'session' or child.poll() is not None:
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


def virtual_audio(stack):
    # A private server with only a null sink. No session manager, device
    # discovery, microphone or connection to the user's audio server.
    os.environ.update(PIPEWIRE_RUNTIME_DIR=str(HOME), PIPEWIRE_REMOTE='pipewire-0')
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
]
''', encoding='utf-8')
    stack.enter_context(process(['pipewire', '-c', str(conf)], 'audio'))
    wait((HOME / 'pipewire-0').is_socket, 'PipeWire socket')
    run('pw-metadata', '-n', 'default', '0', 'default.audio.sink', '{"name":"korsi-test"}', 'Spa:String:JSON')
    run('wpctl', 'set-volume', '@DEFAULT_AUDIO_SINK@', '0.64')
    # Do not use a host backlight or power profile even if installed.
    bin_dir = HOME / 'bin'
    bin_dir.mkdir()
    for name, script in {
        'brightnessctl': '''case "$*" in
  '-c backlight -m info') light=80%; if test -f "$HOME/light"; then light=$(cat "$HOME/light"); fi
                          echo "test,backlight,${light%?},$light,100";;
  '-c backlight set '*) echo "$4" > "$HOME/light";;
  *) exit 1;;
esac''',
        'powerprofilesctl': '''case "$1" in
  get) if test -f "$HOME/power"; then cat "$HOME/power"; else echo balanced; fi;;
  set) echo "$2" > "$HOME/power";;
  *) exit 1;;
esac'''
    }.items():
        path = bin_dir / name
        path.write_text('#!/bin/sh\n' + script + '\n', encoding='utf-8')
        path.chmod(0o700)
    os.environ['PATH'] = str(bin_dir) + ':' + os.environ['PATH']


def bus(service, path, method, *args):
    return run('gdbus', 'call', '--session', '--dest', service, '--object-path', path,
               '--method', method, *args)


def virtual_devices(stack):
    # The outer bus is disposable. The nested shell gets a second, private
    # notification bus, and sees this one in place of a physical system bus.
    python = os.environ.get('KORSI_DBUS_PYTHON', sys.executable)
    for service, template in [(NM, 'networkmanager'), (BLUEZ, 'bluez5'), (UPOWER, 'upower')]:
        stack.enter_context(process([python, '-m', 'dbusmock', '--session', '-t', template], template))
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


def check_radios():
    def read(service, path, interface, prop):
        return 'true' in bus(service, path, 'org.freedesktop.DBus.Properties.Get', interface, prop)
    for x, props in [(960, (NM, MANAGER, NM, 'WirelessEnabled')),
                     (1160, (BLUEZ, '/org/bluez/hci0', 'org.bluez.Adapter1', 'Powered'))]:
        assert read(*props)
        click(x, 160)
        wait(lambda: not read(*props), 'toggle off ' + props[-1])
        click(x, 160)
        wait(lambda: read(*props), 'toggle on ' + props[-1])
    # Simulate a hardware switch and a removable battery. Capability changes
    # must reach the live controls even while Quick settings stays open.
    for enabled in (False, True):
        for service, path, iface, prop in [
                (NM, MANAGER, NM, 'WirelessHardwareEnabled'),
                (UPOWER, '/org/freedesktop/UPower/devices/DisplayDevice', UPOWER + '.Device', 'IsPresent')]:
            bus(service, path, 'org.freedesktop.DBus.Properties.Set', iface, prop, '<' + str(enabled).lower() + '>')
        expect(wifi=enabled, battery=enabled)
    bus(BLUEZ, '/', 'org.bluez.Mock.DisconnectDevice', 'hci0', HEADPHONES)
    bus(NM, '/org/freedesktop', MOCK + 'SetDeviceDisconnected', WIFI)
    bus(UPOWER, '/org/freedesktop/UPower/devices/DisplayDevice', 'org.freedesktop.DBus.Properties.Set',
        UPOWER + '.Device', 'State', '<uint32 1>')
    expect(wifiConnected=False, connections=0, charging=True)
    print('Virtual NetworkManager, BlueZ and UPower state changes passed.', flush=True)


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
    expect(panel='')
    wait(lambda: not any(layer['namespace'] == 'korsi-panel' for layer in niri('layers')), 'release grab')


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


def test_tray():
    # Spawn the client via Niri to use the shell's private session bus.
    expect(tray=0)
    action('spawn', '--', os.environ.get('KORSI_DBUS_PYTHON', sys.executable), str(Path('tests/tray.py').resolve()))
    expect(tray=1)
    panel('alt+t', 'tray')
    click(1024, 151)
    wait((HOME / 'tray-open').exists, 'tray item activation')
    expect(panel='')
    panel('alt+t', 'tray')
    click(1024, 151, 3)
    wait((HOME / 'tray-menu-0').exists, 'tray menu')
    time.sleep(0.22)
    click(1024, 151)
    wait((HOME / 'tray-menu-1').exists, 'tray submenu')
    time.sleep(0.22)
    capture('tray')
    key('BackSpace')
    click(1024, 151)
    time.sleep(0.25)
    click(1024, 151)
    wait((HOME / 'tray-action').exists, 'tray submenu action')
    expect(panel='', tray=0)
    print('System tray registration, activation, nested menu and removal passed.', flush=True)


def notify(app, title, detail, timeout=0):
    action('spawn', '--', 'notify-send', '-a', app, '-t', str(timeout), title, detail)


def notification_actions():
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
        wait(lambda: not state()['status'], 'preview message')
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


def verify(args):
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
    test_live_controls(initial['workspace'], str(second['id']))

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
    close_panel()
    print('Quick settings passed' + (' with a private PipeWire sink.' if audio else ' with devices off.'), flush=True)

    notification_actions()
    print('Replacement, banner and center actions, and transient expiry passed.', flush=True)
    if args.services:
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
    instances = json.loads(run(QS, '-p', 'session.qml', 'list', '-j'))
    assert len(instances) == 1, instances
    pid = instances[0]['pid']
    os.kill(pid, signal.SIGKILL)
    expect(connected=True, windows=1, pins=1, layout='canvas', notifications=0, designs=1, measuring=False)
    assert json.loads(run(QS, '-p', 'session.qml', 'list', '-j'))[0]['pid'] != pid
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


@contextmanager
def nested(env, *options):
    global WINDOW
    with process(['./korsi', 'session', *options], 'session', env) as session:
        sock = wait(lambda: next(HOME.glob('niri.*.sock'), None), 'Niri IPC socket')
        os.environ.update(NIRI_SOCKET=str(sock), WAYLAND_DISPLAY=sock.name.split('.')[1], QT_QPA_PLATFORM='wayland')
        try:
            if 'DISPLAY' in env:
                WINDOW = wait(lambda: run('xdotool', 'search', '--onlyvisible', '--name', '^niri$', check=False), 'nested display').splitlines()[0]
            assert '1280x800' in xdo('getwindowgeometry', WINDOW)
            xdo('windowfocus', WINDOW)
            xdo('mousemove', '--window', WINDOW, 6, 6)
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


def test_recovery(env):
    config = Path(os.environ['XDG_CONFIG_HOME']) / 'korsi'
    active = config / 'preview/current.json'
    saved = json.loads(active.read_bytes())

    def contents():
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in config.rglob('*') if p.is_file()}

    before = contents()
    with nested(env, '--safe-mode'):
        expect(connected=True, apps=1, layout='flow', designs=0, persistent=False, safe=True,
               devices=False, pins=0, damaged=False)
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
        key('space')  # Confirm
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
        if args.services:
            virtual_devices(stack)
        if args.audio or args.services:
            virtual_audio(stack)
        env = os.environ.copy()
        if args.wayland:
            WINDOW = wayland_host(stack)
            env.pop('DISPLAY')
            env['WAYLAND_DISPLAY'] = 'test-host'
        with nested(env, *(['--devices'] if args.audio or args.services else [])):
            verify(args)
        test_recovery(env)
        assert (manual.stat().st_mtime_ns, manual.read_bytes()) == unchanged


if __name__ == '__main__':
    if os.environ.get('KORSI_TEST_XVFB') != '1' or not os.environ.get('DISPLAY'):
        sys.exit('Run tools/session-check.sh to isolate the test.')
    parser = argparse.ArgumentParser()
    parser.add_argument('--audio', action='store_true')
    parser.add_argument('--services', action='store_true', help='Also test audio, Wi-Fi, Bluetooth and battery using private services')
    parser.add_argument('--xwayland', action='store_true', help='Verify X11 client integration via Xwayland Satellite')
    parser.add_argument('--wayland', action='store_true', help='Run Niri inside a private Weston display')
    parser.add_argument('--capture', type=Path, help='Save PNGs of the disposable Niri output here')
    options = parser.parse_args()
    HOME = Path(os.environ['XDG_RUNTIME_DIR'])
    CAPTURE = options.capture
    if CAPTURE:
        CAPTURE.mkdir(parents=True, exist_ok=True)
    QS = shutil.which('quickshell') or shutil.which('qs')
    if not QS:
        sys.exit('Missing Quickshell')
    main(options)
