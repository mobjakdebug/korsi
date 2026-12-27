import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    property bool nested: false
    implicitWidth: nested ? 454 : 430
    implicitHeight: nested ? 186 : 196
    Accessible.role: Accessible.Dialog
    Accessible.name: title.text
    Accessible.description: consequences.text
    Column {
        anchors { fill: parent; margins: 24 }
        spacing: 12
        F.Label { id: title; text: "Apply your changes?"; size: 20; weight: Font.DemiBold }
        F.Label {
            id: consequences
            width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
            text: Profiles.persistent ? "Apply saves this design for the preview and the Wayland session. Discard restores the last saved design."
                : root.nested ? "Apply keeps this design until the shell restarts. Discard restores the previous design."
                : "Apply keeps this design for the preview session. Discard restores the previous design."
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
        spacing: 10; enabled: !Profiles.busy
        F.Action {
            objectName: "keep-editing"; text: "Keep editing"; flat: true
            Accessible.description: consequences.text
            Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
            onClicked: { if (root.nested) Live.dismiss(); else Session.panel = "" }
        }
        F.Action {
            objectName: "discard"; text: "Discard"; destructive: true
            Accessible.description: consequences.text
            onClicked: {
                Profiles.discard()
                if (root.nested) Live.panel = ""
                else Session.close(Session.confirmFrom)
            }
        }
        F.Action {
            objectName: "confirm-apply"; text: "Apply"; primary: true
            Accessible.description: consequences.text
            onClicked: {
                if (root.nested) Live.closeAfterSave = true
                else Session.closeAfterSave = true
                Profiles.apply()
            }
        }
    }
}
