pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

FocusScope {
    id: root
    readonly property Tools tools: Tools {}
    readonly property bool compact: width < 736
    readonly property var editor: Window.window ? Window.window.activeFocusItem : null
    readonly property bool composing: !!editor && !!editor.preeditText
    readonly property int rail: compact ? 56 : 205
    LayoutMirroring.enabled: tools.fa
    LayoutMirroring.childrenInherit: true
    focus: true
    function focusPage() { nav.focusSection() }
    function focusNav() { if (!tools.locked) nav.activate() }
    Keys.onEscapePressed: event => {
        event.accepted = !root.composing && !event.isAutoRepeat
        if (event.accepted) root.tools.cancel()
    }
    Shortcut { sequence: "F6"; enabled: !root.composing; onActivated: root.focusNav() }
    Shortcut { sequence: "Ctrl+W"; enabled: !root.composing; onActivated: root.tools.cancel() }
    Shortcut {
        sequence: "Ctrl+O"; enabled: root.tools.software && !root.tools.locked && root.tools.ready && !root.composing
        onActivated: {
            root.tools.go("install")
            if (root.tools.portal) root.tools.start("choose", {installer: true})
            else root.focusPage()
        }
    }
    Shortcut {
        sequence: "Ctrl+F"; enabled: !root.composing && !root.tools.locked && root.tools.ready
        onActivated: {
            root.tools.go("apps")
            const page = loader.item as AppsPage
            if (page) page.focusSearch()
        }
    }
    // Long package reviews and expanded thumbnail lists include static text.
    // Let keyboard users read the whole list without tabbing to Confirm.
    function scrollReview(direction: int) {
        const limit = Math.max(0, pane.contentHeight - pane.height)
        pane.contentY = Math.max(0, Math.min(limit, pane.contentY + direction * pane.height * 0.8))
    }
    Shortcut { sequence: "PgDown"; enabled: !!root.tools.review && !root.tools.pending; onActivated: root.scrollReview(1) }
    Shortcut { sequence: "PgUp"; enabled: !!root.tools.review && !root.tools.pending; onActivated: root.scrollReview(-1) }
    Shortcut {
        sequence: "Ctrl+L"; enabled: !root.composing && !root.tools.locked && root.tools.writable
        onActivated: root.tools.save("language", root.tools.fa ? "en" : "fa")
    }
    Repeater {
        model: 6
        Item {
            id: shortcutItem
            required property int index
            Shortcut {
                sequence: "Ctrl+" + (shortcutItem.index + 1)
                enabled: !root.composing && !root.tools.locked
                onActivated: { root.tools.go(root.tools.pages[shortcutItem.index].id); root.focusNav() }
            }
        }
    }
    Rectangle { anchors.fill: parent; color: F.Style.bg }
    Rectangle {
        id: sidebar
        width: root.rail; height: root.height; color: F.Style.panel
        anchors.left: parent.left
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: F.Style.divider }
        Image {
            anchors { left: parent.left; leftMargin: root.compact ? 12 : 21; top: parent.top; topMargin: 21 }
            width: 32; height: 32; sourceSize: Qt.size(32, 32); source: F.Style.asset("brand/korsi.svg")
        }
        F.Label {
            visible: !root.compact; anchors { left: parent.left; leftMargin: 65; top: parent.top; topMargin: 17 }
            text: root.tools.tr("Korsi", "کرسی"); size: 17; weight: Font.Bold
        }
        F.Label {
            visible: !root.compact; anchors { left: parent.left; leftMargin: 65; top: parent.top; topMargin: 39 }
            text: root.tools.software ? root.tools.tr("Software", "نرم‌افزارها") : root.tools.tr("Essentials", "ابزارهای اصلی"); color: F.Style.muted; size: 12
        }
        F.PageList {
            id: nav
            Accessible.name: root.tools.software ? root.tools.tr("Software pages", "صفحه‌های نرم‌افزارهای کرسی") : root.tools.tr("Essentials pages", "صفحه‌های ابزارهای کرسی")
            anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 70; bottom: parent.bottom; bottomMargin: root.compact ? 12 : 94 }
            pages: root.tools.pages; pageId: root.tools.page; prefix: "nav-"; section: pane
            rightToLeft: root.tools.fa
            enabled: !root.tools.locked
            onSelected: name => root.tools.go(name)
        }
        Column {
            visible: !root.compact; width: parent.width - 36; spacing: 6
            anchors { left: parent.left; leftMargin: 18; bottom: parent.bottom; bottomMargin: 20 }
            Copy {
                text: root.tools.fedora ? root.tools.tr("Fedora 45  ·  x86-64", "فدورا ۴۵  ·  x86-64")
                    : root.tools.tr("Fedora 45 catalog", "فهرست فدورا ۴۵")
                color: F.Style.text; weight: Font.Medium; size: 12
            }
            Copy { text: root.tools.prefs.offline ? root.tools.tr("Low data · Cache only", "کم‌مصرف · فقط محلی") : root.tools.host(root.tools.prefs.mirror); size: 12 }
        }
    }
    Item {
        id: main
        anchors { left: sidebar.right; right: parent.right; top: parent.top; bottom: parent.bottom }
        readonly property int pad: root.width < 570 ? 14 : 26
        F.Label {
            id: heading
            anchors { left: parent.left; leftMargin: main.pad; right: language.left; rightMargin: 8; top: parent.top; topMargin: 3 }
            height: 65; size: root.width < 510 ? 20 : 25; weight: Font.DemiBold; text: root.tools.title
            horizontalAlignment: Text.AlignLeft
            Accessible.role: Accessible.Heading
        }
        F.Action {
            id: language
            objectName: "language"
            anchors { right: close.left; rightMargin: 8; verticalCenter: heading.verticalCenter }
            text: root.tools.tr("فارسی", "English"); height: 32
            hint: "Ctrl+L"; hintBelow: true; enabled: !root.tools.locked && root.tools.writable
            onClicked: root.tools.save("language", root.tools.fa ? "en" : "fa")
        }
        F.Action {
            id: close
            objectName: "close-hub"
            anchors { right: parent.right; rightMargin: main.pad; verticalCenter: heading.verticalCenter }
            symbol: "x"; flat: true; hintBelow: true
            hint: root.tools.pending === "choose" ? root.tools.tr("Cancel file selection", "لغو انتخاب فایل")
                : root.tools.canStop ? root.tools.tr("Cancel check", "لغو بررسی")
                : root.tools.review ? root.tools.tr("Cancel review", "لغو بازبینی")
                : root.tools.tr("Close", "بستن")
            enabled: !root.tools.pending || root.tools.pending === "choose" || (root.tools.canStop && !root.tools.stopping)
            onClicked: root.tools.cancel()
        }
        Rectangle {
            id: banner
            anchors { top: heading.bottom; left: parent.left; leftMargin: main.pad; right: parent.right; rightMargin: main.pad }
            height: visible ? Math.max(44, status.implicitHeight + 16) : 0; radius: 9
            visible: !!root.tools.message; color: F.Style.alpha(status.color, 0.1)
            Copy {
                id: status
                objectName: "tool-status"
                anchors { left: parent.left; leftMargin: 14; right: reload.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                text: root.tools.message; color: root.tools.error ? F.Style.danger : F.Style.accent
                Accessible.role: Accessible.AlertMessage
                onTextChanged: if (status.text) Accessible.announce(status.text)
            }
            F.Action {
                id: reload
                objectName: "reload"
                anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                width: visible ? 32 : 0; visible: !root.tools.ready && !root.tools.pending
                symbol: "rotate-ccw"; hint: root.tools.tr("Reload", "بازخوانی"); flat: true
                onClicked: root.tools.start("state")
            }
        }
        F.ScrollPane {
            id: pane
            objectName: "utility-scroll"
            anchors { left: parent.left; right: parent.right; top: banner.bottom; bottom: parent.bottom }
            inset: main.pad; bottomInset: 28
            enabled: !root.tools.pending
            Loader {
                id: loader
                width: pane.body.width
                focus: true
                sourceComponent: {
                    if (root.tools.review) return root.tools.fileReview ? fileSummary : summary
                    switch (root.tools.page) {
                    case "install": return install
                    case "library": return library
                    case "mirrors": return mirrors
                    case "network": return network
                    case "apps": return apps
                    case "updates": return updates
                    case "storage": return storage
                    default: return startup
                    }
                }
                onLoaded: {
                    pane.contentY = 0
                    if (root.tools.review) Qt.callLater(root.focusPage)
                }
            }
        }
    }
    Connections {
        target: root.tools
        // Enabling the controls after the first bridge reply can temporarily
        // move focus to a button at the end of the page. Start at its heading.
        function onReadyChanged() {
            if (root.tools.ready) Qt.callLater(() => { root.focusNav(); pane.contentY = 0 })
        }
        function onPendingChanged() {
            if (!root.tools.pending && !root.tools.review) Qt.callLater(root.focusNav)
        }
        function onReviewChanged() { if (!root.tools.review) Qt.callLater(root.focusNav) }
    }
    Component { id: startup; SetupPage { tools: root.tools } }
    Component { id: network; NetworkPage { tools: root.tools } }
    Component { id: mirrors; MirrorsPage { tools: root.tools } }
    Component { id: apps; AppsPage { tools: root.tools } }
    Component { id: updates; UpdatesPage { tools: root.tools } }
    Component { id: storage; StoragePage { tools: root.tools } }
    Component { id: summary; ReviewPage { tools: root.tools; onShowEstimate: result => pane.reveal(result) } }
    Component { id: install; InstallPage { tools: root.tools } }
    Component { id: library; LibraryPage { tools: root.tools } }
    Component { id: fileSummary; FileReview { tools: root.tools } }
    DropArea {
        id: drop
        objectName: "installer-drop"
        anchors.fill: parent
        enabled: root.tools.software && root.tools.ready && !root.tools.locked
        // The source keeps its file. Never agree to a move, including when
        // a modifier changes the proposed action during a drag.
        function offer(event, dropped = false) {
            if (enabled && event.hasUrls && (event.supportedActions & Qt.CopyAction)
                    && (!dropped || root.tools.acceptDrop(event.urls))) event.accept(Qt.CopyAction)
            else event.accepted = false
        }
        onEntered: event => offer(event)
        onPositionChanged: event => offer(event)
        onDropped: event => offer(event, true)
        Rectangle {
            anchors.fill: parent; anchors.margins: 6; radius: 14
            visible: drop.containsDrag; color: F.Style.alpha(F.Style.accent, 0.12)
            border.width: 3; border.color: F.Style.accent
        }
    }
}
