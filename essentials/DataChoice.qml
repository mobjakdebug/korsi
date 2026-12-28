import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    width: parent.width; spacing: 2
    F.Toggle {
        objectName: "low-data"
        width: parent.width; value: root.tools.prefs.offline; enabled: root.tools.writable
        text: root.tools.tr("Low-data mode", "حالت کم‌مصرف")
        Accessible.description: explanation.text
        onEdited: value => root.tools.save("offline", value)
    }
    Copy {
        id: explanation
        text: root.tools.limited ? root.tools.tr("Use cached metadata only. Mirror tests pause. Installation is disabled in this session.",
                                                "فقط از فرادادهٔ محلی استفاده می‌شود. آزمایش آینه‌ها متوقف می‌شود. در این نشست نمی‌توان بسته‌ای نصب کرد.")
            : root.tools.tr("Use cached metadata only. Mirror tests and online installs pause. Signed local RPMs still work.",
                            "فقط از فرادادهٔ محلی استفاده می‌شود. آزمایش آینه‌ها و نصب اینترنتی متوقف می‌شود. نصب بسته‌های محلی امضاشده همچنان ممکن است.")
    }
}
