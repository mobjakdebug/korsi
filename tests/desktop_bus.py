"""Private FileChooser and login1 fixtures for service and Wayland tests."""
import os
import json
from pathlib import Path
import sys

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib


LOGIN = 'org.freedesktop.login1'
MANAGER = LOGIN + '.Manager'
SESSION = LOGIN + '.Session'
ROOT = '/org/freedesktop/login1'
CURRENT = ROOT + '/session/test'
PROPS = 'org.freedesktop.DBus.Properties'
PORTAL = 'org.freedesktop.portal.Desktop'
DESKTOP = '/org/freedesktop/portal/desktop'
CHOOSER = 'org.freedesktop.portal.FileChooser'
REQUEST = 'org.freedesktop.portal.Request'
CONTROL = 'org.korsi.Test'
HOME = Path.home()


class Accessibility(dbus.service.Object):
    @dbus.service.method('org.a11y.Bus', in_signature='', out_signature='s')
    def GetAddress(self):
        (HOME / 'accessibility-requested').touch()
        return (HOME / 'accessibility-address').read_text()


class Manager(dbus.service.Object):
    @dbus.service.method(MANAGER, in_signature='u', out_signature='o', sender_keyword='sender')
    def GetSessionByPID(self, pid, sender=None):
        assert pid == bus.call_blocking('org.freedesktop.DBus', '/org/freedesktop/DBus',
                                        'org.freedesktop.DBus', 'GetConnectionUnixProcessID', 's', (sender,))
        return CURRENT

    @dbus.service.signal(MANAGER, signature='b')
    def PrepareForSleep(self, sleeping):
        pass

    @dbus.service.method(CONTROL, in_signature='s', out_signature='')
    def Set(self, mode):
        if mode in ('sleep', 'resume'):
            self.PrepareForSleep(mode == 'sleep')
        else:
            session.mode = mode
            session.PropertiesChanged(SESSION, {}, ['Active', 'LockedHint'])


