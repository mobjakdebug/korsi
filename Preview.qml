import QtQuick
import "shell"
import "shell/models"

Window {
    id: window
    title: "Korsi Desktop · Aurora preview"
    minimumWidth: 720
    minimumHeight: 500
    width: Math.min(1440, Screen.width - 64)
    height: Math.min(900, Screen.height - 80)
    visible: true
    color: "#14161B"
    Desktop {
        anchors.fill: parent
        initialView: Qt.application.arguments[Qt.application.arguments.length - 1] || "customize"
    }
    Connections {
        target: Session
        function onFullscreenRequested() {
            if (window.visibility === Window.FullScreen) window.showNormal()
            else window.showFullScreen()
        }
        function onExitRequested() { window.close() }
    }
}
