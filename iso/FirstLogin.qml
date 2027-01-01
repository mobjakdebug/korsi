pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Read-only instructions for the console-login image.
Column {
    id: root
    required property bool fa
    spacing: 14
    function tr(en: string, persian: string): string { return fa ? persian : en }

    component Copy: F.Label {
        size: root.width >= 560 ? 16 : 14
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.12; color: F.Style.muted
        Accessible.role: Accessible.StaticText; Accessible.name: text
    }
    component Step: Row {
        id: step
        required property int number
        required property string command
        required property string explanation
        width: parent.width; spacing: 12
        Rectangle {
            width: 30; height: width; radius: width / 2; color: F.Style.selection
            F.Label {
                anchors.centerIn: parent; color: F.Style.accent; weight: Font.DemiBold
                text: step.number.toLocaleString(Qt.locale(root.fa ? "fa_IR" : "en_US"), "f", 0)
            }
        }
        Column {
            width: parent.width - 42; spacing: 3
            Copy {
                objectName: "login-command-" + step.number
                text: "\u2066" + step.command + "\u2069"
                font.family: F.Style.mono; size: 16; weight: Font.DemiBold; color: F.Style.text
                Accessible.role: Accessible.Heading; Accessible.name: step.command
            }
            Copy { objectName: "login-detail-" + step.number; text: step.explanation }
        }
    }
    Step {
        number: 1; command: "niri-session"
        explanation: root.tr("Sign in on the VM console with your local account. Use the US keyboard layout. Type this command and press Enter to start Niri.",
                             "در کنسول ماشین مجازی با حساب محلی خود وارد شوید. چیدمان صفحه‌کلید آمریکایی است. برای اجرای نیری این دستور را بنویسید و کلید ورود را بزنید.")
    }
    Step {
        number: 2; command: "Super+D"
        explanation: root.tr("In Niri, press these keys to search for Foot. Choose Foot and press Enter. You can also search for Lahaf Studio here.",
                             "در نیری این کلیدها را بزنید و \u2066Foot\u2069 را جست‌وجو کنید. گزینهٔ \u2066Foot\u2069 را برگزینید و کلید ورود را بزنید. استودیوی لحاف را هم می‌توانید اینجا پیدا کنید.")
    }
    Step {
        number: 3; command: "korsi setup"
        explanation: root.tr("In Foot, open setup to choose low-data mode. Ctrl+L changes the language of Essentials and Software. Close the window to return to Foot.",
                             "در پایانه اجرا کنید تا حالت کم‌مصرف را برگزینید یا با \u2066Ctrl+L\u2069 زبان ابزارها و نرم‌افزارهای کرسی را تغییر دهید. پنجره را ببندید تا به پایانه برگردید.")
    }
    Step {
        number: 4; command: "korsi session"
        explanation: root.tr("Run in Foot to open the Korsi desktop in a window. Inside it, Alt+Shift+Space switches between English and Persian typing.",
                             "در پایانه اجرا کنید تا میزکار کرسی در پنجره‌ای جدا باز شود. در آن پنجره با \u2066Alt+Shift+Space\u2069 بین تایپ فارسی و انگلیسی جابه‌جا شوید.")
    }
    Rectangle { width: parent.width; height: 1; color: F.Style.divider }
    Copy {
        objectName: "login-quit"
        text: root.tr("Save your work. Leave Korsi with Alt+Shift+E and Enter. Close Foot. Leave Niri with Super+Shift+E and Enter. The console stays signed in. Type exit there and press Enter to log out.",
                      "کارتان را ذخیره کنید. با \u2066Alt+Shift+E\u2069 و کلید ورود از کرسی خارج شوید. \u2066Foot\u2069 را ببندید. با \u2066Super+Shift+E\u2069 و کلید ورود از نیری خارج شوید. حساب هنوز باز است. در کنسول \u2066exit\u2069 را بنویسید و کلید ورود را بزنید.")
    }
}
