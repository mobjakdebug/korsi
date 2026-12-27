import QtQuick
import Quickshell.Services.Pipewire
import ".."

Item {
    id: root
    readonly property AudioOutputs routing: AudioOutputs {
        ready: Pipewire.ready
        nodes: Pipewire.nodes.values
        current: Pipewire.defaultAudioSink
        preferred: Pipewire.preferredDefaultAudioSink
        onRequested: node => Pipewire.preferredDefaultAudioSink = node
    }
    readonly property var sink: routing.current
    readonly property var audio: sink && sink.ready ? sink.audio : null
    readonly property string description: routing.name(sink)
    PwObjectTracker { objects: root.sink ? [root.sink] : [] }
}
