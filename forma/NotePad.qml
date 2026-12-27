import QtQuick
import QtQuick.Controls.Basic as Controls

Controls.ScrollView {
    id: root
    property alias editor: input
    required property string value
    signal edited(string value)
    clip: true
    contentWidth: availableWidth
    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff
    Controls.TextArea {
        id: input
        objectName: root.objectName + "-edit"
        padding: 0
        color: Style.text
        selectedTextColor: Style.accentInk
        selectionColor: Style.accent
        placeholderText: "Write a note…"
        placeholderTextColor: Style.muted
        Accessible.name: "Session notes"
        font.family: /[\u0600-\u06ff]/.test(text + preeditText) ? Style.persian : Style.font
        font.pixelSize: 15
        wrapMode: TextEdit.Wrap
        selectByMouse: true
        textFormat: TextEdit.PlainText
        text: root.value
        onTextChanged: {
            if (!activeFocus) cursorPosition = length
            else if (text !== root.value) root.edited(text)
        }
        background: null
    }
}
