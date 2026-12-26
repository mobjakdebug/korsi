import QtQuick
import "../forma" as F
import "../shell/models"

F.Tile {
    id: root
    required property var task
    required property int size
    property bool vertical: false
    readonly property bool current: task.windows.some(w => w.focused)
    readonly property bool pinned: !!task.app && Live.pins.includes(task.app.id)
    width: size + 10; height: width
    hint: task.name + (task.windows.length > 1 ? " · " + task.windows.length + " windows" : "")
        + (!task.app ? "" : pinned ? " · Right-click to unpin" : " · Right-click to pin")
    Accessible.name: task.name
    onClicked: Live.activate(task)
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: Live.pin(root.task.app)
    }
    AppIcon {
        anchors.centerIn: parent
        app: root.task.app; size: root.size
        scale: root.down ? 0.91 : root.hovered ? 1.07 : 1
        Behavior on scale { NumberAnimation { duration: F.Style.fast } }
    }
    Rectangle {
        visible: !!root.task.windows.length
        x: root.vertical ? 0 : Math.round((parent.width - width) / 2)
        y: root.vertical ? Math.round((parent.height - height) / 2) : parent.height - height
        width: root.current && !root.vertical ? 14 : 4
        height: root.current && root.vertical ? 14 : 4
        radius: 2
        color: root.task.windows.some(w => w.urgent) ? F.Style.danger : root.current ? F.Style.accent : F.Style.muted
    }
}
