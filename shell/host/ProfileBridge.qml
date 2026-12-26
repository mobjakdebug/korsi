import QtQuick
import Quickshell
import Quickshell.Io
import "../models"

Scope {
    id: root
    readonly property string backend: Quickshell.env("KORSI_BACKEND") || ""
    property bool ready: !backend
    signal recovery(string message)

    Connections {
        target: Profiles
        function onSaveRequested(json) {
            writer.exec([root.backend, "profile", "save", json])
        }
    }
    Process {
        id: reader
        running: !!root.backend
        command: [root.backend, "profile", "export"]
        stdout: StdioCollector { id: result }
        // Quickshell 0.3.1's tooling metadata omits QProcess::ExitStatus.
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            let ok = false
            try {
                ok = status === 0 && code === 0 && Profiles.load(JSON.parse(result.text))
            } catch (error) { console.warn("Profile could not be read:", error) }
            Profiles.persistent = ok
            root.ready = true
            if (!ok) root.recovery("Using temporary defaults. Check ./korsi doctor.")
        }
        onRunningChanged: if (!running && !root.ready) {
            root.ready = true
            root.recovery("Profile service unavailable. Changes are temporary.")
        }
    }
    Process {
        id: writer
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            Profiles.complete(status === 0 && code === 0)
        }
        onRunningChanged: if (!running && Profiles.saving) Profiles.complete(false)
    }
}
