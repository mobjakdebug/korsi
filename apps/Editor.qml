import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: editor
    objectName: "editor"
    function activate() { pad.editor.forceActiveFocus() }
    Row {
        x: 20; y: 16; spacing: 10
        F.Icon { symbol: "sticky-note"; color: F.Style.accent }
        F.Label { text: "Session notes"; weight: Font.DemiBold }
    }
    Row {
        anchors.right: parent.right; anchors.rightMargin: 12; y: 10
        spacing: 4
        F.Action { flat: true; symbol: "undo-2"; hint: "Undo"; enabled: pad.editor.canUndo; onClicked: { editor.activate(); pad.editor.undo() } }
        F.Action { flat: true; symbol: "redo-2"; hint: "Redo"; enabled: pad.editor.canRedo; onClicked: { editor.activate(); pad.editor.redo() } }
        F.Action { flat: true; symbol: "grid-2x2"; hint: "Desktop widgets"; onClicked: Session.customize("widgets") }
    }
    Rectangle { x: 20; y: 50; width: parent.width - 40; height: 1; color: F.Style.divider }
    F.NotePad {
        id: pad
        objectName: "editor-input"
        anchors { fill: parent; margins: 22; topMargin: 70; bottomMargin: 54 }
        value: Session.note
        onEdited: text => Session.note = text
    }
    Rectangle { height: 1; y: parent.height - 40; x: 20; width: parent.width - 40; color: F.Style.divider }
    F.Label {
        x: 20; y: parent.height - 28
        text: "Cleared when the preview exits"; size: 12; color: F.Style.muted
    }
    F.Label {
        y: parent.height - 28; anchors.right: parent.right; anchors.rightMargin: 20
        text: Session.note.length + (Session.note.length === 1 ? " character" : " characters")
        color: F.Style.muted; size: 12
    }
}
