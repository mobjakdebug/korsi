pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

Column {
    id: root
    required property Tools tools
    spacing: 15
    function focusSearch() {
        tools.localMode = false
        browser.focusSearch()
    }
    F.Choice {
        visible: !root.tools.software
        anchors.left: parent.left
        objectName: "app-mode"
        options: [{id: "catalog", name: root.tools.tr("Catalog", "فهرست")}, {id: "local", name: root.tools.tr("Local RPM", "بستهٔ محلی")}]
        label: root.tools.tr("Package source", "منبع بسته"); cellWidth: 115
        value: root.tools.localMode ? "local" : "catalog"
        onPicked: choice => {
            root.tools.localMode = choice === "local"
            root.tools.notice = ""
            if (root.tools.ready) root.tools.error = ""
            if (root.tools.localMode) path.forceActiveFocus()
            else browser.focusSearch()
        }
    }
    CatalogPage {
        id: browser; tools: root.tools; width: parent.width; visible: !root.tools.localMode
    }
    Card {
        visible: root.tools.localMode
        F.Action {
            anchors.left: parent.left; visible: !root.tools.software
            text: root.tools.tr("Open Korsi Software", "باز کردن نرم‌افزارهای کرسی"); symbol: "app-window"
            onClicked: root.tools.openSoftware()
        }
        Copy { text: root.tools.tr("For AppImage, DEB, EXE, MSI and Flatpak files.", "برای فایل‌های AppImage، DEB، EXE، MSI و فلت‌پک.") }
        Copy { heading: true; text: root.tools.tr("Check a signed RPM", "بررسی بستهٔ امضاشده") }
        Copy { text: root.tools.tr("Use a trusted x86-64 or noarch binary RPM up to 1 GiB. Dependencies must already be installed. A private copy needs temporary disk space.", "یک بستهٔ باینری مورد اعتماد x86-64 یا noarch تا ۱ گیبی‌بایت انتخاب کنید. پیش‌نیازها باید نصب باشند. رونوشت خصوصی به فضای موقت نیاز دارد.") }
        Input {
            id: path
            objectName: "rpm-path"; symbol: "file-text"; maximumLength: 4096
            text: root.tools.localPath; onTextEdited: root.tools.localPath = text
            placeholderText: root.tools.tr("Full path to a .rpm file", "مسیر کامل فایل ‎.rpm")
            clearText: root.tools.tr("Clear path", "پاک کردن مسیر")
            onAccepted: if (!composing && check.enabled) check.forceActiveFocus(Qt.TabFocusReason)
        }
        Flow {
            width: parent.width; spacing: 8
            F.Action {
                objectName: "browse-rpm"; visible: root.tools.portal && !root.tools.info.safe; enabled: root.tools.ready
                text: root.tools.tr("Browse…", "انتخاب فایل…"); onClicked: root.tools.start("choose")
            }
            F.Action {
                id: check
                objectName: "check-rpm"; primary: true; symbol: "lock-keyhole"
                enabled: root.tools.ready && root.tools.fedora && !!root.tools.localPath
                text: root.tools.tr("Verify RPM", "بررسی امضا")
                onClicked: root.tools.start("local", {path: root.tools.localPath})
            }
        }
        Copy { text: root.tools.tr("Korsi checks the system RPM trust store. It never imports a signing key for you.", "کرسی امضا را با کلیدهای مورد اعتماد سیستم بررسی می‌کند و کلیدی وارد نمی‌کند.") }
    }
}
