pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import "../../shell/models"

// Only instantiated by the explicit --devices mode. Optional Quickshell
// plugins load independently so a missing backend disables just that feature.
Item {
    id: root
    readonly property var audio: sound.service ? sound.service.audio : null
    readonly property string outputName: sound.service ? sound.service.description : ""
    readonly property bool hasWifi: !!network.service && network.service.available
    readonly property bool wifi: hasWifi && network.service.wifi
    readonly property string wifiDetail: hasWifi ? network.service.detail : ""
    readonly property bool wifiConnected: wifi && !!network.service.active
    readonly property bool hasBluetooth: !!blue.service && blue.service.available
    readonly property bool bluetooth: hasBluetooth && blue.service.powered
    readonly property int connections: bluetooth ? blue.service.connected : 0
    readonly property int battery: batteryStatus.service ? batteryStatus.service.percent : -1
    readonly property bool charging: !!batteryStatus.service && batteryStatus.service.charging
    readonly property string backlight: Quickshell.env("KORSI_BRIGHTNESSCTL") || ""
    readonly property string profiles: Quickshell.env("KORSI_POWERPROFILESCTL") || ""
    property int brightness: -1
    property string power: ""
    readonly property bool changingPower: writePower.running

    component OptionalService: Loader { readonly property var service: item }
    OptionalService { id: sound; source: "Audio.qml" }
    OptionalService { id: network; source: "Network.qml" }
    OptionalService { id: blue; source: "BluetoothRadio.qml" }
    OptionalService { id: batteryStatus; source: "Battery.qml" }

    function toggleWifi() { if (hasWifi) network.service.toggle() }
    function toggleBluetooth() { if (hasBluetooth) blue.service.toggle() }
    function refresh() {
        if (backlight && !readLight.running) readLight.running = true
        if (profiles && !readPower.running) readPower.running = true
    }
    function setBrightness(percent) {
        if (brightness < 0 || !backlight) return
        lightDelay.requested = Math.min(100, Math.max(1, Math.round(percent)))
        lightDelay.restart()
    }
    function toggleSaver() {
        if (profiles && power && !changingPower)
            writePower.exec([profiles, "set", power === "power-saver" ? "balanced" : "power-saver"])
    }
    Component.onCompleted: refresh()
    Timer {
        id: lightDelay
        property int requested: 0
        interval: 80
        onTriggered: {
            if (writeLight.running) restart()
            else writeLight.exec([root.backlight, "-c", "backlight", "set", requested + "%"])
        }
    }
    Process {
        id: readLight
        command: [root.backlight, "-c", "backlight", "-m", "info"]
        stdout: StdioCollector { id: light }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const match = light.text.match(/,backlight,\d+,(\d{1,3})%,/)
            root.brightness = !code && !status && match ? Math.min(100, Number(match[1])) : -1
        }
    }
    Process {
        id: writeLight
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.message("Couldn't change the backlight. Check device permissions.")
            readLight.running = true
        }
    }
    Process {
        id: readPower
        command: [root.profiles, "get"]
        stdout: StdioCollector { id: mode }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            const value = mode.text.trim()
            root.power = !code && !status && ["balanced", "power-saver", "performance"].includes(value) ? value : ""
        }
    }
    Process {
        id: writePower
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.message("Couldn't change the power profile.")
            readPower.running = true
        }
    }
}
