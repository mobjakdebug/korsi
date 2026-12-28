import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    readonly property var review: tools.review || ({})
    readonly property var file: review.file || ({})
    readonly property string format: file.kind || ""
    readonly property bool removing: review.kind === "remove"
    readonly property string action: {
        if (removing) return tools.tr("Remove copy", "حذف رونوشت")
        if (review.kind === "open") return tools.tr("Run AppImage", "اجرای AppImage")
        if (review.kind === "uninstaller") return tools.tr("Open Wine uninstaller", "باز کردن حذف‌کنندهٔ واین")
        switch (format) {
        case "appimage": return tools.tr("Add to menu", "افزودن به فهرست")
        case "deb": return tools.tr("Continue to Ubuntu", "ادامه در اوبونتو")
        case "flatpakref": return tools.tr("Continue to Flatpak", "ادامه در فلت‌پک")
        default: return tools.tr("Run with Wine", "اجرا با واین")
        }
    }
    readonly property string explanation: {
        if (removing) return tools.tr("Delete the managed AppImage and its menu shortcut. Your original file and application data stay in place.", "رونوشت AppImage و میان‌بر آن حذف می‌شوند. فایل اصلی و داده‌های برنامه باقی می‌مانند.")
        if (review.kind === "open") return tools.tr("The reviewed copy runs as your user and can access your files and the network.", "رونوشت بررسی‌شده با دسترسی کاربر شما اجرا می‌شود و به فایل‌ها و شبکه دسترسی دارد.")
        if (review.kind === "uninstaller") return tools.tr("Manage Windows programs in this installer’s Wine prefix. Korsi keeps the prefix and its files.", "برنامه‌های ویندوز را در محیط واین این نصب‌کننده مدیریت کنید. محیط و فایل‌های آن باقی می‌مانند.")
        switch (format) {
        case "appimage": return tools.tr("Copy this Type 2 AppImage to your user library. Adding it uses local storage and does not run it. You can open or remove the copy in My apps.", "این AppImage نوع ۲ در کتابخانهٔ کاربر کپی می‌شود. افزودن به فضای دیسک نیاز دارد و برنامه را اجرا نمی‌کند. از «برنامه‌های من» آن را باز یا حذف کنید.")
        case "deb": return tools.tr("Distrobox uses Podman to create or reuse korsi-ubuntu (Ubuntu 24.04). The first download can be large. APT runs inside Ubuntu, which shares your home folder. Package scripts can change your files. Close Foot after each step.", "دیستروباکس با پادمن محیط korsi-ubuntu (اوبونتو ۲۴٫۰۴) را می‌سازد یا به کار می‌گیرد. بارگیری نخست ممکن است بزرگ باشد. APT در اوبونتو اجرا می‌شود و به پوشهٔ خانگی شما دسترسی دارد. اسکریپت‌ها می‌توانند فایل‌ها را تغییر دهند. پس از هر مرحله Foot را ببندید.")
        case "flatpakref": return tools.tr("Flatpak can add a source for your account and download an app and its runtime. Check the source, permissions and size in Foot. A source you accept can remain after cancellation or removal.", "فلت‌پک می‌تواند یک مخزن کاربری اضافه کند و برنامه و محیط اجرای آن را بارگیری کند. منبع، دسترسی‌ها و حجم را در Foot بررسی کنید. ممکن است مخزنی که پذیرفته‌اید پس از لغو نصب یا حذف برنامه باقی بماند.")
        default: return tools.tr("Wine runs this installer now. Each distinct installer gets its own Wine prefix. It can access your files and the network. Compatibility varies. Use My apps to open the Wine uninstaller.", "واین اکنون این نصب‌کننده را اجرا می‌کند. هر نصب‌کننده محیط جداگانه‌ای دارد و می‌تواند به فایل‌ها و شبکه دسترسی داشته باشد. سازگاری قطعی نیست. حذف‌کنندهٔ واین در «برنامه‌های من» در دسترس است.")
        }
    }
    spacing: 14
    F.Action {
        objectName: "cancel-review"; anchors.left: parent.left
        symbol: root.tools.fa ? "arrow-right" : "arrow-left"
        text: root.tools.tr("Cancel", "لغو"); onClicked: root.tools.cancel()
        Accessible.description: (root.file.name || "") + " · " + root.action + (blocked.visible ? " · " + blocked.text : "")
    }
    Card {
        Copy { objectName: "review-file-name"; heading: true; size: 19; text: root.tools.fileLabel(root.file.name || ""); wrapMode: Text.WrapAnywhere }
        Copy {
            text: [root.format === "appimage" ? "AppImage" : root.format.toUpperCase(), root.file.arch,
                   root.tools.bytes(root.file.bytes || 0)].filter(Boolean).join("   ·   "); color: F.Style.accent; size: 16
        }
        Copy { visible: !!root.file.app; text: [root.file.app, root.file.version].filter(Boolean).join(" · "); color: F.Style.text }
        Copy { visible: !!root.file.source; text: root.file.source || ""; font.family: F.Style.mono; wrapMode: Text.WrapAnywhere }
        Copy { visible: !!root.file.runtimeRepo; text: root.file.runtimeRepo || ""; font.family: F.Style.mono; wrapMode: Text.WrapAnywhere }
        Copy { visible: !!root.review.path; text: root.tools.fileLabel(root.review.path || ""); font.family: F.Style.mono; wrapMode: Text.WrapAnywhere }
        Copy { objectName: "file-digest"; text: "SHA-256  " + (root.file.sha256 || ""); font.family: F.Style.mono; size: 12; wrapMode: Text.WrapAnywhere }
    }
    Card {
        Copy { heading: true; text: root.action; color: root.removing ? F.Style.danger : F.Style.text }
        Copy { objectName: "file-explanation"; text: root.explanation; color: F.Style.text }
        Copy {
            visible: !root.removing
            text: root.tools.tr("Publisher unverified. Compare the SHA-256 with the publisher’s checksum. Proceed only if you trust the source.", "ناشر تأیید نشده است. مقدار SHA-256 را با مقدار اعلام‌شدهٔ ناشر مقایسه کنید. تنها در صورت اعتماد به منبع ادامه دهید.")
        }
        Copy {
            id: blocked
            objectName: "file-blocked"; visible: !root.tools.canConfirm && !root.tools.pending; color: F.Style.danger
            text: root.tools.limited ? root.tools.tr("Changes and launches are disabled in this session.", "تغییر و اجرا در این نشست غیرفعال است.")
                : root.tools.needsData && root.tools.prefs.offline ? root.tools.tr("Low-data mode pauses this installer. See Connection.", "حالت کم‌مصرف این نصب را متوقف کرده است. بخش اتصال را ببینید.")
                : root.format === "deb" ? root.tools.tr("Requires Distrobox, Podman and Foot on Wayland.", "به دیستروباکس، پادمن و Foot در ویلند نیاز است.")
                : root.format === "flatpakref" ? root.tools.tr("Requires Flatpak and Foot on Wayland.", "به فلت‌پک و Foot در ویلند نیاز است.")
                : root.format === "appimage" ? root.tools.tr("Requires an x86-64 system.", "به سیستم x86-64 نیاز است.")
                : root.tools.tr("Requires Wine to run Windows installers.", "برای اجرای نصب‌کنندهٔ ویندوز به واین نیاز است.")
        }
        Copy {
            visible: setup.visible
            text: root.tools.tr("Setup checks Fedora metadata and may download a large index. Review the file again after setup.", "راه‌اندازی ممکن است فهرست بزرگی از فدورا دریافت کند. پس از آن فایل را دوباره بررسی کنید.")
        }
        F.Action {
            id: setup
            objectName: "setup-runtime"; anchors.left: parent.left; symbol: "layers"; primary: true
            visible: root.review.kind === "install" && root.tools.fedora && !root.tools.limited && !root.tools.prefs.offline && !!root.tools.toolFor(root.format)
            text: root.tools.tr("Review setup", "بررسی ابزارها")
            onClicked: root.tools.setupTool(root.format)
        }
    }
    F.Action {
        objectName: "confirm-review"; anchors.left: parent.left
        text: root.action; symbol: root.removing ? "trash-2" : "check"
        enabled: root.tools.canConfirm; destructive: root.removing; primary: !root.removing
        Accessible.description: (root.file.name || "") + " · " + root.explanation
        onClicked: root.tools.confirm()
    }
}
