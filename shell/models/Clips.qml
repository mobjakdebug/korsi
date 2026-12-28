pragma Singleton
import QtQuick

QtObject {
    property var rows: []
    property bool available: false
    property bool ready: false
    property bool recording: false
    property bool busy: false
    property string error: ""
    property int generation: 0
    signal requested(var message)

    function close() {
        generation++
        rows = []
        ready = false
        busy = false
        recording = false
        error = ""
    }
    function request(action, id = 0, text = "") {
        if (Live.asleep || Live.panel !== "clipboard" || busy || (!ready && action !== "insert")) return
        busy = true
        error = ""
        requested({action, id, text})
    }
    function receive(value) {
        if (Live.asleep || Live.panel !== "clipboard" || value.generation !== generation) return
        if (value.result) busy = false
        if (value.result === "copied") { Live.dismiss(); return }
        ready = true
        recording = value.enabled
        rows = value.rows
        if (value.result && value.result !== "changed") error = value.result
    }
}
