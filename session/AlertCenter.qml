pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import "../forma" as F
import "../shell/models"

Item {
    id: root
    implicitWidth: 416; implicitHeight: Math.min(520, Math.max(310, messages.contentHeight + 132))
    Accessible.role: Accessible.Dialog
    Accessible.name: "Notifications"
    property string lastAction: ""

    // Grouping rebuilds the delegates when a message arrives, expires or is
    // dismissed. Follow the same notification and action, never its old index.
    Controls.ButtonGroup { id: buttons; exclusive: false }
    component MessageAction: F.Action {
        Controls.ButtonGroup.group: buttons
        onActiveFocusChanged: if (activeFocus) root.lastAction = objectName
    }
    Connections {
        target: Alerts
        function onGroupsChanged() { Qt.callLater(root.restoreFocus) }
    }
    function restoreFocus() {
        if (Live.panel !== "notifications" || !visible || !Window.window) return
        const current = Window.window.activeFocusItem
        if (current && current.activeFocusOnTab && current.visible && current.enabled) return
        const action = buttons.buttons.find(b => b.objectName === lastAction && b.visible && b.enabled)
        const target = action || quiet
        target.forceActiveFocus(Qt.TabFocusReason)
    }

    F.Label { x: 20; y: 22; text: "Notifications"; size: 20; weight: Font.DemiBold }
    F.Action {
        objectName: "live-clear"
        anchors.right: parent.right; anchors.rightMargin: 14; y: 16
        text: "Clear all"; symbol: "trash-2"; flat: true; enabled: !!Alerts.history.length
        onActiveFocusChanged: if (activeFocus) root.lastAction = ""
        onClicked: Alerts.clear()
    }
    F.Toggle {
        id: quiet
        objectName: "alerts-quiet"
        x: 12; y: 60; width: parent.width - 24; value: Alerts.quiet
        text: "Do not disturb"; symbol: value ? "bell-off" : "bell"
        Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
        onActiveFocusChanged: if (activeFocus) root.lastAction = ""
        onEdited: value => Alerts.quiet = value
    }
    Rectangle { x: 20; y: 116; width: parent.width - 40; height: 1; color: F.Style.divider }
    F.ScrollPane {
        id: messages
        x: 0; y: 118; width: root.width; height: root.height - y; inset: 16; spacing: 14
        Repeater {
            model: Alerts.groups
            Column {
                id: group
                required property var modelData
                width: messages.body.width; spacing: 8
                Item {
                    width: parent.width; height: 28
                    F.Label {
                        x: 4; width: parent.width - 50; anchors.verticalCenter: parent.verticalCenter
                        text: group.modelData.name + "  ·  " + group.modelData.entries.length
                        weight: Font.DemiBold; size: 13; color: F.Style.accent
                    }
                    MessageAction {
                        objectName: "clear-group-" + group.modelData.name
                        anchors.right: parent.right; height: 28; iconSize: 15
                        visible: group.modelData.entries.length > 1
                        symbol: "trash-2"; flat: true; hint: "Clear " + group.modelData.name
                        onClicked: Alerts.clear(group.modelData.name)
                    }
                }
                Repeater {
                    model: group.modelData.entries
                    Rectangle {
                        id: card
                        required property var modelData
                        width: group.width; height: textBlock.implicitHeight + 26
                        radius: 10; color: F.Style.surface
                        border.color: modelData.urgent ? F.Style.danger : F.Style.divider
                        Column {
                            id: textBlock
                            x: 14; y: 13; width: card.width - 30; spacing: 6
                            F.Label {
                                width: parent.width - 95; text: card.modelData.title
                                weight: Font.DemiBold; wrapMode: Text.Wrap; maximumLineCount: 2
                            }
                            F.Label {
                                width: parent.width; text: card.modelData.body; visible: !!text
                                size: 13; color: F.Style.muted; wrapMode: Text.Wrap; maximumLineCount: 5
                            }
                            Flow {
                                width: parent.width; spacing: 6; visible: actions.count > 0
                                Repeater {
                                    id: actions
                                    model: card.modelData.source ? card.modelData.source.actions.slice(0, 6) : []
                                    MessageAction {
                                        required property var modelData
                                        objectName: "notification-action-" + card.modelData.id + "-" + modelData.identifier
                                        text: (modelData.text || "Open").slice(0, 26)
                                        Accessible.name: modelData.text || "Open"
                                        Accessible.description: card.modelData.app + ": " + card.modelData.title
                                        flat: true; selected: true; height: 30
                                        onClicked: { modelData.invoke(); Live.panel = "" }
                                    }
                                }
                            }
                        }
                        F.Label {
                            anchors.right: dismiss.left; anchors.rightMargin: 3; y: 15
                            text: Qt.formatTime(card.modelData.at, Session.profile.clock24 ? "HH:mm" : "h:mm AP")
                            size: 11; color: F.Style.muted
                        }
                        MessageAction {
                            id: dismiss
                            objectName: "dismiss-" + card.modelData.id
                            anchors.right: parent.right; anchors.rightMargin: 6; y: 6
                            flat: true; symbol: "x"; iconSize: 15; hint: "Dismiss"
                            Accessible.name: "Dismiss " + card.modelData.title
                            Accessible.description: card.modelData.app + (card.modelData.body ? ": " + card.modelData.body : "")
                            onClicked: Alerts.dismiss(card.modelData)
                        }
                    }
                }
            }
        }
    }
    Column {
        visible: Alerts.history.length === 0
        anchors.centerIn: messages; spacing: 10
        F.Icon { anchors.horizontalCenter: parent.horizontalCenter; symbol: Alerts.quiet ? "bell-off" : "bell"; size: 30; color: F.Style.muted }
        F.Label { text: "No notifications"; color: F.Style.muted }
    }
}
