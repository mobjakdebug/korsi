pragma Singleton
import QtQuick

// Keep a bounded, plain-text history in memory. Expiring a notification drops
// its D-Bus object and actions; transient messages leave no history.
QtObject {
    id: root
    property var history: []
    property var popup: null
    property bool quiet: false
    readonly property int unread: history.filter(n => n.unread).length
    readonly property var groups: {
        const groups = []
        for (const n of history) {
            let group = groups.find(g => g.name === n.app)
            if (!group) { group = {name: n.app, entries: []}; groups.push(group) }
            group.entries.push(n)
        }
        return groups
    }

    onQuietChanged: if (quiet) popup = null
    readonly property Timer bannerTimer: Timer { interval: 5200; onTriggered: root.popup = null }
    readonly property Timer expiry: Timer { onTriggered: root.expireDue() }

    function expireDue() {
        const now = Date.now()
        for (const n of history.filter(item => item.expires && item.expires <= now)) {
            if (n.source) n.source.expire()
        }
        schedule()
    }

    function schedule() {
        const deadlines = history.filter(n => n.expires).map(n => n.expires)
        expiry.stop()
        if (!deadlines.length) return
        expiry.interval = Math.max(1, Math.min(2147483647, Math.min(...deadlines) - Date.now()))
        expiry.start()
    }

    function post(source) {
        const id = source.id
        const now = new Date()
        // Quickshell 0.3.1 passes through the D-Bus timeout in milliseconds.
        const timeout = source.expireTimeout < 0 ? (source.urgency === 2 ? 0 : 5200) : source.expireTimeout
        const n = {id, app: (source.appName || "Application").slice(0, 96),
                   title: (source.summary || "Notification").slice(0, 180),
                   body: source.body.slice(0, 1024), at: now, source,
                   transient: source.transient, urgent: source.urgency === 2,
                   unread: Live.panel !== "notifications", expires: timeout > 0 ? now.getTime() + timeout : 0}
        const next = [n].concat(history.filter(item => item.id !== id))
        history = next.slice(0, 32)
        for (const old of next.slice(32)) if (old.source) old.source.expire()
        if (!quiet && !Live.asleep && !Live.panel && !source.lastGeneration) {
            popup = n
            bannerTimer.restart()
        }
        schedule()
    }

    function closed(id, expired) {
        if (popup && popup.id === id) popup = null
        history = history.filter(n => n.id !== id || (expired && !n.transient))
            .map(n => n.id === id ? Object.assign({}, n, {source: null, expires: 0}) : n)
        schedule()
    }

    function dismiss(n) {
        if (n.source) n.source.dismiss()
        else closed(n.id, false)
    }

    function clear(app = "") {
        for (const n of history.filter(item => !app || item.app === app)) dismiss(n)
    }

    function markRead() {
        popup = null
        history = history.map(n => Object.assign({}, n, {unread: false}))
    }
}
