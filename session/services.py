"""Optional GIO bridge. Run in isolated Python mode, outside the Qt event loop."""
import json
import os
import re
import secrets
import sys
from urllib.parse import unquote

from gi.repository import Gio, GLib


PORTAL = 'org.freedesktop.portal.Desktop'
DESKTOP = '/org/freedesktop/portal/desktop'
REQUEST = 'org.freedesktop.portal.Request'
LOGIN = 'org.freedesktop.login1'
MANAGER = LOGIN + '.Manager'
LOGIN_PATH = '/org/freedesktop/login1'
SESSION = LOGIN + '.Session'
PROPERTIES = 'org.freedesktop.DBus.Properties'


def send(**data):
    print(json.dumps(data, ensure_ascii=True), flush=True)


def call(bus, service, path, interface, method, reply, args=None):
    return bus.call_sync(service, path, interface, method, args, GLib.VariantType.new(reply),
                          Gio.DBusCallFlags.NONE, 3500, None).unpack()


def accessibility_address():
    # Only the explicitly requested accessibility bus crosses into the nested
    # session. Never substitute the host's general session bus for it.
    address = os.getenv('AT_SPI_BUS_ADDRESS')
    if not address:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        address, = call(bus, 'org.a11y.Bus', '/org/a11y/bus', 'org.a11y.Bus', 'GetAddress', '(s)')
    # A bus address may carry a GUID in addition to its socket name.
    host = os.getenv('DBUS_SESSION_BUS_ADDRESS', '').split(';')
    socket = unquote(address.split(',', 1)[0], errors='strict')
    if (not address.startswith(('unix:path=/', 'unix:abstract=')) or ';' in address
            or not address.isprintable() or not Gio.dbus_is_supported_address(address)
            or not socket.isprintable() or socket == 'unix:abstract='
            or any(socket == unquote(entry.split(',', 1)[0]) for entry in host)):
        raise ValueError('Expected a local accessibility bus')
    # A stale address can survive a desktop restart. Check the registry before
    # opening Niri so an opt-in launch cannot silently lose screen reader access.
    # Peer.Ping also works with a registry activated on first use.
    loop = GLib.MainLoop()
    connection = None

    def connected(_source, result):
        nonlocal connection
        connection = result
        loop.quit()

    flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
    Gio.DBusConnection.new_for_address(address, flags, None, None, connected)
    GLib.timeout_add(3000, loop.quit)
    loop.run()
    if connection is None:
        raise ValueError('Accessibility bus unavailable')
    registry = Gio.DBusConnection.new_for_address_finish(connection)
    call(registry, 'org.a11y.atspi.Registry', '/org/a11y/atspi/accessible/root',
         'org.freedesktop.DBus.Peer', 'Ping', '()')
    print(address)


INSTALLERS = ('.rpm', '.appimage', '.deb', '.exe', '.msi', '.flatpakref')


def local_file(uris, suffix):
    if not isinstance(uris, list) or len(uris) != 1:
        return None
    uri = uris[0]
    if not isinstance(uri, str) or not uri.startswith('file:///') or '?' in uri or '#' in uri:
        return None
    if re.search(r'%(?![0-9a-fA-F]{2})', uri):
        return None
    path = unquote(uri[7:], errors='strict')
    if (path.startswith('//') or not path.lower().endswith(suffix) or len(path.encode()) > 4096
            or not path.replace('\u200c', '').isprintable()):
        return None
    return path


