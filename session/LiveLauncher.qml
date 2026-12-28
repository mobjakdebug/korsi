pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import "../forma" as F
import "../shell/models"
import "../shell/models/Calculator.js" as Calculator

Item {
    id: root
    implicitWidth: 572; implicitHeight: 474
    readonly property bool recent: Live.recent
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var actions: [
        {name: "Lahaf Studio", action: "studio", keywords: "customize appearance themes layout wallpapers", symbol: "palette"},
        {name: "Quick settings", action: "quick", keywords: "wifi audio bluetooth brightness power", symbol: "sliders-horizontal"},
        {name: "Korsi Settings", action: "settings", keywords: Session.settingsKeywords(true), symbol: "settings-2"},
        {name: "Korsi Software", utility: "software", keywords: "catalog store fedora python rust development install appimage rpm deb ubuntu exe msi wine windows flatpak فروشگاه فهرست پایتون راست نصب نرم‌افزار ویندوز اوبونتو", symbol: "app-window"},
        {name: "Korsi Apps", utility: "apps", keywords: "packages install dnf5 rpm برنامه نصب بسته", symbol: "grid-2x2"},
        {name: "Korsi Mirrors", utility: "mirrors", keywords: "iran fedora download repos آینه ایران مخزن", symbol: "waves"},
        {name: "Korsi Updates", utility: "updates", keywords: "upgrade packages به‌روزرسانی بروزرسانی", symbol: "rotate-ccw"},
        {name: "Korsi Storage", utility: "storage", keywords: "disk space cleanup thumbnails دیسک حافظه فضا", symbol: "layers"},
        {name: "Korsi Connection", utility: "network", keywords: "network low data اینترنت اتصال شبکه", symbol: "wifi"},
        {name: "Welcome to Korsi", utility: "setup", keywords: "setup essentials language persian فارسی خوش آمدید", symbol: "house"},
        {name: "Displays", action: "displays", keywords: "monitor output scale resolution", symbol: "monitor"},
        {name: "Overview", action: "overview", keywords: "windows workspaces", symbol: "columns-2"},
        {name: "Calendar", action: "calendar", keywords: "date today", symbol: "calendar"},
        {name: "Clipboard and emoji", action: "clipboard", keywords: "super+v history paste copy symbols pins کلیپ‌بورد ایموجی کپی نماد", symbol: "copy"},
        {name: "Notifications", action: "notifications", keywords: "history messages", symbol: "bell"},
        ...(Live.tray ? [{name: "System tray", action: "tray", keywords: "background apps status", symbol: "grid-2x2"}] : []),
        {name: "Notes", action: "notes", keywords: "scratchpad", symbol: "sticky-note"},
        {name: "Session", action: "session", keywords: "exit quit logout leave restart lock", symbol: "power"}
    ]
    readonly property var results: {
        const calc = Calculator.calculate(query)
        if (calc !== null && !recent) return [{name: calc, action: "calculator", symbol: "calculator"}]
        const entries = recent ? Live.documents : Live.applications
        if (!query) return recent ? entries : entries.concat(actions)
        const terms = query.split(/\s+/)
        // Preserve catalog order (or recency) within a rank. Qt's JavaScript
        // sort can reorder equal matches while typing the next character.
        const exact = [], prefixes = [], other = []
        const keys = recent ? null : Live.searchKeys()
        const count = entries.length + (recent ? 0 : actions.length)
        for (let i = 0; i < count; i++) {
            const e = i < entries.length ? entries[i] : actions[i - entries.length]
            const key = keys && keys[i]
            const words = key ? key.words : [e.name, e.generic, e.id, e.keywords].join(" ").toLowerCase()
            let t = 0
            while (t < terms.length && words.includes(terms[t])) t++
            if (t < terms.length) continue
            const name = key ? key.name : e.name.toLowerCase()
            if (name === query) exact.push(e)
            else if (name.startsWith(query)) prefixes.push(e)
            else other.push(e)
        }
        return exact.concat(prefixes, other)
    }
    property int selected: 0
    onResultsChanged: { selected = 0; if (list) list.positionViewAtBeginning() }
    onRecentChanged: {
        search.clear()
        search.forceActiveFocus()
    }
    function select(delta) {
        const n = results.length
        if (!n) return
        selected = (selected + delta % n + n) % n
        list.positionViewAtIndex(selected, ListView.Contain)
    }
    function activate(entry) {
        if (!entry) return
        if (entry.path) Live.command(["recent", "open", entry.path])
        else if (entry.id) Live.command(["apps", "launch", entry.id])
        else if (entry.utility) Live.command(["essentials", entry.utility])
        else if (entry.action === "calculator") { search.text = entry.name; search.selectAll() }
        else if (entry.action === "overview") Live.command(["niri", "overview"])
        else {
            if (entry.action === "settings") Session.settingsPage = Session.settingsTarget(query, true)
            Live.toggle(entry.action, Live.output)
        }
    }
    Shortcut { sequence: "Ctrl+R"; enabled: !search.composing; onActivated: Live.recent = !Live.recent }
    Shortcut {
        sequence: "Ctrl+P"
        enabled: !search.composing
        onActivated: {
            const entry = root.results[root.selected]
            if (entry && entry.id) Live.pin(entry)
        }
    }
    F.SearchField {
        id: search
        objectName: "live-search"
        placeholderText: root.recent ? "Search recent documents…" : "Search apps, actions or calculate…"
        announceResults: !Live.asleep
        selectionDescription: root.results[root.selected]
            ? root.results[root.selected].name + ", " + (root.selected + 1) + " of " + root.results.length
            : Live.readingDocuments && root.recent ? "Reading recent documents" : "No results"
        Keys.onDownPressed: event => { event.accepted = !composing; if (event.accepted) root.select(1) }
        Keys.onUpPressed: event => { event.accepted = !composing; if (event.accepted) root.select(-1) }
        Keys.onPressed: event => {
            if (composing || (event.key !== Qt.Key_PageDown && event.key !== Qt.Key_PageUp)) return
            const size = Math.max(1, Math.floor(list.height / 58))
            const next = root.selected + (event.key === Qt.Key_PageDown ? size : -size)
            root.select(Math.max(0, Math.min(root.results.length - 1, next)) - root.selected)
            event.accepted = true
        }
        onAccepted: if (!composing) root.activate(root.results[root.selected])
    }
    F.Choice {
        x: 18; y: 78; label: "Search"; cellWidth: 106
        objectName: "live-search-mode"
        options: [{name: "Applications", id: "apps"}, {name: "Recent", id: "recent", hint: "Recent documents · Ctrl+R"}]
        value: root.recent ? "recent" : "apps"
        onPicked: value => Live.recent = value === "recent"
    }
    F.Label {
        anchors.right: parent.right; anchors.rightMargin: 24; y: 88
        visible: root.width >= 450
        text: "↑ ↓   Navigate      ↵   Open"; size: 12; color: F.Style.muted
    }
    ListView {
        id: list
        clip: true; x: 16; y: 124; width: root.width - 32; height: Math.max(0, root.height - y - 60)
        boundsBehavior: Flickable.StopAtBounds
        // Changing a string model tears down every row, even for a prefix
        // that kept exactly the same results. Rebind equal-sized lists in place.
        model: root.results.length
        spacing: 2
        F.ListHover { view: list; enabled: !search.composing; onMoved: index => root.selected = index }
        delegate: F.Tile {
            id: row
            required property int index
            readonly property var modelData: root.results[index] || ({name: ""})
            readonly property bool app: !!modelData.id
            readonly property bool pinned: app && Live.pins.includes(modelData.id)
            objectName: "live-result-" + index
            width: list.width - 6; height: 56; corners: 9
            active: root.selected === index
            Accessible.role: Accessible.ListItem
            Accessible.selected: active
            Accessible.onPressAction: if (visible && enabled) click()
            text: modelData.name
            onClicked: root.activate(modelData)
            onVisualFocusChanged: if (visualFocus) { root.selected = index; list.positionViewAtIndex(index, ListView.Contain) }
            AppIcon { visible: row.app; x: 12; y: 10; app: row.app ? row.modelData : null }
            F.Icon { visible: !row.app; x: 19; y: 17; size: 22; symbol: row.modelData.symbol || "file-text"; color: F.Style.accent }
            Column {
                anchors { left: parent.left; leftMargin: 62; right: parent.right; rightMargin: 58; verticalCenter: parent.verticalCenter }
                spacing: 3
                F.Label { width: parent.width; text: row.text; weight: Font.DemiBold }
                F.Label {
                    width: parent.width; size: 12; color: F.Style.muted
                    text: row.app ? row.modelData.generic || row.modelData.id : row.modelData.path || (row.modelData.action === "calculator" ? "Enter to select result" : "Desktop action")
                    elide: row.modelData.path ? Text.ElideLeft : Text.ElideRight
                }
            }
            F.Action {
                visible: row.app; enabled: !Live.pinning
                anchors { verticalCenter: parent.verticalCenter; right: parent.right; rightMargin: 12 }
                flat: true; selected: row.pinned
                symbol: row.pinned && hovered ? "pin-off" : "pin"; iconSize: 16
                hint: row.pinned ? "Unpin from dock · Ctrl+P" : "Pin to dock · Ctrl+P"
                opacity: row.pinned || row.active || hovered || visualFocus ? 1 : 0.5
                onClicked: Live.pin(row.modelData)
            }
        }
        Controls.ScrollBar.vertical: Controls.ScrollBar { width: 5 }
        F.Label {
            anchors.centerIn: parent; visible: !root.results.length; color: F.Style.muted
            text: root.recent ? Live.readingDocuments ? "Reading recent documents…" : "No recent documents found." : "No matches. Try a name or 42 × 3."
        }
    }
    Rectangle { anchors.bottom: parent.bottom; anchors.bottomMargin: 56; width: parent.width; height: 1; color: F.Style.divider }
    Row {
        x: 16; y: root.height - 46; spacing: 6
        F.Action { flat: true; text: "Customize"; symbol: "palette"; onClicked: Live.toggle("studio", Live.output) }
        F.Action { flat: true; text: "Overview"; symbol: "columns-2"; onClicked: Live.command(["niri", "overview"]) }
    }
    F.Action {
        anchors { right: parent.right; rightMargin: 20; bottom: parent.bottom; bottomMargin: 12 }
        symbol: "power"; hint: "Session"; flat: true
        onClicked: Live.toggle("session", Live.output)
    }
}
