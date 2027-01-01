import QtQuick
import Quickshell
import "iso"
import "forma" as F

ShellRoot {
    settings.watchFiles: false
    FloatingWindow {
        title: plan.fa ? "کرسی · طرح دیسک" : "Korsi · Disk planner"
        minimumSize: Qt.size(380, 370)
        implicitWidth: Math.max(380, Math.floor(screen.width * 0.9))
        implicitHeight: Math.max(370, Math.min(screen.height - 64, Math.floor(screen.height * 0.9)))
        fullscreen: plan.consoleSession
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
