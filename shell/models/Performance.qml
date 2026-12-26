pragma Singleton
import QtQuick

QtObject {
    id: root
    property bool available: false
    property bool enabled: false
    property bool studioVisible: false
    property bool failed: false
    readonly property bool active: enabled && studioVisible && available && !failed
    property var samples: []
    property var baseline: null
    property real frameInterval: 0
    property bool settling: true
    readonly property real cpu: median(samples.map(s => s.cpu))
    readonly property real memory: median(samples.map(s => s.pssKiB === null ? null : s.pssKiB / 1024))
    readonly property bool ready: samples.length === 5

    function median(values) {
        if (!values.length || !values.every(n => Number.isFinite(n) && n >= 0)) return -1
        const ordered = values.slice().sort((a, b) => a - b)
        const mid = Math.floor(ordered.length / 2)
        return ordered.length % 2 ? ordered[mid] : (ordered[mid - 1] + ordered[mid]) / 2
    }

    function reset() {
        resetSamples()
        frameInterval = 0
    }

    function resetSamples() {
        samples = []
        settling = true
    }

    function record(sample) {
        if (!active) return
        // Skip the interval spanning a profile change.
        if (settling) { settling = false; return }
        if (!sample || !Number.isFinite(sample.cpu) || sample.cpu < 0) return
        samples = samples.slice(-4).concat([sample])
    }

    function remember() {
        if (ready) baseline = {profile: Profiles.draft, cpu, memory, frameInterval}
    }

    // Enabling process sampling after a transition should keep its timing
    // available for the baseline until the design changes or Studio closes.
    onActiveChanged: resetSamples()
    readonly property Connections edits: Connections {
        target: Profiles
        function onDraftChanged() { root.reset() }
    }
}
