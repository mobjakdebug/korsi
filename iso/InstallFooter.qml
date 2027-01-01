import QtQuick
import "../forma" as F

Rectangle {
    id: root
    required property InstallBanner banner
    readonly property int edge: banner.pad + banner.gutter
    readonly property int buttonHeight: banner.wide ? 48 : 38
    readonly property int buttonFont: banner.wide ? 16 : 13
    anchors { bottom: parent.bottom; left: parent.left; right: parent.right; leftMargin: banner.rail }
    implicitHeight: banner.wide ? (banner.roomy ? 102 : 88) : banner.compact ? 62 : 76
    color: banner.wide ? F.Style.bg : F.Style.panel
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: parent.width - (root.banner.wide ? 2 * root.edge : 0); height: 1; color: F.Style.divider
    }
}
