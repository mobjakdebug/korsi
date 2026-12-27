pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../session" as Wayland
import "../shell/models"

Column {
    id: root
    spacing: 14
    readonly property var routing: Live.devices && Live.devices.routing || null
    readonly property var outputs: routing ? routing.outputs : []
    readonly property bool available: !!routing && routing.available
    readonly property bool changing: !!routing && routing.changing
    property var focusedNode: null
    signal lostFocusTarget()

    // A hotplug can reorder the list or remove the focused control. Restore
    // by node identity, never by the old row number or a recycled PipeWire ID.
    onOutputsChanged: Qt.callLater(restoreFocus)
    // Policy may withdraw just the default without removing any sinks. Allow
    // a transient null during a switch, then leave a disabled row if needed.
    onAvailableChanged: if (!available && !changing) Qt.callLater(restoreFocus)
    onChangingChanged: if (!available && !changing) Qt.callLater(restoreFocus)
    function restoreFocus() {
        if (!visible || !enabled || !Window.window || Live.panel !== "settings" || Session.settingsPage !== "sound") return
        const current = Window.window.activeFocusItem
        if (current && current.visible && current.enabled && current.activeFocusOnTab) return
        const index = focusedNode ? outputs.indexOf(focusedNode) : -1
        const row = index >= 0 ? rows.itemAt(index) : null
        if (row && row.enabled) row.forceActiveFocus(Qt.TabFocusReason)
        else lostFocusTarget()
    }

    component Detail: F.Label {
        width: root.width; color: F.Style.muted; size: 13; wrapMode: Text.WordWrap; lineHeight: 1.25
    }
    F.Label { text: "Output volume"; weight: Font.DemiBold; size: 16 }
    Detail {
        objectName: "sound-current"
        text: !Live.devicesRequested ? "Start Korsi with --devices to control sound on your computer."
            : root.available ? "Current output: " + root.routing.name(root.routing.current)
            : "No active output. Check your host’s sound settings."
        maximumLineCount: 2
    }
    Wayland.DeviceLevel { width: parent.width; sound: true; onLostFocusTarget: root.lostFocusTarget() }
    Rectangle { width: parent.width; height: 1; color: F.Style.divider }
    F.Label { text: "Preferred output"; weight: Font.DemiBold; size: 16 }
    Detail {
        text: Live.devicesRequested
            ? "This preference affects the whole computer and can last after you leave. Your audio service decides which output is in use."
            : "With device access off, Korsi doesn’t look for speakers or headphones."
    }
    Column {
        width: parent.width; spacing: 4
        Repeater {
            id: rows
            model: root.outputs
            F.MenuRow {
                required property var modelData
                required property int index
                objectName: "sound-output-" + index
                width: root.width; height: 46
                readonly property bool inUse: !!root.routing && !!modelData && root.routing.current === modelData
                active: !!root.routing && !!modelData && root.routing.preferred === modelData
                enabled: !!modelData && root.available && !root.changing
                symbol: active ? "check" : "volume-2"; idle: F.Style.surface
                text: root.routing ? root.routing.name(modelData) : ""
                suffix: root.routing && root.routing.changing && root.routing.target === modelData ? "Changing…"
                    : inUse ? "In use" : active ? "Preferred" : ""
                Accessible.role: Accessible.RadioButton
                Accessible.description: suffix
                checked: active
                onActiveFocusChanged: if (activeFocus) root.focusedNode = modelData
                onClicked: root.routing.select(modelData)
            }
        }
    }
    F.Action {
        objectName: "sound-clear"; symbol: "rotate-ccw"; text: "Clear preference"
        Accessible.description: "Let your audio service choose the output."
        visible: !!root.routing && !!root.routing.preferred && root.outputs.includes(root.routing.preferred)
        enabled: visible && root.available && !root.changing
        onVisibleChanged: if (!visible && focus) Qt.callLater(root.restoreFocus)
        onClicked: root.routing.clear()
    }
}
