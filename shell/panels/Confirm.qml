import QtQuick
import "../../forma" as F
import "../models"

Item {
    implicitWidth: 430
    implicitHeight: 196
    Column {
        anchors { fill: parent; margins: 24 }
        spacing: 12
        F.Label { text: "Apply your changes?"; size: 20; weight: Font.DemiBold }
        F.Label {
            width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
            text: Profiles.persistent ? "Apply to save this profile. Discard restores the previous design."
                                      : "Apply keeps this design for the preview session. Discard restores the previous design."
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
        spacing: 10
        F.Action { objectName: "keep-editing"; text: "Keep editing"; flat: true; onClicked: Session.panel = "" }
        F.Action {
            objectName: "discard"; text: "Discard"; destructive: true
            onClicked: { Profiles.discard(); Session.close("studio") }
        }
        F.Action {
            objectName: "confirm-apply"; text: "Apply"; primary: true
            enabled: !Profiles.saving
            onClicked: { Session.closeAfterSave = true; Profiles.apply() }
        }
    }
}
