import QtQuick
import "../shell/models"

// The session manager can remember a preference without routing audio to it.
// Keep both acknowledgements separate and never write the actual default.
QtObject {
    id: root
    required property bool ready
    required property var nodes
    required property var current
    required property var preferred
    property var outputs: []
    readonly property bool available: ready && !!current && outputs.includes(current)
    readonly property bool changing: deadline.running
    property var target: null
    property bool clearing: false
    signal requested(var node)

    function refresh() {
        const next = ready && nodes ? nodes.filter(n => n && n.name && n.isSink && !n.isStream && n.audio) : []
        // Starting and stopping app streams must not rebuild focused rows.
        if (next.length !== outputs.length || next.some((n, i) => n !== outputs[i])) outputs = next
        check()
    }
    onNodesChanged: refresh()
    onReadyChanged: refresh()
    onCurrentChanged: check()
    onPreferredChanged: check()
    Component.onCompleted: refresh()

    function name(node) {
        if (!node) return ""
        const title = n => n.description || n.nickname || n.name
        return title(node) + (outputs.some(n => n && n !== node && title(n) === title(node)) ? " · " + node.id : "")
    }

    function select(node) {
        if (!available || Live.asleep || changing || !node || !outputs.includes(node)) return
        if (preferred === node) {
            if (current !== node) Live.message("Already preferred. Your audio service is using another output.")
            return
        }
        target = node
        clearing = false
        deadline.start()
        requested(node)
    }

    // Only this explicit action can clear a preference. A stale row referencing
    // a device that disappeared must never be interpreted as a reset.
    function clear() {
        if (!available || Live.asleep || changing || !preferred || !outputs.includes(preferred)) return
        target = preferred
        clearing = true
        deadline.start()
        requested(null)
    }

    function check() {
        if (!changing) return
        if (!ready || !target || !outputs.includes(target)) finish("Audio output disconnected. Check Sound in Settings.")
        else if (clearing ? !preferred : preferred === target && current === target) finish("")
    }

    function finish(warning) {
        deadline.stop()
        target = null
        clearing = false
        if (warning && !Live.asleep) Live.message(warning)
    }

    readonly property Timer deadline: Timer {
        interval: 5000
        onTriggered: root.finish(!root.clearing && root.target && root.preferred === root.target
            ? "Preference saved. Your audio service is using another output."
            : "Audio preference unconfirmed. Check your host sound settings.")
    }
    readonly property Connections sleep: Connections {
        target: Live
        function onAsleepChanged() { if (Live.asleep && root.changing) root.finish("") }
    }
}
