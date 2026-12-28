import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    signal showEstimate(Item result)
    readonly property var review: tools.review || ({})
    readonly property string kind: review.kind || ""
    readonly property var pkg: review.pkg || ({})
    readonly property var estimate: review.estimate || null
    readonly property var batch: review.batch || ({files: [], bytes: 0})
    readonly property bool local: kind === "local"
    readonly property bool storage: !!review.batch
    readonly property bool present: review.change === "installed" || (review.installed || []).includes(pkg.version)
    readonly property bool older: review.change === "older"
    readonly property string blocked: older
        ? tools.tr("A newer version is installed. For a deliberate rollback, review the older package separately in DNF5.", "نسخهٔ جدیدتری نصب است. برای بازگشت به نسخهٔ قبل، بسته را جداگانه در DNF5 بررسی کنید.")
        : present ? tools.tr("This version is already installed.", "این نسخه از قبل نصب شده است.")
        : kind === "upgrade" && !(review.installed || []).length ? tools.tr("No installed version found. Check for updates again.", "نسخهٔ نصب‌شده پیدا نشد. به‌روزرسانی‌ها را دوباره بررسی کنید.")
        : !storage && !["install", "upgrade"].includes(review.change) ? tools.tr("Version comparison unavailable. Review the package again.", "مقایسهٔ نسخه‌ها ممکن نیست. بسته را دوباره بررسی کنید.") : ""
    property bool expanded: false
    spacing: 14
    function title() {
        if (blocked) return tools.tr("Review ", "بازبینی ") + (pkg.name || "")
        if (review.change === "upgrade") return tools.tr("Update ", "به‌روزرسانی ") + pkg.name
        switch (kind) {
        case "hold": return tools.tr("Move thumbnails to recovery?", "انتقال تصاویر بندانگشتی به بخش بازیابی؟")
        case "restore": return tools.tr("Restore thumbnails?", "بازگرداندن تصاویر بندانگشتی؟")
        case "purge": return tools.tr("Delete held thumbnails permanently?", "حذف دائمی تصاویر نگهداری‌شده؟")
        case "upgrade": return tools.tr("Update ", "به‌روزرسانی ") + pkg.name
        default: return tools.tr("Install ", "نصب ") + (pkg.name || "") + (review.companion ? " + " + review.companion.name : "")
        }
    }
    function warning() {
        switch (kind) {
        case "hold": return tools.tr("Moving keeps an undo copy in your cache. No space is freed until you separately confirm deletion.", "فایل‌ها برای بازیابی در حافظهٔ نهان نگهداری می‌شوند. تا حذف جداگانه را تأیید نکنید، فضایی آزاد نمی‌شود.")
        case "restore": return tools.tr("Move these files back. Any new files with the same names will be kept.", "این فایل‌ها به جای اول بازمی‌گردند. فایل‌های جدید همنام حفظ می‌شوند.")
        case "purge": return tools.tr("This cannot be undone. The listed cache files will be deleted. Apps can regenerate thumbnails later.", "این کار برگشت‌پذیر نیست. فایل‌های فهرست‌شده از حافظهٔ نهان حذف می‌شوند. برنامه‌ها می‌توانند دوباره تصویر بندانگشتی بسازند.")
        default: return ""
        }
    }
    F.Action {
        id: back
        anchors.left: parent.left
        objectName: "cancel-review"; symbol: root.tools.fa ? "arrow-right" : "arrow-left"
        text: root.tools.tr("Cancel", "لغو"); onClicked: root.tools.cancel()
        Accessible.description: root.title() + (root.storage ? " " + root.warning()
            : !root.tools.canConfirm && !root.tools.pending ? " · " + action.text : "")
    }
    Card {
        Copy { heading: true; size: 20; text: root.title(); color: root.kind === "purge" ? F.Style.danger : F.Style.text }
        Column {
            visible: root.storage; width: parent.width; spacing: 12
            Copy { text: root.tools.num(root.batch.files.length) + root.tools.tr(" files · ", " فایل · ") + root.tools.bytes(root.batch.bytes); color: F.Style.accent; size: 17 }
            Copy { text: root.warning(); color: F.Style.text }
            Copy {
                text: root.tools.storage ? root.tools.storage.cachePath + (root.kind === "hold" ? "/thumbnails/" : "/korsi-thumbnails-v1/") : ""
                font.family: F.Style.mono; size: 12
            }
            Copy {
                objectName: "batch-list"; font.family: F.Style.mono; size: 12
                text: (root.expanded ? root.batch.files : root.batch.files.slice(0, 4)).join("\n")
            }
            F.Action {
                anchors.left: parent.left
                objectName: "expand-batch"
                visible: root.batch.files.length > 4
                text: root.expanded ? root.tools.tr("Show fewer", "نمایش کمتر") : root.tools.tr("Show all files", "نمایش همهٔ فایل‌ها")
                onClicked: {
                    root.expanded = !root.expanded
                    if (root.expanded) back.forceActiveFocus(Qt.TabFocusReason)
                }
            }
        }
        Column {
            visible: !root.storage; width: parent.width; spacing: 12
            onPositioningComplete: if (total.visible) Qt.callLater(total.reveal)
            Copy { text: root.tools.versionLabel([root.review.companion ? root.pkg.name : "", root.pkg.version, root.pkg.arch, root.pkg.repo].filter(Boolean).join("   ·   ")); color: F.Style.accent; size: 16 }
            Copy {
                visible: !!root.review.companion; color: F.Style.accent; size: 16
                text: root.review.companion ? root.tools.versionLabel([root.review.companion.name, root.review.companion.version, root.review.companion.arch, root.review.companion.repo].join("   ·   ")) : ""
            }
            Copy {
                objectName: "installed-versions"
                visible: !!root.review.installed && !!root.review.installed.length
                text: root.tools.tr("Installed: ", "نصب‌شده: ") + root.tools.versionLabel((root.review.installed || []).join(", "))
            }
            Copy {
                text: (root.review.companion ? root.tools.tr("Both RPMs: ", "هر دو بسته: ") : root.tools.estimable ? root.tools.tr("This RPM: ", "فقط این بسته: ") : root.tools.tr("Download: ", "بارگیری: "))
                    + root.tools.bytes((root.pkg.download || 0) + ((root.review.companion || {}).download || 0))
                    + root.tools.tr("    ·    Installed size: ", "    ·    حجم پس از نصب: ") + root.tools.bytes((root.pkg.size || 0) + ((root.review.companion || {}).size || 0))
                color: F.Style.text
            }
            Copy { visible: !root.local; text: root.tools.routeText(root.review.routes) }
            Copy { visible: root.local; text: root.tools.tr("Verified with the system RPM trust store. No repository downloads.", "امضای بسته با کلیدهای سیستم تأیید شد. چیزی از مخازن بارگیری نمی‌شود."); color: F.Style.accent }
            Copy { visible: root.local; text: root.tools.fileLabel(root.review.path || ""); font.family: F.Style.mono; wrapMode: Text.WrapAnywhere }
            Copy { visible: root.local; text: "SHA-256  " + (root.pkg.sha256 || ""); font.family: F.Style.mono; size: 12 }
            F.Action {
                id: calculate
                property bool keyboardFocus: false
                readonly property string explanation: root.tools.tr("Check dependencies using cached metadata. No downloads or installation.", "پیش‌نیازها را با اطلاعات محلی بررسی کنید. چیزی بارگیری یا نصب نمی‌شود.")
                objectName: "estimate-total"; symbol: "calculator"
                visible: root.tools.estimable
                anchors.left: parent.left
                text: root.tools.tr("Estimate total", "برآورد حجم کل")
                Accessible.description: total.summary || explanation
                onClicked: {
                    keyboardFocus = visualFocus
                    root.tools.start("estimate")
                }
                // Qt restores focus after the pane is enabled, but loses
                // the keyboard focus ring while it waits for DNF5.
                onActiveFocusChanged: if (activeFocus && keyboardFocus) {
                    keyboardFocus = false
                    focusReason = Qt.TabFocusReason
                }
            }
            Copy {
                id: total
                objectName: "estimate-result"; visible: !!root.estimate
                color: F.Style.accent; size: 15; weight: Font.DemiBold
                readonly property string summary: {
                    const plan = root.estimate
                    if (!plan) return ""
                    const count = root.tools.num(plan.count) + root.tools.tr(plan.count === 1 ? " package" : " packages", " بسته")
                    const space = root.tools.bytes(Math.abs(plan.disk)) + (plan.disk < 0
                        ? root.tools.tr(" freed", " فضای آزادشده") : root.tools.tr(" extra disk space", " فضای اضافی روی دیسک"))
                    return root.tools.tr("With dependencies: ", "با پیش‌نیازها: ") + count + "   ·   "
                        + root.tools.bytes(plan.bytes) + root.tools.tr(" of RPMs", " در مجموع") + "   ·   " + space
                }
                text: width < 620 ? summary.split("   ·   ").join("\n") : summary
                Accessible.name: summary
                onSummaryChanged: if (summary) total.Accessible.announce(summary)
                function reveal() {
                    if (visible) root.showEstimate(total)
                }
            }
            Copy {
                visible: !root.local
                text: root.estimate
                    ? root.tools.tr("Rounded from cached metadata. Previously downloaded packages may reduce the total. Check the final figures in DNF5.", "برآورد بر پایهٔ اطلاعات محلی است. بسته‌هایی که قبلاً دریافت کرده‌اید ممکن است حجم بارگیری را کم کنند. حجم نهایی را در DNF5 بررسی کنید.")
                    : root.tools.estimable ? calculate.explanation
                    : root.tools.prefs.offline
                        ? root.tools.tr("Cached details may be out of date. The download size is an estimate for this package alone. Nothing was downloaded.", "جزئیات ذخیره‌شده ممکن است قدیمی باشد. حجم بارگیری فقط برای این بسته برآورد شده است. چیزی بارگیری نشد.")
                        : root.tools.tr("Sizes cover this package only. DNF5 shows dependencies and totals before installation. Repository metadata may also be downloaded.", "اندازه‌ها فقط برای این بسته هستند. پیش‌نیازها و حجم کل را DNF5 پیش از نصب نشان می‌دهد. فرادادهٔ مخزن هم ممکن است بارگیری شود.")
            }
        }
    }
    Card {
        visible: !root.storage
        Copy { heading: true; text: root.blocked ? root.tools.tr("Review only", "فقط بازبینی") : root.tools.tr("System-wide change", "تغییر در سراسر سیستم") }
        Copy {
            id: action
            objectName: "package-action"
            color: root.older ? F.Style.danger : F.Style.muted
            text: root.blocked ? root.blocked
                : root.tools.limited ? root.tools.tr("Open Apps directly on your desktop to install software.", "برای نصب، برنامه‌ها را در میزکار اصلی باز کنید.")
                : !root.tools.info.canApply ? root.tools.tr("Installation requires Wayland, Foot and sudo.", "نصب به ویلند، Foot و sudo نیاز دارد.")
                : !root.local && root.tools.prefs.offline ? root.tools.tr("Low-data mode pauses online installs.", "نصب اینترنتی در حالت کم‌مصرف متوقف است.")
                : root.tools.tr("Continue to Foot for system authorization with sudo. Review all changes in DNF5. Answer N to cancel or Y to proceed. Close Foot when the operation finishes.", "برای تأیید دسترسی سیستم با sudo به پایانهٔ Foot بروید. همهٔ تغییرات را در DNF5 بررسی کنید. برای لغو N و برای ادامه Y را بزنید. پس از پایان عملیات پایانه را ببندید.")
        }
    }
    F.Action {
        anchors.left: parent.left
        objectName: "confirm-review"
        primary: root.kind !== "purge"; destructive: root.kind === "purge"; enabled: root.tools.canConfirm
        text: root.kind === "purge" ? root.tools.tr("Delete permanently", "حذف دائمی")
            : root.kind === "restore" ? root.tools.tr("Restore files", "بازگردانی فایل‌ها")
            : root.kind === "hold" ? root.tools.tr("Move to recovery", "انتقال برای بازیابی") : root.tools.tr("Continue to DNF5", "ادامه در DNF5")
        symbol: root.kind === "purge" ? "trash-2" : root.storage ? "check" : "lock-keyhole"
        Accessible.description: root.title() + (root.storage ? " " + root.warning() : "")
        onClicked: root.tools.confirm()
    }
}
