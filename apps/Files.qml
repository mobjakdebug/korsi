pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: files
    objectName: "files"
    readonly property bool wallpaper: Session.filesPlace === "wallpapers"
    readonly property var marks: ["korsi", "wordmark-light", "korsi-light", "korsi-dark", "distributor-logo", "boot-splash"]
    readonly property var entries: wallpaper ? Profiles.wallpapers : marks

    Row {
        x: 16; y: 12; spacing: 4
        F.Action { objectName: "files-wallpapers"; text: "Wallpapers"; symbol: "image"; flat: true; selected: files.wallpaper; onClicked: Session.filesPlace = "wallpapers" }
        F.Action { objectName: "files-brand"; text: "Brand"; symbol: "shapes"; flat: true; selected: !files.wallpaper; onClicked: Session.filesPlace = "brand" }
    }
    F.Label {
        visible: files.width > 520
        anchors.right: parent.right; anchors.rightMargin: 24; y: 23
        text: "Bundled files · Read only"; size: 12; color: F.Style.muted
    }
    Rectangle { y: 60; height: 1; width: parent.width; color: F.Style.divider }
    F.ScrollPane {
        id: pane
        anchors.fill: parent; anchors.topMargin: 60
        inset: 20
        Grid {
            id: grid
            columns: Math.min(6, Math.max(2, Math.floor(pane.body.width / 180)))
            spacing: 14
            Repeater {
                model: files.entries
                F.Tile {
                    id: tile
                    required property int index
                    required property string modelData
                    readonly property bool isMark: files.marks.includes(modelData)
                    width: Math.floor((pane.body.width + grid.spacing) / grid.columns) - grid.spacing
                    height: Math.round(width * .54) + 36
                    text: modelData
                    objectName: "file-" + modelData.toLowerCase()
                    onClicked: {
                        if (files.wallpaper) Session.showPhoto(index)
                        else brandPreview.asset = modelData
                    }
                    F.Thumbnail {
                        visible: !tile.isMark
                        width: parent.width; height: parent.height - 36
                        source: tile.isMark ? "" : F.Style.preview(tile.modelData, Profiles.lightWallpaper)
                        highlighted: tile.hovered || tile.visualFocus
                    }
                    Rectangle {
                        visible: tile.isMark
                        width: parent.width; height: parent.height - 36; radius: 8
                        color: tile.modelData === "korsi-dark" ? "#F7F8FB" : "#20222a"
                        Image {
                            anchors { fill: parent; margins: 20 }
                            source: tile.isMark ? F.Style.asset("brand/" + tile.modelData + ".svg") : ""
                            fillMode: Image.PreserveAspectFit
                            sourceSize.width: 192
                        }
                    }
                    F.Label {
                        width: parent.width - 10; anchors.horizontalCenter: parent.horizontalCenter
                        y: parent.height - 28
                        horizontalAlignment: Text.AlignHCenter
                        text: tile.modelData + (files.wallpaper ? ".webp" : ".svg"); size: 13
                    }
                }
            }
        }
    }
    Rectangle {
        id: brandPreview
        property string asset: ""
        visible: !!asset
        anchors { fill: parent; margins: 2; bottomMargin: 12 }
        color: F.Style.bg
        MouseArea { anchors.fill: parent; onClicked: brandPreview.asset = "" }
        F.Action { x: 16; y: 8; symbol: "arrow-left"; text: "Brand"; flat: true; onClicked: brandPreview.asset = "" }
        F.Label { anchors.horizontalCenter: parent.horizontalCenter; y: 18; text: brandPreview.asset + ".svg"; color: F.Style.muted }
        Rectangle {
            anchors { fill: parent; margins: 20; topMargin: 56 }
            radius: 8; color: brandPreview.asset === "korsi-dark" ? "#F7F8FB" : "#20222a"
            Image {
                anchors { fill: parent; margins: 40 }
                source: brandPreview.asset ? F.Style.asset("brand/" + brandPreview.asset + ".svg") : ""
                fillMode: Image.PreserveAspectFit; sourceSize.width: 700
            }
        }
    }
}
