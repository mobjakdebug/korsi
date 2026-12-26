pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    spacing: 20
    F.Label {
        text: "Choose a starting layout, then fine-tune its parts in the sidebar."
        width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
    }
    Grid {
        columns: 2
        spacing: 18
        Repeater {
            model: Profiles.layouts
            F.Tile {
                id: layout
                required property var modelData
                readonly property string layoutId: modelData.id
                readonly property bool canvas: layoutId === "canvas"
                readonly property bool edge: layoutId === "edge"
                readonly property bool focusMode: layoutId === "focus"
                readonly property bool chosen: Profiles.draft.layout === layoutId
                objectName: "layout-" + layoutId
                width: Math.floor((root.width - 18) / 2)
                height: screen.height + (root.width < 490 ? 70 : 54)
                text: modelData.name
                Accessible.role: Accessible.RadioButton
                Accessible.checked: chosen
                highlight: "transparent"
                onClicked: Profiles.preset(layoutId)
                Item {
                    id: screen
                    width: layout.width
                    height: Math.min(200, Math.round(width * .419))
                    F.Thumbnail {
                        anchors.fill: parent
                        source: F.Style.preview(Profiles.draft.wallpaper, Profiles.lightWallpaper)
                        selected: layout.chosen
                        showCheck: false
                        highlighted: layout.hovered || layout.visualFocus
                    }
                    Rectangle {
                        x: layout.focusMode ? parent.width * .18 : 6
                        width: layout.canvas ? parent.width * .25 : parent.width - x * 2
                        height: layout.edge ? 16 : layout.focusMode ? 7 : 10
                        y: layout.edge ? parent.height - height - 5 : 6
                        color: Session.chrome; radius: 3
                        Row {
                            anchors { left: parent.left; leftMargin: 5; verticalCenter: parent.verticalCenter }
                            spacing: 3
                            Repeater {
                                model: layout.edge ? 6 : 3
                                Rectangle {
                                    required property int index
                                    width: layout.edge ? 8 : index === 0 ? 7 : 3
                                    height: layout.edge ? 8 : 3; radius: 2
                                    color: index === 0 ? F.Style.accent : F.Style.muted
                                }
                            }
                        }
                    }
                    Rectangle {
                        visible: layout.canvas
                        anchors { right: parent.right; top: parent.top; margins: 6 }
                        color: Session.chrome; width: 49; height: 10; radius: 3
                    }
                    Rectangle {
                        visible: layout.canvas
                        anchors { left: parent.left; top: parent.top; margins: 18; topMargin: 26 }
                        color: Session.chrome; width: 65; height: 32; radius: 6
                        F.Label { text: Qt.formatTime(Session.now,"HH:mm"); size: 16; weight: Font.Medium; anchors.centerIn: parent }
                    }
                    Rectangle {
                        visible: layout.layoutId === "flow"
                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 7 }
                        color: Session.chrome; width: 84; height: 16; radius: 5
                        Row {
                            anchors.centerIn: parent; spacing: 4
                            Repeater {
                                model: 6
                                Rectangle {
                                    required property int index
                                    width: 9; height: 9; radius: 2.5
                                    color: index % 2 ? F.Style.accent : F.Style.muted
                                }
                            }
                        }
                    }
                }
                F.Label {
                    y: screen.height + 9
                    text: layout.modelData.name; size: 15; weight: Font.DemiBold
                    color: layout.chosen ? F.Style.accent : F.Style.text
                }
                F.Icon {
                    visible: layout.chosen; symbol: "check"; color: F.Style.accent
                    y: screen.height + 9; anchors.right: parent.right
                }
                F.Label {
                    width: parent.width; y: screen.height + 32
                    text: layout.modelData.description; size: 12; color: F.Style.muted
                    wrapMode: Text.WordWrap; maximumLineCount: 2
                }
            }
        }
    }
}
