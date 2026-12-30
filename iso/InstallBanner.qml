import QtQuick
import "../forma" as F

Item {
    id: root
    required property bool fa
    required property bool compact
    required property int pad
    required property string subtitle
    signal switchLanguage()
    implicitHeight: compact ? 72 : 108
    clip: true
    Image {
        anchors.fill: parent; source: F.Style.wallpaper("fold", false)
        fillMode: Image.PreserveAspectCrop; sourceSize.width: 1280
        verticalAlignment: Image.AlignVCenter
    }
    Rectangle { anchors.fill: parent; color: "#750C0B24" }
    Image {
        id: mark
        anchors { left: parent.left; leftMargin: root.pad; verticalCenter: parent.verticalCenter }
        width: root.compact ? 36 : 48; height: width
        source: F.Style.asset("brand/korsi.svg"); sourceSize: Qt.size(width, height)
    }
    Column {
        anchors { left: mark.right; leftMargin: 12; verticalCenter: parent.verticalCenter; right: language.left; rightMargin: 8 }
        spacing: 3
        F.Label {
            width: parent.width; horizontalAlignment: Text.AlignLeft
            text: root.fa ? "لینوکس کرسی" : "Korsi Linux"; color: "white"
            size: root.compact ? 19 : 23; weight: Font.Bold
        }
        F.Label {
            width: parent.width; horizontalAlignment: Text.AlignLeft
            text: root.subtitle
            size: root.compact ? 12 : 14; color: "#E1DDFF"; weight: Font.Medium
        }
    }
    F.Action {
        id: language
        objectName: "review-language"
        anchors { right: parent.right; rightMargin: root.pad; verticalCenter: parent.verticalCenter }
        text: root.fa ? "English" : "فارسی"; hint: "Ctrl+L"; hintBelow: true
        onClicked: root.switchLanguage()
    }
}
