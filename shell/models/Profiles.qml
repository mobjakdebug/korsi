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
    property var previous: null
    property bool damaged: false
    property string problem: ""
    property var gesture: null
    readonly property bool dirty: !equal(saved, draft)
    readonly property bool lightWallpaper: draft.variant === "light" || (draft.variant === "auto" && draft.theme === "porcelain")
    readonly property int wallpaperIndex: wallpapers.findIndex(w => w.toLowerCase() === draft.wallpaper)
    property bool persistent: false
    property bool saving: false
    readonly property bool busy: saving || !!Designs.pending || Designs.browsing
    readonly property var changes: Object.keys(defaults).filter(k => draft[k] !== saved[k])
    readonly property var modules: defaults.barOrder.split(",")
    signal saveRequested(string json)
    signal finished(bool success, string message)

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
        const order = p.barOrder.split(",")
        return order.length === modules.length && modules.every(k => order.includes(k))
            && Catalog.data.themes.some(t => t.id === p.theme)
            && layouts.some(l => l.id === p.layout)
            && wallpapers.some(w => w.toLowerCase() === p.wallpaper)
    }

    // The Qt-only host can exchange plain JSON without filesystem access.
    // Reject duplicate keys before accepting JSON.parse's last-value result.
    function parse(text) {
        if (typeof text !== "string" || text.length > 16384) return null
        try {
            if (encodeURIComponent(text).replace(/%../g, "_").length > 16384) return null
            const p = JSON.parse(text)
            if (!p || Array.isArray(p) || typeof p !== "object") return null
            const structure = text.replace(/"(?:[^"\\]|\\.)*"/g, '""')
            const keys = Object.keys(p)
            if (structure.split(":").length !== keys.length + 1 || /[-.\[\]]|\d[eE]/.test(structure)) return null
            if (p.version === 1) {
                if (Catalog.data.addedInV2.some(k => keys.includes(k))) return null
                for (const k of Catalog.data.addedInV2) p[k] = defaults[k]
                p.version = defaults.version
            }
            return valid(p) ? p : null
        } catch (error) { return null }
    }

    function load(p) {
        if (busy || !valid(p)) return false
        problem = ""
        saved = p
        discard()
        return true
    }

    function change(p, group) {
        if (busy || !valid(p)) return false
        if (equal(draft, p)) return true
        // Keep the original arrays for this drag. Returning to the starting
        // point should neither consume an undo slot nor erase a redo branch.
        if (!group || !gesture || group !== gesture.key) {
            gesture = group ? {key: group, start: draft, past, future} : null
            past = past.slice(-63).concat([draft])
            future = []
        } else if (equal(gesture.start, p)) {
            past = gesture.past
            future = gesture.future
            endGesture()
        }
        problem = ""
        draft = p
        return true
    }

    function endGesture() {
        gesture = null
    }

    function edit(key, value, continuous = false) {
        if (!Object.prototype.hasOwnProperty.call(defaults, key)) return false
        let next = Object.assign({}, draft)
        next[key] = value
        return change(next, continuous ? key : "")
    }

    function moveModule(from, to) {
        if (![from, to].every(i => Number.isInteger(i) && i >= 0 && i < modules.length)) return false
        const order = draft.barOrder.split(",")
        order.splice(to, 0, order.splice(from, 1)[0])
        return edit("barOrder", order.join(","))
    }

    function moveWidget(name, x, y, continuous = false) {
        if (name !== "clock" && name !== "notes") return false
        const next = Object.assign({}, draft)
        next[name + "X"] = Math.min(100, Math.max(0, Math.round(x)))
        next[name + "Y"] = Math.min(100, Math.max(0, Math.round(y)))
        return change(next, continuous ? name + "Position" : "")
    }

    function preset(id) {
        const layout = layouts.find(l => l.id === id)
        if (!layout) return false
        return change(Object.assign({}, draft, {
            layout: id, bar: layout.bar, dock: layout.dock, clock: layout.clock, notes: layout.notes
        }))
    }

    function undo() {
        jump(past.length - 1)
    }

    function redo() {
        jump(past.length + 1)
    }

    function jump(index) {
        if (busy || !Number.isInteger(index) || index < 0 || index > past.length + future.length) return
        const timeline = past.concat([draft], future)
        problem = ""
        endGesture()
        draft = timeline[index]
        past = timeline.slice(0, index)
        future = timeline.slice(index + 1)
    }

    function discard() {
        if (busy) return
        problem = ""
        draft = saved
        endGesture()
        past = []
        future = []
    }

    function apply() {
        if (busy || !dirty || !valid(draft)) return
        saving = true
        if (persistent) saveRequested(JSON.stringify(draft))
        else complete(true)
    }

    function complete(success, result) {
        if (!saving) return
        const attempt = draft
        const conflict = !success && result && valid(result.conflict)
        saving = false
        if (success) {
            if (!damaged) previous = result ? result.previous : saved
            saved = draft
        } else if (conflict) {
            previous = valid(result.previous) ? result.previous : null
            saved = result.conflict
        }
        discard()
        if (!success) {
            future = [attempt]
            problem = conflict ? "Another editor saved a newer design. Loaded it here. Redo brings back your draft."
                               : "Couldn’t save. Your saved design is back. Use Redo to retry your changes."
        }
        finished(success, success ? (persistent ? "Profile saved" : "Applied for this session")
                                  : conflict ? "A newer design was loaded. Your draft is in Redo." : "Save failed. Restored your last design.")
    }
}
