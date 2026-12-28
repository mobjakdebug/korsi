pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

F.ScrollPane {
    id: root
    implicitWidth: 494; implicitHeight: restarting ? 274 : 414
    inset: 22; spacing: 14
    property bool restarting: false
    readonly property string storage: Live.safe ? "Safe mode" : Profiles.damaged ? "Recovery mode"
        : Profiles.persistent ? "Local designs" : "Temporary designs"
    Accessible.role: Accessible.Dialog
    Accessible.name: restarting ? "Restart the shell?" : "Korsi session"
    Accessible.description: warning.text

    Item {
        width: root.body.width; height: 48
        Image {
            x: 2; y: 3; width: 42; height: 42; sourceSize: Qt.size(42, 42)
            source: F.Style.asset(F.Style.light ? "brand/korsi-dark.svg" : F.Style.contrast ? "brand/korsi-light.svg" : "brand/korsi.svg")
        }
        F.Label { x: 58; text: "Korsi Desktop"; size: 21; weight: Font.DemiBold }
        F.Label { x: 58; y: 29; text: "Essentials 0.5 dev  ·  Nested Wayland session"; size: 13; color: F.Style.muted }
        F.Action { anchors.right: parent.right; symbol: "x"; hint: "Close session menu"; flat: true; onClicked: Live.dismiss() }
    }
    Rectangle {
        width: root.body.width; height: 68; radius: 10; color: F.Style.surface
        Row {
            anchors.fill: parent
            Repeater {
                model: [{value: Live.connected ? "Connected" : "Connecting…", label: "Niri"},
                    {value: String(Live.windows.length), label: "Open windows"},
                    {value: root.storage, label: "Profile storage"}]
                Item {
                    id: metric
                    required property var modelData
                    required property int index
                    height: 68; width: root.body.width / 3
                    Rectangle { x: 0; y: 16; width: 1; height: 36; color: F.Style.divider; visible: metric.index > 0 }
                    Column {
                        x: 14; width: parent.width - 20; spacing: 4; anchors.verticalCenter: parent.verticalCenter
                        F.Label { width: parent.width; size: 12; color: F.Style.muted; text: metric.modelData.label }
                        F.Label { width: parent.width; size: 13; weight: Font.DemiBold; text: metric.modelData.value }
                    }
                }
            }
        }
    }
    Column {
        width: root.body.width; spacing: 3; visible: !root.restarting
        F.MenuRow {
            id: displays
            objectName: "session-displays"; width: parent.width; symbol: "monitor"; text: "Displays"; suffix: "Alt+D"
            active: activeFocus
            Accessible.description: suffix
            onClicked: Live.toggle("displays", Live.output)
            Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
        }
        F.MenuRow {
            objectName: "session-lock"; width: parent.width; symbol: "lock-keyhole"; text: "Ask host to lock"
            readonly property bool available: Live.devicesRequested && Live.hostAvailable
            enabled: available && !Live.requestingLock
            suffix: Live.requestingLock ? "Waiting for host…" : !Live.devicesRequested ? "Devices off" : Live.hostAvailable ? "This login" : "Unavailable"
            Accessible.description: Live.lockError || suffix
            onClicked: Live.lock()
            onAvailableChanged: if (!available && visible && focus) displays.forceActiveFocus(Qt.TabFocusReason)
        }
        F.MenuRow {
            id: restart
            objectName: "session-restart"; width: parent.width; symbol: "rotate-ccw"
            text: Profiles.dirty ? "Review unsaved design" : "Restart shell…"
            suffix: Profiles.dirty ? "Lahaf Studio" : "Keep apps open"
            Accessible.description: suffix
            enabled: !Profiles.busy && !Live.requestingLock
            onClicked: {
                if (Profiles.dirty) Live.toggle("studio", Live.output)
                else { root.restarting = true; cancel.forceActiveFocus(Qt.TabFocusReason) }
            }
        }
    }
    F.Label {
        id: warning
        width: root.body.width; wrapMode: Text.WordWrap; size: 13
        color: Live.lockError && !root.restarting ? F.Style.danger : F.Style.muted
        text: root.restarting ? "Restart the shell? Your apps stay open. Notes, notifications and temporary designs will be lost."
            : Live.lockError || (Profiles.dirty ? "Apply or discard your draft in Studio before restarting or leaving."
                : "Save your work before leaving. Niri will ask for confirmation. Your host desktop handles screen locking.")
    }
    Row {
        anchors.right: parent.right; spacing: 8
        F.Action {
            id: cancel
            objectName: "session-cancel"; text: "Cancel"; flat: true
            Accessible.description: root.restarting ? warning.text : ""
            onClicked: {
                if (!root.restarting) { Live.dismiss(); return }
                root.restarting = false
                root.contentY = 0
                restart.forceActiveFocus(Qt.TabFocusReason)
            }
        }
        F.Action {
            objectName: "session-confirm"; text: root.restarting ? "Restart shell" : "Leave session"
            Accessible.description: warning.text
            symbol: root.restarting ? "rotate-ccw" : "log-out"; destructive: true
            enabled: !Profiles.dirty && !Profiles.busy && !Live.requestingLock && Live.connected
            onEnabledChanged: if (!enabled && focus && visible) cancel.forceActiveFocus(Qt.TabFocusReason)
            onClicked: root.restarting ? Live.restartRequested() : Live.command(["niri", "quit"])
        }
    }
}
