pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Examples from the English Fedora 45 text installer. No guest state or input.
Column {
    id: root
    required property bool fa
    required property bool compact
    spacing: compact ? 10 : 12
    function tr(en: string, persian: string): string { return fa ? persian : en }

    component Copy: F.Label {
        size: root.width >= 560 ? 16 : 14
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.07; color: F.Style.muted
        Accessible.role: Accessible.StaticText; Accessible.name: text
    }
    component Heading: Copy {
        size: root.width >= 560 ? 19 : 16; weight: Font.DemiBold; color: F.Style.text
        Accessible.role: Accessible.Heading
    }
    component Literal: Copy {
        required property string example
        text: "\u2066" + example + "\u2069"; font.family: F.Style.mono; color: F.Style.text
        Accessible.name: example
    }
    Column {
        width: parent.width; spacing: 6
        InstallStage {
            objectName: "steps-heading"
            compact: root.compact; warning: false; instructions: scope.text; announceOnOpen: true
            text: root.tr("Anaconda on the serial console", "آناکوندا در کنسول سریال")
        }
        Copy {
            id: scope
            objectName: "steps-scope"
            text: root.tr("Examples for fresh VM disks only. Leave short trials untouched. This guide cannot see the VM.",
                          "نمونه برای دیسک‌های مجازی تازه است. در آزمون کوتاه هیچ کلیدی نزنید. راهنما به ماشین مجازی وصل نیست.")
        }
    }
    Rectangle {
        width: parent.width; height: disks.height + 28; radius: 12
        color: F.Style.panel; border.color: F.Style.border
        Column {
            id: disks
            anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
            spacing: 6
            Heading { text: "Installation Destination"; color: F.Style.accent }
            Copy {
                objectName: "steps-disks"
                text: root.tr("Both disks can be checked even when Select all is clear. Use the row number and Enter to change a selection. Leave vda checked and vdb clear:",
                              "حتی اگر \u2066Select all\u2069 علامت ندارد، ممکن است هر دو دیسک انتخاب شده باشند. با شمارهٔ سطر و \u2066Enter\u2069 انتخاب را تغییر دهید. فقط \u2066vda\u2069 باید علامت داشته باشد. علامت \u2066vdb\u2069 را بردارید:")
            }
            Literal { objectName: "steps-target"; example: "[x] DISK: 20 GiB (vda)" }
            Literal { objectName: "steps-keep"; example: "[ ] DISK: 512 MiB (vdb)" }
            Literal { objectName: "steps-total"; example: "1 disk selected; 20 GiB capacity; 20 GiB free" }
        }
    }
    Column {
        width: parent.width; spacing: 4
        Heading { text: "Partitioning Options" }
        Copy {
            objectName: "steps-space"
            text: root.tr("Change Use All Space to Use Free Space. Use c and Enter to continue. Check Btrfs on the next page.",
                          "گزینهٔ \u2066Use All Space\u2069 را به \u2066Use Free Space\u2069 تغییر دهید. با \u2066c\u2069 و \u2066Enter\u2069 ادامه دهید. در صفحهٔ بعد \u2066Btrfs\u2069 را بررسی کنید.")
        }
    }
    Column {
        width: parent.width; spacing: 4
        Heading { text: "User creation" }
        Copy {
            objectName: "steps-user"
            text: root.tr("Choose Create user and set a user name. Check Use password and Administrator. Enter a temporary password twice in Anaconda only.",
                          "گزینهٔ \u2066Create user\u2069 را بزنید و نام کاربری را بنویسید. \u2066Use password\u2069 و \u2066Administrator\u2069 را علامت بزنید. گذرواژهٔ موقت را دو بار و فقط در آناکوندا وارد کنید.")
        }
    }
    Rectangle { width: parent.width; height: 1; color: F.Style.divider }
    Column {
        width: parent.width; spacing: 6
        Heading {
            text: root.tr("Stop at the final summary", "در صفحهٔ خلاصهٔ پایانی توقف کنید")
            color: F.Style.accent
        }
        Copy {
            objectName: "steps-host"
            text: root.tr("Check the local source and administrator. On the host, with $work set to this VM’s folder, run:",
                          "منبع محلی و حساب مدیر را بررسی کنید. روی میزبان، با مسیر پوشهٔ این ماشین مجازی در \u2066$work\u2069، اجرا کنید:")
        }
        Literal { objectName: "steps-check"; example: 'python3 -B iso/vm_test.py check-writes "$work"' }
        Copy {
            objectName: "steps-confirm"
            text: root.tr("Stop if the check fails or the summary changes. To start writing to disk after a successful check, press b and Enter in Anaconda.",
                          "اگر بررسی ناموفق بود یا خلاصه تغییر کرد، ادامه ندهید. فقط پس از بررسی موفق، در آناکوندا \u2066b\u2069 و \u2066Enter\u2069 را بزنید تا نوشتن روی دیسک آغاز شود.")
        }
    }
}
