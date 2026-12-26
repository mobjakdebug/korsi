pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

F.ScrollPane {
    id: stage
    objectName: "studio-preview"
    required property bool compact
    required property bool nested
    required property string pageTitle
    property bool comparing: false
    readonly property var design: comparing ? Profiles.saved : Profiles.draft
    signal returnRequested()
    inset: width < 440 ? 16 : 22
    spacing: 14
    bottomInset: 12
    Connections {
        target: Profiles
        function onDraftChanged() { stage.comparing = false }
        function onSavedChanged() { stage.comparing = false }
    }
    Item {
        width: stage.body.width; height: 32
        F.Label {
            text: stage.comparing ? "Applied design" : "Live preview"
            anchors.verticalCenter: parent.verticalCenter
            size: 17; weight: Font.DemiBold; font.letterSpacing: -.35
        }
        Row {
            anchors.right: parent.right; spacing: 6
            F.Action {
                objectName: "compare-design"
                height: 32; symbol: "columns-2"; iconSize: 15
                text: stage.comparing ? "Show draft" : "Compare"
                selected: stage.comparing
                hint: "Switch between the draft and your last applied design"
                enabled: Profiles.dirty
                onClicked: stage.comparing = !stage.comparing
            }
            F.Action {
                objectName: "hide-stage"; visible: stage.compact
                height: 32; symbol: "sliders-horizontal"; iconSize: 15
                text: stage.body.width >= 410 ? stage.pageTitle : ""
                hint: "Back to " + stage.pageTitle
                onClicked: stage.returnRequested()
            }
        }
    }
    MiniDesktop {
        objectName: "mini-desktop"
        // Leave the dock and bar reachable together on short screens.
        width: Math.min(stage.body.width, Math.max(312, Math.floor((stage.height - stage.inset - 56) / .6)))
        height: Math.round(width * 0.6)
        anchors.horizontalCenter: parent.horizontalCenter
        design: stage.design
        nested: stage.nested
        editable: !stage.comparing && !Profiles.busy
    }
    Item {
        width: stage.body.width; height: 22
        F.Label {
            text: "Layout"; size: 14; weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
        F.Label {
            text: F.Style.palettes.find(t => t.id === stage.design.theme).name + "  ·  "
                + Profiles.wallpapers.find(w => w.toLowerCase() === stage.design.wallpaper)
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            size: 12; color: F.Style.muted
        }
    }
    Row {
        id: presets
        width: stage.body.width; spacing: 8
        Repeater {
            model: Profiles.layouts
            F.Tile {
                id: preset
                required property var modelData
                readonly property string layoutId: modelData.id
                objectName: "preset-" + layoutId
                width: (presets.width - 3 * presets.spacing) / 4; height: 66
                active: stage.design.layout === layoutId
                text: modelData.name; corners: 10; idle: F.Style.surface
                Accessible.role: Accessible.RadioButton; Accessible.checked: active
                onClicked: { stage.comparing = false; Profiles.preset(layoutId) }
                Rectangle {
                    id: display
                    anchors.horizontalCenter: parent.horizontalCenter; y: 10
                    width: 40; height: 24; radius: 4
                    color: "transparent"; border.color: preset.active ? F.Style.accent : F.Style.muted
                    Rectangle {
                        x: preset.layoutId === "focus" ? 10 : 4; y: preset.layoutId === "edge" ? 17 : 4
                        width: preset.layoutId === "canvas" ? 11 : parent.width - 2 * x
                        height: 3; radius: 1.5; color: display.border.color
                    }
                    Rectangle {
                        visible: preset.layoutId === "flow" || preset.layoutId === "canvas"
                        x: preset.layoutId === "flow" ? 11 : 26; y: preset.layoutId === "flow" ? 17 : 4
                        width: preset.layoutId === "flow" ? 18 : 10; height: 3; radius: 1.5
                        color: display.border.color
                    }
                    Rectangle { visible: preset.layoutId === "canvas"; x: 4; y: 10; width: 11; height: 8; radius: 2; color: display.border.color; opacity: .5 }
                }
                F.Label {
                    anchors.horizontalCenter: parent.horizontalCenter; y: 40
                    text: preset.text; color: preset.active ? F.Style.accent : F.Style.text
                    size: 13; weight: Font.DemiBold
                }
            }
        }
    }
    F.Label {
        width: stage.body.width; color: F.Style.muted; wrapMode: Text.WordWrap; size: 13
        text: {
            if (stage.comparing) return "Showing the last applied design here. Your desktop still uses the draft."
            if (Session.studioPage === "widgets") return "Drag a widget to place it. Drag its corner to resize it."
            if (Session.studioPage === "windows") return "The sample windows show your gap, borders, corners and shadows."
            if (Session.studioPage === "bar") return "Drag the bar to the top or bottom. Reorder its modules in the controls."
            if (Session.studioPage === "dock") return "Drag the dock to the left, right or bottom edge."
            if (Session.studioPage === "profiles") return "Select a design to try it here. Apply makes it your desktop."
            if (Session.studioPage === "history") return "Select an edit to return to that point. Redo moves forward again."
            return "Select the wallpaper, bar, dock or a widget to edit it."
        }
    }
    Row {
        width: stage.body.width; spacing: 8
        F.Action {
            objectName: "review-changes"; symbol: "history"; iconSize: 16; height: 32
            text: Profiles.changes.length ? Profiles.changes.length + (Profiles.changes.length === 1 ? " change" : " changes")
                                        : Profiles.persistent ? "Applied" : "Session only"
            flat: true; ink: Profiles.dirty ? F.Style.accent : F.Style.muted
            onClicked: { Session.studioPage = "history"; if (stage.compact) stage.returnRequested() }
        }
        F.Action {
            visible: Performance.active
            height: 32; symbol: "activity"; iconSize: 16; flat: true; ink: F.Style.muted
            text: Performance.cpu < 0 ? "Measuring…" : (Performance.memory < 0 ? "" : Performance.memory.toFixed(1) + " MiB  ·  ") + Performance.cpu.toFixed(1) + "% CPU"
            onClicked: { Session.studioPage = "performance"; if (stage.compact) stage.returnRequested() }
        }
    }
}
