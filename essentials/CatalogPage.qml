pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "Apps.js" as Apps

Column {
    id: root
    required property Tools tools
    readonly property bool narrow: width < 480
    readonly property bool showPackages: !!tools.searchKey
    readonly property bool discover: !tools.searching && tools.collection === "picks"
    readonly property var hits: tools.hits
    readonly property int end: tools.packageOffset + (hits ? hits.rows.length : 0)
    readonly property int columns: width >= 645 ? 3 : width >= 435 ? 2 : 1
    readonly property int appCount: tools.packageOffset ? 0 : tools.picks.length
    readonly property bool exact: /^[A-Za-z0-9][A-Za-z0-9._+-]{0,127}$/.test(tools.filter.trim())
        && !tools.filter.trim().toLowerCase().endsWith(".rpm")
    readonly property string total: grouped(tools.catalog.total || 0)
    readonly property string category: {
        const row = Apps.categories.find(c => c[0] === tools.collection) || Apps.categories[0]
        return row[tools.fa ? 2 : 1]
    }
    spacing: 14

    function artworkPath(name: string): url {
        return F.Style.asset(name === "rust" ? "icons/apps/rust-logo-white-outline.svg" : "icons/papirus/" + name + ".svg")
    }
    function grouped(n: int): string {
        return tools.versionLabel(tools.num(n.toLocaleString(Qt.locale("en_US"), "f", 0)))
    }

    function focusSearch() {
        search.forceActiveFocus(Qt.ShortcutFocusReason)
        search.selectAll()
    }
    function focusResult(index) {
        const item = index < 0 ? search : index < apps.count ? apps.itemAt(index) : packages.itemAt(index - apps.count)
        if (item) item.forceActiveFocus(Qt.TabFocusReason)
        return !!item
    }
    function movePage(delta) {
        if (!hits || (delta < 0 ? !tools.packageOffset : end >= hits.count)) return
        tools.packageOffset += delta * 24
        search.forceActiveFocus(Qt.TabFocusReason)
    }
    function choose(id) {
        tools.browse(id)
        if (id === "all") search.forceActiveFocus(Qt.TabFocusReason)
    }
    readonly property bool paging: visible && !tools.locked && !search.composing && !!hits && hits.count > 24
    Shortcut { sequence: "PgDown"; enabled: root.paging; onActivated: root.movePage(1) }
    Shortcut { sequence: "PgUp"; enabled: root.paging; onActivated: root.movePage(-1) }
    Item {
        width: parent.width; height: 46
        Input {
            id: search
            objectName: "catalog-search"
            anchors.left: parent.left; anchors.right: refresh.left; anchors.rightMargin: refresh.visible ? 10 : 0
            placeholderText: root.narrow ? root.tools.tr("Search Fedora", "جست‌وجو در فدورا")
                : root.tools.tr("Search apps, languages and packages", "جست‌وجوی برنامه، زبان و بسته")
            clearText: root.tools.tr("Clear search", "پاک کردن جست‌وجو")
            text: root.tools.filter
            onTextEdited: root.tools.filter = text
            Accessible.description: activeFocus ? count.text : placeholderText
            Keys.onDownPressed: event => { event.accepted = !composing && root.focusResult(0) }
            onAccepted: if (!composing && !root.focusResult(0) && custom.visible) custom.forceActiveFocus(Qt.TabFocusReason)
        }
        F.Action {
            id: refresh
            objectName: "refresh-catalog"; anchors.right: parent.right
            width: visible ? (root.narrow ? 46 : implicitWidth) : 0; height: 46; corners: 10
            visible: root.tools.fedora && !root.tools.info.safe
            symbol: "rotate-ccw"; selected: true
            text: root.narrow ? "" : root.tools.prefs.offline ? root.tools.tr("Read cache", "خواندن حافظهٔ محلی") : root.tools.tr("Refresh", "تازه‌سازی")
            hint: root.tools.prefs.offline ? root.tools.tr("Index cached Fedora metadata", "ساخت فهرست از داده‌های محلی")
                : root.tools.tr("Refresh from Fedora mirrors", "تازه‌سازی از آینه‌های فدورا")
            hintBelow: true
            Accessible.description: context.text
            onClicked: root.tools.start("refresh")
        }
    }
    Copy {
        id: context
        size: 12
        text: {
            const t = root.tools
            if (!t.ready) return ""
            const index = root.total + t.tr(" packages", " بسته") + "  ·  " + (t.catalog.date ? t.versionLabel(t.num(t.catalog.date)) : t.tr("Fedora 45 release", "انتشار فدورا ۴۵"))
            return index + "  ·  " + (!t.fedora ? t.tr("Browse only outside Fedora 45", "خارج از فدورا ۴۵ فقط مرور کنید")
                : t.prefs.offline ? t.tr("Offline · Cached details only", "آفلاین · فقط اطلاعات محلی")
                : t.tr("Refresh and details may download a large index.", "تازه‌سازی و دریافت جزئیات ممکن است حجم زیادی مصرف کند."))
        }
    }
    Flow {
        width: parent.width; spacing: 5; visible: !root.tools.searching
        Repeater {
            model: Apps.categories
            F.Action {
                required property var modelData
                objectName: "category-" + modelData[0]
                text: modelData[root.tools.fa ? 2 : 1]; fontSize: 12; height: 32; corners: 16
                width: contentItem.implicitWidth + 21
                selected: root.tools.collection === modelData[0]
                Accessible.selected: selected
                onClicked: root.choose(modelData[0])
            }
        }
    }
    F.Tile {
        id: showcase
        objectName: "developer-collection"
        width: parent.width; height: root.narrow ? 116 : 139; corners: 16
        visible: root.discover
        text: root.tools.tr("Languages & tools", "زبان‌ها و ابزارها")
        Accessible.description: subtitle.text
        onClicked: { root.choose("code"); root.focusResult(0) }
        Keys.onReturnPressed: click()
        background: Rectangle {
            radius: 16
            border.color: F.Style.accent; border.width: showcase.visualFocus ? 2 : F.Style.contrast ? 1 : 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: F.Style.light ? "#e4dcff" : F.Style.contrast ? "#000000" : "#28214b" }
                GradientStop { position: 1; color: F.Style.light ? "#ccdfff" : F.Style.contrast ? "#000000" : "#293b66" }
            }
        }
        readonly property color ink: F.Style.light ? "#221942" : "#ffffff"
        Column {
            anchors { left: parent.left; leftMargin: root.narrow ? 16 : 24; verticalCenter: parent.verticalCenter }
            width: parent.width - (root.narrow ? 111 : 237); spacing: 6
            F.Label { text: showcase.text; size: root.narrow ? 17 : 24; color: showcase.ink; weight: Font.Bold; width: parent.width; horizontalAlignment: Text.AlignLeft }
            Copy { id: subtitle; text: root.tools.tr("Python, Rust, Go and more", "پایتون، راست، گو و بیشتر"); color: showcase.ink; size: root.narrow ? 12 : 14 }
            Row {
                anchors.left: parent.left; spacing: 7; topPadding: 5
                F.Label { text: root.tools.tr("Explore development", "ابزارهای برنامه‌نویسی"); size: 13; color: F.Style.light ? "#493198" : "#d2caff"; weight: Font.DemiBold }
                F.Icon { symbol: root.tools.fa ? "arrow-left" : "arrow-right"; size: 16; color: showcase.ink }
            }
        }
        Item {
            anchors { right: parent.right; rightMargin: root.narrow ? 13 : 32; verticalCenter: parent.verticalCenter }
            width: root.narrow ? 76 : 181; height: parent.height
            Repeater {
                model: ["python", "rust"]
                Rectangle {
                    required property string modelData
                    required property int index
                    width: root.narrow ? 52 : 85; height: width; radius: width / 4
                    rotation: (index ? 11 : -10) * (showcase.hovered ? 0.5 : 1)
                    Behavior on rotation { NumberAnimation { duration: F.Style.fast } }
                    x: index ? parent.width - width : 0
                    y: (parent.height - height) / 2 + (index ? 1 : -1) * (root.narrow ? 15 : 9)
                    color: F.Style.light ? "#f9fbff" : "#232843"
                    border.width: 1; border.color: F.Style.alpha(showcase.ink, 0.22)
                    Image {
                        anchors.centerIn: parent; sourceSize: Qt.size(96, 96)
                        width: parent.width * 0.76; height: width; smooth: true
                        source: root.artworkPath(parent.modelData)
                    }
                }
            }
        }
    }
    Copy {
        id: count
        objectName: "catalog-count"; heading: true; size: 16
        text: {
            const t = root.tools
            if (!root.showPackages) return root.discover ? t.tr("Everyday picks", "انتخاب‌های روزمره") : root.category
            if (!root.hits) return t.tr("Searching locally…", "جست‌وجوی محلی…")
            if (root.hits.error) return t.tr("Package index unavailable", "فهرست بسته‌ها در دسترس نیست")
            const n = root.hits.count + t.picks.length
            if (!n) return t.tr("No local matches", "نتیجه‌ای در فهرست محلی نیست")
            return (t.searching ? t.tr("Search results", "نتیجهٔ جست‌وجو") : root.category) + "  ·  " + root.grouped(n)
        }
        onTextChanged: if (search.activeFocus && !search.composing) announceResults.restart()
        Timer {
            id: announceResults; interval: 220
            onTriggered: if (search.activeFocus && !search.composing && root.hits) count.Accessible.announce(count.text)
        }
    }
    Grid {
        id: grid
        width: parent.width; columns: root.columns; spacing: 10
        visible: apps.count > 0
        Repeater {
            id: apps
            model: root.appCount ? root.tools.picks : []
            F.Tile {
                id: tile
                required property var modelData
                required property int index
                readonly property string artwork: modelData.icon
                objectName: "app-" + modelData.id
                width: Math.floor((grid.width - (root.columns - 1) * grid.spacing) / root.columns)
                height: Math.max(root.columns === 1 ? 75 : 90, labels.implicitHeight + 16); corners: 13
                idle: F.Style.panel; highlight: F.Style.surface; text: modelData.name
                Accessible.description: [description.text, modelData.id, root.tools.fedora ? root.tools.tr("Get package details", "دریافت جزئیات بسته") : root.tools.tr("Preview only", "فقط پیش‌نمایش")].join(" · ")
                onClicked: root.tools.reviewPackage(modelData.id)
                Keys.onReturnPressed: click()
                Keys.onEnterPressed: click()
                Keys.onLeftPressed: root.focusResult(index + (root.tools.fa ? 1 : -1))
                Keys.onRightPressed: root.focusResult(index + (root.tools.fa ? -1 : 1))
                Keys.onUpPressed: root.focusResult(index - root.columns)
                Keys.onDownPressed: root.focusResult(Math.min(index + root.columns, apps.count))
                Item {
                    anchors { left: parent.left; leftMargin: 13; verticalCenter: parent.verticalCenter }
                    width: 45; height: width
                    Image {
                        anchors.fill: parent; sourceSize: Qt.size(64, 64)
                        source: tile.artwork.startsWith("#") || tile.artwork.startsWith("@") ? "" : root.artworkPath(tile.artwork)
                    }
                    Rectangle {
                        visible: tile.artwork.startsWith("#") || tile.artwork.startsWith("@")
                        anchors.fill: parent; radius: 13; color: F.Style.selection
                        F.Icon { anchors.centerIn: parent; symbol: tile.artwork.startsWith("#") ? tile.artwork.slice(1) : ""; color: F.Style.accent; size: 23 }
                        F.Label { anchors.centerIn: parent; text: tile.artwork.startsWith("@") ? tile.artwork.slice(1) : ""; size: 16; weight: Font.Bold; color: F.Style.accent }
                    }
                }
                Column {
                    id: labels
                    anchors { left: parent.left; leftMargin: 68; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 4
                    Copy { heading: true; size: 14; text: tile.text }
                    Copy { id: description; size: 12; text: root.tools.fa ? tile.modelData.fa : tile.modelData.en }
                }
            }
        }
    }
    F.Action {
        id: custom
        objectName: "custom-package"; anchors.left: parent.left
        visible: root.exact && root.tools.fedora && !root.tools.packageOffset
            && !root.tools.picks.some(app => app.id === root.tools.filter.trim() || app.name.toLowerCase() === root.tools.filter.trim().toLowerCase())
            && !!root.hits && !root.hits.rows.some(pkg => pkg.id === root.tools.filter.trim())
        enabled: root.tools.ready; text: root.tools.tr("Check exact package name", "بررسی نام دقیق بسته")
        symbol: "search"; onClicked: root.tools.reviewPackage(root.tools.filter.trim())
    }
    component Pager: Item {
        width: parent.width; height: 34; visible: !!root.hits && root.hits.count > 24
        F.Label {
            anchors { left: parent.left; right: prev.left; verticalCenter: parent.verticalCenter }
            size: 13; color: F.Style.accent; horizontalAlignment: Text.AlignLeft
            text: root.tools.tr("Packages  ", "بسته‌ها  ") + root.tools.versionLabel(root.tools.num(root.tools.packageOffset + 1) + "–" + root.tools.num(root.end))
                + root.tools.tr(" of ", " از ") + root.grouped(root.hits ? root.hits.count : 0)
        }
        F.Action {
            id: prev; anchors { right: next.left; rightMargin: 6 }
            enabled: root.tools.packageOffset > 0; symbol: root.tools.fa ? "arrow-right" : "arrow-left"
            hint: root.tools.tr("Previous page", "صفحهٔ قبلی"); onClicked: root.movePage(-1)
        }
        F.Action {
            id: next; anchors.right: parent.right; objectName: "next-packages"
            enabled: !!root.hits && root.end < root.hits.count; symbol: root.tools.fa ? "arrow-left" : "arrow-right"
            hint: root.tools.tr("Next page", "صفحهٔ بعدی"); onClicked: root.movePage(1)
        }
    }
    Pager {}
    Column {
        width: parent.width; spacing: 6; visible: packages.count > 0
        Repeater {
            id: packages
            model: root.hits ? root.hits.rows : []
            Option {
                required property var modelData
                required property int index
                objectName: "package-" + modelData.id; rtl: root.tools.fa
                text: modelData.id; symbol: "layers"
                detail: modelData.summary || ""
                badge: modelData.version ? root.tools.versionLabel([modelData.version, modelData.arch, modelData.repo, root.tools.bytes(modelData.bytes)].join("   ·   ")) : ""
                Keys.onUpPressed: root.focusResult(apps.count + index - 1)
                Keys.onDownPressed: root.focusResult(apps.count + index + 1)
                onClicked: root.tools.reviewPackage(modelData.id)
            }
        }
    }
    Pager {}
}
