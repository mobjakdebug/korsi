//@ pragma AppId org.korsi.Preview
import QtQuick
import Quickshell
import "shell"
import "shell/host"
import "shell/models"

ShellRoot {
    // Replacing the package must not reload an unsaved Studio draft.
    settings.watchFiles: false
    ProfileBridge {
        id: host
        onRecovery: message => Session.notify("Profile recovery", message, "welcome")
    }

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
            enabled: host.ready
            initialView: Quickshell.env("KORSI_VIEW") || "customize"
        }
    }

    Connections {
        target: Session
        function onFullscreenRequested() { window.fullscreen = !window.fullscreen }
        function onExitRequested() { Qt.quit() }
    }
}
