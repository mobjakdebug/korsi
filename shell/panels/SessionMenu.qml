pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: menu
    implicitWidth: 432
    implicitHeight: 264
    Column {
        anchors { fill: parent; margins: 24 }
        spacing: 16
        F.Label { text: "Preview session"; size: 22; weight: Font.DemiBold }
        F.Label {
            width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
            text: "Closing this window ends the preview and clears session notes and temporary profiles. Your computer stays on."
        }
        F.MenuRow {
            objectName: "fullscreen"; width: parent.width; symbol: "fullscreen"; text: "Toggle full screen"; suffix: "F11"
            onClicked: { Session.panel = ""; Session.fullscreenRequested() }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 24 }
        spacing: 8
        F.Action { text: "Cancel"; flat: true; onClicked: Session.panel = "" }
        F.Action { objectName: "quit"; text: "Exit preview"; symbol: "log-out"; destructive: true; onClicked: Session.exitRequested() }
    }
}
