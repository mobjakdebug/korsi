import QtQuick

Tile {
    id: root
    required property bool value
    property string description: ""
    property string symbol: ""
    signal edited(bool value)
    implicitHeight: description ? 58 : 44
    Accessible.role: Accessible.CheckBox
    Accessible.description: description
    checked: value
    onClicked: edited(!value)
    Icon {
        id: leading
        anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
        visible: !!root.symbol
        symbol: root.symbol
        color: Style.muted
    }
    Column {
        spacing: 3
        anchors {
            left: parent.left; leftMargin: leading.visible ? 38 : 8
            right: track.left; rightMargin: 8; verticalCenter: parent.verticalCenter
        }
        Label { width: parent.width; text: root.text; weight: Font.Medium }
        Label {
            width: parent.width; visible: !!text; text: root.description; color: Style.muted; size: 12
            wrapMode: Text.WordWrap; maximumLineCount: 2
        }
    }
    Rectangle {
        id: track
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
        width: 38; height: 22; radius: 11
        color: root.value ? Style.accent : Style.raised
        border.width: root.value ? 0 : 1
        border.color: Style.contrast ? Style.text : Style.border
        Behavior on color { ColorAnimation { duration: Style.fast } }
        Rectangle {
            x: root.value ? 19 : 3; y: 3
            width: 16; height: 16; radius: 8
            color: root.value ? Style.accentInk : Style.muted
            Behavior on x { NumberAnimation { duration: Style.fast; easing.type: Style.curve } }
        }
    }
}
