pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// A snapshot of vm_test.boot_report(). No raw serial log or guest connection.
Window {
    id: root
    required property var report
    property bool fa: Qt.locale().name.split("_")[0] === "fa"
    readonly property bool compact: width < 560 || height < 500
    readonly property int pad: compact ? 16 : 26
    readonly property bool failures: report.device_timeouts > 0 || report.dependency_failures > 0
                                     || report.failed_units > 0 || report.audit_start_failures > 0
    function tr(en: string, persian: string): string { return fa ? persian : en }
    function count(n: int): string { return n.toLocaleString(Qt.locale(fa ? "fa_IR" : "en_US"), "f", 0) }
    title: tr("Korsi · Boot report", "کرسی · گزارش راه‌اندازی")
    color: F.Style.bg
    minimumWidth: 380; minimumHeight: 350
    width: Math.max(minimumWidth, Math.min(680, Screen.width - 48))
    height: Math.max(minimumHeight, Math.min(680, Screen.height - 80))
    visible: true
    Shortcut { sequence: "Ctrl+L"; onActivated: root.fa = !root.fa }
    Shortcut { sequence: "Ctrl+W"; onActivated: root.close() }
    Shortcut { sequence: "Esc"; onActivated: root.close() }
    Shortcut { sequence: "PgDown"; onActivated: pane.pageScroll(1) }
    Shortcut { sequence: "PgUp"; onActivated: pane.pageScroll(-1) }
    onFaChanged: pane.contentY = 0

    component Copy: F.Label {
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.1; color: F.Style.muted
        Accessible.role: Accessible.StaticText; Accessible.name: text; Accessible.ignored: !visible
    }
    component Metric: Copy {
        required property string label
        required property int value
        text: label + ": " + root.count(value)
        color: value > 0 ? F.Style.text : F.Style.muted
    }
    Item {
        anchors.fill: parent
        LayoutMirroring.enabled: root.fa
        LayoutMirroring.childrenInherit: true
        InstallBanner {
            id: banner
            width: parent.width; fa: root.fa; compact: root.compact; pad: root.pad
            subtitle: root.tr("Boot report  ·  Test VM", "گزارش راه‌اندازی  ·  ماشین مجازی")
            onSwitchLanguage: root.fa = !root.fa
        }
        F.ScrollPane {
            id: pane
            objectName: "boot-content"
            anchors { left: parent.left; right: parent.right; top: banner.bottom; bottom: footer.top }
            inset: root.pad; bottomInset: 12; spacing: root.compact ? 10 : 12
            InstallStage {
                objectName: "boot-heading"
                compact: root.compact; warning: root.report.kernel_panic || root.report.emergency || root.failures
                instructions: detail.text; announceOnOpen: true
                text: root.report.kernel_panic ? root.tr("Kernel panic recorded", "توقف کرنل ثبت شد")
                    : root.report.emergency ? root.tr("Emergency mode recorded", "حالت اضطراری ثبت شد")
                    : root.failures ? root.tr("Startup errors recorded", "خطاهای راه‌اندازی ثبت شد")
                    : root.report.login_prompt ? root.tr("Serial login prompt recorded", "درخواست ورود در کنسول سریال ثبت شد")
                                               : root.tr("No serial login prompt recorded", "درخواست ورود در کنسول سریال ثبت نشد")
            }
            Copy {
                id: detail
                objectName: "boot-detail"
                text: root.report.kernel_panic ? root.tr("Keep the log and both disk images. Check the VM display before starting another trial.",
                                                         "گزارش و هر دو تصویر دیسک را نگه دارید. پیش از آزمون دوباره، نمایشگر ماشین مجازی را بررسی کنید.")
                    : root.report.emergency && root.report.login_prompt ? root.tr(
                          "A serial login prompt appeared later. Keep this boot marked as interrupted. Check local login on the VM display separately.",
                          "کنسول سریال پس از وقفه در راه‌اندازی، درخواست ورود داد. ورود محلی را جداگانه روی نمایشگر ماشین مجازی بررسی کنید.")
                    : root.report.emergency || root.failures ? root.tr(
                          "Keep the boot log. Check the VM display and the system journal before making changes.",
                          "گزارش راه‌اندازی را نگه دارید. پیش از هر تغییری، نمایشگر ماشین مجازی و گزارش رویدادهای سیستم را بررسی کنید.")
                    : root.report.login_prompt ? root.tr("Check for a local prompt on the VM display. Sign in and verify the installed filesystems separately.",
                                                         "در نمایشگر ماشین مجازی به دنبال درخواست ورود محلی بگردید. وارد شوید و سامانه‌های پروندهٔ نصب‌شده را جداگانه بررسی کنید.")
                    : root.tr("This log may be incomplete. Check the VM display and reopen the report after more messages arrive.",
                              "ممکن است گزارش ناقص باشد. نمایشگر ماشین مجازی را بررسی کنید و پس از دریافت پیام‌های بیشتر، گزارش را دوباره باز کنید.")
            }
            Rectangle {
                width: parent.width; height: observations.height + 32
                color: F.Style.panel; radius: 12; border.color: F.Style.border
                Column {
                    id: observations
                    anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
                    spacing: 6
                    Copy {
                        color: F.Style.accent; weight: Font.DemiBold
                        text: root.tr("Serial log snapshot", "خلاصهٔ گزارش سریال")
                    }
                    Copy {
                        objectName: "boot-prompt"
                        text: root.report.login_prompt ? root.tr("Login prompt: seen", "درخواست ورود: دیده شد")
                                                       : root.tr("Login prompt: not seen", "درخواست ورود: دیده نشد")
                    }
                    Copy {
                        visible: root.report.kernel_panic && root.report.emergency
                        text: root.tr("Emergency mode recorded", "حالت اضطراری ثبت شد")
                    }
                    Metric { objectName: "boot-timeouts"; label: root.tr("Device timeouts", "پایان مهلت انتظار برای دستگاه‌ها"); value: root.report.device_timeouts }
                    Metric { objectName: "boot-dependencies"; label: root.tr("Dependency failures", "خطاهای وابستگی"); value: root.report.dependency_failures }
                    Metric { objectName: "boot-units"; label: root.tr("Failed unit messages", "پیام‌های شکست واحدها"); value: root.report.failed_units }
                    Metric { objectName: "boot-audit"; label: root.tr("Failed starts in audit", "شروع‌های ناموفق در گزارش ممیزی"); value: root.report.audit_start_failures }
                    Copy {
                        objectName: "boot-mounts"
                        text: root.report.mounts_seen.length ? root.tr("Mount messages: ", "پیام‌های اتصال: ")
                              + "\u2066" + root.report.mounts_seen.join(", ") + "\u2069"
                              : root.tr("Mount messages: none seen", "پیام‌های اتصال: دیده نشد")
                    }
                    Copy {
                        objectName: "boot-generator"
                        visible: root.report.dracut_generator_error
                        color: F.Style.text
                        text: root.tr("Early boot: dracut generator error", "خطای مولد \u2066dracut\u2069 در آغاز راه‌اندازی")
                    }
                }
            }
            Copy {
                objectName: "boot-scope"
                text: root.tr("This snapshot stops at the first serial login prompt. One issue can produce several messages. Missing messages can mean the console was quiet.",
                              "این خلاصه تا نخستین درخواست ورود در کنسول سریال را پوشش می‌دهد. یک مشکل ممکن است چند پیام ایجاد کند. گاهی کنسول همهٔ پیام‌ها را نشان نمی‌دهد.")
            }
        }
        Rectangle {
            id: footer
            anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
            height: root.compact ? 68 : 76; color: F.Style.panel
            Rectangle { width: parent.width; height: 1; color: F.Style.divider }
            Copy {
                objectName: "boot-hint"
                anchors { left: parent.left; leftMargin: root.pad; right: dismiss.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                size: 13
                text: root.tr("Page Up / Down to scroll. Reopen to update.", "با \u2066Page Up / Down\u2069 پیمایش کنید. برای به‌روزرسانی دوباره باز کنید.")
            }
            F.Action {
                id: dismiss
                objectName: "boot-close"
                anchors { right: parent.right; rightMargin: root.pad; verticalCenter: parent.verticalCenter }
                focus: true; text: root.tr("Close", "بستن")
                onClicked: root.close()
            }
        }
    }
}
