pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    spacing: 12
    readonly property var reference: Performance.baseline
    readonly property int differences: reference ? Object.keys(Profiles.defaults).filter(k => reference.profile[k] !== Profiles.draft[k]).length : 0
    property var times: []
    property double last: 0
    property int passes: 0
    property bool tooFew: false

    function format(value, unit) {
        return value < 0 ? "—" : value.toFixed(1) + unit
    }
    function difference(current, before, unit) {
        // Compare the two readings at the precision shown on screen.
        const change = Number(current.toFixed(1)) - Number(before.toFixed(1))
        return (change > 0 ? "+" : "") + change.toFixed(1) + unit
    }
    F.Toggle {
        id: monitor
        objectName: "measure-shell"; width: parent.width; height: 72; symbol: "activity"
        text: "Measure the shell"; value: Performance.enabled; enabled: Performance.available
        description: "Sample while Studio is visible. Readings stay in memory."
        visible: Performance.available
        onEdited: value => { Performance.failed = false; Performance.enabled = value }
    }
    F.Label {
        width: parent.width; visible: !Performance.available
        wrapMode: Text.WordWrap; color: F.Style.muted; size: 13
        text: "Open Korsi with Quickshell and korsi-core outside safe mode to measure shell CPU and memory. You can test frame timing here."
    }
    Column {
        width: parent.width; spacing: 8
        visible: Performance.enabled && Performance.available
        F.Label {
            width: parent.width; size: 12; color: F.Style.muted; wrapMode: Text.WordWrap
            text: Performance.failed ? "Process readings are unavailable. Turn monitoring off and back on to retry."
                : !Performance.ready ? "Collecting samples  ·  " + Performance.samples.length + " of 5" : "Median of the last 5 one-second samples"
        }
        F.Label {
            width: parent.width; size: 12; color: F.Style.muted; wrapMode: Text.WordWrap
            visible: Performance.ready && Performance.memory < 0
            text: "Memory is unavailable. This system did not provide proportional memory readings."
        }
        Repeater {
            model: [{name: "Memory · PSS", metric: "memory", unit: " MiB"}, {name: "CPU · one core", metric: "cpu", unit: "%"}]
            Rectangle {
                id: metric
                required property var modelData
                readonly property real current: Performance[modelData.metric]
                readonly property real before: root.reference ? root.reference[modelData.metric] : -1
                color: F.Style.surface; width: root.width; height: root.reference ? 78 : 64; radius: 10
                F.Label { x: 14; y: 10; text: metric.modelData.name; size: 12; color: F.Style.muted }
                F.Label { x: 14; y: 28; text: root.format(metric.current, metric.modelData.unit); weight: Font.DemiBold; size: 21 }
                F.Label {
                    x: 14; y: 54; size: 12; visible: !!root.reference; color: F.Style.muted
                    text: "Baseline: " + root.format(metric.before, metric.modelData.unit)
                }
                F.Label {
                    objectName: "difference-" + metric.modelData.metric
                    anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                    visible: metric.before >= 0 && Performance.ready && metric.current >= 0
                    text: root.difference(metric.current, metric.before, metric.modelData.metric === "cpu" ? " pp" : " MiB")
                    weight: Font.Medium; color: F.Style.accent
                }
            }
        }
        Row {
            spacing: 8
            F.Action {
                objectName: "remember-performance"; enabled: Performance.ready
                text: root.reference ? "Replace baseline" : "Set baseline"; symbol: "pin"
                onClicked: Performance.remember()
            }
            F.Action { visible: !!root.reference; text: "Clear"; flat: true; onClicked: Performance.baseline = null }
        }
        F.Label {
            width: parent.width; visible: !!root.reference; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap
            text: {
                if (!root.reference) return ""
                const p = root.reference.profile
                const layout = Profiles.layouts.find(l => l.id === p.layout).name
                const theme = F.Style.palettes.find(t => t.id === p.theme).name
                const changes = !root.differences ? "Same design" : root.differences === 1 ? "1 setting changed" : root.differences + " settings changed"
                return "Baseline: " + layout + " · " + theme + "  ·  " + changes
            }
        }
        F.Label {
            width: parent.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap
            text: "Whole Quickshell process, including Studio. Excludes Niri, helpers and apps."
        }
    }
    Rectangle { width: parent.width; height: 1; color: F.Style.divider }
    Item {
        width: parent.width; height: 36
        F.Label { anchors.verticalCenter: parent.verticalCenter; text: "Frame interval"; weight: Font.DemiBold; size: 15 }
        F.Action {
            anchors.right: parent.right
            objectName: "measure-frames"; symbol: "circle-play"; text: run.running ? "Measuring…" : "Test transition"
            enabled: !F.Style.reduceMotion && !run.running
            onClicked: {
                root.passes = 0
                root.last = 0
                root.times = []
                root.tooFew = false
                Performance.frameInterval = 0
                run.start()
            }
        }
    }
    Item {
        id: track
        width: parent.width; height: 14
        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 4; radius: 2; color: F.Style.raised }
        Rectangle { id: marker; width: 36; height: 14; radius: 7; color: F.Style.accent }
        SequentialAnimation {
            id: run
            loops: 3
            NumberAnimation { target: marker; property: "x"; from: 0; to: track.width - marker.width; duration: F.Style.normal; easing.type: F.Style.curve }
            NumberAnimation { target: marker; property: "x"; from: track.width - marker.width; to: 0; duration: F.Style.normal; easing.type: F.Style.curve }
            onFinished: {
                // A slow renderer may have presented very few frames. Keep
                // the chosen duration and collect at most two more passes.
                if (++root.passes < 3 && root.times.length < 5 && !F.Style.reduceMotion && Performance.studioVisible) {
                    root.last = 0
                    run.start()
                    return
                }
                root.tooFew = root.times.length < 5
                Performance.frameInterval = root.tooFew ? 0 : Performance.median(root.times)
            }
        }
        Connections {
            target: root.Window.window
            enabled: run.running
            function onFrameSwapped() {
                const now = Date.now()
                if (root.last > 0 && now > root.last && root.times.length < 512) root.times.push(now - root.last)
                root.last = now
            }
        }
        Connections {
            target: Profiles
            function onDraftChanged() { run.stop(); marker.x = 0; root.tooFew = false }
        }
        Connections {
            target: Performance
            function onStudioVisibleChanged() {
                if (!Performance.studioVisible) { run.stop(); marker.x = 0 }
            }
        }
    }
    F.Label {
        width: parent.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap
        text: Session.powerSaver ? "Power saver has paused animations." : F.Style.reduceMotion ? "Reduce motion is on." : root.tooFew ? "Too few frames. Try a longer duration."
            : (Performance.frameInterval > 0 ? Performance.frameInterval + " ms · " : "")
                + "Median time between Qt frame swaps during this transition. Display refresh and rendering mode affect this reading."
                + (root.reference && root.reference.frameInterval > 0 ? " Baseline: " + root.reference.frameInterval + " ms." : "")
    }
    F.Action {
        objectName: "reduce-effects"; width: parent.width; symbol: "leaf"; text: "Reduce effects"
        enabled: Profiles.draft.shadows || !Profiles.draft.reduceMotion || Profiles.draft.opacity !== 100
        onClicked: Profiles.change(Object.assign({}, Profiles.draft, {reduceMotion: true, shadows: false, opacity: 100}))
    }
    F.Label { width: parent.width; color: F.Style.muted; size: 12; wrapMode: Text.WordWrap; text: "Turns off shadows and motion and makes panels opaque. Undo restores all three settings." }
}
