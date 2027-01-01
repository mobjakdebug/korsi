pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// The two fixed virtual disks in vm_test.py. Never present an arbitrary host disk here.
Column {
    id: root
    required property bool fa
    property bool planning: false
    property bool compact: false
    property bool wide: false
    property bool chosen: false
    readonly property alias control: target
    function tr(en: string, persian: string): string { return fa ? persian : en }
    component Copy: F.Label {
        width: parent.width; size: root.wide ? 15 : 14; color: F.Style.muted
        wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.14
    }
    component Capacity: F.Label {
        visible: root.wide
        anchors { right: parent.right; rightMargin: 22; verticalCenter: parent.verticalCenter }
        weight: Font.DemiBold; size: 18
    }
    F.Tile {
        id: target
        objectName: "review-target"
        focus: !root.planning
        width: parent.width; height: description.height + (root.compact ? 16 : root.wide ? 40 : 36)
        text: root.planning ? root.tr("Test disk · 20 GiB", "دیسک آزمایشی · ۲۰ گیبی‌بایت")
                            : root.tr("Empty disk · 20 GiB", "دیسک خالی · ۲۰ گیبی‌بایت")
        idle: F.Style.surface; corners: root.wide ? 16 : 12; active: root.chosen; checked: root.chosen
        Accessible.role: Accessible.CheckBox
        Accessible.description: free.text
        onClicked: root.chosen = !root.chosen
        Rectangle {
            anchors.fill: parent; radius: target.corners; color: "transparent"
            border.width: target.visualFocus || root.chosen ? 2 : 1
            border.color: target.visualFocus ? F.Style.text : root.chosen ? F.Style.accent : F.Style.border
        }
        Rectangle {
            anchors { left: parent.left; leftMargin: root.wide ? 22 : 16; verticalCenter: parent.verticalCenter }
            width: root.wide ? 26 : 22; height: width; radius: 7
            color: root.chosen ? F.Style.accent : "transparent"
            border.color: root.chosen ? F.Style.accent : F.Style.muted
            F.Icon { anchors.centerIn: parent; symbol: "check"; color: F.Style.accentInk; visible: root.chosen }
        }
        Capacity {
            id: targetSize
            text: root.tr("20 GiB", "۲۰ گیبی‌بایت")
            color: root.chosen ? F.Style.accent : F.Style.text
        }
        Column {
            id: description
            anchors { left: parent.left; leftMargin: root.wide ? 68 : 54; right: parent.right
                      rightMargin: root.wide ? targetSize.width + 38 : 16; verticalCenter: parent.verticalCenter }
            spacing: root.compact ? 3 : 6
            Copy {
                text: root.wide ? (root.planning ? root.tr("Test disk", "دیسک آزمایشی") : root.tr("Empty disk", "دیسک خالی")) : target.text
                weight: Font.DemiBold; color: F.Style.text; size: root.wide ? 20 : 17
            }
            Copy {
                id: free
                text: root.planning ? root.tr("/dev/vda  ·  No partitions detected", "\u2066/dev/vda\u2069  ·  پارتیشنی پیدا نشد")
                                    : root.tr("/dev/vda  ·  20 GiB free", "\u2066/dev/vda\u2069  ·  ۲۰ گیبی‌بایت فضای آزاد")
            }
        }
    }
    Rectangle {
        objectName: "review-preserved"
        width: parent.width; height: keep.height + (root.compact ? 16 : root.wide ? 40 : 36)
        color: F.Style.panel; radius: root.wide ? 16 : 12; border.color: F.Style.border
        F.Icon {
            anchors { left: parent.left; leftMargin: root.wide ? 24 : 18; verticalCenter: parent.verticalCenter }
            symbol: "lock-keyhole"; color: F.Style.muted; size: root.wide ? 22 : 18
        }
        Capacity { id: keptSize; text: root.tr("512 MiB", "۵۱۲ مِبی‌بایت"); color: F.Style.muted }
        Column {
            id: keep
            anchors { left: parent.left; leftMargin: root.wide ? 68 : 54; right: parent.right
                      rightMargin: root.wide ? keptSize.width + 38 : 16; verticalCenter: parent.verticalCenter }
            spacing: root.compact ? 3 : 6
            Copy {
                text: root.wide ? root.tr("Keep unchanged", "بدون تغییر") : root.tr("Keep unchanged · 512 MiB", "بدون تغییر · ۵۱۲ مِبی‌بایت")
                weight: Font.DemiBold; color: F.Style.text; size: root.wide ? 20 : 17
            }
            Copy {
                text: root.planning ? root.tr("/dev/vdb  ·  KORSI_KEEP  ·  Excluded from the plan", "\u2066/dev/vdb  ·  KORSI_KEEP\u2069  ·  خارج از طرح")
                                    : root.tr("/dev/vdb  ·  Existing data. Excluded from installation.", "\u2066/dev/vdb\u2069  ·  دارای داده است و از نصب کنار گذاشته شده است.")
            }
        }
    }
}
