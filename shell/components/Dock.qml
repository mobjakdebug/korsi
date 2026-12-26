pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    property string position: Session.profile.dock
    readonly property bool vertical: position === "left" || position === "right"
    readonly property bool shown: position !== "off"
    readonly property int available: vertical ? parent.height - Session.barHeight - 72 : parent.width - 48
    readonly property int count: Session.dockApps.length + 1
    readonly property int size: Math.min(Session.profile.dockSize, Math.floor((available - 52) / count) - 10)
    readonly property int thickness: size + 24
    readonly property int reserve: shown ? thickness + 16 : 0
    readonly property bool cover: shown && Session.profile.autoHide && Session.maximized
    readonly property real restingY: vertical ? Math.round((parent.height - height) / 2) + (Session.barTop ? 1 : -1) * (Session.barHeight / 2 + 4)
                                              : parent.height - height - 16 - (Session.barTop ? 0 : Session.barHeight + Session.margin)
    readonly property real restingX: !vertical ? Math.round((parent.width - width) / 2) : position === "left" ? 16 : parent.width - width - 16
    property bool reveal: false
    readonly property bool tucked: cover && !reveal
    visible: shown
    enabled: !tucked
    width: vertical ? thickness : items.implicitWidth + 20
    height: vertical ? items.implicitHeight + 20 : thickness
    x: !tucked || !vertical ? restingX : position === "left" ? -width + 2 : parent.width - 2
    y: !tucked || vertical ? restingY : parent.height - 4
    opacity: tucked ? 0 : 1
    Behavior on opacity { NumberAnimation { duration: F.Style.fast } }
    Behavior on y { NumberAnimation { duration: F.Style.transition; easing.type: F.Style.curve } }
    Behavior on x { NumberAnimation { duration: F.Style.transition; easing.type: F.Style.curve } }
    // Keep the trigger stationary through the slide. Once open, cover only
    // the gap to the edge so hover and tooltips reach the buttons themselves.
    readonly property bool pointerInside: edgeHover.hovered || dockHover.hovered
    onPointerInsideChanged: {
        if (pointerInside) { hideDelay.stop(); reveal = true }
        else hideDelay.restart()
    }
    HoverHandler { id: dockHover; enabled: root.cover && !root.tucked && !Session.panel }
    Item {
        parent: root.parent
        visible: root.cover && !Session.panel
        width: root.vertical ? (root.tucked ? 4 : 16) : root.width
        height: root.vertical ? root.height : root.tucked ? 4 : parent.height - root.restingY - root.height
        x: !root.vertical ? root.restingX : root.position === "left" ? 0 : parent.width - width
        y: root.vertical ? root.restingY : parent.height - height
        HoverHandler { id: edgeHover }
        onVisibleChanged: if (!visible) root.reveal = false
    }
    Timer { id: hideDelay; interval: Math.max(320, F.Style.transition); onTriggered: root.reveal = false }

    Surface { anchors.fill: parent }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
    Grid {
        id: items
        anchors.centerIn: parent
        columns: root.vertical ? 1 : Session.dockApps.length + 2
        F.Tile {
            objectName: "dock-launcher"
            width: root.size + 10; height: width
            corners: 10
            hint: "Applications · Ctrl+" + Session.launcherKey
            active: Session.panel === "launcher"
            onClicked: Session.togglePanel("launcher")
            Grid {
                anchors.centerIn: parent
                columns: 3
                spacing: Math.max(2, Math.floor(root.size / 10))
                Repeater {
                    model: 9
                    Rectangle {
                        width: Math.round(root.size / 7); height: width
                        radius: Math.min(2, width / 2)
                        color: F.Style.text
                    }
                }
            }
        }
        Item {
            width: root.vertical ? root.size + 10 : 16
            height: root.vertical ? 16 : root.size + 10
            Rectangle {
                anchors.centerIn: parent
                width: root.vertical ? root.size * .7 : 1
                height: root.vertical ? 1 : root.size * .7
                color: F.Style.border
            }
        }
        Repeater {
            model: Session.dockApps
            DockEntry {
                required property string modelData
                objectName: "dock-" + modelData
                appId: modelData
                vertical: root.vertical
                size: root.size
            }
        }
    }
}
