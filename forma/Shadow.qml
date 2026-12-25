import QtQuick

BorderImage {
    property int depth: 8
    anchors.fill: parent
    anchors.margins: -32
    anchors.topMargin: -32 + depth
    anchors.bottomMargin: -32 - depth
    border { left: 52; right: 52; top: 52; bottom: 52 }
    source: Style.asset("shadow.png")
    opacity: Style.light ? 0.23 : 0.5
    visible: !Style.contrast
    z: -1
}
