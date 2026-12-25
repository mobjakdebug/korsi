pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    implicitWidth: 352
    implicitHeight: 398
    property date selected: Session.now
    readonly property int month: selected.getMonth()
    readonly property int year: selected.getFullYear()
    readonly property int offset: (new Date(year, month, 1).getDay() + 6) % 7
    function move(amount) { selected = new Date(year, month + amount, 1) }
    function same(a, b) { return a.toDateString() === b.toDateString() }
    F.Label { x: 22; y: 22; text: Qt.formatDate(root.selected, "MMMM yyyy"); size: 19; weight: Font.DemiBold }
    Row {
        anchors.right: parent.right; anchors.rightMargin: 16; y: 16; spacing: 1
        F.Action { objectName: "prev-month"; flat: true; symbol: "chevron-left"; hint: "Previous month"; onClicked: root.move(-1) }
        F.Action { objectName: "next-month"; flat: true; symbol: "chevron-right"; hint: "Next month"; onClicked: root.move(1) }
    }
    Grid {
        x: 22; y: 68; columns: 7; columnSpacing: 6; rowSpacing: 4
        Repeater {
            model: ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
            F.Label {
                required property string modelData
                width: 38; height: 24
                text: modelData; size: 12; weight: Font.Medium; color: F.Style.muted
                horizontalAlignment: Text.AlignHCenter
            }
        }
        Repeater {
            model: 42
            F.Tile {
                id: day
                required property int index
                readonly property date date: new Date(root.year, root.month, index + 1 - root.offset)
                readonly property bool current: root.same(date, root.selected)
                text: Qt.formatDate(date, "dddd, MMMM d, yyyy")
                width: 38; height: 34; corners: 8
                idle: current ? F.Style.accent : "transparent"
                highlight: current ? F.Style.accent : F.Style.hover
                onClicked: root.selected = date
                F.Label {
                    anchors.centerIn: parent
                    text: day.date.getDate(); size: 13
                    color: day.current ? F.Style.accentInk : day.date.getMonth() === root.month ? F.Style.text : F.Style.muted
                    weight: day.current ? Font.DemiBold : Font.Normal
                }
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter; y: 28
                    visible: root.same(Session.now, day.date) && !day.current
                    width: 4; height: 4; radius: 2; color: F.Style.accent
                }
            }
        }
    }
    Rectangle { width: parent.width - 40; x: 20; y: 336; height: 1; color: F.Style.divider }
    F.Label { x: 22; y: 358; text: Qt.formatDate(root.selected,"dddd, MMM d"); size: 13; color: F.Style.muted }
    F.Action {
        objectName: "calendar-today"
        y: 348; anchors.right: parent.right; anchors.rightMargin: 16
        text: "Today"; flat: true; ink: F.Style.accent
        onClicked: root.selected = Session.now
    }
}
