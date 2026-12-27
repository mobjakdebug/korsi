import QtQuick
import "../forma" as F
import "../shell/models"

Row {
    id: root
    readonly property int level: Live.devices ? Live.devices.battery : -1
    readonly property bool charging: !!Live.devices && Live.devices.charging
    readonly property string symbol: charging ? "battery-charging" : level <= 5 ? "battery"
        : level < 34 ? "battery-low" : level < 67 ? "battery-medium" : "battery-full"
    readonly property color ink: level <= 15 && !charging ? F.Style.danger : F.Style.text
    spacing: 5
    Accessible.role: Accessible.StaticText
    Accessible.name: level < 0 ? "" : (charging ? "Charging, " : "Battery, ") + level + "%"
    F.Icon { symbol: root.symbol; size: 20; color: root.ink }
    F.Label {
        anchors.verticalCenter: parent.verticalCenter
        text: root.level + "%"; size: 13; weight: Font.Medium; color: root.ink
    }
}