def choose(mode):
    saving = mode == 'save'
    suffix = {'rpm': '.rpm', 'installer': INSTALLERS}.get(mode, '.json')
    # Subscribe before sending the request: a fast chooser can respond before
    # the method returns. Only this connection's unique request is accepted.
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    token = 'korsi_' + secrets.token_hex(12)
    sender = bus.get_unique_name()[1:].replace('.', '_')
    handle = f'{DESKTOP}/request/{sender}/{token}'
    loop = GLib.MainLoop()
    result = {}
    responded = False

    def response(_bus, source, path, _interface, _signal, params):
        nonlocal responded
        if source != owner or path != handle or not params.is_of_type(GLib.VariantType.new('(ua{sv})')):
            return
        responded = True
        code, values = params.unpack()
        # The GTK backend can report Escape as "other" with an explicit
        # empty URI list. Leave the existing field alone in either case.
        if code == 1 or (code == 2 and values.get('uris') == []):
            result['cancelled'] = True
        elif code == 0:
            try:
                result['path'] = local_file(values.get('uris'), suffix)
            except UnicodeError:
                result['path'] = None
        loop.quit()

    bus.signal_subscribe(PORTAL, REQUEST, 'Response', None, None, Gio.DBusSignalFlags.NONE, response)
    name, patterns = ('RPM', ['*.rpm']) if mode == 'rpm' else ('Korsi designs', ['*.json'])
    if mode == 'installer':
        name = 'Installers'
        patterns = ['*.' + ''.join(f'[{c}{c.upper()}]' for c in ext[1:]) for ext in INSTALLERS]
    options = {'handle_token': GLib.Variant('s', token),
               'filters': GLib.Variant('a(sa(us))', [(name, [(0, p) for p in patterns])])}
    if saving:
        options['current_name'] = GLib.Variant('s', 'korsi-design.json')
    method, title = ('SaveFile', 'Export Korsi design') if saving else ('OpenFile', 'Import Korsi design')
    if mode == 'rpm':
        title = 'Open RPM'
    elif mode == 'installer':
        title = 'Korsi Software'
    returned, = call(bus, PORTAL, DESKTOP, 'org.freedesktop.portal.FileChooser', method, '(o)',
                     GLib.Variant('(ssa{sv})', ('', title, options)))
    if returned != handle:
        raise ValueError('Unexpected request handle')
    owner, = call(bus, 'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                  'GetNameOwner', '(s)', GLib.Variant('(s)', (PORTAL,)))
    Gio.bus_watch_name_on_connection(bus, owner, Gio.BusNameWatcherFlags.NONE, None,
                                     lambda *_: loop.quit())
    GLib.timeout_add_seconds(120, loop.quit)

    def cancel(*_):
        result['cancelled'] = True
        loop.quit()

    GLib.io_add_watch(sys.stdin, GLib.PRIORITY_DEFAULT, GLib.IO_IN | GLib.IO_HUP, cancel)
    loop.run()
    if not responded:
        try:
            call(bus, owner, handle, REQUEST, 'Close', '()')
        except GLib.Error:
            pass
    send(**result)


def host_path(bus):
    # Resolve the caller through logind. Do not trust an inherited session ID,
    # search other seats or act on a session selected by an application.
    path, = call(bus, LOGIN, LOGIN_PATH, MANAGER, 'GetSessionByPID', '(o)',
                 GLib.Variant('(u)', (os.getpid(),)))
    return path


def host_properties(bus, path):
    props, = call(bus, LOGIN, path, PROPERTIES, 'GetAll', '(a{sv})', GLib.Variant('(s)', (SESSION,)))
    if (props.get('User', (None,))[0] != os.getuid() or props.get('Remote') is not False
            or props.get('Class') != 'user' or props.get('Type') not in ('wayland', 'x11')
            or not isinstance(props.get('LockedHint'), bool)):
        raise ValueError('Not a local graphical session')
    return props


def watch_host():
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    loop = GLib.MainLoop()
    path = None

    def refresh(*_):
        nonlocal path
        try:
            path = host_path(bus)
            props = host_properties(bus, path)
            send(available=props.get('Active') is True, locked=props.get('LockedHint') is True)
        except (GLib.Error, ValueError):
            send(available=False, locked=False)

    def properties(_bus, _sender, changed_path, _interface, _signal, params):
        if changed_path == path:
            iface, changed, invalidated = params.unpack()
            relevant = {'Active', 'LockedHint', 'Class', 'Remote', 'Type', 'User'}
            if iface == SESSION and relevant & (set(changed) | set(invalidated)):
                refresh()

    def sleep(_bus, _sender, _path, _interface, _signal, params):
        if params.is_of_type(GLib.VariantType.new('(b)')):
            sleeping, = params.unpack()
            send(sleeping=sleeping)
            if not sleeping:
                refresh()

    bus.signal_subscribe(LOGIN, PROPERTIES, 'PropertiesChanged', None, SESSION,
                         Gio.DBusSignalFlags.NONE, properties)
    bus.signal_subscribe(LOGIN, MANAGER, 'PrepareForSleep', LOGIN_PATH, None,
                         Gio.DBusSignalFlags.NONE, sleep)
    Gio.bus_watch_name_on_connection(bus, LOGIN, Gio.BusNameWatcherFlags.NONE,
                                     refresh, lambda *_: send(available=False, locked=False, sleeping=False))
    # Some Quickshell plugins retain the last device object after the service
    # disappears. Gate the controls immediately, without starting any daemon.
    for name, key in [('org.freedesktop.NetworkManager', 'network'), ('org.bluez', 'bluez'),
                      ('org.freedesktop.UPower', 'upower')]:
        Gio.bus_watch_name_on_connection(bus, name, Gio.BusNameWatcherFlags.NONE,
                                          lambda _bus, _name, owner, k=key: send(service=k, owner=owner),
                                          lambda *_, k=key: send(service=k, owner=''))
    GLib.io_add_watch(sys.stdin, GLib.PRIORITY_DEFAULT, GLib.IO_HUP, lambda *_: loop.quit())
    loop.run()


def lock_host():
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    path = host_path(bus)
    props = host_properties(bus, path)
    if props.get('Active') is not True or props.get('LockedHint') is not False:
        raise ValueError('Cannot request a lock in this session')
    # Success means only that logind accepted the request. The watcher checks
    # the host's separate LockedHint; Korsi never handles authentication input.
    call(bus, LOGIN, path, SESSION, 'Lock', '()')


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['accessibility']:
            accessibility_address()
        elif os.environ.get('KORSI_SAFE') == '1':
            sys.exit(2)
        elif sys.argv[1:] in (['open'], ['save'], ['rpm'], ['installer']):
            choose(sys.argv[1])
        elif os.environ.get('KORSI_DEVICES') == '1' and os.environ.get('KORSI_SAFE') == '0':
            if sys.argv[1:] == ['watch']:
                watch_host()
            elif sys.argv[1:] == ['lock']:
                lock_host()
            else:
                sys.exit(2)
        else:
            sys.exit(2)
    except (GLib.Error, ValueError, BrokenPipeError):
        # Keep service messages and file names out of the shell log.
        sys.exit(1)
