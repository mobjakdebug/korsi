import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: root
    property string symbol: ""
    property string hint: ""
    property bool hintBelow: false
    property bool primary: false
    property bool flat: false
    property bool selected: false
    property bool destructive: false
    property int iconSize: 17
    property int fontSize: 13
    property int corners: Style.small
    property color ink: primary ? Style.accentInk : destructive ? Style.danger : selected ? Style.accent : Style.text

    implicitWidth: text ? contentItem.implicitWidth + 28 : 32
    implicitHeight: text ? 36 : 32
    padding: 0
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text || hint
    opacity: enabled ? 1 : 0.48
    HoverHandler { cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
    background: Rectangle {
        radius: root.corners
        color: {
            if (root.primary) return root.down ? Qt.darker(Style.accent, 1.14) : root.hovered ? Qt.lighter(Style.accent, 1.07) : Style.accent
            if (root.down) return Style.selection
            if (root.selected) return Style.selection
            if (root.hovered) return root.flat ? Style.hover : Style.raised
            return root.flat ? "transparent" : Style.surface
        }
        border.color: root.visualFocus ? (root.primary ? Style.accentInk : Style.accent) : Style.border
        border.width: root.visualFocus ? 2 : (Style.contrast && !root.flat ? 1 : 0)
        Behavior on color { ColorAnimation { duration: Style.fast } }
    }
    contentItem: Item {
        implicitWidth: row.implicitWidth
        implicitHeight: row.implicitHeight
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Icon {
                visible: !!root.symbol
                anchors.verticalCenter: parent.verticalCenter
                symbol: root.symbol
                size: root.iconSize
                color: root.ink
            }
            Label {
                visible: !!root.text
                anchors.verticalCenter: parent.verticalCenter
                text: root.text
                weight: Font.DemiBold
                size: root.fontSize
                color: root.ink
            }
        }
    }
    onPressed: tooltip.dismissed = true
    Hint { id: tooltip; text: root.hint; below: root.hintBelow; requested: root.hovered && root.enabled }
}
