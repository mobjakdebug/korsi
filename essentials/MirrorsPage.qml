pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    spacing: 15
    function country(code) {
        switch (code) {
        case "IR": return tools.tr("Iran · Isfahan University of Technology", "ایران · دانشگاه صنعتی اصفهان")
        case "DE": return tools.tr("Germany · 23M", "آلمان · 23M")
        case "US": return tools.tr("United States · Princeton", "ایالات متحده · پرینستون")
        default: return tools.tr("Global · kernel.org", "جهانی · kernel.org")
        }
    }
    function verdict(value) {
        switch (value) {
        case "current": return tools.tr("verified", "تأیید شد")
        case "offline": return tools.tr("unreachable", "در دسترس نیست")
        case "mismatch": return tools.tr("out of sync", "ناهماهنگ")
        case "unknown": return tools.tr("unverified", "تأیید نشده")
        default: return tools.tr("untested", "آزمایش نشده")
        }
    }
    Card {
        Copy { heading: true; text: root.tools.tr("Preferred source", "منبع برگزیده") }
        Copy { text: root.tools.host(root.tools.prefs.mirror); color: F.Style.accent; size: 18; weight: Font.Medium }
        Copy { text: root.tools.tr("Only Apps and Updates use this choice. Each repository falls back to Fedora if its metadata cannot be verified. System repository files stay unchanged.", "این انتخاب فقط برای برنامه‌ها و به‌روزرسانی‌های کرسی است. هر مخزنی که فراداده‌اش تأیید نشود به منبع پیش‌فرض فدورا برمی‌گردد. فایل‌های مخزن سیستم تغییر نمی‌کنند.") }
        Flow {
            width: parent.width; spacing: 8
            F.Action {
                objectName: "compare-mirrors"; primary: true; symbol: "activity"; enabled: root.tools.ready && !root.tools.prefs.offline
                text: root.tools.tr("Test mirrors", "آزمایش آینه‌ها"); onClicked: root.tools.start("test")
            }
            F.Action {
                objectName: "reset-mirrors"; symbol: "rotate-ccw"; enabled: root.tools.writable && root.tools.prefs.mirror !== "auto"
                text: root.tools.tr("Use Fedora default", "پیش‌فرض فدورا"); onClicked: root.tools.save("mirror", "auto")
            }
        }
        Copy {
            text: root.tools.prefs.offline ? root.tools.tr("Low-data mode is on. Turn it off in Connection to test mirrors.", "حالت کم‌مصرف روشن است. برای آزمایش، آن را در بخش اتصال خاموش کنید.")
                : root.tools.tr("Up to 1.5 MiB of metadata over HTTPS. Times measure the slowest verified response per mirror.", "تا ۱٫۵ مبی‌بایت فراداده با HTTPS دریافت می‌شود. زمان هر آینه مربوط به کندترین پاسخ تأییدشده است.")
        }
    }
    Copy { heading: true; text: root.tools.tr("Choose a source", "انتخاب منبع") }
    Column {
        width: parent.width; spacing: 6
        Repeater {
            model: root.tools.sources
            Option {
                required property var modelData
                objectName: "mirror-" + modelData.id
                symbol: "waves"; rtl: root.tools.fa; active: root.tools.prefs.mirror === modelData.id
                mark: active; checked: active; Accessible.role: Accessible.RadioButton
                enabled: root.tools.writable && (!modelData.fedora || !!modelData.ms)
                text: root.country(modelData.country)
                detail: modelData.host + (modelData.ms ? "    ·    " + root.tools.num(modelData.ms) + root.tools.tr(" ms", " میلی‌ثانیه") : "")
                badge: modelData.fedora ? root.tools.tr("Base: ", "پایه: ") + root.verdict(modelData.fedora)
                    + root.tools.tr("     Updates: ", "     به‌روزرسانی: ") + root.verdict(modelData.updates) : ""
                badgeInk: modelData.fedora === "current" && modelData.updates === "current" ? F.Style.accent : F.Style.danger
                onClicked: root.tools.save("mirror", modelData.id)
            }
        }
    }
}
