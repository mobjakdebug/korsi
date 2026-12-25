pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import "../forma" as F
import "../shell/models"

Column {
    id: root
    spacing: 18
    F.Label {
        width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
        text: Profiles.persistent ? "Apply saves the active profile to this account. Copies are kept until you close the preview."
                                  : "This preview keeps profiles in memory until you close it."
    }
    Row {
        spacing: 8
        F.Action {
            objectName: "copy-profile"
            text: "Save a copy"; symbol: "copy"
            enabled: Profiles.copies.length < 12
            hint: enabled ? "Copy the current design" : "This preview keeps up to 12 copies."
            onClicked: Profiles.duplicate()
        }
        F.Action {
            objectName: "discard-profile"
            text: "Revert"; symbol: "undo-2"; enabled: Profiles.dirty
            onClicked: Profiles.change(Profiles.saved)
        }
        F.Action {
            objectName: "default-profile"
            text: "Defaults"; symbol: "rotate-ccw"; enabled: !Profiles.equal(Profiles.defaults, Profiles.draft)
            onClicked: Profiles.change(Profiles.defaults)
        }
    }
    F.Label { text: "Session copies"; weight: Font.DemiBold; size: 15 }
    F.Label {
        width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted
        text: "Save a copy before you try a different look. Select it here to preview it again."
        visible: Profiles.copies.length === 0
    }
    Repeater {
        model: Profiles.copies
        RowLayout {
            id: item
            required property var modelData
            required property int index
            width: root.width
            spacing: 12
            F.Tile {
                id: choose
                Layout.fillWidth: true; Layout.preferredHeight: 64
                text: item.modelData.name
                objectName: "use-copy-" + item.index
                onClicked: Profiles.change(item.modelData.data)
                Row {
                    anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
                    spacing: 14
                    F.Thumbnail {
                        width: 76; height: 44; corners: 6
                        readonly property var config: item.modelData.data
                        source: F.Style.preview(config.wallpaper, config.variant === "light" || (config.variant === "auto" && config.theme === "porcelain"))
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 4
                        F.Label { text: choose.text; weight: Font.DemiBold }
                        F.Label { text: item.modelData.data.layout + " · " + item.modelData.data.theme; size: 12; color: F.Style.muted }
                    }
                }
                F.CheckMark { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; visible: Profiles.equal(item.modelData.data, Profiles.draft) }
            }
            F.Action {
                objectName: "remove-copy-" + item.index
                flat: true; symbol: "trash-2"; hint: "Remove " + item.modelData.name; destructive: hovered
                onClicked: Profiles.copies = Profiles.copies.filter((_, i) => i !== item.index)
            }
        }
    }
}
