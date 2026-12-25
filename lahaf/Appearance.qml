pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    objectName: "appearance"
    readonly property int gap: width < 520 ? 8 : 12
    readonly property int columns: width < 486 ? 2 : 4
    readonly property int wallColumns: width < 486 ? 2 : 3
    spacing: 20

    Column {
        width: parent.width
        spacing: 12
        F.Label { text: "Color theme"; size: 15; weight: Font.DemiBold }
        Grid {
            columns: root.columns; spacing: root.gap
            Repeater {
                model: F.Style.palettes
                F.Tile {
                    id: theme
                    required property var modelData
                    required property int index
                    readonly property bool chosen: Profiles.draft.theme === modelData.id
                    objectName: "theme-" + modelData.id
                    width: Math.floor((root.width + root.gap) / root.columns) - root.gap
                    height: 88
                    corners: 10
                    text: modelData.name
                    Accessible.role: Accessible.RadioButton
                    Accessible.checked: chosen
                    onClicked: Profiles.edit("theme", modelData.id)
                    background: Rectangle {
                        radius: theme.corners
                        color: theme.modelData.panel
                        border.width: theme.chosen || theme.hovered || theme.visualFocus ? 2 : 1
                        border.color: theme.chosen ? F.Style.accent : theme.hovered || theme.visualFocus ? F.Style.text : F.Style.border
                    }
                    F.Icon {
                        anchors { left: parent.left; top: parent.top; margins: 14 }
                        symbol: ["moon", "sun", "waves", "contrast"][theme.index]
                        color: theme.modelData.accent
                        size: 22
                    }
                    F.CheckMark {
                        visible: theme.chosen
                        anchors { right: parent.right; top: parent.top; margins: 12 }
                    }
                    F.Label {
                        id: title
                        anchors { left: parent.left; bottom: parent.bottom; margins: 14 }
                        text: theme.text; weight: Font.DemiBold; size: 14
                        color: theme.modelData.text
                    }
                    Row {
                        visible: theme.width > title.implicitWidth + implicitWidth + 36
                        anchors { right: parent.right; rightMargin: 12; verticalCenter: title.verticalCenter }
                        spacing: -4
                        Repeater {
                            model: [theme.modelData.raised, theme.modelData.secondary, theme.modelData.accent]
                            Rectangle {
                                required property string modelData
                                width: 15; height: width; radius: width / 2
                                color: modelData
                                border.color: theme.modelData.panel
                            }
                        }
                    }
                }
            }
        }
    }

    Column {
        width: parent.width
        spacing: 12
        Item {
            width: parent.width; height: 34
            F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Wallpaper"; size: 15; weight: Font.DemiBold }
            F.Choice {
                objectName: "variant"
                label: "Wallpaper variant"
                anchors.right: parent.right
                cellWidth: root.width < 470 ? 45 : 76
                value: Profiles.draft.variant
                options: [
                    {id: "auto", name: "Auto", symbol: "sun-moon", hint: "Follow the theme", iconOnly: root.width < 470},
                    {id: "light", name: "Light", symbol: "sun", hint: "Use the light wallpaper", iconOnly: root.width < 470},
                    {id: "dark", name: "Dark", symbol: "moon", hint: "Use the dark wallpaper", iconOnly: root.width < 470}
                ]
                onPicked: value => Profiles.edit("variant", value)
            }
        }
        Grid {
            columns: root.wallColumns; spacing: root.gap
            Repeater {
                model: Profiles.wallpapers
                F.Tile {
                    id: wallpaper
                    required property string modelData
                    readonly property bool chosen: Profiles.draft.wallpaper === modelData.toLowerCase()
                    objectName: "wall-" + modelData.toLowerCase()
                    width: Math.floor((root.width + root.gap) / root.wallColumns) - root.gap
                    height: Math.min(166, Math.round(width * 0.54))
                    text: modelData
                    Accessible.role: Accessible.RadioButton
                    Accessible.checked: chosen
                    onClicked: Profiles.edit("wallpaper", modelData.toLowerCase())
                    F.Thumbnail {
                        anchors.fill: parent
                        source: F.Style.preview(wallpaper.modelData, Profiles.lightWallpaper)
                        caption: wallpaper.modelData
                        selected: wallpaper.chosen
                        highlighted: wallpaper.hovered || wallpaper.visualFocus
                        corners: 10
                    }
                }
            }
        }
    }
}
