import QtQuick

Tile {
    id: root
    required property bool value
    property string description: ""
    property string symbol: ""
    property bool compact: false
    signal edited(bool value)
    implicitHeight: compact ? 62 : description ? 58 : 44
    active: compact && value
    corners: compact ? 10 : Style.small
    idle: compact ? Style.surface : "transparent"
    highlight: compact ? Style.raised : Style.hover
    opacity: enabled || compact ? 1 : 0.46
    Accessible.role: Accessible.CheckBox
    Accessible.description: description
    checked: value
    onClicked: edited(!value)
    Icon {
        id: leading
        anchors { left: parent.left; leftMargin: root.compact ? 14 : 8; verticalCenter: parent.verticalCenter }
        visible: !!root.symbol
        symbol: root.symbol
        size: root.compact ? 20 : 18
        color: root.active ? Style.accent : Style.muted
    }
    Column {
        spacing: 3
        anchors {
            left: parent.left; leftMargin: !leading.visible ? 8 : root.compact ? 46 : 38
            right: root.compact ? parent.right : track.left; rightMargin: root.compact ? 6 : 8; verticalCenter: parent.verticalCenter
        }
        Label {
            width: parent.width; text: root.text; weight: root.compact ? Font.DemiBold : Font.Medium
            size: root.compact ? 13 : 14
            color: root.compact && !root.enabled ? Style.muted : root.active ? Style.accent : Style.text
        }
        Label {
            width: parent.width; visible: !!text; text: root.description; color: Style.muted; size: 12
            wrapMode: Text.WordWrap; maximumLineCount: root.compact ? 1 : 2
        }
    }
    Rectangle {
        id: track
        visible: !root.compact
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
