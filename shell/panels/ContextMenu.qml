pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    implicitWidth: 246
    implicitHeight: contents.implicitHeight + 16
    Column {
        id: contents
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
        component RowButton: F.MenuRow { width: contents.width; height: 38; size: 13 }
        RowButton {
            objectName: "customize"; text: "Customize"; symbol: "palette"; suffix: "Ctrl+,"
            onClicked: Session.customize()
        }
        RowButton {
            objectName: "change-layout"; text: "Change layout"; symbol: "layout-dashboard"
            onClicked: Session.customize("layout")
        }
        RowButton {
            text: "Desktop widgets"; symbol: "grid-2x2"
            onClicked: Session.customize("widgets")
        }
        Item {
            width: parent.width; height: 9
            Rectangle { width: parent.width; height: 1; color: F.Style.divider; anchors.centerIn: parent }
        }
        RowButton {
            objectName: "context-overview"; text: "Overview"; symbol: "columns-2"; suffix: "Ctrl+Tab"
            onClicked: Session.togglePanel("overview")
        }
        RowButton {
            text: "Settings"; symbol: "settings-2"; suffix: "Ctrl+Shift+S"
            onClicked: Session.settings()
        }
        RowButton {
            text: "About Korsi"; symbol: "info"
            onClicked: Session.open("welcome")
        }
    }
}
