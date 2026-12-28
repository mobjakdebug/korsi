import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    readonly property var info: tools.connection
    spacing: 15
    function stateText() {
        if (!info) return tools.tr("Check local status", "بررسی وضعیت محلی")
        if (!info.known) return tools.tr("NetworkManager unavailable", "مدیر شبکه در دسترس نیست")
        if (!info.enabled) return tools.tr("Networking is disabled", "شبکه غیرفعال است")
        if (!info.connected) return tools.tr("Disconnected", "بدون اتصال")
        switch (info.connectivity) {
        case "full": return tools.tr("Internet available", "اینترنت در دسترس است")
        case "portal": return tools.tr("Sign in to the network in a browser", "در مرورگر وارد شبکه شوید")
        case "limited": case "none": return tools.tr("Local connection · Internet limited", "اتصال محلی · اینترنت محدود")
        default: return tools.tr("Connected · Internet status unknown", "متصل · وضعیت اینترنت نامشخص")
        }
    }
    Card {
        F.Icon { anchors.left: parent.left; symbol: root.info && !root.info.connected ? "wifi-off" : "wifi"; size: 29; color: F.Style.accent }
        Copy { heading: true; text: root.stateText() }
        Copy {
            visible: !!root.info && !!root.info.known
            text: !visible ? "" : (root.info.wifi ? root.tools.tr("Wi-Fi on", "وای‌فای روشن") : root.tools.tr("Wi-Fi off", "وای‌فای خاموش"))
                + "   ·   " + (root.info.metered ? root.tools.tr("Metered device reported", "اتصال با حجم محدود") : root.tools.tr("No metered device reported", "اتصال محدود گزارش نشده است"))
        }
        Copy { text: root.tools.tr("Read the last status reported by NetworkManager without contacting a website. Use your desktop’s network settings to connect.", "آخرین وضعیت گزارش‌شدهٔ مدیر شبکه بدون تماس با وب‌سایت خوانده می‌شود. برای اتصال از تنظیمات شبکهٔ میزکار استفاده کنید.") }
        F.Action {
            anchors.left: parent.left
            objectName: "read-connection"; primary: true; enabled: root.tools.ready; symbol: "activity"
            text: root.tools.tr("Read status", "خواندن وضعیت")
            onClicked: root.tools.start("connection")
        }
    }
    Card { DataChoice { tools: root.tools } }
    Option {
        rtl: root.tools.fa; symbol: "waves"; text: root.tools.tr("Fedora mirrors", "آینه‌های فدورا")
        detail: root.tools.tr("Compare sources on your connection.", "منابع را با اتصال خودتان مقایسه کنید.")
        onClicked: root.tools.go("mirrors")
    }
}
