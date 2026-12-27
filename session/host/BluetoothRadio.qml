import QtQuick
import Quickshell.Bluetooth

Item {
    // Quickshell 0.3.1 metadata leaves the adapter's C++ type unqualified.
    readonly property var adapter: Bluetooth.defaultAdapter // qmllint disable unresolved-type
    readonly property bool available: !!adapter
    readonly property bool powered: available && adapter.enabled
    readonly property int connected: powered ? adapter.devices.values.filter(d => d.connected).length : 0
    readonly property string path: adapter ? adapter.dbusPath : ""
}
