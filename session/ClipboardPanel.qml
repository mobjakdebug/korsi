pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import "../forma" as F
import "../shell/models"
import "../shell/models/Characters.js" as Characters

Item {
    id: root
    objectName: "clipboard-panel"
    implicitWidth: 496; implicitHeight: 568
    property bool persian: /persian|farsi|فارسی/i.test(Live.language)
    LayoutMirroring.enabled: persian
    LayoutMirroring.childrenInherit: true
    function tr(en, fa) { return persian ? fa : en }
    property string tab: "history"
    property int selected: 0
    property var previousIds: []
    property string previousTab: ""
    property string previousQuery: ""
    property bool confirming: false
    readonly property bool picker: tab === "emoji" || tab === "symbols"
    readonly property bool compact: width < 424
    readonly property bool invite: !picker && Clips.ready && !Clips.recording && !Clips.rows.length
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var results: {
        const terms = query.split(/\s+/)
        if (picker) {
            const set = tab === "emoji" ? Characters.emoji : Characters.symbols
            return set.map((a, i) => ({index: i, name: tr(a[1], a[2]), value: a[0], words: a.join(" ").toLowerCase()}))
                .filter(item => terms.every(t => item.words.includes(t)))
        }
        return Clips.rows.filter(item => {
            if (tab === "pins" && !item.pinned) return false
            const words = (item.width > 0 ? "image picture photo تصویر عکس " + item.width + "×" + item.height
                : "text متن " + item.preview.toLowerCase()) + (item.pinned ? " pinned سنجاق" : "")
            return terms.every(t => words.includes(t))
        })
    }
    readonly property var current: results[selected] || null
    readonly property string title: current ? current.name || describe(current) : tr("No matches", "نتیجه‌ای نیست")
    function describe(item) {
        if (item.width > 0) return tr("Image", "تصویر") + "  ·  " + item.width + " × " + item.height
        return item.preview || tr("Whitespace", "فاصله")
    }
    function detail(item) {
        const bytes = item.bytes
        const size = bytes >= 1048576 ? (bytes / 1048576).toFixed(1) + " MiB" : Math.ceil(bytes / 1024) + " KiB"
        const kind = item.width > 0 ? "PNG  ·  " + size : tr("Text", "متن")
        const stamp = new Date(item.time)
        const time = Qt.formatDateTime(stamp, stamp.toDateString() === Session.now.toDateString() ? "HH:mm" : "yyyy-MM-dd")
        return kind + "   ·   " + time + (item.pinned ? tr("   ·   Saved", "   ·   ذخیره‌شده") : "")
    }
    function focusSearch() {
        if (invite) enableHistory.forceActiveFocus()
        else if (search.visible) search.forceActiveFocus()
        else closeButton.forceActiveFocus()
    }
    function changeTab(name) {
        if (confirming || search.composing) return
        tab = name
        search.clear()
        focusSearch()
    }
    function move(step) {
        if (!results.length || search.composing) return
        selected = Math.max(0, Math.min(results.length - 1, selected + step))
        if (picker) grid.positionViewAtIndex(selected, GridView.Contain)
        else list.positionViewAtIndex(selected, ListView.Contain)
    }
    function choose(item) {
        if (item && !confirming && !search.composing) Clips.request(picker ? "insert" : "copy", item.id || 0, item.value || "")
    }
    function edit(action, item) {
        if (item && !picker && !confirming && !search.composing) Clips.request(action, item.id)
    }
    function clear(action) {
        confirming = false
        if (action) { search.clear(); Clips.request(action) }
        focusSearch()
    }
    onResultsChanged: {
        // Keep the user's selection if a new copy arrives or a pin changes.
        const id = previousTab === tab && previousQuery === query ? previousIds[selected] : 0
        previousIds = picker ? [] : results.map(item => item.id)
        previousTab = tab
        previousQuery = query
        selected = id ? Math.max(0, previousIds.indexOf(id)) : 0
        if (grid && list) {
            if (selected) Qt.callLater(() => root.move(0))
            else { list.positionViewAtBeginning(); grid.positionViewAtBeginning() }
        }
    }
    Connections {
        target: Clips
        function onReadyChanged() { if (Clips.ready) Qt.callLater(root.focusSearch) }
    }
    onInviteChanged: Qt.callLater(focusSearch)
    Component.onCompleted: focusSearch()
    Keys.onEscapePressed: event => {
        event.accepted = root.confirming
        if (event.accepted) root.clear("")
    }
    Shortcut { sequence: "Ctrl+1"; onActivated: root.changeTab("history") }
    Shortcut { sequence: "Ctrl+2"; onActivated: root.changeTab("pins") }
    Shortcut { sequence: "Ctrl+3"; onActivated: root.changeTab("emoji") }
    Shortcut { sequence: "Ctrl+4"; onActivated: root.changeTab("symbols") }
    Shortcut { sequence: "Ctrl+L"; enabled: !search.composing; onActivated: root.persian = !root.persian }
    Shortcut { sequence: "Ctrl+F"; enabled: search.visible && !search.composing; onActivated: { search.forceActiveFocus(); search.selectAll() } }
    Shortcut { sequence: "Ctrl+P"; autoRepeat: false; onActivated: root.edit("pin", root.current) }
    Shortcut { sequence: "Ctrl+Delete"; autoRepeat: false; onActivated: root.edit("delete", root.current) }
    Shortcut {
        sequence: "Ctrl+H"; autoRepeat: false
        enabled: !root.confirming && !root.picker && !root.invite && !search.composing && Clips.ready
        onActivated: Clips.request(Clips.recording ? "pause" : "enable")
    }

    Rectangle {
        anchors { left: parent.left; leftMargin: 18; top: parent.top; topMargin: 16 }
        width: 34; height: 34; radius: 11; color: F.Style.selection
        F.Icon { anchors.centerIn: parent; symbol: "copy"; color: F.Style.accent; size: 19 }
    }
    F.Label {
        anchors { left: parent.left; leftMargin: 63; top: parent.top; topMargin: 16 }
        height: 34; size: 20; weight: Font.DemiBold; text: root.tr("Clipboard", "کلیپ‌بورد")
    }
    Row {
        anchors { right: parent.right; rightMargin: 16; top: parent.top; topMargin: 16 }
        spacing: 6
        F.Action {
            text: root.tr("فارسی", "EN"); hint: "English / فارسی · Ctrl+L"; flat: true; height: 32
            onClicked: { root.persian = !root.persian; root.focusSearch() }
        }
        F.Action { id: closeButton; symbol: "x"; flat: true; hint: root.tr("Close", "بستن"); onClicked: Live.dismiss() }
    }
    F.Choice {
        id: tabs
        objectName: "clip-tab"
        anchors { left: parent.left; right: parent.right; margins: 18 }
        y: 64; height: 38; enabled: !root.confirming
        label: root.tr("Clipboard", "کلیپ‌بورد")
        options: [
            {id: "history", name: root.tr("History", "تاریخچه"), symbol: root.compact ? "" : "history", hint: "Ctrl+1"},
            {id: "pins", name: root.tr("Pinned", "سنجاق‌ها"), symbol: root.compact ? "" : "pin", hint: "Ctrl+2"},
            {id: "emoji", name: root.tr("Emoji", "ایموجی"), hint: "Ctrl+3"},
            {id: "symbols", name: root.tr("Symbols", "نمادها"), hint: "Ctrl+4"}
        ]
        value: root.tab
        onPicked: value => root.changeTab(value)
    }
    F.SearchField {
        id: search
        objectName: "clip-search"
        anchors.topMargin: 114; height: 40
        visible: !root.confirming && (root.picker || (Clips.ready && !root.invite))
        placeholderText: root.tab === "emoji" ? root.tr("Search emoji…", "جستجوی ایموجی…")
            : root.tab === "symbols" ? root.tr("Search symbols…", "جستجوی نمادها…")
            : root.tr("Search text or type “image”…", "جستجوی متن یا «تصویر»…")
        Accessible.name: placeholderText
        announceResults: !Live.asleep && visible
        selectionDescription: root.title + (root.current ? ", " + (root.selected + 1) + " / " + root.results.length : "")
        Keys.onPressed: event => {
            if (composing || event.modifiers !== Qt.NoModifier) return
            // While editing a filter, leave left/right for the caret and
            // let up/down reach every result, including a single short row.
            const step = root.picker && !text ? grid.columns : 1
            if (event.key === Qt.Key_Down) root.move(step)
            else if (event.key === Qt.Key_Up) root.move(-step)
            else if (event.key === Qt.Key_Right && root.picker && !text) root.move(root.persian ? -1 : 1)
            else if (event.key === Qt.Key_Left && root.picker && !text) root.move(root.persian ? 1 : -1)
            else if (event.key === Qt.Key_PageDown || event.key === Qt.Key_PageUp)
                root.move((event.key === Qt.Key_PageDown ? 1 : -1) * step * Math.max(1, Math.floor(area.height / (root.picker ? grid.cellHeight : 68))))
            else return
            event.accepted = true
        }
        onAccepted: root.choose(root.current)
    }
    Item {
        id: area
        anchors { left: parent.left; right: parent.right; margins: 16; top: parent.top; topMargin: search.visible ? 166 : 110
                  bottom: footer.top; bottomMargin: 10 }
        ListView {
            id: list
            objectName: "clip-list"
            visible: !root.picker && !root.confirming; anchors.fill: parent; clip: true; spacing: 5
            model: visible ? root.results.length : 0
            boundsBehavior: Flickable.StopAtBounds
            F.ListHover { view: list; enabled: !search.composing; onMoved: index => root.selected = index }
            delegate: F.Tile {
                id: row
                required property int index
                readonly property var entry: list.visible && root.results[index] && root.results[index].id ? root.results[index] : null
                readonly property bool picture: !!entry && entry.width > 0
                objectName: "clip-row-" + index
                width: list.width - 6; height: 63; corners: 10
                active: root.selected === index; idle: F.Style.surface
                text: entry ? root.describe(entry) : ""
                Accessible.role: Accessible.ListItem
                Accessible.selected: active
                Accessible.onPressAction: if (visible && enabled) click()
                onClicked: root.choose(entry)
                onVisualFocusChanged: if (visualFocus) { root.selected = index; root.move(0) }
                Rectangle {
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    width: 48; height: 43; color: F.Style.alpha(F.Style.text, 0.055); radius: 8
                    F.Icon { visible: !row.picture; anchors.centerIn: parent; symbol: "file-text"; size: 21; color: F.Style.accent }
                    Image {
                        objectName: "clip-thumbnail-" + row.index
                        anchors.fill: parent; anchors.margins: 2; fillMode: Image.PreserveAspectFit
                        cache: false; source: row.picture ? row.entry.preview : ""
                    }
                }
                Column {
                    anchors { left: parent.left; leftMargin: 70; right: parent.right; rightMargin: 86; verticalCenter: parent.verticalCenter }
                    spacing: 4
                    F.Label { width: parent.width; text: row.text; weight: Font.Medium }
                    F.Label { width: parent.width; size: 12; color: F.Style.muted; text: row.entry ? root.detail(row.entry) : "" }
                }
                Row {
                    anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 3
                    F.Action {
                        objectName: "clip-pin-" + row.index
                        flat: true; selected: !!row.entry && row.entry.pinned
                        symbol: selected && hovered ? "pin-off" : "pin"
                        ink: selected ? F.Style.accent : F.Style.muted
                        hint: (selected ? root.tr("Unpin", "برداشتن سنجاق") : root.tr("Pin · save on disk", "سنجاق و ذخیره روی دیسک")) + " · Ctrl+P"
                        onClicked: root.edit("pin", row.entry)
                    }
                    F.Action {
                        flat: true; symbol: "trash-2"; ink: hovered ? F.Style.danger : F.Style.muted
                        hint: root.tr("Delete", "حذف") + " · Ctrl+Delete"; onClicked: root.edit("delete", row.entry)
                    }
                }
            }
            Controls.ScrollBar.vertical: Controls.ScrollBar { width: 5 }
        }
        GridView {
            id: grid
            readonly property int columns: Math.max(1, Math.floor(width / 54))
            anchors.fill: parent; anchors.rightMargin: 6; clip: true; visible: root.picker
            cellWidth: Math.floor(width / columns); cellHeight: 54
            boundsBehavior: Flickable.StopAtBounds
            model: visible ? root.results.length : 0
            delegate: F.Tile {
                id: tile
                required property int index
                readonly property var entry: grid.visible && root.results[index] && root.results[index].value ? root.results[index] : null
                objectName: "clip-char-" + index
                width: grid.cellWidth - 3; height: grid.cellHeight - 3; corners: 10
                text: entry ? entry.name : ""; hint: text; active: root.selected === index
                onClicked: root.choose(entry)
                onVisualFocusChanged: if (visualFocus) { root.selected = index; root.move(0) }
                Item {
                    visible: root.tab === "emoji" && !!tile.entry
                    anchors.centerIn: parent; width: 32; height: 32; clip: true
                    // A single shared texture keeps the picker independent of system emoji fonts.
                    Image {
                        readonly property int cell: tile.entry ? tile.entry.index : 0
                        source: parent.visible ? F.Style.asset("emoji/twemoji.webp") : ""
                        x: -(cell % 16) * 32; y: -Math.floor(cell / 16) * 32
                        width: 512; height: 256
                    }
                }
                F.Label {
                    anchors.centerIn: parent; visible: root.tab === "symbols"
                    text: !visible || !tile.entry ? "" : tile.entry.index ? tile.entry.value : "ZWNJ"
                    size: text === "ZWNJ" ? 12 : 23
                }
            }
            Controls.ScrollBar.vertical: Controls.ScrollBar { width: 5 }
        }
        Column {
            anchors.centerIn: parent; width: Math.min(parent.width - 16, 340); spacing: 12
            visible: !root.confirming && !root.results.length
            F.Icon {
                visible: area.height > 214; anchors.horizontalCenter: parent.horizontalCenter
                symbol: root.query ? "search" : root.tab === "pins" ? "pin" : "history"; size: 34; color: F.Style.accent
            }
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; size: 17; weight: Font.DemiBold
                text: root.query ? root.tr("No matches", "نتیجه‌ای نیست")
                    : !Clips.available ? root.tr("History unavailable", "تاریخچه در دسترس نیست")
                    : !Clips.ready ? root.tr("Opening clipboard…", "در حال باز کردن…")
                    : root.invite ? root.tr("Remember what you copy", "آنچه کپی می‌کنید نگه دارید")
                    : root.tab === "pins" ? root.tr("No pins yet", "هنوز چیزی سنجاق نشده")
                    : root.tr("Ready for your first copy", "آمادهٔ اولین کپی")
            }
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; size: 13; color: F.Style.muted
                wrapMode: Text.Wrap; lineHeight: 1.2; visible: !root.query
                text: !Clips.available ? (Live.safe ? root.tr("Safe mode skips history and pins.", "در حالت امن تاریخچه و سنجاق‌ها غیرفعال‌اند.")
                    : root.tr("Check ./korsi doctor and the private clipboard folder. Emoji and symbols are still available.", "پوشهٔ کلیپ‌بورد و فرمان ‎./korsi doctor‎ را بررسی کنید. ایموجی و نمادها در دسترس‌اند."))
                    : !Clips.ready ? ""
                    : root.invite ? root.tr("Keep up to 32 copies in memory. Only pins are saved on disk, without encryption. Pause before copying secrets.", "تا ۳۲ مورد در حافظه می‌ماند. فقط سنجاق‌ها بدون رمزگذاری روی دیسک ذخیره می‌شوند. پیش از کپی اطلاعات حساس مکث کنید.")
                    : root.tab === "pins" ? root.tr("Pin a copy with Ctrl+P to keep it across restarts.", "برای نگه‌داشتن یک مورد پس از راه‌اندازی دوباره، آن را با ‎Ctrl+P‎ سنجاق کنید.")
                    : root.tr("Copy text or an image in an app, then come back with Super+V.", "متن یا تصویری را کپی کنید و با ‎Super+V‎ برگردید.")
            }
            F.Action {
                id: enableHistory
                objectName: "clip-enable"
                visible: root.invite; primary: true; anchors.horizontalCenter: parent.horizontalCenter
                text: root.tr("Turn on history", "فعال کردن تاریخچه")
                onClicked: Clips.request("enable")
                Keys.onReturnPressed: if (visible) click()
            }
        }
        Column {
            visible: root.confirming; anchors.centerIn: parent; spacing: 18; width: parent.width
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; size: 17; weight: Font.DemiBold
                text: root.tr("Clear clipboard history?", "تاریخچهٔ کلیپ‌بورد پاک شود؟")
            }
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignHCenter; color: F.Style.muted; wrapMode: Text.Wrap
                text: root.tr("Your current clipboard stays available for pasting.", "مورد فعلی کلیپ‌بورد برای چسباندن باقی می‌ماند.")
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter; spacing: 6
                F.Action { id: cancel; text: root.tr("Cancel", "لغو"); onClicked: root.clear("") }
                F.Action { text: root.tr("Keep pins", "حفظ سنجاق‌ها"); onClicked: root.clear("recent") }
                F.Action { objectName: "clip-clear-all"; destructive: true; text: root.tr("Clear all", "پاک کردن همه"); onClicked: root.clear("clear") }
            }
        }
    }
    Item {
        id: footer
        anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
        height: 55
        Rectangle { height: 1; width: parent.width; color: F.Style.divider }
        Row {
            id: actions
            visible: !root.picker && !root.confirming && !root.invite && Clips.ready
            anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 4
            F.Action {
                objectName: "clip-pause"; flat: true; selected: !Clips.recording
                text: Clips.recording ? root.tr("Pause", "مکث") : root.tr("Resume", "ادامه")
                hint: "Ctrl+H"; onClicked: Clips.request(Clips.recording ? "pause" : "enable")
            }
            F.Action {
                objectName: "clip-clear"; flat: true; enabled: Clips.rows.length > 0
                text: root.tr("Clear…", "پاک کردن…"); onClicked: { root.confirming = true; cancel.forceActiveFocus() }
            }
        }
        F.Label {
            anchors { left: parent.left; leftMargin: 20; right: parent.right; rightMargin: 190; verticalCenter: parent.verticalCenter }
            visible: root.picker && !Clips.error; text: root.title; size: 13; weight: Font.Medium
        }
        F.Label {
            anchors { right: parent.right; rightMargin: 20; left: parent.left; leftMargin: actions.visible ? actions.width + 20 : 20; verticalCenter: parent.verticalCenter }
            horizontalAlignment: Text.AlignRight; size: 12; color: Clips.error ? F.Style.danger : F.Style.muted
            text: Clips.error === "limit" ? root.tr("Pin limit: 8 items / 12 MiB", "حداکثر ۸ سنجاق و ۱۲ مگابایت")
                : Clips.error === "temporaryPause" ? root.tr("Paused only until restart", "مکث فقط تا راه‌اندازی دوباره")
                : Clips.error ? root.tr("Couldn’t change history", "تغییر تاریخچه ممکن نشد")
                : root.confirming ? "Esc" : root.invite || (!root.picker && !Clips.ready) ? "Super+V"
                : root.tr("Enter to copy  ·  Ctrl+V to paste", "کپی با ‎Enter‎  ·  چسباندن با ‎Ctrl+V‎")
        }
    }
}
