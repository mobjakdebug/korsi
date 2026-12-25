import QtQuick
import QtQuick.Layouts
import "../../forma" as F
import "../models"

RowLayout {
    id: root
    property bool audio: true
    readonly property int level: audio ? Session.volume : Session.brightness
    spacing: 12
    F.Action {
        objectName: root.objectName + "-button"
        flat: true
        symbol: root.audio ? Session.volume ? "volume-2" : "volume-x" : "sun"
        hint: root.audio ? Session.volume ? "Mute" : "Unmute" : "Full brightness"
        onClicked: {
            if (root.audio) Session.toggleMute()
            else Session.brightness = 100
        }
    }
    F.Slider {
        objectName: root.objectName + "-slider"
        Layout.fillWidth: true
        Accessible.name: root.audio ? "Volume" : "Brightness"
        from: root.audio ? 0 : 20
        to: 100
        value: root.level
        onMoved: {
            if (root.audio) Session.volume = Math.round(value)
            else Session.brightness = Math.round(value)
        }
    }
    F.Label {
        text: root.level + "%"; size: 13; color: F.Style.muted
        Layout.preferredWidth: 44
        horizontalAlignment: Text.AlignRight
    }
}
