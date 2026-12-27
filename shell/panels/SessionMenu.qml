pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: menu
    implicitWidth: 454
    implicitHeight: actions.implicitHeight + 110
    Accessible.role: Accessible.Dialog
    Accessible.name: "Preview session"
    Accessible.description: warning.text
    Column {
        id: actions
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: 24 }
        spacing: 16
        F.Label { text: "Preview session"; size: 22; weight: Font.DemiBold }
        F.Label {
            id: warning
            width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
            text: Profiles.busy ? "A design operation is in progress. Finish it or cancel the file dialog before exiting."
                : "Exiting clears Notes, unsaved changes and temporary designs. Your computer stays on."
        }
        F.MenuRow {
            objectName: "review-design"; width: parent.width; symbol: "palette"
            visible: Session.unsavedDesign; enabled: !Profiles.busy
            text: "Review in Lahaf Studio"
            onClicked: Session.customize()
        }
        F.MenuRow {
            objectName: "fullscreen"; width: parent.width; symbol: "fullscreen"; text: "Toggle full screen"; suffix: "F11"
            Accessible.description: suffix
            onClicked: { Session.panel = ""; Session.fullscreenRequested() }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 24 }
        spacing: 8
        F.Action {
            objectName: "cancel-exit"; text: "Cancel"; flat: true
            Accessible.description: warning.text
            Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
            onClicked: Session.panel = ""
        }
        F.Action {
            objectName: "quit"; text: "Exit preview"; symbol: "log-out"; destructive: true
            enabled: !Profiles.busy; Accessible.description: warning.text
            onClicked: Session.exitPreview()
        }
    }
}
