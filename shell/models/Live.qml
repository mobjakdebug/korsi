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
    readonly property var focusedSpace: workspaces.find(w => w.focused) || null
    readonly property string focusedOutput: focusedSpace && focusedSpace.output || ""
    // A keyboard-exclusive panel can take focus from the active application.
    readonly property var activeWindow: focused || (focusedSpace && windows.find(w =>
        w.workspace === focusedSpace.id && w.id === focusedSpace.activeWindow)) || null
    property var applications: []
    // Build the searchable text on the first query. Keep the keys with the
    // catalog, never with a user's query or recent documents.
    readonly property var searchCache: ({keys: null})
    onApplicationsChanged: searchCache.keys = null
    function searchKeys() {
        if (!searchCache.keys) searchCache.keys = applications.map(entry => ({
            name: entry.name.toLowerCase(),
            words: [entry.name, entry.generic, entry.id, entry.keywords].join(" ").toLowerCase()
        }))
        return searchCache.keys
    }
    property var pins: []
    property bool pinning: false
    property var documents: []
    property bool recent: false
    property bool readingDocuments: false
    property var devices: null
    property bool devicesRequested: false
    property bool hostAccessibility: false
    property var services: ({})
    property var tray: null
    property string panel: ""
    readonly property bool editingDesign: panel === "studio" || panel === "settings"
    property string confirmFrom: "studio"
    property bool interactive: false
    property string output: ""
    property var screenNames: []
    property bool hostAvailable: false
    property bool hostLocked: false
    property bool sleeping: false
    readonly property bool asleep: sleeping || hostLocked
    // The bar, dock and widgets are separate accessible windows. Keep their
    // actions out of confirmations, including on a second monitor.
    readonly property bool desktopEnabled: !asleep && !Profiles.busy && !Designs.formOpen && !Displays.trial
        && panel !== "confirm" && panel !== "session"
    property bool requestingLock: false
    property string lockError: ""
    property bool safe: false
    property string status: ""
    property bool closeAfterSave: false
    readonly property Timer messageTimer: Timer { interval: 3400; onTriggered: root.status = "" }

    signal command(var args)
    signal changePin(string appId, bool add)
    signal refreshApps()
    signal readDocuments()
    signal requestLock()
    signal restartRequested()
    signal statusPosted()

    function lock() {
        if (!devicesRequested || !hostAvailable || requestingLock || asleep || panel !== "session") return
        lockError = ""
        requestingLock = true
        lockDeadline.restart()
        requestLock()
    }

    function lockFailed() {
        if (!requestingLock) return
        lockError = "Host lock unconfirmed. Use your desktop’s own lock shortcut."
        requestingLock = false
        lockDeadline.stop()
        message(lockError)
    }

    readonly property Timer lockDeadline: Timer { interval: 6000; onTriggered: root.lockFailed() }
    onHostLockedChanged: if (hostLocked) {
        requestingLock = false
        lockError = ""
        lockDeadline.stop()
    }
    onAsleepChanged: {
        Alerts.popup = null
        Performance.reset()
        if (asleep) {
            status = ""
            if (Displays.trial) Displays.decide(false)
            if (Designs.browsing) Designs.cancelBrowse()
            if (!editingDesign && panel !== "confirm") panel = ""
        } else {
            Session.refreshClock()
            Alerts.expireDue()
            if (devices) devices.refresh()
        }
    }

    function resolveOutput(preferred) {
        if (screenNames.includes(preferred)) return preferred
        return screenNames.includes(focusedOutput) ? focusedOutput : screenNames[0] || ""
    }

    // Commit the fallback once. Plugging a removed screen back in must not
    // steal a panel from the display where the user continued working.
    onScreenNamesChanged: {
        if (panel && screenNames.length && !screenNames.includes(output)) output = resolveOutput(output)
        if (Displays.trial && !screenNames.includes(Displays.trial.name)) Displays.decide(false)
    }

    function update(data) {
        if (Array.isArray(data.workspaces)) {
            workspaces = data.workspaces
            connected = true
        }
        if (Array.isArray(data.windows)) windows = data.windows
        if (data.keyboard && Array.isArray(data.keyboard.names)) keyboard = data.keyboard
    }

    function updateApplications(entries) {
        // The refresh can finish after the first keystroke. Replacing an
        // identical list would rebuild the rows and reset the user's selection.
        if (entries.length === applications.length && entries.every((entry, index) => {
            const old = applications[index]
            return old.id === entry.id && old.name === entry.name && old.generic === entry.generic
                && old.keywords === entry.keywords && old.icon === entry.icon && old.class === entry.class
        })) return
        applications = entries
    }

    function disconnect() {
        if (Displays.trial) Displays.decide(false)
        connected = false
        workspaces = []
        windows = []
        keyboard = {names: [], current_idx: 0}
    }

    function message(text) {
        status = text
        messageTimer.restart()
        // A retry can fail with the same message while it is still visible.
        statusPosted()
    }

    function dismiss() {
        if (Displays.trial) { Displays.decide(false); return }
        if (Profiles.busy || asleep) return
        if (Designs.formOpen) { message("Finish or cancel the open design form first."); return }
        if (panel === "confirm") panel = confirmFrom
        else if (editingDesign && Profiles.dirty) {
            confirmFrom = panel
            panel = "confirm"
        }
        else panel = ""
    }

    function toggle(name, screen = "") {
        if (Designs.browsing && name === "studio") { Designs.cancelBrowse(); return }
        if (asleep || Profiles.busy) return
        if (!["launcher", "clipboard", "quick", "settings", "notifications", "calendar", "studio", "session", "notes", "tray", "context", "displays"].includes(name)) return
        if (Displays.trial) { Displays.decide(false); return }
        if (name === "tray" && !tray) { message("System tray support is unavailable."); return }
        // Moving between Settings and Studio continues editing the same draft.
        // An open form also holds text that isn't part of that draft.
        if (panel === name || panel === "confirm" || Designs.formOpen
            || (editingDesign && Profiles.dirty && name !== "studio" && name !== "settings")) {
            dismiss()
            return
        }
        output = screenNames.length ? resolveOutput(screen || focusedOutput) : screen || focusedOutput
        panel = name
    }

    onPanelChanged: {
        if (panel !== "clipboard") Clips.close()
        if (panel === "launcher") refreshApps()
        else recent = false
        if (panel === "displays") {
            Displays.selection = output
            Displays.refresh()
        } else {
            if (Displays.trial) Displays.decide(false)
            Displays.outputs = []
            Displays.error = ""
        }
        if (panel === "notifications") Alerts.markRead()
        if (panel) Alerts.popup = null
        if ((panel === "quick" || panel === "settings") && devices) devices.refresh()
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

    function selectLayout(index) {
        if (asleep || !connected || !Number.isInteger(index) || index < 0 || index >= keyboard.names.length
            || index === keyboard.current_idx) return
        command(["niri", "keyboard", String(index)])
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
