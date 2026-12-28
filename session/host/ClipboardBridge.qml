pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import "../../shell/models"

Scope {
    id: root
    readonly property string helper: Quickshell.env("KORSI_SAFE") === "0" ? Quickshell.env("KORSI_CLIPBOARD") || "" : ""
    function send(message) { reader.write(JSON.stringify(message) + "\n") }
    function syncPanel() {
        if (reader.running) {
            if (Live.asleep) send({action: "sleep"})
            else send({action: Live.panel === "clipboard" ? "show" : "hide", generation: Clips.generation})
        } else if (Clips.available && Live.panel === "clipboard" && !Live.asleep) reader.running = true
    }
    Component.onCompleted: {
        Clips.available = !!helper
        if (helper && Quickshell.env("KORSI_CLIPBOARD_START") === "1") reader.running = true
    }
    Connections {
        target: Live
        function onPanelChanged() { if (Live.panel === "clipboard" || reader.running) root.syncPanel() }
        function onAsleepChanged() {
            if (reader.running) root.send({action: Live.asleep ? "sleep" : "wake"})
        }
    }
    Connections {
        target: Clips
        function onRequested(message) {
            if (reader.running && Clips.ready) root.send(message)
            else if (message.action === "insert" && Live.interactive && !Live.asleep) {
                // No history reader in safe mode. Only write an explicitly chosen character.
                Quickshell.clipboardText = message.text
                Live.dismiss()
            } else Clips.busy = false
        }
    }
    Process {
        id: reader
        command: [root.helper]
        stdinEnabled: true
        onStarted: root.syncPanel()
        onRunningChanged: if (!running) {
            Clips.close()
            Clips.available = false
        }
        stdout: SplitParser {
            onRead: line => {
                if (!line) return
                try { Clips.receive(JSON.parse(line)) }
                catch (error) { reader.running = false }
            }
        }
    }
}
