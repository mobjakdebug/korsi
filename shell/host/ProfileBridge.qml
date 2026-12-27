import QtQuick
import Quickshell
import Quickshell.Io
import "../models"

Scope {
    id: root
    readonly property string backend: Quickshell.env("KORSI_BACKEND") || ""
    readonly property bool safe: Quickshell.env("KORSI_SAFE") === "1"
    property bool nested: false
    property bool ready: !backend || safe
    signal recovery(string message)
    readonly property string python: Quickshell.env("KORSI_GIO_PYTHON") || ""
    readonly property string services: Quickshell.env("KORSI_ROOT") + "/session/services.py"
    Component.onCompleted: {
        Performance.available = !!backend && !safe
        Designs.canBrowse = !!backend && !safe && !!python
    }

    function parse(text) {
        try { return JSON.parse(text) } catch (error) { return null }
    }

    Connections {
        target: Profiles
        function onSaveRequested(json) {
            writer.exec([root.backend, "profile", root.nested ? "commit-session" : "commit", json, JSON.stringify(Profiles.saved)])
        }
    }
    Process {
        id: reader
        running: !!root.backend && !root.safe
        command: [root.backend, "profile", "inspect"]
        stdout: StdioCollector { id: result }
        // Quickshell 0.3.1's tooling metadata omits QProcess::ExitStatus.
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const state = status === 0 && code === 0 ? root.parse(result.text) : null
            Designs.connected = !!state
            if (state) Designs.load(state.library)
            Profiles.previous = state && Profiles.valid(state.previous) ? state.previous : null
            Profiles.persistent = !!state && Profiles.load(state.current)
            Profiles.damaged = !!state && !Profiles.persistent
            root.ready = true
            if (!Profiles.persistent) root.recovery("Using temporary defaults. Open Profiles in Lahaf Studio for recovery.")
            else if (Designs.damaged) root.recovery("Can’t read the library. Check Profiles in Lahaf Studio.")
        }
        onRunningChanged: if (!running && !root.ready) {
            root.ready = true
            root.recovery("Profile service unavailable. Changes are temporary.")
        }
    }
    Process {
        id: writer
        stdout: StdioCollector { id: saved }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const result = status === 0 && code === 0 ? root.parse(saved.text) : null
            Profiles.complete(!!result && result.saved === true, result)
        }
        onRunningChanged: if (!running && Profiles.saving) Profiles.complete(false)
    }
    Connections {
        target: Designs
        function onRequested(args) { transfer.exec([root.backend, "profile"].concat(args)) }
        function onBrowseRequested(saving) {
            chooser.exec([root.python, "-I", root.services, saving ? "save" : "open"])
        }
        function onCancelBrowse() {
            if (chooser.running) chooser.write("cancel\n")
        }
    }
    Process {
        id: chooser
        stdinEnabled: true
        stdout: StdioCollector { id: selection }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            Designs.picked(!code && !status ? root.parse(selection.text) : null)
        }
        onRunningChanged: if (!running && Designs.browsing) Designs.picked(null)
    }
    Process {
        id: transfer
        stdout: StdioCollector { id: output }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            Designs.finish(status === 0 && code === 0, root.parse(output.text))
        }
        onRunningChanged: if (!running && Designs.pending) Designs.finish(false, null)
    }
    Process {
        command: [root.backend, "performance", "watch"]
        running: Performance.active
        stdout: SplitParser {
            onRead: data => { if (data) Performance.record(root.parse(data)) }
        }
        onRunningChanged: if (!running && Performance.active) Performance.failed = true
    }
}
