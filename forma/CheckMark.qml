import QtQuick

Rectangle {
    property int size: 20
    width: size
    height: size
    radius: size / 2
    color: Style.accent
    Icon {
        anchors.centerIn: parent
        symbol: "check"
        size: parent.size - 6
        color: Style.accentInk
    }
}
