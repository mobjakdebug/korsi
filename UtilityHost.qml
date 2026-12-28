pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import "essentials"
import "forma" as F
import "shell/models"

ShellRoot {
    id: root
    // Keep the review and its worker alive while DNF replaces Korsi itself.
    settings.watchFiles: false
    property bool software: false
    readonly property string folder: Quickshell.env("KORSI_ROOT") || ""
    readonly property string python: Quickshell.env("KORSI_PYTHON") || ""
    readonly property string gio: Quickshell.env("KORSI_GIO_PYTHON") || ""
    readonly property string core: Quickshell.env("KORSI_BACKEND") || ""
    readonly property bool safe: Quickshell.env("KORSI_SAFE") === "1"
    readonly property Tools tools: hub.tools
    function parse(text) {
        try { return JSON.parse(text) } catch (error) { return null }
    }
    Component.onCompleted: {
        if (!folder || !python) { console.error("Use korsi essentials"); Qt.quit(); return }
        tools.backend = !!core
        tools.portal = !!gio && !safe
        tools.software = software
        if (software) {
            tools.page = Quickshell.env("KORSI_VIEW") === "install" ? "install" : "apps"
            tools.installer = Quickshell.env("KORSI_INSTALL_FILE") || ""
        }
        tools.firstRun = Quickshell.env("KORSI_VIEW") === "essentials"
        tools.go(Quickshell.env("KORSI_VIEW") || "setup")
        tools.start("state")
    }
    // Read the applied design once. This window never edits a Lahaf profile.
    Process {
        command: [root.core, "profile", "export"]
        running: !!root.core && !root.safe
        stdout: StdioCollector { id: profile }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const design = !code && !status ? root.parse(profile.text) : null
            if (Profiles.valid(design)) Profiles.load(design)
        }
    }
    Binding { target: F.Style; property: "theme"; value: Profiles.draft.theme }
    Binding { target: F.Style; property: "accentName"; value: Profiles.draft.accent }
    Binding { target: F.Style; property: "typeface"; value: root.tools.fa ? "vazirmatn" : Profiles.draft.font }
    Binding { target: F.Style; property: "reduceMotion"; value: Profiles.draft.reduceMotion }
    Binding { target: F.Style; property: "duration"; value: Profiles.draft.duration }
    Connections {
        target: root.tools
        function onSearchKeyChanged() { debounce.restart() }
        function onClose() { Qt.quit() }
        function onStudio() { Quickshell.execDetached([root.folder + "/korsi", root.safe ? "safe-mode" : "customize"]) }
        function onOpenSoftware() { Quickshell.execDetached([root.folder + "/korsi", "software"]) }
        function onDismissChooser() { if (worker.running) worker.write("cancel\n") }
        function onStopRead() { if (worker.running && root.tools.canStop) worker.running = false }
        function onRun(action, data) {
            if (worker.running) { root.tools.complete({error: "busy"}); return }
            worker.storage = ["scan", "hold", "restore", "purge"].includes(action)
            if (worker.storage) {
                const args = [root.core, "storage", action]
                if (action !== "scan" && data.approved === true) args.push(data.revision, "confirm")
                worker.exec(args)
            } else if (action === "choose") {
                worker.exec([root.gio, "-I", root.folder + "/session/services.py", data.installer ? "installer" : "rpm"])
            } else {
                worker.exec([root.python, "-IB", root.folder + "/essentials/bridge.py", action, JSON.stringify(data)])
            }
        }
    }
    // Reuse one local reader during typing and paging. Never queue obsolete
    // queries, and release the expanded index after six idle seconds.
    Timer {
        id: debounce
        interval: root.tools.filter.trim() ? 85 : 1
        onTriggered: {
            if (lookup.key || lookup.retiring || !root.tools.searchKey || root.tools.searchKey === root.tools.resultKey) return
            idle.stop()
            lookup.key = root.tools.searchKey
            if (lookup.running) lookup.write(lookup.key + "\n")
            else lookup.running = true
        }
    }
    Timer {
        id: idle; interval: 6000
        onTriggered: if (lookup.running && !lookup.key) {
            lookup.retiring = true
            lookup.running = false
        }
    }
    Process {
        id: lookup
        property string key: ""
        property bool retiring: false
        command: [root.python, "-ISB", root.folder + "/essentials/catalog.py", "--stream"]
        stdinEnabled: true
        onStarted: write(key + "\n")
        function finish(data) {
            root.tools.receivePage(key, data)
            key = ""
            if (root.tools.searchKey !== root.tools.resultKey) debounce.restart()
        }
        stdout: SplitParser {
            onRead: line => {
                if (!lookup.key || !line) return
                lookup.finish(root.parse(line))
                idle.restart()
            }
        }
        onRunningChanged: if (!running) {
            retiring = false
            finish(null)
        }
    }
    Process {
        id: worker
        property bool storage: false
        property bool quitAfterExit: false
        stdinEnabled: true
        stdout: StdioCollector { id: output }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const data = !code && !status ? root.parse(output.text) : null
            root.tools.complete(data || {error: storage ? "storage" : root.tools.pending === "choose" ? "portal" : "unavailable"})
        }
        onRunningChanged: {
            if (running) return
            if (root.tools.pending) root.tools.complete(null)
            if (quitAfterExit) Qt.quit()
        }
    }
    FloatingWindow {
        id: window
        title: (root.software ? root.tools.tr("Korsi Software", "نرم‌افزارهای کرسی") : root.tools.tr("Korsi Essentials", "ابزارهای کرسی")) + " · " + root.tools.title
        minimumSize: Qt.size(398, 380)
        implicitWidth: Math.min(946, screen.width - 48)
        implicitHeight: Math.min(778, screen.height - 66)
        color: F.Style.bg; visible: true
        onClosed: {
            if (["apply", "install", "manage", "hold", "restore", "purge"].includes(root.tools.pending)) visible = true
            else if (worker.running) {
                // Let the bridge reap its child, close a portal or finish an
                // atomic settings write before the Quickshell host exits.
                worker.quitAfterExit = true
                root.tools.cancel()
            }
            else Qt.quit()
        }
        Hub { id: hub; anchors.fill: parent }
    }
}
