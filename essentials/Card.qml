import QtQuick
import "../forma" as F

Rectangle {
    id: root
    default property alias content: body.data
    property int inset: 17
    property alias spacing: body.spacing
    width: parent.width
    implicitHeight: body.implicitHeight + inset * 2
    color: F.Style.panel
    radius: 14
    border.width: 1
    border.color: F.Style.divider
    Column {
        id: body
        x: root.inset; y: root.inset; width: root.width - 2 * root.inset
        spacing: 11
    }
}
