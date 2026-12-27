import QtQuick
import Quickshell.Networking as Net

Item {
    readonly property var radios: Net.Networking.devices.values.filter(d => d.type === Net.DeviceType.Wifi)
    readonly property bool available: Net.Networking.wifiHardwareEnabled && radios.length > 0
    readonly property bool wifi: Net.Networking.wifiEnabled
    readonly property var active: radios.find(d => d.connected) || null
    readonly property string detail: {
        if (!wifi) return "Off"
        if (active) {
            const network = active.networks.values.find(n => n.connected)
            return network && network.name ? network.name : "Connected"
        }
        return radios.some(d => d.state === Net.ConnectionState.Connecting) ? "Connecting…" : "Not connected"
    }
}
