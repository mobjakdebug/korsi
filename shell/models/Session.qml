pragma Singleton
import QtQuick
import "../../forma" as F

QtObject {
    id: root
    // One source for the sidebar and launcher. A narrow query such as
    // “reduce motion” goes straight to the page in either host.
    readonly property var settingsPages: [
        {id: "system", title: "System", symbol: "monitor", terms: "power battery brightness display quiet"},
        {id: "desktop", title: "Desktop", symbol: "layout-dashboard", terms: "layout appearance dock widgets"},
        {id: "sound", title: "Sound", symbol: "volume-2", terms: "volume audio output speakers headphones mute", nested: true},
        {id: "connections", title: "Connectivity", symbol: "wifi", terms: "network bluetooth wifi wi-fi"},
        {id: "keyboard", title: "Keyboard", symbol: "keyboard", terms: "input english persian shortcuts", nested: true},
        {id: "access", title: "Accessibility", symbol: "accessibility", terms: "high contrast reduce motion interface scale"},
        {id: "about", title: "About", symbol: "info", terms: "version aurora"}
    ]
    readonly property var previewPages: settingsPages.filter(p => !p.nested)
    function settingsKeywords(nested) {
        return (nested ? "preferences devices " : "preferences sound volume audio mute ")
            + (nested ? settingsPages : previewPages).map(p => p.title + " " + p.terms).join(" ")
    }
    function settingsTarget(query, nested) {
        const terms = query.split(/\s+/).filter(t => t && !["korsi", "settings", "preferences"].includes(t))
        if (!terms.length) return settingsPage
        const matches = settingsPages.filter(p => {
            const words = (p.title + " " + p.terms).toLowerCase().split(" ")
            return terms.every(t => words.some(w => w.startsWith(t)))
        })
        if (matches.length !== 1) return settingsPage
        if (!nested && matches[0].nested) return "system"
        return matches[0].id
    }
    readonly property var apps: [
        {id: "studio", title: "Lahaf Studio", keywords: "customize design appearance layout wallpapers themes profiles performance", icon: "apps/lahaf", file: "../../lahaf/Studio.qml", w: 1112, h: 632},
        {id: "settings", title: "Korsi Settings", keywords: settingsKeywords(false), icon: "apps/settings", file: "../../settings/Settings.qml", w: 716, h: 490},
        {id: "welcome", title: "Korsi Welcome", keywords: "about aurora version shortcuts help tour", icon: "apps/welcome", file: "../../apps/Welcome.qml", w: 612, h: 428},
        {id: "files", title: "Files", keywords: "thunar home folders wallpapers pictures", icon: "papirus/folder-blue", file: "../../apps/Files.qml", w: 724, h: 470},
        {id: "browser", title: "Firefox · Korsi Guide", keywords: "web browser guide shortcuts help", icon: "papirus/firefox", file: "../../apps/Guide.qml", w: 752, h: 502},
        {id: "terminal", title: "Terminal", keywords: "foot command line", icon: "papirus/utilities-terminal", file: "../../apps/Terminal.qml", w: 656, h: 420},
        {id: "editor", title: "Text Editor", keywords: "mousepad notes write", icon: "papirus/accessories-text-editor", file: "../../apps/Editor.qml", w: 588, h: 408},
        {id: "photos", title: "Image Viewer", keywords: "ristretto images gallery photos wallpapers", icon: "papirus/multimedia-photo-viewer", file: "../../apps/Photos.qml", w: 728, h: 506}
    ]
    readonly property var pinned: ["browser", "files", "terminal", "editor", "photos", "settings", "studio"]
    readonly property var dockApps: pinned.concat(Object.keys(tasks).filter(k => !pinned.includes(k)))
    readonly property var profile: Profiles.draft
    readonly property bool edge: profile.layout === "edge"
    readonly property bool canvas: profile.layout === "canvas"
    readonly property bool compact: profile.layout === "focus"
    readonly property bool barTop: profile.bar === "top"
    readonly property int barHeight: profile.barHeight + (edge ? 8 : compact ? -4 : 0)
    readonly property int margin: edge ? 0 : compact ? 8 : 12
    readonly property color chrome: F.Style.alpha(F.Style.panel, F.Style.contrast ? 1 : profile.opacity / 100)
    readonly property string launcherKey: profile.launcherKey === "space" ? "Space" : profile.launcherKey.toUpperCase()
    readonly property string studioKey: profile.studioKey === "comma" ? "," : profile.studioKey.toUpperCase()

    function scaleFor(width, height) {
        // Never shrink a usable desktop below the preview's minimum size.
        return Math.min(profile.uiScale / 100, Math.max(1, Math.min(width / 720, height / 500)))
    }

    property date now: new Date()
    function refreshClock() {
        now = new Date()
        clockTimer.restart()
    }
    readonly property Timer clockTimer: Timer {
        interval: Math.max(80, 60020 - (root.now.getTime() % 60000))
        running: true
        onTriggered: root.refreshClock()
    }
    readonly property string timeText: Qt.formatTime(now, profile.clock24 ? "HH:mm" : "h:mm AP")
    readonly property string dateText: Qt.formatDate(now, "ddd, MMM d")

    // These controls belong to the preview. Nothing here talks to a host service.
    property int volume: 64
    property int brightness: 100
    property int previousVolume: 64
    property bool wifi: true
    property bool bluetooth: false
    property bool dnd: false
    property bool powerSaver: false
    property string previousTheme: "eclipse"
    onProfileChanged: if (profile.theme !== "contrast") previousTheme = profile.theme
    property string note: ""
    property string guidePage: "home"
    property string filesPlace: "wallpapers"
    property string transcript: ""
    property var commands: []
    property bool showLight: Profiles.lightWallpaper
    property int photo: 0
    property string studioPage: "appearance"
    property bool previewing: false
    property bool showingDesktop: false
    readonly property bool hidingWindows: previewing || showingDesktop
    property string settingsPage: "system"
    property string panel: ""
    property real menuX: 0
    property real menuY: 0
    property string confirmFrom: "studio"
    property bool closeAfterSave: false
    property var notifications: []
    property int unread: 0
    signal toast(string message)
    signal fullscreenRequested()
    signal exitRequested()

    readonly property bool unsavedDesign: Profiles.dirty || !!Profiles.problem || Designs.formOpen
        || (!Profiles.persistent && !Profiles.equal(Profiles.saved, Profiles.defaults))
        || (!Designs.connected && Designs.copies.length > 0)
    property bool exiting: false

    // A window-manager close can arrive while a save or export is pending.
    // A repeated close request must never count as accepting the warning.
    function acceptClose() {
        if (exiting) return true
        if (panel !== "session" && !Profiles.busy && !unsavedDesign && !note) return true
        panel = "session"
        return false
    }

    function exitPreview() {
        if (panel !== "session" || Profiles.busy) return
        exiting = true
        exitRequested()
        exiting = false
    }

    function toggleMute() {
        if (volume) {
            previousVolume = volume
            volume = 0
        } else volume = previousVolume
    }

    function notify(title, message, action) {
        notifications = [{title, message, action, at: new Date()}].concat(notifications.slice(0, 19))
        if (panel !== "notifications") {
            unread = Math.min(notifications.length, unread + 1)
            if (!dnd) toast(message)
        }
    }

    function togglePanel(name) {
        panel = panel === name ? "" : name
        if (panel === "notifications") unread = 0
    }

    function app(id) {
        return apps.find(a => a.id === id)
    }

    function icon(id) {
        return F.Style.asset("icons/" + app(id).icon + ".svg")
    }

    function file(id) {
        return Qt.resolvedUrl(app(id).file)
    }

    // A single preview window per app. A task's z-order survives a workspace switch.
    property int workspace: 0
    property int sequence: 0
    property var tasks: ({})
    readonly property string activeId: {
        if (hidingWindows) return ""
        let best = ""
        for (const k of Object.keys(tasks)) {
            const task = tasks[k]
            if (!task.minimized && task.workspace === workspace && (!best || task.z > tasks[best].z)) best = k
        }
        return best
    }
    readonly property bool maximized: !hidingWindows && Object.values(tasks).some(t => !t.minimized && t.workspace === workspace && t.maximized)

    function update(id, changes) {
        const next = Object.assign({}, tasks)
        next[id] = Object.assign({}, next[id], changes)
        tasks = next
    }

    function switchTo(index) {
        if (!Number.isInteger(index) || index < 0 || index > 3) return
        panel = ""
        previewing = false
        showingDesktop = false
        workspace = index
    }

    function moveActiveTo(index) {
        if (!activeId || !Number.isInteger(index) || index < 0 || index > 3 || workspace === index) return
        update(activeId, {workspace: index, z: ++sequence})
        switchTo(index)
    }

    function open(id) {
        if (!app(id)) return
        panel = ""
        previewing = false
        showingDesktop = false
        if (tasks[id]) workspace = tasks[id].workspace
        if (activeId !== id) update(id, {workspace: workspace, z: ++sequence, minimized: false})
    }

    function customize(page = "") {
        // A link from Settings or the wallpaper must not replace a hidden
        // name, path or JSON editor. Bring that form back first.
        const resumeForm = tasks.studio && Designs.formOpen && page && page !== studioPage
        if (!tasks.studio || (page && !Profiles.busy && !resumeForm)) studioPage = page || "appearance"
        open("studio")
        if (resumeForm) toast("Finish or cancel the open design form first.")
    }

    function preview() {
        panel = ""
        showingDesktop = false
        previewing = true
    }

    function settings(page = settingsPage) {
        settingsPage = page
        open("settings")
    }

    function showPhoto(index) {
        showLight = Profiles.lightWallpaper
        photo = index
        open("photos")
    }

    function toggleApp(id) {
        if (activeId === id && !panel) minimize(id)
        else open(id)
    }

    function minimize(id) {
        if (tasks[id]) update(id, {minimized: true})
    }

    function maximize(id) {
        open(id)
        update(id, {maximized: !tasks[id].maximized})
    }

    function close(id) {
        if (!tasks[id]) return
        if (id === "studio" || id === "settings") {
            if (Profiles.busy) return
            if (id === "studio" && Designs.formOpen) {
                open(id)
                toast("Finish or cancel the open design form first.")
                return
            }
            if (Profiles.dirty) {
                open(id)
                confirmFrom = id
                panel = "confirm"
                return
            }
        }
        const next = Object.assign({}, tasks)
        delete next[id]
        if (id === "terminal") { transcript = ""; commands = [] }
        if (id === "studio") previewing = false
        tasks = next
        if (id === confirmFrom && panel === "confirm") panel = ""
    }

    function showDesktop() {
        panel = ""
        // Leave z-order and manually minimized windows untouched.
        showingDesktop = !!activeId
        previewing = false
    }
}
