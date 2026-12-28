pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    required property Tools tools
    // Vazirmatn has taller line metrics. Retain the full-sized text and keep
    // the last checklist action in view at the default window size.
    spacing: tools.fa ? 9 : 13
    Rectangle {
        width: parent.width; height: Math.max(110, intro.implicitHeight + 34); color: "#1C1E25"
        Image {
            anchors.fill: parent; fillMode: Image.PreserveAspectCrop
            source: F.Style.preview(Profiles.draft.wallpaper, false)
            opacity: F.Style.contrast ? 0 : 1
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: root.tools.fa ? "#630c0e19" : "#f00c0e19" }
                GradientStop { position: 1; color: root.tools.fa ? "#f00c0e19" : "#630c0e19" }
            }
        }
        Column {
            id: intro
            anchors.centerIn: parent; width: parent.width - 44; spacing: root.tools.fa ? 5 : 9
            Copy { text: root.tools.tr("Make it yours.", "کرسی را از آن خود کنید."); size: root.width > 420 ? 28 : 21; color: "white"; weight: Font.DemiBold }
            Copy { text: root.tools.date; visible: !!text; color: "#f4f2ff"; size: 14 }
        }
    }
    Flow {
        id: preferences
        width: parent.width; spacing: 12
        readonly property bool split: width >= 590
        readonly property real panelWidth: split ? Math.floor((width - spacing) / 2) : width
        readonly property real panelHeight: Math.max(language.implicitHeight, data.implicitHeight)
        Card {
            id: language
            inset: root.tools.fa ? 14 : 17
            width: preferences.panelWidth; height: preferences.split ? preferences.panelHeight : implicitHeight
            Copy { heading: true; text: root.tools.tr("Language", "زبان") }
            F.Choice {
                anchors.left: parent.left
                objectName: "language-choice"
                options: [{id: "en", name: "English"}, {id: "fa", name: "فارسی"}]
                value: root.tools.prefs.language; enabled: root.tools.writable
                cellWidth: 94; label: root.tools.tr("Essentials language", "زبان ابزارهای کرسی")
                onPicked: value => root.tools.save("language", value)
            }
            Copy { text: root.tools.tr("Only Essentials changes. Your system language and keyboard stay the same.", "فقط زبان ابزارهای کرسی تغییر می‌کند. زبان سیستم و صفحه‌کلید شما ثابت می‌ماند.") }
        }
        Card {
            id: data
            inset: root.tools.fa ? 14 : 17
            width: preferences.panelWidth; height: preferences.split ? preferences.panelHeight : implicitHeight
            Copy { heading: true; text: root.tools.tr("Data usage", "مصرف داده") }
            DataChoice { tools: root.tools }
        }
    }
    Copy { heading: true; text: root.tools.prefs.finished ? root.tools.tr("Setup complete", "راه‌اندازی انجام شد") : root.tools.tr("First steps", "گام‌های نخست") }
    Copy { text: root.tools.tr("Every step is optional. After setup, Essentials opens Apps. Revisit this page with korsi setup.", "همهٔ گام‌ها اختیاری‌اند. پس از راه‌اندازی، صفحهٔ برنامه‌ها باز می‌شود. با ‎korsi setup‎ به این صفحه برگردید.") }
    Column {
        width: parent.width; spacing: 5
        Option {
            objectName: "setup-mirrors"; rtl: root.tools.fa; symbol: "waves"
            text: root.tools.tr("Choose a Fedora mirror", "انتخاب آینهٔ فدورا")
            detail: root.tools.host(root.tools.prefs.mirror); onClicked: root.tools.go("mirrors")
        }
        Option {
            objectName: "setup-apps"; rtl: root.tools.fa; symbol: "grid-2x2"
            text: root.tools.tr("Find apps", "یافتن برنامه‌ها")
            detail: root.tools.tr("Browse the offline catalog or check a local RPM.", "فهرست آفلاین را ببینید یا بستهٔ محلی را بررسی کنید.")
            onClicked: root.tools.go("apps")
        }
        Option {
            objectName: "setup-studio"; rtl: root.tools.fa; symbol: "palette"
            text: root.tools.tr("Open Lahaf Studio", "باز کردن استودیوی لحاف")
            detail: root.tools.tr("Choose colors, wallpapers and a desktop layout.", "رنگ، پس‌زمینه و چیدمان میزکار را انتخاب کنید.")
            onClicked: root.tools.studio()
        }
    }
    F.Action {
        anchors.left: parent.left
        objectName: "finish-setup"; primary: !root.tools.prefs.finished; enabled: root.tools.writable
        text: root.tools.prefs.finished ? root.tools.tr("Show Welcome on launch", "نمایش خوشامدگویی در آغاز") : root.tools.tr("Finish setup", "پایان راه‌اندازی")
        symbol: root.tools.prefs.finished ? "rotate-ccw" : "check"
        onClicked: root.tools.save("finished", !root.tools.prefs.finished)
    }
    Copy { text: root.tools.tr("F6 returns to navigation. Use ↑ and ↓ to change pages, → to enter, and Ctrl+L to switch languages.", "با F6 به فهرست برگردید. با بالا و پایین صفحه را عوض کنید، با چپ وارد شوید و با Ctrl+L زبان را تغییر دهید.") }
}
