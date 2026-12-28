import QtQuick
import "../forma" as F

F.Tile {
    id: root
    property string symbol: ""
    property string detail: ""
    property string badge: ""
    property bool rtl: false
    property bool mark: false
    property color badgeInk: F.Style.accent
    width: parent.width
    implicitHeight: Math.max(60, description.implicitHeight + (rtl ? 12 : 22))
    corners: 10
    idle: F.Style.panel; highlight: F.Style.surface
    Accessible.description: [detail, badge].filter(Boolean).join(" · ")
    Keys.onReturnPressed: event => { if (!event.isAutoRepeat && enabled && visible) click() }
    Keys.onEnterPressed: event => { if (!event.isAutoRepeat && enabled && visible) click() }
    Rectangle {
        width: 36; height: 36; radius: 11; color: F.Style.selection
        anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
        F.Icon { anchors.centerIn: parent; size: 18; symbol: root.symbol; color: F.Style.accent }
    }
    Column {
        id: description
        anchors { left: parent.left; leftMargin: 61; right: parent.right; rightMargin: 40; verticalCenter: parent.verticalCenter }
        spacing: 3
        Copy { text: root.text; heading: true; size: 14 }
        Copy { text: root.detail; visible: !!text; size: 12 }
        Copy { text: root.badge; visible: !!text; color: root.badgeInk; size: 12; weight: Font.Medium }
    }
    F.Icon {
        anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        symbol: root.mark ? "check" : root.rtl ? "chevron-left" : "chevron-right"
        color: root.mark ? F.Style.accent : F.Style.muted; size: 17
    }
}
