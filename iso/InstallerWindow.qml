import QtQuick
import "../forma" as F

// Leave space for the host's panels and window frame. F11 uses the whole screen.
Window {
    minimumWidth: 380; minimumHeight: 350
    width: Math.max(minimumWidth, Math.floor(Screen.width * 0.9))
    height: Math.max(minimumHeight, Math.min(Screen.height - 64, Math.floor(Screen.height * 0.9)))
    color: F.Style.bg
    visible: true
}
