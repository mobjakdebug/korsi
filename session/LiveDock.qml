pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"
import "../shell/components"

Item {
    id: dock
    enabled: Live.desktopEnabled
    required property string output
    readonly property string side: Session.profile.dock
    readonly property bool vertical: side === "left" || side === "right"
    readonly property int available: Math.max(160, (vertical ? height : width) - 56)
    readonly property int capacity: Math.max(0, Math.floor(available / 36) - 3)
    readonly property var tasks: Live.dock.slice(0, capacity)
    readonly property bool overflow: tasks.length < Live.dock.length
    readonly property int size: Math.max(20, Math.min(Session.profile.dockSize,
        Math.floor(available / (tasks.length + (overflow ? 3 : 2))) - 10))
    readonly property int thickness: size + 40
    readonly property var space: Live.spaces(output).find(w => w.active)
    readonly property bool covered: Session.profile.autoHide && !!space && Live.windows.some(w => w.workspace === space.id && !w.floating)
    property bool bottomEdgeHovered: false
    property bool revealed: false
    readonly property bool tucked: covered && !revealed
    readonly property alias hitArea: hit
    readonly property bool pointerInside: hover.hovered || bottomEdgeHovered
    onPointerInsideChanged: {
        if (pointerInside) { hide.stop(); revealed = true }
        else hide.restart()
    }

    Item {
        id: hit
        width: dock.vertical ? dock.tucked ? 4 : parent.width : surface.width
        height: !dock.vertical ? dock.tucked ? 4 : dock.thickness : surface.height
        x: !dock.vertical ? surface.x : dock.side === "left" ? 0 : parent.width - width
        y: dock.vertical ? surface.y : parent.height - height
        HoverHandler { id: hover }
    }
    Timer { id: hide; interval: Math.max(320, F.Style.transition); onTriggered: dock.revealed = false }
    Surface {
        id: surface
        width: icons.implicitWidth + 16; height: icons.implicitHeight + 16
        x: dock.vertical ? dock.side === "left" ? 12 : parent.width - width - 12 : Math.round((parent.width - width) / 2)
        y: dock.vertical ? Math.round((parent.height - height) / 2) : parent.height - height - 12
        enabled: !dock.tucked
        opacity: dock.tucked ? 0 : 1
        transform: Translate {
            x: dock.tucked && dock.vertical ? (dock.side === "left" ? -1 : 1) * dock.thickness : 0
            y: dock.tucked && !dock.vertical ? dock.thickness : 0
            Behavior on x { NumberAnimation { duration: F.Style.transition; easing.type: F.Style.curve } }
            Behavior on y { NumberAnimation { duration: F.Style.transition; easing.type: F.Style.curve } }
        }
        Behavior on opacity { NumberAnimation { duration: F.Style.fast } }
        Grid {
            id: icons
            anchors.centerIn: parent
            columns: dock.vertical ? 1 : dock.tasks.length + 4
            F.Tile {
                objectName: "live-dock-launcher"
                width: dock.size + 10; height: width; corners: 10
                hint: "Applications · Alt+" + Session.launcherKey
                onClicked: Live.toggle("launcher", dock.output)
                Grid {
                    anchors.centerIn: parent; columns: 3; spacing: Math.max(2, Math.floor(dock.size / 10))
                    Repeater {
                        model: 9
                        Rectangle { width: Math.round(dock.size / 7); height: width; radius: 2; color: F.Style.text }
                    }
                }
            }
            Item {
                width: dock.vertical ? dock.size + 10 : 16
                height: dock.vertical ? 16 : dock.size + 10
                Rectangle {
                    anchors.centerIn: parent
                    width: dock.vertical ? dock.size * .7 : 1; height: dock.vertical ? 1 : dock.size * .7
                    color: F.Style.border
                }
            }
            Repeater {
                model: dock.tasks
                TaskButton {
                    required property var modelData
                    task: modelData; size: dock.size; vertical: dock.vertical
                }
            }
            F.Action {
                visible: dock.overflow; width: dock.size + 10; height: width
                flat: true; symbol: "columns-2"; hint: "All windows · Alt+O"
                onClicked: Live.command(["niri", "overview"])
            }
            F.Tile {
                width: dock.size + 10; height: width; corners: 10
                hint: "Lahaf Studio · Alt+" + Session.studioKey
                onClicked: Live.toggle("studio", dock.output)
                Image {
                    anchors.centerIn: parent; width: dock.size; height: width
                    sourceSize: Qt.size(width, height); source: F.Style.asset("icons/apps/lahaf.svg")
                }
            }
        }
    }
}
