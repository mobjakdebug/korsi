import QtQuick
import Quickshell.Services.Pipewire

Item {
    id: root
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var audio: sink && sink.ready ? sink.audio : null
    readonly property string description: sink ? sink.description : ""
    PwObjectTracker { objects: root.sink ? [root.sink] : [] }
}
