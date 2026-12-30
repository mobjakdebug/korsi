import QtQuick
import Quickshell
import "iso"
import "forma" as F

ShellRoot {
    settings.watchFiles: false
    FloatingWindow {
        title: plan.fa ? "کرسی · طرح دیسک" : "Korsi · Disk planner"
        minimumSize: Qt.size(380, 370)
        implicitWidth: Math.min(780, screen.width - 48)
        implicitHeight: Math.min(640, screen.height - 48)
        color: F.Style.bg; visible: true
        onClosed: Qt.quit()
        InstallPlan {
            id: plan
            anchors.fill: parent
            sample: Quickshell.env("KORSI_PLAN") !== "lab"
            consoleSession: Quickshell.env("KORSI_CONSOLE") === "1"
            onDismiss: Qt.quit()
            onPrintPlan: Qt.exit(42)
        }
    }
}
