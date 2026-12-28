pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "Apps.js" as Apps

Column {
    id: root
    required property Tools tools
    readonly property var matches: Apps.matches(tools.filter)
    readonly property bool exact: /^[A-Za-z0-9][A-Za-z0-9._+-]{0,127}$/.test(tools.filter.trim())
        && !tools.filter.trim().toLowerCase().endsWith(".rpm")
    spacing: 15
    function focusSearch() {
        tools.localMode = false
        search.forceActiveFocus(Qt.ShortcutFocusReason)
        search.selectAll()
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
            else search.forceActiveFocus()
        }
    }
    Copy {
        visible: !root.tools.fedora && root.tools.ready
        text: root.tools.tr("Offline catalog preview. Package checks and installation need Fedora 45 x86-64 with DNF5.", "پیش‌نمایش فهرست آفلاین. بررسی و نصب بسته به فدورا ۴۵ برای x86-64 و DNF5 نیاز دارد.")
    }
    Column {
        width: parent.width; visible: !root.tools.localMode; spacing: 13
        Input {
            id: search
            objectName: "catalog-search"
            placeholderText: root.tools.tr(width < 410 ? "Search apps or packages" : "Search apps or enter a Fedora package name", "جست‌وجو یا نام بستهٔ فدورا")
            clearText: root.tools.tr("Clear search", "پاک کردن جست‌وجو")
            text: root.tools.filter
            onTextEdited: root.tools.filter = text
            // Qt can initially use the placeholder even when a description
            // was supplied. Publish the live count when the field gains focus.
            Accessible.description: activeFocus ? count.text : placeholderText
            Keys.onDownPressed: event => {
                event.accepted = !composing && !!results.count
                if (event.accepted) results.itemAt(0).forceActiveFocus(Qt.TabFocusReason)
            }
            onAccepted: {
                if (composing) return
                if (results.count) results.itemAt(0).forceActiveFocus(Qt.TabFocusReason)
                else if (custom.visible && custom.enabled) custom.forceActiveFocus(Qt.TabFocusReason)
            }
        }
        Copy {
            visible: root.tools.fedora
            text: root.tools.prefs.offline ? root.tools.tr("Package details use the local cache. Turn off low-data mode to install online.", "جزئیات بسته از حافظهٔ محلی خوانده می‌شود. برای نصب اینترنتی حالت کم‌مصرف را خاموش کنید.")
                : root.tools.tr("Search works offline. Selecting a package asks DNF5 for details and may download a large repository index. You’ll confirm any system change separately.", "جست‌وجو آفلاین است. انتخاب بسته برای دریافت جزئیات ممکن است فهرست بزرگی از مخزن را بارگیری کند. تغییرات سیستم تأیید جداگانه می‌خواهند.")
        }
        F.Action {
            id: custom
            anchors.left: parent.left
            objectName: "custom-package"
            visible: root.exact && !root.matches.some(app => app.id === root.tools.filter.trim()) && root.tools.fedora
            enabled: root.tools.ready; text: root.tools.tr("Check exact package name", "بررسی نام دقیق بسته")
            symbol: "search"; onClicked: root.tools.start("details", {name: root.tools.filter.trim()})
        }
        Copy {
            id: count
            objectName: "catalog-count"
            text: root.matches.length ? root.tools.tr("Offline catalog · ", "فهرست آفلاین · ") + root.tools.num(root.matches.length)
                : root.tools.tr("No matches in the offline catalog.", "برنامه‌ای در فهرست آفلاین پیدا نشد.")
            weight: Font.Medium
            onTextChanged: if (search.activeFocus && !search.composing) announceResults.restart()
            Timer {
                id: announceResults; interval: 200
                onTriggered: if (search.activeFocus && !search.composing) count.Accessible.announce(count.text)
            }
        }
        Column {
            width: parent.width; spacing: 6
            Repeater {
                id: results
                model: root.matches
                Option {
                    required property var modelData
                    required property int index
                    objectName: "app-" + modelData.id; rtl: root.tools.fa
                    symbol: modelData.icon; text: modelData.name
                    detail: (root.tools.fa ? modelData.fa : modelData.en) + "  ·  " + modelData.id
                    Accessible.description: detail + " · " + (root.tools.fedora ? root.tools.tr("Get package details", "دریافت جزئیات بسته") : root.tools.tr("Preview only", "فقط پیش‌نمایش"))
                    Keys.onUpPressed: {
                        if (index) results.itemAt(index - 1).forceActiveFocus(Qt.TabFocusReason)
                        else search.forceActiveFocus()
                    }
                    Keys.onDownPressed: if (index + 1 < results.count) results.itemAt(index + 1).forceActiveFocus(Qt.TabFocusReason)
                    onClicked: {
                        if (root.tools.fedora) root.tools.start("details", {name: modelData.id})
                        else root.tools.notice = modelData.name + "  ·  " + root.tools.tr("Fedora package: ", "بستهٔ فدورا: ") + modelData.id
                    }
                }
            }
        }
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
