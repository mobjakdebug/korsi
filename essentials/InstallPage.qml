pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    spacing: 14
    readonly property var formats: [
        {id: "rpm", name: "RPM", symbol: "layers", pkg: "foot", detail: tools.tr("Signed Fedora package · DNF5, sudo and Foot on Wayland", "بستهٔ امضاشدهٔ فدورا · DNF5، sudo و Foot در ویلند")},
        {id: "appimage", name: "AppImage", symbol: "app-window", pkg: "", detail: tools.tr("Type 2 · Add a copy to your application menu", "نوع ۲ · افزودن یک رونوشت به فهرست برنامه‌ها")},
        {id: "deb", name: "Ubuntu · DEB", symbol: "grid-2x2", pkg: "distrobox", detail: tools.tr("Ubuntu 24.04 · Distrobox, Podman and Foot on Wayland", "اوبونتو ۲۴٫۰۴ · دیستروباکس، پادمن و Foot در ویلند")},
        {id: "wine", name: "Windows · EXE / MSI", symbol: "monitor", pkg: "wine", detail: tools.tr("Wine · A separate environment for each installer", "واین · یک محیط جدا برای هر نصب‌کننده")},
        {id: "flatpakref", name: "Flatpak · .flatpakref", symbol: "shapes", pkg: "flatpak", detail: tools.tr("Per-user installation · Flatpak and Foot on Wayland", "نصب برای کاربر فعلی · فلت‌پک و Foot در ویلند")}
    ]
    Card {
        spacing: 13
        Rectangle {
            width: parent.width; height: intro.implicitHeight + 32; radius: 11; color: F.Style.selection
            F.Icon {
                anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter }
                size: 30; symbol: "layers"; color: F.Style.accent
            }
            Column {
                id: intro
                anchors { left: parent.left; leftMargin: 61; right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                spacing: 5
                Copy { heading: true; size: root.width > 400 ? 20 : 16; text: root.tools.tr("Drop an installer here", "فایل نصب را اینجا رها کنید") }
                Copy { text: root.tools.tr("Review the file before anything runs. Only open software you trust.", "پیش از اجرا، فایل را بازبینی کنید. فقط نرم‌افزار مورد اعتماد را باز کنید."); color: F.Style.text }
            }
        }
        Input {
            id: path
            objectName: "installer-path"; maximumLength: 4096; symbol: "file-text"
            placeholderText: root.tools.tr("Full path to an installer", "مسیر کامل فایل نصب")
            clearText: root.tools.tr("Clear path", "پاک کردن مسیر")
            text: root.tools.installer
            onTextEdited: { root.tools.installer = text; if (root.tools.ready) root.tools.error = "" }
            onAccepted: if (!composing && review.enabled) root.tools.inspectFile()
        }
        Flow {
            width: parent.width; spacing: 8
            F.Action {
                objectName: "browse-installer"; symbol: "file-text"; visible: root.tools.portal
                text: root.tools.tr("Browse…", "انتخاب فایل…"); hint: "Ctrl+O"; enabled: root.tools.ready
                onClicked: root.tools.start("choose", {installer: true})
            }
            F.Action {
                id: review
                objectName: "review-installer"; symbol: "eye"; primary: true
                text: root.tools.tr("Review file", "بازبینی فایل"); enabled: root.tools.ready && !!root.tools.installer
                onClicked: root.tools.inspectFile()
            }
            F.Action {
                flat: true; symbol: "search"; text: root.tools.tr("Find Fedora apps", "یافتن برنامه‌های فدورا"); hint: "Ctrl+F"
                onClicked: root.tools.go("apps")
            }
        }
    }
    Copy { heading: true; text: root.tools.tr("Supported formats", "قالب‌های پشتیبانی‌شده") }
    Copy {
        text: root.tools.limited ? root.tools.tr("Review only in this session.", "در این نشست فقط بازبینی ممکن است.")
            : root.tools.prefs.offline ? root.tools.tr("Low-data mode: RPM and AppImage only. Other installers may download files.", "حالت کم‌مصرف: فقط RPM و AppImage. نصب‌کننده‌های دیگر ممکن است فایل بارگیری کنند.")
            : root.tools.tr("Optional tools stay off your system until you choose them. Select a missing tool to find it in the catalog.", "ابزارهای اختیاری تنها با انتخاب شما نصب می‌شوند. برای جست‌وجو در فهرست، ابزار مورد نیاز را انتخاب کنید.")
    }
    Column {
        width: parent.width; spacing: 5
        Repeater {
            model: root.formats
            F.Tile {
                id: tile
                required property var modelData
                readonly property bool ready: root.tools.available(modelData.id)
                readonly property bool canFind: !ready && !!modelData.pkg && root.tools.fedora
                objectName: "format-" + modelData.id
                width: parent.width; height: Math.max(58, labels.implicitHeight + 16); corners: 10
                text: modelData.name; idle: F.Style.panel; highlight: F.Style.surface
                Accessible.description: modelData.detail + " · " + stateText.text
                onClicked: {
                    if (canFind) { root.tools.filter = modelData.pkg; root.tools.go("apps") }
                    else { path.forceActiveFocus(); root.tools.notice = modelData.detail }
                }
                F.Icon {
                    anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter }
                    symbol: tile.modelData.symbol; size: 21; color: F.Style.accent
                }
                Column {
                    id: labels
                    anchors { left: parent.left; leftMargin: 50; right: parent.right; rightMargin: 15; verticalCenter: parent.verticalCenter }
                    spacing: 4
                    Copy { width: parent.width - (parent.width > 310 ? stateText.implicitWidth + 14 : 0); text: tile.text; heading: true; size: 14 }
                    Copy { text: tile.modelData.detail; size: 12 }
                    Copy { visible: parent.width <= 310; text: stateText.text; size: 12; color: stateText.color }
                }
                F.Label {
                    id: stateText
                    visible: labels.width > 310
                    anchors { right: parent.right; rightMargin: 15; top: labels.top }
                    size: 12; color: tile.ready ? F.Style.accent : F.Style.muted
                    text: tile.ready ? root.tools.tr("Available", "آماده") : tile.canFind ? root.tools.tr("Find ", "یافتن ") + tile.modelData.pkg : root.tools.tr("Needs setup", "نیاز به راه‌اندازی")
                }
            }
        }
    }
}
