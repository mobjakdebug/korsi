import QtQuick
import "../forma" as F
import "../shell/models"

// No optimistic changes: the switch follows the service, including after a
// rejected request. Keep the same labels and states in both Settings views.
F.Toggle {
    id: root
    required property string setting
    readonly property var devices: Live.devices
    readonly property bool radio: setting === "wifi" || setting === "bluetooth"
    readonly property bool present: !!devices && (setting === "wifi" ? devices.hasWifi
        : setting === "bluetooth" ? devices.hasBluetooth : setting === "power" && !!devices.power)
    readonly property bool available: setting === "quiet" || (present && (!radio || !!devices.dbus))
    readonly property bool pending: present && (setting === "wifi" ? devices.changingWifi
        : setting === "bluetooth" ? devices.changingBluetooth : devices.changingPower)
    readonly property string detail: {
        if (setting === "quiet") return value ? "Quiet" : "Off"
        if (pending) return "Changing…"
        if (!present) return Live.devicesRequested ? "Unavailable" : "Disabled"
        if (!available) return "Read only"
        if (setting === "wifi") return devices.wifiDetail
        if (setting === "bluetooth") return !value ? "Off" : devices.connections ? devices.connections + " connected" : "On"
        return value ? "On" : devices.power === "performance" ? "Performance" : "Balanced"
    }
    signal lostFocusTarget()
    onAvailableChanged: if (!available && focus) lostFocusTarget()
    objectName: "live-" + setting
    text: setting === "wifi" ? "Wi-Fi" : setting === "bluetooth" ? "Bluetooth" : setting === "power" ? "Power saver" : "Do not disturb"
    symbol: setting === "wifi" ? (value ? "wifi" : "wifi-off") : setting === "bluetooth" ? "bluetooth"
        : setting === "power" ? "leaf" : value ? "bell-off" : "bell"
    description: detail
    value: setting === "quiet" ? Alerts.quiet : present && (setting === "wifi" ? devices.wifi
        : setting === "bluetooth" ? devices.bluetooth : devices.power === "power-saver")
    enabled: available && !pending
    onEdited: value => {
        if (!available || pending || Live.asleep) return
        if (setting === "quiet") Alerts.quiet = value
        else if (setting === "wifi") devices.toggleWifi()
        else if (setting === "bluetooth") devices.toggleBluetooth()
        else if (setting === "power") devices.toggleSaver()
    }
}
