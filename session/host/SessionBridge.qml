pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import "../../shell/models"

Scope {
    id: root
    required property string python
    required property string services
    required property string core
    readonly property var screens: Quickshell.screens.filter(s => !!s).map(s => ({name: s.name, width: s.width,
        height: s.height, x: s.x, y: s.y, scale: s.devicePixelRatio}))
    Binding { target: Live; property: "screenNames"; value: root.screens.map(s => s.name) }
    onScreensChanged: if (Live.panel === "displays") settle.restart()

    // Re-query only when needed. A screen's scale can change independently of
    // the workspace stream or before the compositor finishes its layout pass.
    Timer {
        id: settle
        interval: 120
        onTriggered: {
            if (Live.panel !== "displays") return
            if (snapshot.running) restart()
            else snapshot.running = true
        }
    }
    Connections {
        target: Displays
        function onRefresh() { settle.restart() }
        function onPreview(name, before, percent) {
            trial.result = ""
            trial.exec([root.core, "niri", "try-scale", name, before, percent])
        }
        function onAnswer(keep) { trial.write(keep ? "keep\n" : "undo\n") }
    }
    Process {
        id: snapshot
        property bool received: false
        command: [root.core, "niri", "displays"]
        stdout: StdioCollector { id: data }
        onRunningChanged: {
            if (running) received = false
            else if (!received && Live.panel === "displays") Displays.update(null)
        }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            received = true
            if (Live.panel !== "displays") return
            let rows = null
            if (!code && !status) {
                try { rows = JSON.parse(data.text) } catch (e) { rows = null }
            }
            Displays.update(rows)
        }
    }
    Process {
        id: trial
        property string result: ""
        stdinEnabled: true
        stdout: SplitParser {
            onRead: line => {
                if (line === "ready") Displays.started()
                else if (line) trial.result = line
            }
        }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            Displays.finish(code || status ? "" : result)
        }
        onRunningChanged: if (!running && Displays.trial) Displays.finish("")
    }

    Connections {
        target: Live
        function onRestartRequested() { if (!Profiles.busy && !Profiles.dirty && !Displays.trial) Qt.quit() }
        function onRequestLock() {
            if (!watch.running || lock.running) { Live.lockFailed(); return }
            lock.exec([root.python, "-I", root.services, "lock"])
        }
    }
    Process {
        id: lock
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.lockFailed()
        }
    }
    Process {
        id: watch
        command: [root.python, "-I", root.services, "watch"]
        running: Live.devicesRequested && !!root.python
        stdinEnabled: true
        stdout: SplitParser {
            onRead: line => {
                if (!line) return
                let state
                try { state = JSON.parse(line) } catch (e) { return }
                reconnect.interval = 1000
                if (["network", "bluez", "upower"].includes(state.service) && typeof state.owner === "string")
                    Live.services = Object.assign({}, Live.services, {[state.service]: state.owner})
                if (typeof state.available === "boolean") Live.hostAvailable = state.available
                if (typeof state.locked === "boolean") Live.hostLocked = state.locked
                if (typeof state.sleeping === "boolean") Live.sleeping = state.sleeping
                if (!Live.hostAvailable && !Live.hostLocked) Live.lockFailed()
            }
        }
        onRunningChanged: if (!running) {
            Live.hostAvailable = false
            Live.hostLocked = false
            Live.sleeping = false
            Live.lockFailed()
            Live.services = {}
            if (Live.devicesRequested && root.python) reconnect.restart()
        }
    }
    Timer {
        id: reconnect
        interval: 1000
        onTriggered: {
            interval = Math.min(30000, interval * 2)
            if (Live.devicesRequested && root.python && !watch.running) watch.running = true
        }
    }
}
