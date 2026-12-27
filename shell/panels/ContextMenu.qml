pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: menu
    property bool nested: false
    function customize(page) {
        if (nested) {
            Session.studioPage = page
            Live.panel = "studio"
        } else Session.customize(page)
    }
    implicitWidth: 246
    implicitHeight: contents.implicitHeight + 16
    Column {
        id: contents
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
        component RowButton: F.MenuRow { width: contents.width; height: 38; size: 13 }
        RowButton {
            objectName: "customize"; text: "Customize"; symbol: "palette"; suffix: (menu.nested ? "Alt+" : "Ctrl+") + Session.studioKey
            onClicked: menu.customize("appearance")
        }
        RowButton {
            objectName: "change-layout"; text: "Change layout"; symbol: "layout-dashboard"
            onClicked: menu.customize("layout")
        }
        RowButton {
            text: "Desktop widgets"; symbol: "grid-2x2"
            onClicked: menu.customize("widgets")
        }
        RowButton {
            text: "Profiles"; symbol: "layers"
            onClicked: menu.customize("profiles")
        }
        Item {
            width: parent.width; height: 9
            Rectangle { width: parent.width; height: 1; color: F.Style.divider; anchors.centerIn: parent }
        }
        RowButton {
            objectName: "context-overview"; text: "Overview"; symbol: "columns-2"; suffix: menu.nested ? "Alt+O" : "Ctrl+Tab"
            onClicked: menu.nested ? Live.command(["niri", "overview"]) : Session.togglePanel("overview")
        }
        RowButton {
            objectName: "context-settings"; text: "Settings"; symbol: "settings-2"; suffix: menu.nested ? "Alt+P" : "Ctrl+Shift+S"
            onClicked: menu.nested ? Live.toggle("settings", Live.output) : Session.settings()
        }
        RowButton {
            visible: menu.nested; text: "Displays"; symbol: "monitor"; suffix: "Alt+D"
            onClicked: Live.toggle("displays", Live.output)
        }
        RowButton {
            visible: !menu.nested; text: "About Korsi"; symbol: "info"
            onClicked: Session.open("welcome")
        }
    }
}
