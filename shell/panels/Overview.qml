pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    implicitWidth: 786; implicitHeight: 440
    F.Label { x: 22; y: 20; text: "Workspaces"; size: 21; weight: Font.DemiBold }
    Row {
        visible: !!Session.activeId
        anchors { right: closeButton.left; rightMargin: 16; verticalCenter: closeButton.verticalCenter }
        spacing: 4
        F.Label {
            anchors.verticalCenter: parent.verticalCenter
            text: Session.activeId ? "Move " + Session.app(Session.activeId).title + " to" : ""
            rightPadding: 6; size: 13; color: F.Style.muted
        }
        Repeater {
            model: 4
            F.Action {
                required property int index
                objectName: "move-to-" + (index + 1)
                text: index + 1; width: 32; height: 32
                selected: index === Session.workspace
                enabled: !selected
                Accessible.name: "Move active window to workspace " + text
                hint: "Move window · Ctrl+Shift+" + text
                onClicked: Session.moveActiveTo(index)
            }
        }
    }
    F.Action {
        id: closeButton
        anchors.right: parent.right; anchors.rightMargin: 12; y: 16
        symbol: "x"; flat: true; hint: "Close overview"
        onClicked: Session.panel = ""
    }
    Row {
        x: 20; y: 64; spacing: 10
        Repeater {
            model: 4
            F.Tile {
                id: workspace
                required property int index
                objectName: "overview-" + index
                width: Math.floor((root.width - 70) / 4); height: root.height - 84
                idle: F.Style.surface; highlight: F.Style.raised
                text: "Workspace " + (index + 1)
                active: index === Session.workspace
                onClicked: Session.switchTo(index)
                F.Label { x: 12; y: 13; text: workspace.text; color: workspace.active ? F.Style.accent : F.Style.text; weight: Font.DemiBold }
                ListView {
                    id: list
                    anchors.fill: parent; anchors.topMargin: 44; anchors.margins: 6
                    clip: true; spacing: 4
                    model: Session.apps.filter(a => Session.tasks[a.id] && Session.tasks[a.id].workspace === workspace.index)
                    delegate: F.MenuRow {
                        required property var modelData
                        width: list.width; height: 36; size: 12; inset: 6
                        text: modelData.title; objectName: "overview-" + modelData.id
                        image: Session.icon(modelData.id); iconSize: 23
                        onClicked: Session.open(modelData.id)
                    }
                    F.Label {
                        visible: list.count === 0
                        text: "Empty"; size: 12; color: F.Style.muted
                        anchors.centerIn: parent
                    }
                }
            }
        }
    }
}
