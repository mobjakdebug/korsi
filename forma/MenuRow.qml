import QtQuick
import QtQuick.Layouts

Tile {
    id: root
    property string symbol: ""
    property string suffix: ""
    property url image
    property color ink: active ? Style.accent : Style.text
    property int size: 14
    property int iconSize: 18
    property int inset: 12
    property int trailingSpace: 0

    implicitHeight: 40
    implicitWidth: 180
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: root.inset
        anchors.rightMargin: root.inset + root.trailingSpace
        spacing: 12
        Image {
            visible: root.image.toString() !== ""
            source: root.image
            sourceSize: Qt.size(root.iconSize, root.iconSize)
            Layout.preferredWidth: root.iconSize
            Layout.preferredHeight: root.iconSize
        }
        Icon {
            visible: root.symbol !== ""
            symbol: root.symbol
            size: root.iconSize
            color: root.active ? Style.accent : root.ink
        }
        Label {
            Layout.fillWidth: true
            text: root.text
            color: root.ink
            size: root.size
            weight: root.active ? Font.DemiBold : Font.Medium
        }
        Label { visible: !!root.suffix; text: root.suffix; size: 12; color: Style.muted }
    }
}
