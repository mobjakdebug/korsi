import QtQuick
import QtQuick.Controls.impl as Impl
import "../forma" as F

Item {
    id: root
    required property var app
    property int size: 36
    width: size; height: size
    readonly property string category: app ? (app.id + " " + app.generic + " " + app.icon).toLowerCase() : ""
    readonly property string fallback: {
        if (/firefox/.test(category)) return "firefox"
        if (/terminal|foot|ptyxis|konsole|alacritty|kitty/.test(category)) return "utilities-terminal"
        if (/file manager|nautilus|thunar|dolphin/.test(category)) return "folder-blue"
        if (/text editor|mousepad|gedit|kate/.test(category)) return "accessories-text-editor"
        if (/image viewer|loupe|ristretto|gwenview/.test(category)) return "multimedia-photo-viewer"
        return ""
    }
    readonly property string icon: app ? app.icon || "" : ""
    Impl.IconImage {
        id: picture
        anchors.fill: parent
        color: "transparent"
        name: root.icon.includes("/") ? "" : root.icon
        source: root.icon.startsWith("/") ? "file://" + root.icon : root.fallback ? F.Style.asset("icons/papirus/" + root.fallback + ".svg") : ""
        sourceSize: Qt.size(root.size, root.size)
        fillMode: Image.PreserveAspectFit
    }
    Rectangle {
        anchors.fill: parent
        visible: picture.status !== Image.Ready
        radius: Math.round(root.size * 0.25)
        color: F.Style.selection
        F.Icon { anchors.centerIn: parent; symbol: "app-window"; size: Math.round(root.size * 0.64); color: F.Style.accent }
    }
}
