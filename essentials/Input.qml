import QtQuick
import QtQuick.Controls.Basic as Controls
import "../forma" as F

Controls.TextField {
    id: root
    required property string clearText
    property string symbol: "search"
    readonly property bool composing: preeditText.length > 0
    width: parent.width; height: 46
    maximumLength: 128
    Accessible.name: placeholderText
    leftPadding: 43; rightPadding: 43
    color: F.Style.text; placeholderTextColor: F.Style.muted
    selectionColor: F.Style.accent; selectedTextColor: F.Style.accentInk
    font.family: /[\u0600-\u06ff]/.test(displayText || placeholderText) ? F.Style.persian : F.Style.font
    font.pixelSize: 14
    background: Rectangle {
        radius: 10; color: F.Style.surface
        border.color: root.activeFocus ? F.Style.accent : F.Style.border
        border.width: root.activeFocus ? 2 : 1
    }
    F.Icon {
        anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
        symbol: root.symbol; color: F.Style.muted
    }
    F.Action {
        anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
        visible: !!root.text; symbol: "x"; flat: true; hint: root.clearText
        onClicked: { root.clear(); root.textEdited(); root.forceActiveFocus() }
    }
}
