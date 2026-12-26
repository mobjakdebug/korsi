pragma Singleton
import QtQuick

// The compositor owns windows and focus. Actions request a change; only events
// update the model, including when the user acts outside the shell.
QtObject {
    id: root
    property bool connected: false
    property var workspaces: []
    property var windows: []
    property var keyboard: ({names: [], current_idx: 0})
    readonly property string language: keyboard.names[keyboard.current_idx] || ""
    readonly property var focused: windows.find(w => w.focused) || null
    readonly property string focusedOutput: (workspaces.find(w => w.focused) || {}).output || ""
    property var applications: []
    property var pins: []
    property bool pinning: false
    property var documents: []
    property bool recent: false
    property bool readingDocuments: false
    property var devices: null
    property bool devicesRequested: false
    property var tray: null
    property string panel: ""
    property bool interactive: false
    property string output: ""
    property string status: ""
    property bool closeAfterSave: false
    readonly property Timer messageTimer: Timer { interval: 3400; onTriggered: root.status = "" }

    signal command(var args)
    signal changePin(string appId, bool add)
    signal refreshApps()
    signal readDocuments()

    function update(data) {
        if (Array.isArray(data.workspaces)) {
            workspaces = data.workspaces
            connected = true
        }
        if (Array.isArray(data.windows)) windows = data.windows
        if (data.keyboard && Array.isArray(data.keyboard.names)) keyboard = data.keyboard
    }

    function disconnect() {
        connected = false
        workspaces = []
        windows = []
        keyboard = {names: [], current_idx: 0}
    }

    function message(text) {
        status = text
        messageTimer.restart()
    }

    function dismiss() {
        if (Profiles.busy) return
        if (panel === "confirm") panel = "studio"
        else if (panel === "studio" && Profiles.dirty) panel = "confirm"
        else panel = ""
    }

    function toggle(name, screen = "") {
        if (Profiles.busy) return
        if (!["launcher", "quick", "notifications", "calendar", "studio", "session", "notes", "tray", "context"].includes(name)) return
        if (name === "tray" && !tray) { message("System tray support is unavailable."); return }
        if (panel === name || panel === "confirm" || (panel === "studio" && Profiles.dirty)) {
            dismiss()
            return
        }
        output = screen || focusedOutput
        panel = name
    }

    onPanelChanged: {
        if (panel === "launcher") refreshApps()
        else recent = false
        if (panel === "notifications") Alerts.markRead()
        if (panel) Alerts.popup = null
        if (panel === "quick" && devices) devices.refresh()
    }
    onRecentChanged: {
        if (recent && panel === "launcher") readDocuments()
        else documents = []
    }

    function spaces(outputName) {
        return workspaces.filter(w => w.output === outputName || !w.output)
    }

    function switchTo(space) {
        if (!space || !workspaces.some(w => w.id === space.id)) return
        command(["niri", "workspace", space.id])
    }

    function match(window) {
        const id = window.app.toLowerCase().replace(/\.desktop$/, "")
        if (!id) return null
        return applications.find(a => a.id.toLowerCase() === id)
            || applications.find(a => a.class && a.class.toLowerCase() === id)
            || applications.find(a => a.id.toLowerCase().endsWith("." + id)) || null
    }

    readonly property var dock: {
        const items = []
        for (const id of pins) {
            const app = applications.find(a => a.id === id)
            if (app) items.push({app, name: app.name, windows: []})
        }
        for (const win of windows) {
            const app = match(win)
            let item = items.find(i => app ? i.app && i.app.id === app.id : !i.app && win.app && i.raw === win.app)
            if (!item) {
                item = {app, raw: win.app, name: app ? app.name : win.title || win.app || "Window", windows: []}
                items.push(item)
            }
            item.windows.push(win)
        }
        return items
    }

    function activate(item) {
        if (!item.windows.length) {
            if (item.app) command(["apps", "launch", item.app.id])
            return
        }
        const next = (item.windows.findIndex(w => w.focused) + 1) % item.windows.length
        command(["niri", "focus", item.windows[next].id])
    }

    function pin(app) {
        if (!app || pinning) return
        const add = !pins.includes(app.id)
        if (add && dock.filter(i => i.app && pins.includes(i.app.id)).length >= 12) {
            message("Unpin an application first. The dock holds 12 favorites.")
            return
        }
        pinning = true
        changePin(app.id, add)
    }
}
