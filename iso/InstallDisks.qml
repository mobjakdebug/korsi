pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// The two fixed virtual disks in vm_test.py. Never present an arbitrary host disk here.
Column {
    id: root
    required property bool fa
    property bool planning: false
    property bool compact: false
    property bool chosen: false
    readonly property alias control: target
    function tr(en: string, persian: string): string { return fa ? persian : en }
    component Copy: F.Label {
        width: parent.width; size: 14; color: F.Style.muted
        wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.14
    }
    F.Tile {
        id: target
        objectName: "review-target"
        focus: true
        width: parent.width; height: description.height + (root.compact ? 16 : 36)
        text: root.planning ? root.tr("Test disk · 20 GiB", "دیسک آزمایشی · ۲۰ گیبی‌بایت")
                            : root.tr("Empty disk · 20 GiB", "دیسک خالی · ۲۰ گیبی‌بایت")
        idle: F.Style.surface; corners: 12; active: root.chosen; checked: root.chosen
        Accessible.role: Accessible.CheckBox
        Accessible.description: free.text
        onClicked: root.chosen = !root.chosen
        Rectangle {
            anchors.fill: parent; radius: target.corners; color: "transparent"
            border.width: target.visualFocus ? 2 : 1
            border.color: root.chosen || target.visualFocus ? F.Style.accent : F.Style.border
        }
        Rectangle {
            anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter }
            width: 22; height: 22; radius: 6
            color: root.chosen ? F.Style.accent : "transparent"
            border.color: root.chosen ? F.Style.accent : F.Style.muted
            F.Icon { anchors.centerIn: parent; symbol: "check"; color: F.Style.accentInk; visible: root.chosen }
        }
        Column {
            id: description
            anchors { left: parent.left; leftMargin: 54; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
            spacing: root.compact ? 3 : 6
            Copy { text: target.text; weight: Font.DemiBold; color: F.Style.text; size: 17 }
            Copy {
                id: free
                text: root.planning ? root.tr("/dev/vda  ·  No partitions detected", "\u2066/dev/vda\u2069  ·  پارتیشنی پیدا نشد")
                                    : root.tr("/dev/vda  ·  20 GiB free", "\u2066/dev/vda\u2069  ·  ۲۰ گیبی‌بایت فضای آزاد")
            }
        }
    }
    Rectangle {
        objectName: "review-preserved"
        width: parent.width; height: keep.height + (root.compact ? 16 : 36)
        color: F.Style.panel; radius: 12; border.color: F.Style.border
        F.Icon {
            anchors { left: parent.left; leftMargin: 18; verticalCenter: parent.verticalCenter }
            symbol: "lock-keyhole"; color: F.Style.muted
        }
        Column {
            id: keep
            anchors { left: parent.left; leftMargin: 54; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
            spacing: root.compact ? 3 : 6
            Copy { text: root.tr("Keep unchanged · 512 MiB", "بدون تغییر · ۵۱۲ مِبی‌بایت"); weight: Font.DemiBold; color: F.Style.text; size: 17 }
            Copy {
                text: root.planning ? root.tr("/dev/vdb  ·  KORSI_KEEP  ·  Excluded from the plan", "\u2066/dev/vdb  ·  KORSI_KEEP\u2069  ·  خارج از طرح")
                                    : root.tr("/dev/vdb  ·  Existing data. Excluded from installation.", "\u2066/dev/vdb\u2069  ·  دارای داده است و از نصب کنار گذاشته شده است.")
            }
        }
    }
}
