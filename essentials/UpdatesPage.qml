pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    property int pageSize: 12
    readonly property var rows: tools.updates ? tools.updates.updates : []
    readonly property int end: Math.min(rows.length, tools.offset + pageSize)
    spacing: 14
    Card {
        Copy { heading: true; text: root.tools.tr("Fedora packages", "بسته‌های فدورا") }
        Copy {
            text: !root.tools.fedora ? root.tools.tr("Update checks require Fedora 45 x86-64 and DNF5.", "بررسی به‌روزرسانی‌ها به فدورا ۴۵ برای x86-64 و DNF5 نیاز دارد.")
                : root.tools.prefs.offline ? root.tools.tr("Only cached results are available. They may be out of date.", "فقط نتیجه‌های محلی در دسترس‌اند و ممکن است قدیمی باشند.")
                : root.tools.tr("Refresh Fedora metadata, then choose one update to review. The first refresh may download a large index. DNF5 may require related packages.", "فرادادهٔ فدورا را تازه کنید و یک به‌روزرسانی را برگزینید. فهرست اولیه ممکن است حجیم باشد. DNF5 ممکن است به بسته‌های مرتبط نیاز داشته باشد.")
        }
        F.Action {
            anchors.left: parent.left
            objectName: "check-updates"; primary: true; symbol: "rotate-ccw"; enabled: root.tools.ready && root.tools.fedora
            text: root.tools.prefs.offline ? root.tools.tr("Read cache", "خواندن حافظهٔ محلی") : root.tools.tr("Check for updates", "بررسی به‌روزرسانی‌ها")
            onClicked: root.tools.start("updates")
        }
    }
    Copy {
        visible: !!root.tools.updates; color: F.Style.accent
        text: root.tools.updates ? root.tools.routeText(root.tools.updates.routes) : ""
    }
    Copy {
        visible: !!root.tools.updates; heading: true
        text: !root.rows.length ? root.tools.tr("No updates in this index.", "این فهرست به‌روزرسانی ندارد.") :
              root.tools.num(root.tools.offset + 1) + "–" + root.tools.num(root.end) + root.tools.tr(" of ", " از ") + root.tools.num(root.rows.length)
    }
    Flow {
        visible: root.rows.length > root.pageSize; width: parent.width; spacing: 6
        F.Action {
            objectName: "previous-updates"; enabled: root.tools.offset > 0
            text: root.tools.tr("Previous", "قبلی"); onClicked: root.tools.offset -= root.pageSize
        }
        F.Action {
            objectName: "next-updates"; enabled: root.end < root.rows.length
            text: root.tools.tr("Next", "بعدی"); onClicked: root.tools.offset += root.pageSize
        }
    }
    Column {
        width: parent.width; spacing: 5
        Repeater {
            model: root.rows.slice(root.tools.offset, root.end)
            Option {
                required property var modelData
                required property int index
                objectName: "upgrade-" + modelData.name
                symbol: "rotate-ccw"; rtl: root.tools.fa; text: modelData.name + "." + modelData.arch
                detail: root.tools.versionLabel(modelData.version) + "  ·  " + root.tools.bytes(modelData.download)
                onClicked: root.tools.selectUpdate(root.tools.offset + index)
            }
        }
    }
}
