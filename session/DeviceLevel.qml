import QtQuick
import "../forma" as F
import "../shell/models"

// Shared by Quick settings and the full Settings panel. Only a reported
// device is adjustable; the preview uses its separate simulated levels.
Item {
    id: row
    required property bool sound
    readonly property var devices: Live.devices
    readonly property var audio: devices ? devices.audio : null
    readonly property bool available: sound ? !!audio : !!devices && devices.brightness >= 0
    readonly property int percent: !available ? 0 : sound ? Math.round(audio.volume * 100) : devices.brightness
    signal lostFocusTarget()
    onAvailableChanged: if (!available && (mute.focus || slider.focus)) lostFocusTarget()
    implicitHeight: 36
    F.Action {
        id: mute
        objectName: row.sound ? "live-mute" : "light-icon"
        flat: true; height: 36; width: 36; iconSize: 20
        enabled: row.available && row.sound
        opacity: row.available ? 1 : 0.46
        hint: !row.sound || !row.available ? "" : row.audio.muted ? "Unmute" : "Mute"
        symbol: !row.sound ? "sun" : !row.audio || row.audio.muted ? "volume-x" : row.percent < 45 ? "volume-1" : "volume-2"
        onClicked: row.audio.muted = !row.audio.muted
    }
    F.Slider {
        id: slider
        objectName: row.sound ? "live-volume" : "live-brightness"
        anchors { left: parent.left; leftMargin: 46; right: reading.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
        Accessible.name: row.sound ? "Volume" : "Brightness"
        enabled: row.available; opacity: enabled ? 1 : 0.38
        from: row.sound ? 0 : 1
        // Rejected writes must return to the reported level, even if the
        // device reading itself didn't change during the request.
        modelValue: !row.sound && row.available && row.devices.requestedBrightness || row.percent
        onEdited: newValue => {
            if (row.sound && row.audio) {
                row.audio.volume = newValue / 100
                if (newValue > 0) row.audio.muted = false
            } else if (!row.sound && row.available) row.devices.setBrightness(newValue)
        }
    }
    F.Label {
        id: reading
        anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
        text: !row.available ? (Live.devicesRequested ? "Unavailable" : "Disabled")
            : row.sound && row.audio.muted ? "Muted" : (slider.pressed ? Math.round(slider.value) : row.percent) + "%"
        size: 12; color: F.Style.muted; weight: Font.Medium
    }
}
