pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    spacing: 13
    Card {
        Copy { heading: true; text: root.tools.tr("AppImages and Wine environments", "برنامه‌های AppImage و محیط‌های واین") }
        Copy { text: root.tools.tr("This list covers copies and environments created here. Manage Fedora packages in DNF5, DEBs inside korsi-ubuntu and Flatpaks with Flatpak.", "این فهرست رونوشت‌ها و محیط‌های ساخته‌شده در اینجا را نشان می‌دهد. بسته‌های فدورا را در DNF5، بسته‌های DEB را در korsi-ubuntu و فلت‌پک‌ها را با Flatpak مدیریت کنید.") }
        Flow {
            width: parent.width; spacing: 8
            F.Action { symbol: "rotate-ccw"; text: root.tools.tr("Refresh", "تازه‌سازی"); enabled: root.tools.ready; onClicked: root.tools.start("library") }
            F.Action { symbol: "plus"; text: root.tools.tr("Add software", "افزودن نرم‌افزار"); primary: true; onClicked: root.tools.go("install") }
        }
    }
    Copy { visible: !!root.tools.library && !root.tools.library.items.length; text: root.tools.tr("No managed apps yet.", "هنوز برنامه‌ای اضافه نشده است.") }
    Copy { visible: !!root.tools.library && !!root.tools.library.skipped; text: root.tools.tr("Some entries could not be read.", "بعضی ورودی‌ها خوانده نشدند."); color: F.Style.danger }
    Repeater {
        model: root.tools.library ? root.tools.library.items : []
        Card {
            id: item
            required property var modelData
            readonly property bool image: modelData.kind === "appimage"
            Copy { heading: true; text: root.tools.fileLabel(item.modelData.name); wrapMode: Text.WrapAnywhere }
            Copy { text: (item.image ? "AppImage · " + root.tools.bytes(item.modelData.bytes) : root.tools.tr("Wine environment", "محیط واین")) + "  ·  " + item.modelData.sha256.slice(0, 12) }
            Flow {
                width: parent.width; spacing: 8; enabled: !root.tools.limited
                F.Action {
                    objectName: "library-open"; symbol: "app-window"
                    text: item.image ? root.tools.tr("Open", "باز کردن") : root.tools.tr("Manage in Wine", "مدیریت در واین")
                    onClicked: root.tools.selectFile(item.modelData, item.image ? "open" : "uninstaller")
                }
                F.Action {
                    objectName: "library-remove"; visible: item.image; symbol: "trash-2"; destructive: true
                    text: root.tools.tr("Remove…", "حذف…"); onClicked: root.tools.selectFile(item.modelData, "remove")
                }
            }
        }
    }
}
