pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import "../forma" as F
import "../shell/models"

Column {
    id: root
    required property string page
    property bool nested: false
    spacing: 5
    readonly property string modifier: nested ? "Alt+" : "Ctrl+"
    readonly property var rows: ({
        bar: [
            {key: "bar", label: "Position", options: ["Top", "Bottom"]},
            {key: "barOrder", label: "Modules"},
            {key: "barHeight", label: "Bar height"},
            {key: "barPadding", label: "Side padding"},
            {key: "panelRadius", label: "Panel radius"},
            {key: "opacity", label: "Panel opacity", unit: "%"},
            {key: "workspaces", label: "Workspace indicators"},
            {key: "showDate", label: "Show date"},
            {key: "clock24", label: "24-hour clock"}
        ],
        dock: [
            {key: "dock", label: "Position", options: ["Bottom", "Left", "Right", "Off"]},
            {key: "dockSize", label: "Icon size"},
            {key: "autoHide", label: "Smart hiding", description: nested ? "Hide beside tiled windows. Move to the edge to reveal it." : "Hide the dock under maximized windows. Move to the edge to reveal it."}
        ],
        widgets: [
            {key: "clock", label: "Clock and date", description: "Select the desktop clock to open the calendar.", symbol: "clock-3"},
            {key: "clockSize", label: "Clock size", unit: "%", widget: "clock"},
            {key: "clockX", label: "Horizontal", unit: "%", widget: "clock"},
            {key: "clockY", label: "Vertical", unit: "%", widget: "clock"},
            {key: "notes", label: "Notes", description: nested ? "A local scratchpad for this session." : "A scratchpad shared with Text Editor for this session.", symbol: "sticky-note"},
            {key: "notesSize", label: "Notes size", unit: "%", widget: "notes"},
            {key: "notesX", label: "Horizontal", unit: "%", widget: "notes"},
            {key: "notesY", label: "Vertical", unit: "%", widget: "notes"}
        ],
        windows: [
            {key: "gap", label: "Window gap"},
            {key: "windowRadius", label: "Corner radius"},
            {key: "shadows", label: "Shadows"},
            {key: "borders", label: "Window borders"}
        ],
        motion: [
            {key: "reduceMotion", label: "Reduce motion", description: "Turn off window, panel and control transitions.", symbol: "accessibility"},
            {key: "duration", label: "Duration", unit: " ms"},
            {key: "easing", label: "Easing", options: ["Cubic", "Quad", "Linear"]}
        ],
        shortcuts: [
            {key: "launcherKey", label: "Open the launcher", options: [modifier + "Space", modifier + "K", modifier + "J"]},
            {key: "studioKey", label: "Open Lahaf Studio", options: [modifier + ",", modifier + "I", modifier + "U"]},
            {key: "barSwipe", label: "Swipe along the bar", description: "Drag left for the next workspace or right to go back.", symbol: "move"}
        ]
    })
    Repeater {
        model: root.rows[root.page] || []
        delegate: Item {
            id: row
            required property var modelData
            readonly property string key: modelData.key
            readonly property bool slider: key in Profiles.ranges
            readonly property bool small: width < (modelData.options && modelData.options.length > 2 ? 475 : 320)
            visible: !modelData.widget || Profiles.draft[modelData.widget]
            width: root.width
            height: key === "barOrder" ? content.implicitHeight : (modelData.options || slider) && small ? 82
                : root.page === "widgets" ? (slider ? 44 : 64) : modelData.description ? 72 : 50
            enabled: {
                if (key === "opacity" || key === "shadows" || key === "borders") return !F.Style.contrast
                if (key === "duration" || key === "easing") return !F.Style.reduceMotion
                if (key === "autoHide" || key === "dockSize") return Profiles.draft.dock !== "off"
                return true
            }
            F.Label {
                visible: !!row.modelData.options || row.slider
                text: row.modelData.label
                weight: Font.Medium
                x: 8; y: row.small ? 6 : (row.height - height) / 2
                opacity: row.enabled ? 1 : .55
            }
            Loader {
                id: content
                anchors.fill: parent
                sourceComponent: row.key === "barOrder" ? order : row.slider ? slide : row.modelData.options ? choice : toggle
            }
            Component { id: order; BarModules {} }
            Component {
                id: slide
                Item {
                    RowLayout {
                        spacing: 8
                        width: row.small ? row.width - 16 : Math.min(360, row.width * 0.61)
                        anchors { right: parent.right; rightMargin: 8 }
                        y: row.small ? 36 : (parent.height - height) / 2
                        opacity: row.enabled ? 1 : .5
                        F.Slider {
                            objectName: "slider-" + row.key
                            Accessible.name: (row.modelData.widget ? row.modelData.widget + " " : "") + row.modelData.label
                            Layout.fillWidth: true
                            from: Profiles.ranges[row.key][0]
                            to: Profiles.ranges[row.key][1]
                            modelValue: Profiles.draft[row.key]
                            onEdited: newValue => Profiles.edit(row.key, newValue, pressed)
                            onPressedChanged: if (!pressed) Profiles.endGesture()
                        }
                        F.Label {
                            Layout.preferredWidth: 54
                            horizontalAlignment: Text.AlignRight
                            text: Profiles.draft[row.key] + (row.modelData.unit || " px")
                            size: 13; color: F.Style.muted
                        }
                    }
                }
            }
            Component {
                id: choice
                Item {
                    F.Choice {
                        objectName: "option-" + row.key
                        anchors { right: parent.right; rightMargin: 8 }
                        y: row.small ? 36 : (parent.height - height) / 2
                        label: row.modelData.label
                        value: Profiles.draft[row.key]
                        cellWidth: Math.min(root.page === "shortcuts" ? 102 : 79, Math.floor((row.width - 22) / row.modelData.options.length))
                        options: row.modelData.options.map((name, index) => ({name, id: Profiles.choices[row.key][index]}))
                        onPicked: value => Profiles.edit(row.key, value)
                    }
                }
            }
            Component {
                id: toggle
                F.Toggle {
                    objectName: "toggle-" + row.key
                    text: row.modelData.label
                    description: row.modelData.description || ""
                    symbol: row.modelData.symbol || ""
                    value: Profiles.draft[row.key]
                    onEdited: value => Profiles.edit(row.key, value)
                }
            }
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: F.Style.divider }
        }
    }
    F.Label {
        width: root.width
        topPadding: 12; leftPadding: 8; rightPadding: 8
        color: F.Style.muted; size: 13; wrapMode: Text.WordWrap
        visible: !!text
        text: {
            if (F.Style.contrast && (root.page === "bar" || root.page === "windows"))
                return "Contrast keeps panels opaque and window borders visible, and turns off shadows."
            if (root.page === "motion" && Session.powerSaver) return "Power saver has paused animations."
            if (root.page === "dock" && Session.edge) return "Edge includes a taskbar. You can add a separate dock here."
            if (root.page === "widgets") return "Korsi fits widgets to each display and keeps them apart."
            if (root.page === "shortcuts") return "Shortcuts use Ctrl in the preview and Alt in nested Niri. Right-click the wallpaper to reopen Studio at any time."
            if (root.page === "bar" && Session.canvas) return "Canvas places the date on the clock widget."
            return ""
        }
    }
    F.Action {
        visible: root.page === "motion"
        text: "Preview transition"; symbol: "circle-play"
        enabled: !F.Style.reduceMotion
        onClicked: sample.restart()
    }
    Rectangle {
        id: sampleMarker
        visible: root.page === "motion"
        width: 40; height: 8; radius: 4
        color: F.Style.accent
        SequentialAnimation on x {
            id: sample
            running: false
            NumberAnimation { from: 0; to: root.width - 40; duration: F.Style.normal; easing.type: F.Style.curve }
            NumberAnimation { from: root.width - 40; to: 0; duration: F.Style.normal; easing.type: F.Style.curve }
        }
    }
}
