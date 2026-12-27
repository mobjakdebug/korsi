pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    implicitWidth: 392
    implicitHeight: Math.min(452, 144 + Math.max(160, Session.notifications.length * 86))
    Accessible.role: Accessible.Dialog
    Accessible.name: "Notifications"
    F.Label { x: 20; y: 23; text: "Notifications"; size: 20; weight: Font.DemiBold }
    F.Action {
        objectName: "clear-alerts"
        anchors.right: parent.right; anchors.rightMargin: 16; y: 16
        flat: true; text: "Clear all"; symbol: "trash-2"
        enabled: Session.notifications.length > 0
        onClicked: { Session.notifications = []; Session.unread = 0; quiet.forceActiveFocus(Qt.TabFocusReason) }
    }
    F.Toggle {
        id: quiet
        objectName: "notifications-dnd"
        x: 12; y: 62; width: parent.width - 24
        text: "Do not disturb"; symbol: "bell-off"; value: Session.dnd
        Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
        onEdited: value => Session.dnd = value
    }
    Rectangle { x: 20; y: 118; width: parent.width - 40; height: 1; color: F.Style.divider }
    ListView {
        id: list
        x: 16; y: 132; width: root.width - 32; height: root.height - y - 14
        spacing: 8; clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: Session.notifications
        Column {
            anchors.centerIn: parent; spacing: 8
            visible: list.count === 0
            F.Icon { anchors.horizontalCenter: parent.horizontalCenter; symbol: "bell"; size: 28; color: F.Style.muted }
            F.Label { anchors.horizontalCenter: parent.horizontalCenter; text: "All caught up"; weight: Font.DemiBold }
            F.Label { text: "New notifications will appear here."; size: 13; color: F.Style.muted }
        }
        delegate: F.Tile {
            id: entry
            required property var modelData
            required property int index
            width: list.width; height: 78; corners: 8; idle: F.Style.surface; highlight: F.Style.raised
            text: modelData.title + ": " + modelData.message
            onClicked: Session.open(modelData.action)
            Image {
                x: 10; y: 12; width: 26; height: 26
                source: Session.icon(entry.modelData.action); sourceSize: Qt.size(26, 26)
            }
            Column {
                x: 46; y: 12; width: parent.width - 86; spacing: 5
                Row {
                    spacing: 10
                    F.Label { text: entry.modelData.title; weight: Font.DemiBold }
                    F.Label { anchors.verticalCenter: parent.verticalCenter; text: Qt.formatTime(entry.modelData.at, "hh:mm"); size: 11; color: F.Style.muted }
                }
                F.Label { text: entry.modelData.message; size: 12; color: F.Style.muted; width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2 }
            }
            F.Action {
                anchors.right: parent.right; y: 4
                flat: true; symbol: "x"; hint: "Dismiss"; iconSize: 15
                Accessible.name: "Dismiss " + entry.modelData.title
                Accessible.description: entry.modelData.message
                onClicked: {
                    quiet.forceActiveFocus(Qt.TabFocusReason)
                    Session.notifications = Session.notifications.filter((_, i) => i !== entry.index)
                }
            }
        }
    }
}