class Session(dbus.service.Object):
    mode = 'active'

    @dbus.service.method(PROPS, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        assert interface == SESSION
        uid = os.getuid() + (self.mode == 'other-user')
        return {'User': dbus.Struct((dbus.UInt32(uid), dbus.ObjectPath('/user')), signature='uo'),
                'Active': self.mode != 'inactive', 'Remote': self.mode == 'remote',
                'Type': 'tty' if self.mode == 'tty' else 'wayland',
                'Class': 'greeter' if self.mode == 'greeter' else 'user', 'LockedHint': self.mode == 'locked'}

    @dbus.service.signal(PROPS, signature='sa{sv}as')
    def PropertiesChanged(self, iface, values, invalidated):
        pass

    @dbus.service.method(SESSION, in_signature='', out_signature='')
    def Lock(self):
        with (HOME / 'locks').open('a') as out:
            print(self.mode, file=out)
        if self.mode == 'denied':
            raise dbus.DBusException('Permission denied', name='org.freedesktop.DBus.Error.AccessDenied')
        if self.mode == 'active':
            self.mode = 'locked'
            self.PropertiesChanged(SESSION, {'LockedHint': True}, [])


class Request(dbus.service.Object):
    @dbus.service.method(REQUEST, in_signature='', out_signature='')
    def Close(self):
        (HOME / 'portal-closed').touch()
        self.remove_from_connection()

    @dbus.service.signal(REQUEST, signature='ua{sv}')
    def Response(self, code, values):
        pass


class Chooser(dbus.service.Object):
    def choose(self, sender, options, save):
        if options['filters'][0][0] == 'Installers':
            import fnmatch
            patterns = options['filters'][0][1]
            for ext in ('RPM', 'AppImage', 'deb', 'exe', 'MsI', 'flatpakref'):
                assert any(kind == 0 and fnmatch.fnmatch('file.' + ext, p) for kind, p in patterns)
        else:
            pattern = '*.rpm' if options['filters'][0][0] == 'RPM' else '*.json'
            assert options['filters'][0][1] == [(0, pattern)]
        if save:
            assert options['current_name'] == 'korsi-design.json'
        path = f"{DESKTOP}/request/{sender[1:].replace('.', '_')}/{options['handle_token']}"
        request = Request(bus, path)
        (HOME / 'portal-open').touch()
        mode = (HOME / 'portal-mode').read_text().strip()
        if mode == 'wait':
            return path
        if mode == 'exit':
            GLib.idle_add(loop.quit)
            return path
        if mode == 'cancel':
            request.Response(1, {})
        elif mode == 'escape':
            request.Response(2, {'uris': dbus.Array([], signature='s')})
        elif mode == 'error':
            request.Response(2, {})
        else:
            # Both signals precede the method reply. Only the second matches
            # the request path, even though the sender is identical.
            other = Request(bus, path + '_other')
            other.Response(0, {'uris': dbus.Array(['file:///wrong.json'], signature='s')})
            other.remove_from_connection()
            request.Response(0, {'uris': dbus.Array(mode.splitlines(), signature='s')})
        request.remove_from_connection()
        return path

    @dbus.service.method(CHOOSER, in_signature='ssa{sv}', out_signature='o', sender_keyword='sender')
    def OpenFile(self, parent, title, options, sender=None):
        return self.choose(sender, options, False)

    @dbus.service.method(CHOOSER, in_signature='ssa{sv}', out_signature='o', sender_keyword='sender')
    def SaveFile(self, parent, title, options, sender=None):
        return self.choose(sender, options, True)


if __name__ == '__main__':
    runtime = Path(os.environ.get('XDG_RUNTIME_DIR', ''))
    activated = (sys.argv[1:] == ['activation'] and os.environ.get('KORSI_TEST_XVFB') == '1'
                 and runtime.parent == HOME and runtime.name.startswith('korsi.')
                 and str(runtime) == os.environ.get('KORSI_SESSION_DIR'))
    if (os.environ.get('KORSI_TEST_BUS') != '1' and os.environ.get('KORSI_TEST_XVFB') != '1'
            or (runtime != HOME and not activated) or not os.environ.get('DBUS_SESSION_BUS_ADDRESS')):
        sys.exit('Use tools/services-check.sh or tools/session-check.sh --services')
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    loop = GLib.MainLoop()
    if sys.argv[1:] == ['accessibility']:
        accessibility = Accessibility(bus, '/org/a11y/bus')
        owner = dbus.service.BusName('org.a11y.Bus', bus, do_not_queue=True)
    elif sys.argv[1:] == ['registry']:
        registry = dbus.service.Object(bus, '/org/a11y/atspi/accessible/root')
        owner = dbus.service.BusName('org.a11y.atspi.Registry', bus, do_not_queue=True)
    elif sys.argv[1:] == ['login']:
        manager = Manager(bus, ROOT)
        session = Session(bus, CURRENT)
        owner = dbus.service.BusName(LOGIN, bus, do_not_queue=True)
    elif sys.argv[1:] == ['portal']:
        chooser = Chooser(bus, DESKTOP)
        owner = dbus.service.BusName(PORTAL, bus, do_not_queue=True)
        (HOME / 'portal-ready').touch()
    elif sys.argv[1:] == ['activation']:
        keys = ('DISPLAY', 'WAYLAND_DISPLAY', 'NIRI_SOCKET', 'XDG_CURRENT_DESKTOP',
                'XDG_SESSION_TYPE', 'QT_QPA_PLATFORM', 'XDG_RUNTIME_DIR', 'PIPEWIRE_RUNTIME_DIR',
                'PULSE_RUNTIME_PATH', 'AT_SPI_BUS_ADDRESS')
        (HOME / 'activated.json').write_text(json.dumps({k: os.environ.get(k) for k in keys}))
        owner = dbus.service.BusName('org.korsi.Test.Activation', bus, do_not_queue=True)
        GLib.timeout_add_seconds(2, loop.quit)
    else:
        sys.exit(2)
    loop.run()
