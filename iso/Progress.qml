pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import "../forma" as F

Window {
    id: root
    required property var progress
    property bool fa: Qt.locale().name.split("_")[0] === "fa"
    property bool startup: false
    readonly property string phase: progress.phase || "unavailable"
    readonly property bool standaloneGuide: !startup && phase === "guide"
    readonly property bool showGuide: standaloneGuide || (!startup && phase === "passed")
    readonly property bool atSummary: startup && phase === "startup" && progress.task === "summary"
    property bool stepsOpen: false
    readonly property bool showSteps: atSummary ? stepsOpen : !startup && phase === "steps"
    onAtSummaryChanged: stepsOpen = false
    onShowStepsChanged: pane.contentY = 0
    readonly property bool compact: width < 560 || height < 480
    readonly property int pad: compact ? 16 : 30
    readonly property bool warning: phase === "unavailable" || phase === "attention" || (startup && progress.task === "stopped")
    readonly property bool packages: !startup && phase === "installing" && progress.total > 0
    function tr(en: string, persian: string): string { return fa ? persian : en }
    function number(n: int): string { return n.toLocaleString(Qt.locale(fa ? "fa_IR" : "en_US"), "f", 0) }
    title: showSteps ? tr("Korsi · Full install guide", "کرسی · راهنمای نصب کامل")
        : startup ? tr("Korsi · Installer startup", "کرسی · راه‌اندازی نصب‌کننده")
        : standaloneGuide ? tr("Korsi · First login", "کرسی · نخستین ورود")
                          : tr("Korsi · Installation progress", "کرسی · روند نصب")
    color: F.Style.bg
    minimumWidth: 380; minimumHeight: 350
    width: Math.max(minimumWidth, Math.min(720, Screen.width - 48))
    height: Math.max(minimumHeight, Math.min(phase === "steps" ? 840 : standaloneGuide ? 760 : 520, Screen.height - 80))
    visible: true
    Shortcut { sequence: "Esc"; onActivated: { if (root.stepsOpen) root.stepsOpen = false; else root.close() } }
    Shortcut { sequence: "PgDown"; onActivated: pane.pageScroll(1) }
    Shortcut { sequence: "PgUp"; onActivated: pane.pageScroll(-1) }

    component Copy: F.Label {
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.14; color: F.Style.muted
    }
    HostShortcuts {
        anchors.fill: parent
        guideEnabled: root.atSummary
        onToggleGuide: root.stepsOpen = !root.stepsOpen
        onSwitchLanguage: root.fa = !root.fa
        onCloseRequested: root.close()
        LayoutMirroring.enabled: root.fa
        LayoutMirroring.childrenInherit: true
        InstallBanner {
            id: banner
            width: parent.width; fa: root.fa; compact: root.compact; pad: root.pad
            subtitle: root.stepsOpen ? root.tr("Test VM  ·  Page Up / Down", "ماشین مجازی  ·  \u2066Page Up / Down\u2069")
                : root.showSteps ? root.tr("Full install guide  ·  Test VM", "راهنمای نصب کامل  ·  ماشین مجازی")
                : root.showGuide ? root.tr("First login  ·  Test VM", "نخستین ورود  ·  ماشین مجازی آزمایشی")
                                     : root.tr("Offline installer  ·  Test VM", "نصب آفلاین  ·  ماشین مجازی آزمایشی")
            onSwitchLanguage: root.fa = !root.fa
        }
        F.ScrollPane {
            id: pane
            objectName: "progress-content"
            anchors { left: parent.left; right: parent.right; top: banner.bottom; bottom: footer.top }
            inset: root.pad; bottomInset: 12; spacing: root.compact || root.showGuide ? 12 : 18
            Loader {
                objectName: "progress-startup"
                width: parent.width; active: root.startup && !root.showSteps; visible: active
                sourceComponent: InstallStartup {
                    fa: root.fa; compact: root.compact
                    task: root.phase === "startup" ? root.progress.task : "error"
                    reason: root.progress.reason || ""
                    // Reveal the next heading even after scrolling. Repeated file
                    // notifications for the same task leave the reader in place.
                    onTaskChanged: { pane.cancelFlick(); pane.contentY = 0 }
                }
            }
            Loader {
                objectName: "progress-steps"
                width: parent.width; active: root.showSteps; visible: active
                sourceComponent: InstallGuide { fa: root.fa; compact: root.compact }
            }
            InstallStage {
                objectName: "progress-heading"
                visible: !root.startup && !root.showSteps
                compact: root.compact; warning: root.warning
                instructions: root.warning || root.phase === "reading" || root.phase === "finish" ? note.text : ""
                text: {
                    switch (root.phase) {
                    case "guide": return root.tr("Start your desktop", "راه‌اندازی میزکار")
                    case "preparing": return root.tr("Preparing the installation", "آماده‌سازی برای نصب")
                    case "storage": return root.tr("Setting up the disk", "آماده‌سازی دیسک")
                    case "reading": return root.tr("Preparing packages offline", "آماده‌سازی آفلاین بسته‌ها")
                    case "installing": return root.tr("Installing packages", "نصب بسته‌ها")
                    case "configuring":
                        switch (root.progress.task) {
                        case "bootloader": return root.tr("Installing the bootloader", "نصب راه‌انداز سیستم")
                        case "certificates": return root.tr("Importing certificates", "درون‌ریزی گواهی‌ها")
                        case "network": return root.tr("Saving network settings", "ذخیرهٔ تنظیمات شبکه")
                        case "users": return root.tr("Creating the local account", "ساخت حساب محلی")
                        case "addons": return root.tr("Configuring add-ons", "پیکربندی افزونه‌ها")
                        case "initramfs": return root.tr("Building the startup image", "ساخت تصویر راه‌اندازی")
                        case "scripts": return root.tr("Running final setup scripts", "اجرای اسکریپت‌های پایانی نصب")
                        default: return root.tr("Configuring the system", "پیکربندی سیستم")
                        }
                    case "verified": return root.tr("Package list verified", "فهرست بسته‌ها تأیید شد")
                    case "finish": return root.tr("Finish in Anaconda", "پایان نصب در آناکوندا")
                    case "poweroff": return root.tr("Waiting for the disk check", "در انتظار بررسی دیسک")
                    case "passed": return root.tr("Installation checks passed", "بررسی‌های نصب موفق بود")
                    case "attention": return root.tr("Check the installer console", "پایانهٔ نصب را بررسی کنید")
                    default: return root.tr("Progress unavailable", "روند نصب در دسترس نیست")
                    }
                }
            }
            Rectangle {
                visible: root.packages
                width: parent.width; height: details.height + 36; radius: 12
                color: F.Style.panel; border.color: F.Style.border
                Column {
                    id: details
                    anchors { left: parent.left; right: parent.right; margins: 18; verticalCenter: parent.verticalCenter }
                    spacing: 12
                    Copy {
                        id: count
                        objectName: "progress-count"
                        color: F.Style.text; size: 17; weight: Font.DemiBold
                        text: root.packages ? root.tr("Package %1 of %2", "بستهٔ %1 از %2").arg(root.number(root.progress.current)).arg(root.number(root.progress.total)) : ""
                    }
                    Controls.ProgressBar {
                        id: bar
                        objectName: "progress-bar"
                        width: parent.width; height: 8
                        from: 0; to: root.progress.total || 1; value: root.progress.current || 0
                        Accessible.name: count.text
                        Accessible.ignored: !visible
                        background: Rectangle { color: F.Style.raised; radius: 4 }
                        contentItem: Item {
                            Rectangle {
                                anchors.left: parent.left; height: parent.height; width: parent.width * bar.position
                                radius: 4; color: F.Style.accent
                            }
                        }
                    }
                    Copy {
                        objectName: "progress-package"
                        text: root.packages ? "\u2066" + root.progress.package + "\u2069" : ""
                        font.family: F.Style.mono; size: 13; wrapMode: Text.WrapAnywhere
                    }
                }
            }
            Copy {
                objectName: "progress-configuring"
                visible: !root.startup && root.phase === "configuring" && !!root.progress.package
                text: visible ? "\u2066" + root.progress.package + "\u2069" : ""
                color: F.Style.text; font.family: F.Style.mono; size: 14; wrapMode: Text.WrapAnywhere
            }
            Copy {
                id: note
                objectName: "progress-note"
                visible: !root.startup && !root.showSteps
                Accessible.role: Accessible.StaticText; Accessible.name: text; Accessible.ignored: !visible
                text: root.warning ? root.tr("Check the VM and host terminal for details. This window cannot resume or stop installation.",
                                             "جزئیات را در ماشین مجازی و پایانهٔ میزبان ببینید. از این پنجره نمی‌توان نصب را ادامه داد یا متوقف کرد.")
                    : root.standaloneGuide ? root.tr("After the checks pass and the VM shuts down, remove the ISO and boot from disk.",
                                                      "پس از تأیید نصب و خاموش شدن ماشین مجازی، فایل ایزو را جدا کنید و از دیسک نصب‌شده راه‌اندازی کنید.")
                    : root.phase === "passed" ? root.tr("The guest powered off and the second disk is unchanged. Boot the installed disk with the ISO detached.",
                                                         "ماشین مجازی خاموش شد و دیسک دوم تغییری نکرد. فایل ایزو را جدا کنید و از دیسک نصب‌شده راه‌اندازی کنید.")
                    : root.phase === "finish" ? root.tr("The package list matches. If Anaconda is asking you to press Enter to quit, do so in its console. Wait for the host to check the second disk.",
                                                         "فهرست بسته‌ها مطابقت دارد. اگر آناکوندا برای خروج از شما خواسته است که Enter را بزنید، این کار را در پایانهٔ آن انجام دهید. منتظر بررسی دیسک دوم روی میزبان بمانید.")
                    : root.phase === "verified" || root.phase === "poweroff" ? root.tr("Wait for the VM to shut down and the host to check the second disk. Follow any prompts in Anaconda.",
                                                                                           "منتظر خاموش شدن ماشین مجازی و بررسی دیسک دوم روی میزبان بمانید. پیام‌های آناکوندا را دنبال کنید.")
                    : root.phase === "reading" ? root.tr(
                          "Anaconda calls the ISO copy “Downloading”. No internet is needed. The percentage tracks the copy only. The package count may take a while to appear.",
                          "آناکوندا هنگام کپی از فایل ایزو «\u2066Downloading\u2069» می‌نویسد. اینترنت لازم نیست. درصد فقط مربوط به کپی است. نمایش شمارندهٔ بسته‌ها ممکن است کمی طول بکشد.")
                    : root.packages ? root.tr("This bar tracks packages only. System setup and the final checks follow.",
                                              "این نوار فقط روند نصب بسته‌ها را نشان می‌دهد. سپس سیستم پیکربندی و بررسی می‌شود.")
                    : root.phase === "configuring" && root.progress.task === "initramfs" ? root.tr(
                          "Fedora is preparing the files it needs to start from disk (initramfs). This can take a while without new messages. Keep the VM running.",
                          "فدورا در حال آماده‌سازی فایل‌های لازم برای راه‌اندازی از دیسک (\u2066initramfs\u2069) است. شاید مدتی پیام تازه‌ای نبینید. ماشین مجازی را روشن نگه دارید.")
                    : root.phase === "configuring" ? root.tr("System setup can take a while after the last package. Keep the VM running until the package list is verified and the guest shuts down.",
                                                              "پس از آخرین بسته، پیکربندی سیستم ممکن است طول بکشد. تا تأیید فهرست بسته‌ها و خاموش شدن ماشین مجازی، آن را روشن نگه دارید.")
                    : root.tr("Korsi is installing from the local ISO. Follow any prompts in Anaconda.",
                              "کرسی از فایل ایزوی محلی نصب می‌شود. پیام‌های آناکوندا را دنبال کنید.")
            }
            Loader {
                objectName: "progress-guide"
                width: parent.width; active: root.showGuide; visible: active
                sourceComponent: FirstLogin { fa: root.fa }
            }
        }
        Rectangle {
            id: footer
            width: parent.width; height: root.compact ? 68 : 76
            anchors.bottom: parent.bottom; color: F.Style.panel
            Rectangle { width: parent.width; height: 1; color: F.Style.divider }
            F.Action {
                objectName: "progress-toggle-steps"
                visible: root.atSummary
                anchors { left: parent.left; leftMargin: root.pad; verticalCenter: parent.verticalCenter }
                text: root.showSteps ? root.tr("Back to summary", "بازگشت به خلاصه") : root.tr("Full install guide", "راهنمای نصب کامل")
                hint: "Ctrl+G"
                Accessible.description: hint
                onClicked: root.stepsOpen = !root.stepsOpen
            }
            Copy {
                visible: !root.atSummary
                anchors { left: parent.left; leftMargin: root.pad; right: dismiss.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                size: 13
                Accessible.role: Accessible.StaticText; Accessible.name: text; Accessible.ignored: !visible
                text: root.startup ? root.tr("Last recorded step. Closing this window leaves the VM alone.",
                                            "آخرین مرحلهٔ ثبت‌شده. بستن پنجره اثری بر ماشین مجازی ندارد.")
                    : root.showGuide || root.showSteps ? root.tr("Page Up / Down to scroll. These steps work offline.",
                                                                 "با \u2066Page Up / Down\u2069 پیمایش کنید. این مراحل آفلاین‌اند.")
                                     : root.tr("Closing this window does not stop the VM.", "بستن این پنجره اثری بر ماشین مجازی ندارد.")
            }
            F.Action {
                id: dismiss
                objectName: "progress-close"
                anchors { right: parent.right; rightMargin: root.pad; verticalCenter: parent.verticalCenter }
                focus: true; text: root.tr("Close", "بستن")
                onClicked: root.close()
            }
        }
    }
}
