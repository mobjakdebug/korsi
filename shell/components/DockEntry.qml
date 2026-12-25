import QtQuick
import "../../forma" as F
import "../models"

F.Tile {
    id: root
    required property string appId
    required property int size
    property bool vertical: false
    readonly property bool focusedApp: Session.activeId === appId
    readonly property bool running: !!Session.tasks[appId]
    implicitWidth: size + 10
    implicitHeight: size + 10
    hint: Session.app(appId).title
    corners: 10
    onClicked: Session.toggleApp(appId)
    Image {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: root.vertical ? 0 : -1
        source: Session.icon(root.appId)
        sourceSize: Qt.size(root.size, root.size)
        width: root.size; height: width
        scale: root.down ? 0.91 : root.hovered ? 1.07 : 1
        Behavior on scale { NumberAnimation { duration: F.Style.fast; easing.type: F.Style.curve } }
    }
    Rectangle {
        visible: root.running
        width: !root.vertical && root.focusedApp ? 12 : 4
        height: root.vertical && root.focusedApp ? 12 : 4
        x: root.vertical ? 0 : Math.round((parent.width - width) / 2)
        y: root.vertical ? Math.round((parent.height - height) / 2) : parent.height - height
        color: root.focusedApp ? F.Style.accent : F.Style.muted
        radius: 2
    }
}
