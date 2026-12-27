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
    Accessible.role: Accessible.Dialog
    Accessible.name: "Quick settings"

    // Qt remembers focus while a request briefly disables a button. Only
    // move it when the capability itself goes away, including mid-request.
    function unavailable(item: Item) {
        if (item.focus && visible && Live.panel === "quick") quiet.forceActiveFocus(Qt.TabFocusReason)
    }

    component Switch: F.Tile {
        id: tile
        required property string symbol
        required property string detail
        property bool available: true
        property bool pending: false
        enabled: available && !pending
        onAvailableChanged: if (!available) root.unavailable(tile)
        width: (root.body.width - 10) / 2; height: 62; corners: 10
        idle: F.Style.surface; highlight: enabled ? F.Style.raised : idle
        opacity: 1
        Accessible.role: Accessible.CheckBox
        checked: active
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
        onAvailableChanged: if (!available) {
            root.unavailable(mute)
            root.unavailable(slider)
        }
        readonly property int percent: !available ? 0 : sound ? Math.round(root.audio.volume * 100) : root.devices.brightness
        width: root.body.width; height: 36
        F.Action {
            id: mute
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
            // When a write is denied, even an unchanged device reading must
            // restore the slider before the next keyboard adjustment.
            modelValue: !row.sound && row.available && root.devices.requestedBrightness || row.percent
            onEdited: newValue => {
                if (row.sound && root.audio) {
                    root.audio.volume = newValue / 100
                    if (newValue > 0) root.audio.muted = false
                } else if (!row.sound && root.hasLight) root.devices.setBrightness(newValue)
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
            anchors { right: refresh.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            visible: !!root.devices && root.devices.battery >= 0
        }
        F.Action {
            id: refresh
            objectName: "refresh-devices"; anchors.right: close.left; flat: true
            symbol: "rotate-ccw"; hint: "Refresh brightness and power profile"
            visible: !!root.devices; width: visible ? 32 : 0
            onVisibleChanged: if (!visible) root.unavailable(refresh)
            enabled: !!root.devices && !root.devices.refreshing
            onClicked: root.devices.refresh()
        }
        F.Action { id: close; anchors.right: parent.right; flat: true; symbol: "x"; hint: "Close"; onClicked: Live.dismiss() }
    }
    Grid {
        columns: 2; spacing: 10
        Switch {
            objectName: "live-wifi"; text: "Wi-Fi"; symbol: active ? "wifi" : "wifi-off"
            available: !!root.devices && root.devices.hasWifi && !!root.devices.dbus
            pending: !!root.devices && root.devices.changingWifi
            active: !!root.devices && root.devices.wifi
            detail: pending ? "Changing…" : !root.devices || !root.devices.hasWifi ? root.missing
                : !root.devices.dbus ? "Read only" : root.devices.wifiDetail
            onClicked: root.devices.toggleWifi()
        }
        Switch {
            objectName: "live-bluetooth"; text: "Bluetooth"; symbol: "bluetooth"
            available: !!root.devices && root.devices.hasBluetooth && !!root.devices.dbus
            pending: !!root.devices && root.devices.changingBluetooth
            active: !!root.devices && root.devices.bluetooth
            detail: pending ? "Changing…" : !root.devices || !root.devices.hasBluetooth ? root.missing
                : !root.devices.dbus ? "Read only"
                : !active ? "Off" : root.devices.connections ? root.devices.connections + " connected" : "On"
            onClicked: root.devices.toggleBluetooth()
        }
        Switch {
            id: quiet
            objectName: "live-quiet"; text: "Do not disturb"; symbol: active ? "bell-off" : "bell"
            active: Alerts.quiet; detail: active ? "Quiet" : "Off"
            Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
            onClicked: Alerts.quiet = !Alerts.quiet
        }
        Switch {
            objectName: "live-power"; text: "Power saver"; symbol: "leaf"
            available: !!root.devices && !!root.devices.power
            pending: !!root.devices && root.devices.changingPower
            active: !!root.devices && root.devices.power === "power-saver"
            detail: pending ? "Changing…" : !available ? root.missing
                : active ? "On" : root.devices.power === "performance" ? "Performance" : "Balanced"
            onClicked: root.devices.toggleSaver()
        }
    }
    Level { sound: true }
    Level { sound: false }
    Rectangle { width: root.body.width; height: 1; color: F.Style.divider }
    F.MenuRow {
        objectName: "quick-keyboard"; Accessible.description: suffix
        width: root.body.width; height: 30; inset: 6; symbol: "keyboard"
        text: Live.language || "Keyboard unavailable"; suffix: "Switch layout"
        enabled: Live.keyboard.names.length > 1
        onEnabledChanged: if (!enabled) root.unavailable(this)
        onClicked: Live.command(["niri", "keyboard"])
    }
    F.MenuRow {
        objectName: "quick-studio"; Accessible.description: suffix
        width: root.body.width; height: 30; inset: 6; symbol: "palette"
        text: F.Style.palette.name; suffix: "Lahaf Studio"
        onClicked: Live.toggle("studio", Live.output)
    }
    F.MenuRow {
        objectName: "reconnect-devices"; width: root.body.width; height: 36; inset: 6
        visible: !!root.devices && !!root.devices.needsRestart
        onVisibleChanged: if (!visible) root.unavailable(this)
        text: "Restart shell to reconnect devices"; symbol: "rotate-ccw"; size: 13
        suffix: "Session"; onClicked: Live.toggle("session", Live.output)
    }
    F.Label {
        visible: !root.devices || !root.devices.needsRestart
        width: root.body.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap; maximumLineCount: 2
        text: !Live.devicesRequested ? "Device controls are off. Launch with --devices to enable them."
            : root.audio ? "Output: " + root.devices.outputName : "Only controls supported by this device are available."
    }
}
