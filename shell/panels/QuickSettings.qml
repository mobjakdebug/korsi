pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../components"
import "../models"

Item {
    id: root
    implicitWidth: 382
    implicitHeight: 402
    Accessible.role: Accessible.Dialog
    Accessible.name: "Quick settings"
    component Switch: F.Tile {
        id: toggle
        required property string symbol
        required property string subtext
        width: 166; height: 64
        corners: 10
        idle: F.Style.surface; highlight: F.Style.raised
        Accessible.role: Accessible.CheckBox
        checked: active
        Accessible.description: subtext
        F.Icon {
            anchors { left: parent.left; leftMargin: 13; verticalCenter: parent.verticalCenter }
            symbol: toggle.symbol
            size: 20; color: toggle.active ? F.Style.accent : F.Style.muted
        }
        Column {
            anchors { left: parent.left; leftMargin: 44; verticalCenter: parent.verticalCenter }
            spacing: 3
            F.Label { text: toggle.text; weight: Font.DemiBold; size: 13; color: toggle.active ? F.Style.accent : F.Style.text }
            F.Label { text: toggle.subtext; size: 12; color: F.Style.muted }
        }
    }
    Column {
        x: 20; y: 18; width: 342
        spacing: root.height < 400 ? 12 : 15
        Item {
            width: parent.width; height: 32
            F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Quick settings"; size: 20; weight: Font.DemiBold }
            F.Action { anchors.right: parent.right; flat: true; symbol: "settings-2"; hint: "Open Settings"; onClicked: Session.settings() }
        }
        Grid {
            columns: 2; spacing: 10
            Switch {
                objectName: "quick-wifi"; text: "Wi-Fi"; active: Session.wifi
                subtext: active ? "On" : "Off"; symbol: active ? "wifi" : "wifi-off"
                onClicked: Session.wifi = !Session.wifi
            }
            Switch {
                objectName: "quick-bluetooth"; text: "Bluetooth"; active: Session.bluetooth
                subtext: active ? "On" : "Off"; symbol: "bluetooth"
                onClicked: Session.bluetooth = !Session.bluetooth
            }
            Switch {
                objectName: "quick-dnd"; text: "Do not disturb"; active: Session.dnd
                subtext: active ? "Quiet" : "Off"; symbol: active ? "bell-off" : "bell"
                Component.onCompleted: forceActiveFocus(Qt.TabFocusReason)
                onClicked: Session.dnd = !Session.dnd
            }
            Switch {
                objectName: "quick-saver"; text: "Power saver"; active: Session.powerSaver
                subtext: active ? "Effects paused" : "Balanced"; symbol: "leaf"
                onClicked: Session.powerSaver = !Session.powerSaver
            }
        }
        Level { objectName: "quick-volume"; width: parent.width }
        Level { objectName: "quick-brightness"; width: parent.width; audio: false }
        Rectangle { width: parent.width; height: 1; color: F.Style.divider }
        F.MenuRow {
            width: parent.width; height: 30
            text: F.Style.palette.name; suffix: "Edit theme"; symbol: "palette"; inset: 6
            Accessible.description: suffix
            onClicked: Session.customize("appearance")
        }
        F.Label { text: "Preview only · Your device settings stay unchanged."; size: 12; color: F.Style.muted }
    }
}
