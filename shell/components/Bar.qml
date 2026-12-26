pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"
import "../models/Geometry.js" as Geometry

Item {
    id: root
    readonly property bool narrow: width < 880
    readonly property bool showName: !Session.edge && !Session.canvas && !Session.compact && !narrow
    readonly property int target: Math.min(36, height - 6)
    readonly property var slots: Geometry.bar(Session.profile, width, {
        launcher: launcher.width, workspaces: workspaceGroup.width, clock: dateButton.visible ? dateButton.width : 0,
        notifications: notices.width, settings: settings.width, session: power.width
    })
    readonly property int taskSize: Math.min(narrow ? 26 : 32, height - 14)
    readonly property int capacity: Math.max(0, Math.floor((slots.end - slots.start - 24) / (taskSize + 10)))
    height: Session.barHeight
    width: Math.min(parent.width - Session.margin * 2, Session.compact ? 920 : parent.width)
    x: Math.round((parent.width - width) / 2)
    y: Session.barTop ? Session.margin : parent.height - height - Session.margin

    WorkspaceSwipe { onStep: direction => Session.switchTo(Session.workspace + direction) }

    component Separator: Item {
        width: 16; height: root.target
        Rectangle { anchors.centerIn: parent; width: 1; height: 16; color: F.Style.border }
    }
    Surface {
        width: root.slots.leftSpan
        height: parent.height
        radius: Session.edge ? 0 : Session.profile.panelRadius
        border.width: Session.edge ? 0 : 1
    }
    Surface {
        visible: Session.canvas
        anchors.right: parent.right
        width: root.slots.rightSpan
        height: parent.height
    }
    Row {
        id: launcher
        x: root.slots.pos.launcher; anchors.verticalCenter: parent.verticalCenter
        F.Tile {
            objectName: "bar-launcher"
            width: brand.width + 18
            height: root.target
            hint: "Applications · Ctrl+" + Session.launcherKey
            hintBelow: Session.barTop
            active: Session.panel === "launcher"
            onClicked: Session.togglePanel("launcher")
            Row {
                id: brand
                anchors.centerIn: parent
                spacing: 6
                Image {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 23; height: 23
                    sourceSize: Qt.size(23, 23)
                    source: F.Style.asset(F.Style.light ? "brand/korsi-dark.svg" : F.Style.contrast ? "brand/korsi-light.svg" : "brand/korsi.svg")
                }
                F.Label {
                    visible: root.showName
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Korsi"; weight: Font.DemiBold; size: 15
                    font.letterSpacing: -0.35
                }
            }
        }
    }
    Row {
        id: workspaceGroup
        x: root.slots.pos.workspaces; anchors.verticalCenter: parent.verticalCenter
        Separator { visible: Session.profile.workspaces && (!Session.edge || !root.narrow) }
        Row {
            anchors.verticalCenter: parent.verticalCenter
            visible: Session.profile.workspaces && (!Session.edge || !root.narrow)
            Repeater {
                model: 4
                F.Tile {
                    id: dot
                    required property int index
                    readonly property bool current: Session.workspace === index
                    readonly property bool occupied: Object.values(Session.tasks).some(t => t.workspace === index)
                    objectName: "workspace-" + (index + 1)
                    width: current ? 32 : 20; height: root.target
                    hint: "Workspace " + (index + 1) + " · Ctrl+" + (index + 1)
                    hintBelow: Session.barTop
                    Accessible.checked: current
                    onClicked: Session.switchTo(index)
                    Rectangle {
                        anchors.centerIn: parent
                        width: dot.current ? 23 : 7
                        height: 7; radius: 4
                        color: dot.current ? F.Style.accent : dot.occupied || dot.hovered ? F.Style.text : F.Style.alpha(F.Style.text, 0.38)
                        Behavior on width { NumberAnimation { duration: F.Style.fast } }
                    }
                }
            }
        }
    }
    Row {
        x: root.slots.start; anchors.verticalCenter: parent.verticalCenter
        visible: Session.edge && root.capacity > 0
        Separator {}
        Row {
            anchors.verticalCenter: parent.verticalCenter
            visible: Session.edge
            Repeater {
                model: Session.edge ? Session.dockApps.slice(0, root.capacity) : []
                DockEntry {
                    required property string modelData
                    objectName: "task-" + modelData
                    appId: modelData
                    size: root.taskSize
                    hintBelow: Session.barTop
                }
            }
        }
    }
    F.Tile {
        id: dateButton
        objectName: "bar-calendar"
        visible: !Session.canvas && (!Session.edge || root.width >= 748)
        x: root.slots.pos.clock
        anchors.verticalCenter: parent.verticalCenter
        height: root.target
        width: dateRow.width + 24
        text: Session.dateText + " " + Session.timeText
        active: Session.panel === "calendar"
        onClicked: Session.togglePanel("calendar")
        Row {
            id: dateRow
            anchors.centerIn: parent
            spacing: 10
            F.Label {
                id: dateLabel
                visible: Session.profile.showDate && !(Session.edge && root.width < 1000)
                text: Session.dateText
                size: 13; weight: Font.Medium
            }
            Rectangle {
                visible: dateLabel.visible
                anchors.verticalCenter: parent.verticalCenter
                width: 3; height: 3; radius: 2
                color: F.Style.muted
            }
            F.Label { text: Session.timeText; size: 13; weight: Font.DemiBold }
        }
    }
    Row {
        id: notices
        x: root.slots.pos.notifications; anchors.verticalCenter: parent.verticalCenter
        F.Action {
            objectName: "bar-notifications"
            width: root.target; height: root.target
            symbol: Session.dnd ? "bell-off" : "bell"
            flat: true; iconSize: 17
            hint: "Notifications"; hintBelow: Session.barTop
            selected: Session.panel === "notifications"
            onClicked: Session.togglePanel("notifications")
            Rectangle {
                visible: Session.unread > 0 && !Session.dnd
                width: 7; height: 7; radius: 4
                x: parent.width / 2 + 3; y: parent.height / 2 - 10
                color: F.Style.accent
                border.color: F.Style.panel
            }
        }
    }
    Row {
        id: settings
        x: root.slots.pos.settings; anchors.verticalCenter: parent.verticalCenter
        Separator {}
        F.Tile {
            objectName: "bar-quick"
            width: status.width + 18
            height: root.target
            hint: "Quick settings"; hintBelow: Session.barTop
            active: Session.panel === "quick"
            onClicked: Session.togglePanel("quick")
            Row {
                id: status
                spacing: 13
                anchors.centerIn: parent
                F.Icon { anchors.verticalCenter: parent.verticalCenter; symbol: Session.wifi ? "wifi" : "wifi-off"; size: 18 }
                F.Icon { anchors.verticalCenter: parent.verticalCenter; visible: Session.bluetooth; symbol: "bluetooth"; size: 17 }
                F.Icon {
                    anchors.verticalCenter: parent.verticalCenter
                    symbol: !Session.volume ? "volume-x" : Session.volume < 45 ? "volume-1" : "volume-2"
                    size: 18
                }
                Row {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6
                    F.Icon {
                        anchors.verticalCenter: parent.verticalCenter
                        symbol: "battery-full"; size: 21
                        color: Session.powerSaver ? F.Style.accent : F.Style.text
                    }
                    F.Label {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !Session.compact && !root.narrow
                        text: "86%"; size: 13; weight: Font.Medium
                    }
                }
            }
        }
    }
    Row {
        id: power
        x: root.slots.pos.session; anchors.verticalCenter: parent.verticalCenter
        F.Action {
            objectName: "bar-session"
            width: root.target; height: root.target
            symbol: "power"; flat: true
            hint: "Session"; hintBelow: Session.barTop
            selected: Session.panel === "session"
            onClicked: Session.togglePanel("session")
        }
    }
}
