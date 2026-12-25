pragma Singleton
import QtQuick
import "../../themes/Catalog.js" as Catalog

QtObject {
    id: root
    readonly property var defaults: Catalog.data.defaults
    readonly property var layouts: Catalog.data.layouts
    readonly property var wallpapers: Catalog.data.wallpapers
    readonly property var ranges: Catalog.data.ranges
    readonly property var choices: Catalog.data.choices

    // New objects replace snapshots. No control ever mutates a saved profile.
    property var saved: defaults
    property var draft: saved
    property var past: []
    property var future: []
    property var copies: []
    property int copyNumber: 0
    property string continuousEdit: ""
    readonly property bool dirty: !equal(saved, draft)
    readonly property bool lightWallpaper: draft.variant === "light" || (draft.variant === "auto" && draft.theme === "porcelain")
    readonly property int wallpaperIndex: wallpapers.findIndex(w => w.toLowerCase() === draft.wallpaper)
    property bool persistent: false
    property bool saving: false
    signal saveRequested(string json)
    signal finished(bool success, string message)

    function duplicate() {
        if (copies.length >= 12) return
        copies = [{name: "Design " + (++copyNumber), data: draft}].concat(copies)
    }

    function equal(a, b) {
        return Object.keys(defaults).every(k => a[k] === b[k])
    }

    function valid(p) {
        if (!p || typeof p !== "object" || Array.isArray(p) || p.version !== defaults.version)
            return false
        const keys = Object.keys(defaults)
        if (Object.keys(p).length !== keys.length) return false
        for (const key of keys) {
            if (!Object.prototype.hasOwnProperty.call(p, key) || typeof p[key] !== typeof defaults[key])
                return false
            if (key in ranges) {
                const limits = ranges[key]
                if (!Number.isInteger(p[key]) || p[key] < limits[0] || p[key] > limits[1]) return false
            } else if (key in choices && !choices[key].includes(p[key])) return false
        }
        return Catalog.data.themes.some(t => t.id === p.theme)
            && layouts.some(l => l.id === p.layout)
            && wallpapers.some(w => w.toLowerCase() === p.wallpaper)
    }

    function load(p) {
        if (saving || !valid(p)) return false
        saved = p
        discard()
        return true
    }

    function change(p, group) {
        if (saving || !valid(p)) return false
        if (equal(draft, p)) return true
        if (!group || group !== continuousEdit) past = past.slice(-63).concat([draft])
        continuousEdit = group || ""
        future = []
        draft = p
        return true
    }

    function edit(key, value, continuous = false) {
        let next = Object.assign({}, draft)
        next[key] = value
        return change(next, continuous ? key : "")
    }

    function preset(id) {
        const layout = layouts.find(l => l.id === id)
        if (!layout) return false
        return change(Object.assign({}, draft, {
            layout: id, bar: layout.bar, dock: layout.dock, clock: layout.clock, notes: layout.notes
        }))
    }

    function undo() {
        if (!past.length || saving) return
        continuousEdit = ""
        future = [draft].concat(future)
        draft = past[past.length - 1]
        past = past.slice(0, -1)
    }

    function redo() {
        if (!future.length || saving) return
        continuousEdit = ""
        past = past.concat([draft])
        draft = future[0]
        future = future.slice(1)
    }

    function discard() {
        if (saving) return
        draft = saved
        continuousEdit = ""
        past = []
        future = []
    }

    function apply() {
        if (saving || !dirty || !valid(draft)) return
        saving = true
        if (persistent) saveRequested(JSON.stringify(draft))
        else complete(true)
    }

    function complete(success) {
        if (!saving) return
        saving = false
        if (success) saved = draft
        discard()
        finished(success, success ? (persistent ? "Profile saved" : "Applied for this session")
                                  : "Couldn’t save. Restored the previous profile.")
    }
}
