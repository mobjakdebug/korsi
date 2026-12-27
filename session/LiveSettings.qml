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
    Accessible.role: Accessible.Dialog
    Accessible.name: "Quick settings"

    // Qt remembers focus while a request briefly disables a button. Only
    // move it when the capability itself goes away, including mid-request.
    function restoreFocus() {
        if (visible && Live.panel === "quick") quiet.forceActiveFocus(Qt.TabFocusReason)
    }

    component Switch: DeviceSwitch {
        compact: true; width: (root.body.width - 10) / 2
        onLostFocusTarget: root.restoreFocus()
    }
    component Level: DeviceLevel {
        width: root.body.width
        onLostFocusTarget: root.restoreFocus()
    }
    Item {
        width: root.body.width; height: 32
        F.Label { text: "Quick settings"; size: 20; weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        BatteryIndicator {
            anchors { right: settings.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            visible: !!root.devices && root.devices.battery >= 0
        }
        F.Action {
            id: settings
            objectName: "quick-settings"; anchors.right: refresh.left; flat: true
            symbol: "settings-2"; hint: "Open Korsi Settings · Alt+P"
            onClicked: Live.toggle("settings", Live.output)
        }
        F.Action {
            id: refresh
            objectName: "refresh-devices"; anchors.right: close.left; flat: true
            symbol: "rotate-ccw"; hint: "Refresh brightness and power profile"
            visible: !!root.devices; width: visible ? 32 : 0
            onVisibleChanged: if (!visible && focus) root.restoreFocus()
            enabled: !!root.devices && !root.devices.refreshing
            onClicked: root.devices.refresh()
        }
        F.Action { id: close; anchors.right: parent.right; flat: true; symbol: "x"; hint: "Close"; onClicked: Live.dismiss() }
    }
    Grid {
        columns: 2; spacing: 10
        Switch { setting: "wifi" }
        Switch { setting: "bluetooth" }
        Switch {
            id: quiet
            setting: "quiet"
            Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
        }
        Switch { setting: "power" }
    }
    Level { sound: true }
    Level { sound: false }
    Rectangle { width: root.body.width; height: 1; color: F.Style.divider }
    F.MenuRow {
        objectName: "quick-keyboard"; Accessible.description: suffix
        width: root.body.width; height: 30; inset: 6; symbol: "keyboard"
        text: Live.language || "Keyboard unavailable"; suffix: "Switch layout"
        enabled: Live.keyboard.names.length > 1
        onEnabledChanged: if (!enabled && focus) root.restoreFocus()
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
        onVisibleChanged: if (!visible && focus) root.restoreFocus()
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
