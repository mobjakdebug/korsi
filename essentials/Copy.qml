import QtQuick
import "../forma" as F

F.Label {
    property bool heading: false
    width: parent.width
    size: heading ? 16 : 13
    weight: heading ? Font.DemiBold : Font.Normal
    color: heading ? F.Style.text : F.Style.muted
    wrapMode: Text.Wrap
    horizontalAlignment: Text.AlignLeft
    elide: Text.ElideNone
    lineHeight: 1.15
}
