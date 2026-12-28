pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    readonly property var report: tools.storage
    readonly property bool held: !!report && report.held.files.length > 0
    readonly property var batch: report ? (held ? report.held : report.ready) : null
    spacing: 14
    Card {
        Copy { heading: true; text: root.tools.tr("Disk usage", "مصرف دیسک") }
        Copy { text: root.tools.tr("Measure the filesystems that hold your system and home. They may share the same disk. A scan changes no files.", "فضای فایل‌سیستم‌های ریشه و خانه را اندازه بگیرید. ممکن است هر دو روی یک دیسک باشند. بررسی فایلی را تغییر نمی‌دهد.") }
        F.Action {
            anchors.left: parent.left
            objectName: "storage-scan"; primary: true; symbol: "activity"; enabled: root.tools.ready && root.tools.backend
            text: root.tools.tr("Scan storage", "بررسی فضا"); onClicked: root.tools.start("scan")
        }
        Copy { visible: !root.tools.backend; text: root.tools.tr("Build korsi-core to enable Storage.", "برای استفاده از این ابزار korsi-core را بسازید.") }
        Repeater {
            model: root.report ? [{label: root.tools.tr("System · /", "سیستم · /"), fs: root.report.system}, {label: root.tools.tr("Home", "خانه"), fs: root.report.home}] : []
            Column {
                id: volume
                required property var modelData
                width: parent.width; spacing: 7
                Copy { text: volume.modelData.label; heading: true; size: 14 }
                Rectangle {
                    width: parent.width; height: 8; color: F.Style.raised; radius: 4
                    Rectangle {
                        anchors.left: parent.left; height: parent.height; radius: 4; color: F.Style.accent
                        width: parent.width * Math.min(1, volume.modelData.fs.used / Math.max(1, volume.modelData.fs.total))
                    }
                }
                Copy {
                    text: root.tools.bytes(volume.modelData.fs.used) + root.tools.tr(" used of ", " استفاده‌شده از ") + root.tools.bytes(volume.modelData.fs.total)
                        + "    ·    " + root.tools.bytes(volume.modelData.fs.available) + root.tools.tr(" available", " در دسترس")
                }
            }
        }
    }
    Card {
        Copy { heading: true; text: root.held ? root.tools.tr("Held for recovery", "نگهداری برای بازیابی") : root.tools.tr("Old thumbnails", "تصاویر بندانگشتی قدیمی") }
        Copy {
            text: root.held ? root.tools.tr("These files still use disk space. Restore them or review permanent deletion. Newer thumbnails are never overwritten.", "این فایل‌ها هنوز فضا اشغال می‌کنند. آن‌ها را بازگردانید یا برای حذف دائمی بررسی کنید. فایل تازه جایگزین نمی‌شود.")
                : root.tools.tr("Only your cached PNG thumbnails at least 30 days old qualify. Review up to 128 at a time. Originals, downloads and system files are excluded.", "فقط تصاویر بندانگشتی PNG در حافظهٔ شما با عمر دست‌کم ۳۰ روز بررسی می‌شوند. هر بار تا ۱۲۸ مورد؛ بدون دسترسی به اصل تصاویر، بارگیری‌ها یا فایل‌های سیستم.")
        }
        Copy {
            objectName: "storage-count"; visible: !!root.report; color: F.Style.accent; size: 16; weight: Font.Medium
            text: !root.batch ? "" : root.tools.num(root.batch.files.length) + root.tools.tr(" files · ", " فایل · ") + root.tools.bytes(root.batch.bytes)
                + (root.batch.more ? root.tools.tr(" · More batches available", " · گروه‌های بیشتری مانده است") : "")
        }
        Copy {
            visible: !!root.report && !!(root.report.held.skipped || root.report.ready.skipped)
            text: root.tools.tr("Some files were changed or unreadable and were left in place.", "برخی فایل‌ها تغییر کرده یا خواندنی نبودند و دست‌نخورده ماندند.")
        }
        Copy { visible: root.tools.limited; text: root.tools.tr("Read-only in this session. Open Storage directly on your desktop to make changes.", "این نشست فقط خواندنی است. برای تغییر، این ابزار را در میزکار اصلی باز کنید.") }
        Flow {
            visible: !!root.batch && root.batch.files.length > 0; enabled: !root.tools.limited
            width: parent.width; spacing: 8
            F.Action {
                objectName: "review-hold"; visible: !root.held; symbol: "eye"
                text: root.tools.tr("Review cleanup", "بازبینی پاک‌سازی"); onClicked: root.tools.selectBatch("hold")
            }
            F.Action {
                objectName: "review-restore"; visible: root.held; symbol: "undo-2"
                text: root.tools.tr("Review restore", "بازبینی بازیابی"); onClicked: root.tools.selectBatch("restore")
            }
            F.Action {
                objectName: "review-purge"; visible: root.held; destructive: true; symbol: "trash-2"
                text: root.tools.tr("Review deletion", "بازبینی حذف"); onClicked: root.tools.selectBatch("purge")
            }
        }
    }
}
