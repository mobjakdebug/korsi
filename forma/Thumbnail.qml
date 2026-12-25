import QtQuick

// A small decode size keeps wallpaper grids independent of source resolution.
// Paint the corners with a matching inset stroke instead of a live effect layer.
Item {
    id: root
    required property url source
    property int corners: 8
    property color surround: Style.bg
    property bool selected: false
    property bool highlighted: false
    property int resolution: 512
    property string caption: ""
    property bool showCheck: true

    Image {
        anchors.fill: parent
        source: root.source
        sourceSize.width: root.resolution
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        retainWhileLoading: true
        clip: true
    }
    Rectangle {
        anchors.fill: parent
        visible: !!root.caption
        gradient: Gradient {
            GradientStop { position: 0.32; color: "transparent" }
            GradientStop { position: 0.78; color: "#94040412" }
            GradientStop { position: 1; color: "#c0040412" }
        }
    }
    Label {
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: 12; bottomMargin: 9 }
        text: root.caption
        size: 13
        weight: Font.DemiBold
        color: "white"
    }
    Rectangle {
        readonly property int inset: Math.ceil(root.corners * 0.55)
        anchors.fill: parent
        anchors.margins: -inset
        radius: root.corners + inset
        color: "transparent"
        border.width: inset
        border.color: root.surround
    }
    Rectangle {
        anchors.fill: parent
        radius: root.corners
        color: "transparent"
        border.width: root.selected || root.highlighted ? 2 : 1
        border.color: root.selected ? Style.accent : root.highlighted ? Style.text : Style.divider
    }
    CheckMark {
        visible: root.selected && root.showCheck
        anchors { top: parent.top; right: parent.right; margins: 9 }
    }
}
