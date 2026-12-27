"""Small StatusNotifier client for the private bus in tests/session.py."""
import os
from pathlib import Path
import sys

import dbus
from dbus.mainloop.glib import DBusGMainLoop
import dbus.service
from gi.repository import GLib

SNI = 'org.kde.StatusNotifierItem'
MENU = 'com.canonical.dbusmenu'
PROPERTIES = 'org.freedesktop.DBus.Properties'


class Client(dbus.service.Object):
    @dbus.service.method(PROPERTIES, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        # Send an ARGB pixmap so the test does not require a host icon theme.
        pixels = dbus.ByteArray(bytes((255, 180, 172, 255)) * (16 * 16))
        icon = dbus.Array([(16, 16, pixels)], signature='(iiay)')
        return {'Id': 'studio-test', 'Title': 'Studio helper', 'Status': 'Active',
                'Category': 'ApplicationStatus', 'IconPixmap': icon, 'ItemIsMenu': False,
                'Menu': dbus.ObjectPath('/Menu')}

    @dbus.service.method(SNI, in_signature='ii', out_signature='')
    def Activate(self, x, y):
        (home / 'tray-open').touch()


class Menu(dbus.service.Object):
    @dbus.service.method(PROPERTIES, in_signature='s', out_signature='a{sv}')
    def GetAll(self, interface):
        return {'Version': dbus.UInt32(4), 'Status': 'normal', 'TextDirection': 'ltr'}

    @dbus.service.method(MENU, in_signature='i', out_signature='b')
    def AboutToShow(self, item):
        return False

    @dbus.service.method(MENU, in_signature='iias', out_signature='u(ia{sv}av)')
    def GetLayout(self, parent, depth, properties):
        def node(index, levels):
            attrs = {'label': ['Root', '_Designs', '_Open saved design', '', 'Saving…', '_Show previews'][index]}
            children = dbus.Array([], signature='v')
            if index < 2:
                attrs['children-display'] = 'submenu'
                if levels:
                    for child in ([1, 3, 4, 5] if index == 0 else [2]):
                        children.append(node(child, levels - 1))
            elif index == 3:
                attrs = {'type': 'separator'}
            elif index == 4:
                attrs['enabled'] = False
            elif index == 5:
                attrs.update({'toggle-type': 'checkmark', 'toggle-state': dbus.Int32(1)})
            return dbus.Struct((index, dbus.Dictionary(attrs, signature='sv'), children), signature='ia{sv}av')
        return 1, node(parent, depth)

    @dbus.service.method(MENU, in_signature='isvu', out_signature='')
    def Event(self, item, event, data, timestamp):
        if event == 'opened':
            (home / f'tray-menu-{item}').touch()
        elif event == 'clicked' and item == 2:
            (home / 'tray-action').touch()
            loop.quit()


if __name__ == '__main__':
    if os.environ.get('KORSI_TEST_XVFB') != '1' or not os.environ.get('NIRI_SOCKET'):
        sys.exit('Use tools/session-check.sh --services')
    home = Path(os.environ['XDG_RUNTIME_DIR'])
    DBusGMainLoop(set_as_default=True)
    loop = GLib.MainLoop()
    bus = dbus.SessionBus()
    client = Client(bus, '/StatusNotifierItem')
    menu = Menu(bus, '/Menu')
    watcher = bus.get_object('org.kde.StatusNotifierWatcher', '/StatusNotifierWatcher')
    watcher.RegisterStatusNotifierItem('/StatusNotifierItem', dbus_interface='org.kde.StatusNotifierWatcher')
    GLib.timeout_add_seconds(90, loop.quit)
    loop.run()
