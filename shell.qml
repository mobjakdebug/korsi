//@ pragma AppId org.korsi.Preview
import QtQuick
import Quickshell
import Quickshell.Io
import "shell"
import "shell/models"

ShellRoot {
    id: host
    readonly property string backend: Quickshell.env("KORSI_BACKEND") || ""
    property bool ready: !backend

    // A normal toplevel, never an exclusive layer or input grab on the host.
    FloatingWindow {
        id: window
        title: "Korsi Desktop · Aurora preview"
        minimumSize: Qt.size(720, 500)
        implicitWidth: Math.min(1440, screen.width - 64)
        implicitHeight: Math.min(900, screen.height - 80)
        color: "#14161B"
        visible: true
        onClosed: Qt.quit()
        Desktop {
            anchors.fill: parent
            enabled: host.ready
            initialView: Quickshell.env("KORSI_VIEW") || "customize"
        }
    }

    Connections {
        target: Session
        function onFullscreenRequested() { window.fullscreen = !window.fullscreen }
        function onExitRequested() { Qt.quit() }
    }
    Connections {
        target: Profiles
        function onSaveRequested(json) {
            writer.exec([host.backend, "profile", "save", json])
        }
    }
    Process {
        id: reader
        running: !!host.backend
        command: [host.backend, "profile", "export"]
        stdout: StdioCollector { id: result }
        // Quickshell 0.3.1's tooling metadata omits QProcess::ExitStatus.
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            let ok = false
            try {
                ok = status === 0 && code === 0 && Profiles.load(JSON.parse(result.text))
            } catch (error) { console.warn("Profile could not be read:", error) }
            Profiles.persistent = ok
            host.ready = true
            if (!ok) Session.notify("Profile recovery", "Using defaults for this session. Check ./korsi doctor.", "welcome")
        }
        onRunningChanged: if (!running && !host.ready) {
            host.ready = true
            Session.toast("Profile service unavailable. Changes are temporary.")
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
