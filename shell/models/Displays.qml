pragma Singleton
import QtQuick

// Keep the live Niri layout separate from Lahaf's interface scale. The
// backend owns the rollback deadline even when the shell is interrupted.
QtObject {
    id: root
    property var outputs: []
    property string selection: ""
    property string error: ""
    readonly property var selected: outputs.find(d => d.name === selection) || null
    property var trial: null
    property bool ready: false
    property bool deciding: false
    property int seconds: 0
    readonly property var scales: [100, 125, 150, 175, 200, 225, 250]
    signal refresh()
    signal preview(string name, string before, string percent)
    signal answer(bool keep)

    function update(rows) {
        if (!Array.isArray(rows)) {
            outputs = []
            error = "Couldn’t read Niri’s displays. Refresh to try again."
            if (trial) decide(false)
            return
        }
        error = ""
        outputs = rows
        if (!selected) selection = (rows.find(d => d.name === Live.output) || rows[0] || {}).name || ""
        if (trial && !rows.some(d => d.name === trial.name)) decide(false)
    }

    function fits(d, percent) {
        return !!d && scales.includes(percent) && d.width * d.scale * 100 >= 720 * percent
            && d.height * d.scale * 100 >= 500 * percent
    }

    function start(percent) {
        if (!Live.connected || Live.panel !== "displays" || trial || !fits(selected, percent)
                || selected.scale === percent / 100) return
        trial = {name: selected.name, before: selected.scale, percent}
        preview(trial.name, String(trial.before), String(percent))
    }

    function started() {
        if (!trial) return
        seconds = 15
        ready = true
        refresh()
        if (Live.panel !== "displays" || Live.asleep || !Live.connected) decide(false)
    }

    function decide(keep) {
        if (!trial || deciding || (keep && (!ready || seconds <= 0))) return
        deciding = true
        answer(keep)
    }

    function finish(result) {
        if (!trial) return
        ready = false
        deciding = false
        trial = null
        seconds = 0
        Live.message(result === "kept" ? "Scale kept for this session" : result === "restored"
            ? "Previous scale restored" : "Check the display. Niri couldn’t confirm the requested scale.")
        if (Live.panel === "displays") refresh()
    }

    readonly property Timer countdown: Timer {
        running: root.ready && !root.deciding
        interval: 1000; repeat: true
        onTriggered: if (--root.seconds <= 0) root.decide(false)
    }
}
