import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: root
    property string prefix: "scale-"
    implicitHeight: 34
    F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Interface scale"; weight: Font.Medium }
    Row {
        anchors.right: parent.right; spacing: 4
        F.Action {
            objectName: root.prefix + "down"; symbol: "minus"; hint: "Smaller interface"
            enabled: Profiles.draft.uiScale > Profiles.ranges.uiScale[0]
            onClicked: Profiles.edit("uiScale", Math.max(Profiles.ranges.uiScale[0], Profiles.draft.uiScale - 5))
            onEnabledChanged: if (!enabled && focus && root.enabled) reset.forceActiveFocus(Qt.TabFocusReason)
        }
        F.Action {
            id: reset
            objectName: root.prefix + "default"; text: Profiles.draft.uiScale + "%"; width: 76; height: 32
            hint: "Reset to 100%"; Accessible.description: hint
            onClicked: Profiles.edit("uiScale", 100)
        }
        F.Action {
            objectName: root.prefix + "up"; symbol: "plus"; hint: "Larger interface"
            enabled: Profiles.draft.uiScale < Profiles.ranges.uiScale[1]
            onClicked: Profiles.edit("uiScale", Math.min(Profiles.ranges.uiScale[1], Profiles.draft.uiScale + 5))
            onEnabledChanged: if (!enabled && focus && root.enabled) reset.forceActiveFocus(Qt.TabFocusReason)
        }
    }
}
