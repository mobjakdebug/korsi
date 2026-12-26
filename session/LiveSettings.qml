pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

F.ScrollPane {
    id: root
    implicitWidth: 404; implicitHeight: 470
    inset: 20; spacing: 13
    readonly property var devices: Live.devices
    readonly property var audio: devices ? devices.audio : null
    readonly property string missing: Live.devicesRequested ? "Unavailable" : "Disabled"
    readonly property bool hasLight: !!devices && devices.brightness >= 0

    component Switch: F.Tile {
        id: tile
        required property string symbol
        required property string detail
        width: (root.body.width - 10) / 2; height: 62; corners: 10
        idle: F.Style.surface; highlight: enabled ? F.Style.raised : idle
        opacity: 1
        Accessible.role: Accessible.CheckBox
        Accessible.checked: active
        Accessible.description: detail
        F.Icon { anchors.verticalCenter: parent.verticalCenter; x: 14; size: 20; symbol: tile.symbol; color: tile.active ? F.Style.accent : F.Style.muted }
        Column {
            anchors.verticalCenter: parent.verticalCenter; x: 46; width: parent.width - 52; spacing: 3
            F.Label { width: parent.width; text: tile.text; size: 13; weight: Font.DemiBold; color: !tile.enabled ? F.Style.muted : tile.active ? F.Style.accent : F.Style.text }
            F.Label { width: parent.width; text: tile.detail; size: 12; color: F.Style.muted }
        }
    }
    component Level: Item {
        id: row
        required property bool sound
        readonly property bool available: sound ? !!root.audio : root.hasLight
        readonly property int percent: !available ? 0 : sound ? Math.round(root.audio.volume * 100) : root.devices.brightness
        width: root.body.width; height: 36
        F.Action {
            objectName: row.sound ? "live-mute" : "light-icon"
            flat: true; height: 36; width: 36; iconSize: 20
            enabled: row.available && row.sound
            opacity: row.available ? 1 : 0.46
            hint: !row.sound || !row.available ? "" : root.audio.muted ? "Unmute" : "Mute"
            symbol: !row.sound ? "sun" : !root.audio || root.audio.muted ? "volume-x" : row.percent < 45 ? "volume-1" : "volume-2"
            onClicked: root.audio.muted = !root.audio.muted
        }
        F.Slider {
            id: slider
            objectName: row.sound ? "live-volume" : "live-brightness"
            anchors { left: parent.left; leftMargin: 46; right: reading.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
            Accessible.name: row.sound ? "Volume" : "Brightness"
            enabled: row.available; opacity: enabled ? 1 : 0.38
            from: row.sound ? 0 : 1
            value: row.percent
            onMoved: {
                if (row.sound && root.audio) {
                    root.audio.volume = value / 100
                    if (value > 0) root.audio.muted = false
                } else if (!row.sound && root.hasLight) root.devices.setBrightness(value)
            }
        }
        F.Label {
            id: reading
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
            text: !row.available ? root.missing : row.sound && root.audio.muted ? "Muted" : (slider.pressed ? Math.round(slider.value) : row.percent) + "%"
            size: 12; color: F.Style.muted; weight: Font.Medium
        }
    }
    Item {
        width: root.body.width; height: 32
        F.Label { text: "Quick settings"; size: 20; weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        BatteryIndicator {
            anchors { right: close.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            visible: !!root.devices && root.devices.battery >= 0
        }
        F.Action { id: close; anchors.right: parent.right; flat: true; symbol: "x"; hint: "Close"; onClicked: Live.dismiss() }
    }
    Grid {
        columns: 2; spacing: 10
        Switch {
            objectName: "live-wifi"; text: "Wi-Fi"; symbol: active ? "wifi" : "wifi-off"
            enabled: !!root.devices && root.devices.hasWifi
            active: enabled && root.devices.wifi; detail: !enabled ? root.missing : root.devices.wifiDetail
            onClicked: root.devices.toggleWifi()
        }
        Switch {
            objectName: "live-bluetooth"; text: "Bluetooth"; symbol: "bluetooth"
            enabled: !!root.devices && root.devices.hasBluetooth
            active: enabled && root.devices.bluetooth
            detail: !enabled ? root.missing : !active ? "Off" : root.devices.connections ? root.devices.connections + " connected" : "On"
            onClicked: root.devices.toggleBluetooth()
        }
        Switch {
            objectName: "live-quiet"; text: "Do not disturb"; symbol: active ? "bell-off" : "bell"
            active: Alerts.quiet; detail: active ? "Quiet" : "Off"
            onClicked: Alerts.quiet = !Alerts.quiet
        }
        Switch {
            objectName: "live-power"; text: "Power saver"; symbol: "leaf"
            enabled: !!root.devices && !!root.devices.power && !root.devices.changingPower
            active: !!root.devices && root.devices.power === "power-saver"
            detail: root.devices && root.devices.changingPower ? "Changing…" : !enabled ? root.missing
                : active ? "On" : root.devices.power === "performance" ? "Performance" : "Balanced"
            onClicked: root.devices.toggleSaver()
        }
    }
    Level { sound: true }
    Level { sound: false }
    Rectangle { width: root.body.width; height: 1; color: F.Style.divider }
    F.MenuRow {
        width: root.body.width; height: 30; inset: 6; symbol: "keyboard"
        text: Live.language || "Keyboard unavailable"; suffix: "Switch layout"
        enabled: Live.keyboard.names.length > 1
        onClicked: Live.command(["niri", "keyboard"])
    }
    F.MenuRow {
        width: root.body.width; height: 30; inset: 6; symbol: "palette"
        text: F.Style.palette.name; suffix: "Lahaf Studio"
        onClicked: Live.toggle("studio", Live.output)
    }
    F.Label {
        width: root.body.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap; maximumLineCount: 2
        text: !Live.devicesRequested ? "Device controls are off. Launch with --devices to enable them."
            : root.audio ? "Output: " + root.devices.outputName : "Only controls supported by this device are available."
    }
}
