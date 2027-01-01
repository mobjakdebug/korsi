pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// The startup observer has no disk access, installer controls or installation verdict.
Column {
    id: root
    required property string task
    required property string reason
    required property bool fa
    required property bool compact
    readonly property bool stopped: task === "stopped" || task === "error"
    spacing: compact ? 12 : 18
    function tr(en: string, persian: string): string { return fa ? persian : en }
    function stopDetail(): string {
        // Only display our own translations, including for unknown or older reports.
        switch (reason) {
        case "no-draft": return tr("Forma closed without a completed review. This can happen if you cancel or close the window.",
                                   "فورما بدون تکمیل بازبینی بسته شد. ممکن است بازبینی را لغو کرده یا پنجره را بسته باشید.")
        case "session": case "account": case "console": case "runtime":
            return tr("Fedora could not complete the private installer session on virtual console 6.",
                      "فدورا نتوانست نشست خصوصی نصب‌کننده را در کنسول مجازی ۶ کامل کند.")
        case "display": case "compositor": case "window":
            return tr("The graphical session or the Forma window could not run correctly.",
                      "نشست گرافیکی یا پنجرهٔ فورما به‌درستی اجرا نشد.")
        case "media": case "packages":
            return tr("Forma could not verify the read-only media or prepare its files. Check the ISO on the host.",
                      "فورما نتوانست رسانهٔ فقط‌خواندنی را تأیید یا فایل‌هایش را آماده کند. ایزو را روی میزبان بررسی کنید.")
        case "offline": return tr("Forma requires an offline UEFI test VM with no network adapter.",
                                  "فورما به ماشین مجازی آزمایشی با راه‌اندازی UEFI و بدون کارت شبکه نیاز دارد.")
        case "probe": case "target": case "preservation": case "changed":
            return tr("Forma could not verify both test disks. Check the empty 20 GiB target and the 512 MiB disk to preserve.",
                      "فورما نتوانست هر دو دیسک آزمایشی را تأیید کند. دیسک مقصد خالی ۲۰ گیبی‌بایتی و دیسک ۵۱۲ مبی‌بایتی برای نگهداری را بررسی کنید.")
        case "writes": return tr("The disk check found unexpected writes or discards. Keep both disk images for inspection.",
                                 "در بررسی دیسک، نوشتن یا آزادسازی غیرمنتظرهٔ بلوک‌ها دیده شد. هر دو تصویر دیسک را برای بررسی نگه دارید.")
        case "draft": return tr("The returned disk plan did not match the expected review.",
                                "طرح دیسک با بازبینی مورد انتظار هم‌خوانی نداشت.")
        default: return tr("The review was cancelled or could not finish. Check the host’s disk report before starting a new trial.",
                           "بازبینی لغو شد یا به پایان نرسید. پیش از آزمون تازه، گزارش دیسک‌ها را در میزبان بررسی کنید.")
        }
    }

    component Copy: F.Label {
        size: root.width >= 560 ? 16 : 14
        width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft; lineHeight: 1.14; color: F.Style.muted
        Accessible.role: Accessible.StaticText; Accessible.name: text
    }
    InstallStage {
        objectName: "startup-heading"
        compact: root.compact; warning: root.stopped
        announceOnOpen: instructions !== ""
        instructions: root.stopped ? detail.text + " " + consoleHint.text
                      : root.task === "summary" ? consoleHint.text
                      : root.task === "planner" || root.task === "reviewed" ? detail.text : ""
        text: {
            switch (root.task) {
            case "waiting": return root.tr("Waiting for Linux", "در انتظار لینوکس")
            case "linux": return root.tr("Starting Linux", "راه‌اندازی لینوکس")
            case "fedora": return root.tr("Loading the Fedora installer", "بارگذاری نصب‌کنندهٔ فدورا")
            case "anaconda": return root.tr("Anaconda started", "آناکوندا اجرا شد")
            case "checks": return root.tr("Checking the installation media", "بررسی رسانهٔ نصب")
            case "media": return root.tr("Media checks finished", "بررسی رسانهٔ نصب پایان یافت")
            case "planner": return root.tr("Disk review in Forma", "بازبینی دیسک‌ها در فورما")
            case "reviewed": return root.tr("Disk review finished", "بازبینی دیسک‌ها پایان یافت")
            case "stopped": return root.tr("Disk review stopped", "بازبینی دیسک‌ها متوقف شد")
            case "summary": return root.tr("Anaconda reached the first summary", "آناکوندا به نخستین صفحهٔ خلاصه رسید")
            default: return root.tr("Check the host terminal", "پایانهٔ میزبان را بررسی کنید")
            }
        }
    }
    Copy {
        id: detail
        objectName: "startup-detail"
        text: {
            switch (root.task) {
            case "checks": return root.tr("Korsi checks file contents and package signatures on the local ISO. This can take a while without new messages.",
                                          "کرسی محتوای فایل‌ها و امضای بسته‌ها را در ایزوی محلی بررسی می‌کند. ممکن است مدتی پیام تازه‌ای نبینید.")
            case "media": return root.tr("The installer reported that the file and package checks passed. Disk and account choices are still ahead.",
                                         "نصب‌کننده تأیید کرد که بررسی فایل‌ها و بسته‌ها موفق بود. انتخاب دیسک و ساخت حساب در مراحل بعدی است.")
            case "planner": return root.tr("Wait for Forma on the VM display. After Finish review or Cancel, wait for the result here. If the screen stays the same, do not press the key again.",
                                           "منتظر نمایش فورما در ماشین مجازی بمانید. پس از «پایان بازبینی» یا «لغو»، نتیجه را اینجا ببینید. اگر تصویر تغییر نکرد، دوباره کلید نزنید.")
            case "reviewed": return root.tr("Forma applied no settings. A short trial may end here. For a full install, wait for Anaconda’s first summary on the serial console.",
                                            "فورما هیچ تنظیمی را اعمال نکرد. آزمون کوتاه ممکن است همین‌جا پایان یابد. برای نصب کامل، منتظر نخستین صفحهٔ خلاصهٔ آناکوندا در کنسول سریال بمانید.")
            case "summary": return root.tr("At the first prompt, Anaconda still needed a destination and a local account. This startup view ends at that prompt.",
                                           "در نخستین صفحه، مقصد نصب و حساب محلی هنوز مشخص نشده بودند. این پنجره فقط مراحل راه‌اندازی تا همان صفحه را نشان می‌دهد.")
            case "stopped": return root.stopDetail()
            case "error": return root.tr("The installer reported an error or the startup log is unavailable. Check the VM and the host command.",
                                         "نصب‌کننده خطایی گزارش کرده یا گزارش راه‌اندازی در دسترس نیست. ماشین مجازی و فرمان روی میزبان را بررسی کنید.")
            default: return root.tr("Fedora starts from the local ISO. Software emulation can leave the display unchanged for several minutes.",
                                    "فدورا از ایزوی محلی اجرا می‌شود. در شبیه‌سازی نرم‌افزاری ممکن است تصویر چند دقیقه تغییر نکند.")
            }
        }
    }
    Rectangle {
        width: parent.width; height: hint.height + 32
        color: F.Style.panel; radius: 12; border.color: F.Style.border
        Column {
            id: hint
            anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
            spacing: 6
            Copy {
                color: F.Style.accent; weight: Font.DemiBold
                text: root.tr("Serial console", "کنسول سریال")
            }
            Copy {
                id: consoleHint
                objectName: "startup-console"
                text: root.stopped ? root.tr("Do not continue this trial.", "این آزمون را ادامه ندهید.")
                    : root.task === "summary" ? root.tr("Leave short trials untouched. For a full install, review both disks in Anaconda and check for writes on the host before confirming.",
                                                        "در آزمون کوتاه هیچ کلیدی نزنید. برای نصب کامل، هر دو دیسک را در آناکوندا بازبینی کنید و پیش از تأیید، روی میزبان بررسی کنید که چیزی روی دیسک‌ها نوشته نشده باشد.")
                    : root.tr("Leave the serial console untouched during startup. This window cannot select a disk or start installation.",
                              "هنگام راه‌اندازی در کنسول سریال هیچ کلیدی نزنید. از این پنجره نمی‌توان دیسکی انتخاب کرد یا نصب را آغاز کرد.")
            }
        }
    }
}
