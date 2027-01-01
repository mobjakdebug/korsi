pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property bool fa
    required property bool sample
    required property bool consoleSession
    required property bool wide
    required property bool compact
    signal selectLanguage(bool persian)
    objectName: "plan-welcome"
    spacing: compact ? 14 : wide ? 28 : 20
    function tr(en: string, persian: string): string { return fa ? persian : en }

    component Copy: F.Label {
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.12
        size: root.wide ? 17 : 14; color: F.Style.muted
    }
    component Language: F.Tile {
        id: option
        required property bool persian
        objectName: persian ? "plan-persian" : "plan-english"
        width: (options.width - options.spacing) / 2; height: root.wide ? 84 : root.compact ? 54 : 68
        text: persian ? "فارسی" : "English"
        checked: root.fa === persian; active: checked; corners: 14; idle: F.Style.panel
        Accessible.role: Accessible.RadioButton
        onClicked: root.selectLanguage(persian)
        Rectangle {
            anchors.fill: parent; radius: option.corners; color: "transparent"
            border.color: option.visualFocus ? F.Style.text : option.checked ? F.Style.accent : F.Style.border
            border.width: option.visualFocus ? 3 : option.checked ? 2 : 1
        }
        F.Label {
            anchors { left: parent.left; leftMargin: root.wide ? 22 : 14; verticalCenter: parent.verticalCenter }
            text: option.text; weight: Font.DemiBold; size: root.wide ? 21 : 17
            color: option.checked ? F.Style.accent : F.Style.text
        }
        Rectangle {
            anchors { right: parent.right; rightMargin: root.wide ? 22 : 14; verticalCenter: parent.verticalCenter }
            width: 22; height: width; radius: width / 2
            color: option.checked ? F.Style.accent : "transparent"
            border.color: option.checked ? F.Style.accent : F.Style.muted
            F.Icon { anchors.centerIn: parent; symbol: "check"; visible: option.checked; color: F.Style.accentInk; size: 16 }
        }
    }
    Column {
        width: parent.width; spacing: root.compact ? 6 : 12
        Copy {
            objectName: "welcome-heading"; Accessible.role: Accessible.Heading
            text: root.tr("Welcome to Korsi", "به کرسی خوش آمدید")
            color: F.Style.text; size: root.compact ? 28 : root.wide ? Math.min(54, Math.floor(width / 9)) : 36
            font.letterSpacing: root.fa ? 0 : -size * 0.035; weight: Font.DemiBold
        }
        Copy {
            text: root.tr("Choose a language for the disk review. Your keyboard layout stays the same.",
                          "زبان بازبینی دیسک‌ها را انتخاب کنید. چیدمان صفحه‌کلید شما تغییر نمی‌کند.")
        }
    }
    Row {
        id: options
        width: parent.width; spacing: root.wide ? 16 : 12
        Language { persian: false }
        Language { persian: true }
    }
    Row {
        width: parent.width; spacing: 12
        F.Icon { y: 2; symbol: "info"; size: 20; color: F.Style.accent }
        Copy {
            objectName: "welcome-safety"; width: parent.width - 32
            text: root.sample ? root.tr("Try the planner with two sample disks. This preview cannot read or change your disks.",
                                       "طرح نصب را با دو دیسک نمونه ببینید. این پیش‌نمایش به دیسک‌های شما دسترسی ندارد.")
                : root.consoleSession ? root.tr("This review leaves both disks unchanged. You’ll choose the destination again in Anaconda on the serial console. Cancel stops the test.",
                                                "این بازبینی هیچ‌یک از دو دیسک را تغییر نمی‌دهد. مقصد را دوباره در آناکوندا روی کنسول سریال انتخاب می‌کنید. با لغو، آزمایش متوقف می‌شود.")
                    : root.tr("Review the test disks and print a draft. This planner cannot change a disk or start installation.",
                              "دیسک‌های آزمایشی را بازبینی و طرح را در پایانه مشاهده کنید. این ابزار نمی‌تواند دیسک را تغییر دهد یا نصب را آغاز کند.")
        }
    }
}
