pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    objectName: "appearance"
    readonly property int gap: width < 520 ? 8 : 12
    readonly property int columns: width < 530 ? 2 : 4
    readonly property int wallColumns: width < 300 ? 2 : 3
    spacing: 14

    Column {
        width: parent.width
        spacing: 10
        F.Label { text: "Color theme"; size: 14; weight: Font.DemiBold }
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
                    height: root.columns === 2 ? 52 : 78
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
                        x: 12; y: root.columns === 2 ? 16 : 12
                        symbol: ["moon", "sun", "waves", "contrast"][theme.index]
                        color: theme.modelData.accent
                        size: 20
                    }
                    F.CheckMark {
                        visible: theme.chosen
                        anchors { right: parent.right; rightMargin: 10 }
                        y: root.columns === 2 ? (theme.height - height) / 2 : 10
                    }
                    F.Label {
                        id: title
                        x: root.columns === 2 ? 40 : 12
                        y: root.columns === 2 ? (theme.height - height) / 2 : theme.height - height - 12
                        text: theme.text; weight: Font.DemiBold; size: 13
                        color: theme.modelData.text
                    }
                    Row {
                        visible: root.columns === 4 && theme.width > title.implicitWidth + implicitWidth + 36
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

    Item {
        width: parent.width; height: 34
        F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Accent"; weight: Font.DemiBold }
        Row {
            anchors.right: parent.right; spacing: 5
            Repeater {
                model: Profiles.choices.accent
                F.Tile {
                    id: accent
                    required property string modelData
                    objectName: "accent-" + modelData
                    width: 34; height: 34; corners: 17
                    enabled: !F.Style.contrast || modelData === "auto"
                    text: modelData === "auto" ? "Theme accent" : modelData[0].toUpperCase() + modelData.slice(1)
                    hint: F.Style.contrast ? "Contrast uses its own accent" : text
                    Accessible.role: Accessible.RadioButton
                    Accessible.checked: modelData === (F.Style.contrast ? "auto" : Profiles.draft.accent)
                    onClicked: Profiles.edit("accent", modelData)
                    Rectangle {
                        anchors.centerIn: parent
                        width: 30; height: 30; radius: 15; color: "transparent"
                        border.width: accent.Accessible.checked ? 2 : 0; border.color: F.Style.accent
                        Rectangle {
                            anchors.centerIn: parent
                            width: 22; height: 22; radius: 11
                            color: accent.modelData === "auto" ? F.Style.surface : F.Style.accentFor(F.Style.palette, accent.modelData)
                            F.Icon { anchors.centerIn: parent; visible: accent.modelData === "auto"; symbol: "palette"; size: 15 }
                            F.Icon { anchors.centerIn: parent; visible: accent.modelData !== "auto" && accent.Accessible.checked; symbol: "check"; color: F.Style.accentInk; size: 15 }
                        }
                    }
                }
            }
        }
    }
    Column {
        width: parent.width
        spacing: 10
        Item {
            width: parent.width; height: 34
            F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Wallpaper"; size: 14; weight: Font.DemiBold }
            F.Choice {
                objectName: "variant"
                label: "Wallpaper variant"
                anchors.right: parent.right
                cellWidth: root.width < 310 ? 45 : root.width < 470 ? 58 : 76
                value: Profiles.draft.variant
                options: [
                    {id: "auto", name: "Auto", symbol: root.width < 310 || root.width >= 470 ? "sun-moon" : "", hint: "Follow the theme", iconOnly: root.width < 310},
                    {id: "light", name: "Light", symbol: root.width < 310 || root.width >= 470 ? "sun" : "", hint: "Use the light wallpaper", iconOnly: root.width < 310},
                    {id: "dark", name: "Dark", symbol: root.width < 310 || root.width >= 470 ? "moon" : "", hint: "Use the dark wallpaper", iconOnly: root.width < 310}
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
                    height: Math.min(166, Math.max(68, Math.round(width * 0.58)))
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
    Rectangle { width: parent.width; height: 1; color: F.Style.divider }
    Item {
        width: parent.width; height: 34
        F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Interface font"; weight: Font.Medium }
        F.Choice {
            anchors.right: parent.right; objectName: "option-font"; label: "Interface font"; cellWidth: 84
            value: Profiles.draft.font
            options: [{id: "inter", name: "Inter"}, {id: "vazirmatn", name: "Vazirmatn"}]
            onPicked: value => Profiles.edit("font", value)
        }
    }
    Item {
        width: parent.width; height: 34
        F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Interface scale"; weight: Font.Medium }
        Row {
            anchors.right: parent.right; spacing: 4
            F.Action {
                objectName: "scale-down"; symbol: "minus"; hint: "Smaller interface"; enabled: Profiles.draft.uiScale > Profiles.ranges.uiScale[0]
                onClicked: Profiles.edit("uiScale", Math.max(Profiles.ranges.uiScale[0], Profiles.draft.uiScale - 5))
            }
            F.Action {
                objectName: "scale-default"; text: Profiles.draft.uiScale + "%"; width: 76; height: 32; hint: "Reset to 100%"
                onClicked: Profiles.edit("uiScale", 100)
            }
            F.Action {
                objectName: "scale-up"; symbol: "plus"; hint: "Larger interface"; enabled: Profiles.draft.uiScale < Profiles.ranges.uiScale[1]
                onClicked: Profiles.edit("uiScale", Math.min(Profiles.ranges.uiScale[1], Profiles.draft.uiScale + 5))
            }
        }
    }
    F.Label {
        width: parent.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap
        text: "Scale affects Korsi controls. It’s capped on small screens to keep the editor usable."
    }
}
