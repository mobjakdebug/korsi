import QtQuick
import Quickshell.Networking

Item {
    readonly property var radios: Networking.devices.values.filter(d => d.type === DeviceType.Wifi)
    readonly property bool available: Networking.wifiHardwareEnabled && radios.length > 0
    readonly property bool wifi: Networking.wifiEnabled
    readonly property var active: radios.find(d => d.connected) || null
    readonly property string detail: {
        if (!wifi) return "Off"
        if (active) {
            const network = active.networks.values.find(n => n.connected)
            return network && network.name ? network.name : "Connected"
        }
        return radios.some(d => d.state === ConnectionState.Connecting) ? "Connecting…" : "Not connected"
    }
    function toggle() { Networking.wifiEnabled = !wifi }
}
