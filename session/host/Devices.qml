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
    readonly property var routing: sound.service ? sound.service.routing : null
    readonly property string outputName: sound.service ? sound.service.description : ""
    readonly property bool hasWifi: !!network.service && network.service.available
    readonly property bool wifi: hasWifi && network.service.wifi
    readonly property string wifiDetail: hasWifi ? network.service.detail : ""
    readonly property bool wifiConnected: wifi && !!network.service.active
    readonly property bool hasBluetooth: !!blue.service && blue.service.available
    readonly property bool bluetooth: hasBluetooth && blue.service.powered
    readonly property int connections: bluetooth ? blue.service.connected : 0
    readonly property int battery: batteryStatus.service ? batteryStatus.service.percent : -1
    readonly property bool charging: battery >= 0 && batteryStatus.service.charging
    readonly property string backlight: Quickshell.env("KORSI_BRIGHTNESSCTL") || ""
    readonly property string profiles: Quickshell.env("KORSI_POWERPROFILESCTL") || ""
    readonly property string dbus: Quickshell.env("KORSI_GDBUS") || ""
    property int brightness: -1
    // A positive request drives the thumb only until the next confirmed read.
    property int requestedBrightness: 0
    property string power: ""
    readonly property bool changingPower: writePower.pending || readPower.pending
    readonly property bool changingWifi: writeWifi.pending || wifiDeadline.running
    readonly property bool changingBluetooth: writeBluetooth.pending || bluetoothDeadline.running
    readonly property bool refreshing: readPower.pending || readLight.pending

    readonly property bool watchingServices: !!Quickshell.env("KORSI_GIO_PYTHON")
    readonly property bool needsRestart: network.replaced || blue.replaced || batteryStatus.replaced

    // Quickshell 0.3.1 keeps these D-Bus clients for the life of the process.
    // Wait for first availability. After a daemon replacement its old objects
    // can still look valid, so keep the affected controls off until a restart.
    component OptionalService: Loader {
        property string key: ""
        property string original: ""
        readonly property string owner: Live.services[key] || ""
        readonly property bool replaced: !!original && !!owner && owner !== original
        active: !key || !root.watchingServices || (!!owner && !replaced)
        readonly property var service: active ? item : null
        onLoaded: if (key && !original) original = owner
    }
    OptionalService { id: sound; source: "Audio.qml" }
    OptionalService { id: network; key: "network"; source: "Network.qml" }
    OptionalService { id: blue; key: "bluez"; source: "BluetoothRadio.qml" }
    OptionalService { id: batteryStatus; key: "upower"; source: "Battery.qml" }

    // Quickshell's radio setters update their cache before D-Bus replies. Send
    // the request separately and let only service events change the indicators.
    // When monitoring is available, address the exact owner we displayed.
    function setRadio(owner, path, iface, property, value) {
        return [dbus, "call", "--system", "--timeout", "3", "--dest", owner, "--object-path", path,
                "--method", "org.freedesktop.DBus.Properties.Set", iface, property, value ? "<true>" : "<false>"]
    }
    function toggleWifi() {
        if (!dbus || !hasWifi || changingWifi || Live.asleep) return
        const nm = "org.freedesktop.NetworkManager"
        wifiDeadline.start()
        writeWifi.run(setRadio(network.owner || nm, "/org/freedesktop/NetworkManager", nm, "WirelessEnabled", !wifi))
    }
    function toggleBluetooth() {
        if (!dbus || !hasBluetooth || changingBluetooth || Live.asleep) return
        bluetoothDeadline.start()
        writeBluetooth.run(setRadio(blue.owner || "org.bluez", blue.service.path, "org.bluez.Adapter1", "Powered", !bluetooth))
    }
    onWifiChanged: wifiDeadline.stop()
    onBluetoothChanged: bluetoothDeadline.stop()
    onHasWifiChanged: if (!hasWifi) wifiDeadline.stop()
    onHasBluetoothChanged: if (!hasBluetooth) bluetoothDeadline.stop()
    component Confirmation: Timer {
        required property string warning
        interval: 5000
        onTriggered: Live.message(warning)
        function rejected() { if (running) { stop(); Live.message(warning) } }
    }
    Confirmation { id: wifiDeadline; warning: "Wi-Fi change unconfirmed. Check NetworkManager permissions." }
    Confirmation { id: bluetoothDeadline; warning: "Bluetooth change unconfirmed. Check the adapter and permissions." }
    Utility { id: writeWifi; onFinished: ok => { if (!ok) wifiDeadline.rejected() } }
    Utility { id: writeBluetooth; onFinished: ok => { if (!ok) bluetoothDeadline.rejected() } }
    Connections {
        target: Live
        function onAsleepChanged() {
            if (!Live.asleep) return
            lightDelay.stop()
            root.requestedBrightness = 0
            bluetoothDeadline.stop()
            wifiDeadline.stop()
        }
    }
    function refresh() {
        if (Live.asleep) return
        if (backlight && !writeLight.pending) readLight.run([backlight, "-c", "backlight", "-m", "info"])
        if (profiles && !writePower.pending) readPower.run([profiles, "get"])
    }
    function setBrightness(percent) {
        if (brightness < 0 || !backlight || Live.asleep || !Number.isFinite(percent)) return
        requestedBrightness = Math.min(100, Math.max(1, Math.round(percent)))
        lightDelay.restart()
    }
    function toggleSaver() {
        if (profiles && power && !changingPower && !Live.asleep)
            writePower.run([profiles, "set", power === "power-saver" ? "balanced" : "power-saver"])
    }
    Component.onCompleted: refresh()
    Timer {
        id: lightDelay
        interval: 80
        onTriggered: {
            if (root.brightness < 0 || !root.requestedBrightness || Live.asleep) return
            if (writeLight.pending || readLight.pending) restart()
            else writeLight.run([root.backlight, "-c", "backlight", "set", root.requestedBrightness + "%"])
        }
    }
    // Failed starts only emit runningChanged in Quickshell 0.3.1. Release
    // the control on that path too, and never wait forever on a device tool.
    component Utility: Process {
        id: job
        property bool pending: false
        property bool expired: false
        signal finished(bool ok)
        function run(args) {
            if (pending || running) return
            expired = false
            pending = true
            deadline.restart()
            exec(args)
        }
        function complete(ok) {
            if (!pending) return
            deadline.stop()
            pending = false
            finished(ok && !expired)
        }
        readonly property Timer deadline: Timer {
            interval: 4000
            onTriggered: {
                job.expired = true
                if (job.running && Number(job.processId) > 1) job.signal(9)
                else job.complete(false)
            }
        }
        onExited: (code, status) => complete(!code && !status) // qmllint disable signal-handler-parameters
        onRunningChanged: if (!running) complete(false)
    }
    Utility {
        id: readLight
        stdout: StdioCollector { id: light }
        onFinished: ok => {
            const match = light.text.trim().match(/^[^,\n]+,backlight,\d+,(\d{1,3})%,[1-9]\d*$/)
            root.brightness = ok && match && Number(match[1]) <= 100 ? Number(match[1]) : -1
            if (root.brightness < 0) lightDelay.stop()
            if (!lightDelay.running) root.requestedBrightness = 0
            if (expired) Live.message("Backlight check timed out. Refresh to try again.")
        }
    }
    Utility {
        id: writeLight
        onFinished: ok => {
            if (!ok) {
                lightDelay.stop()
                Live.message("Couldn't change the backlight. Check device permissions.")
            }
            if (!Live.asleep) readLight.run([root.backlight, "-c", "backlight", "-m", "info"])
        }
    }
    Utility {
        id: readPower
        stdout: StdioCollector { id: mode }
        onFinished: ok => {
            const value = mode.text.trim()
            root.power = ok && ["balanced", "power-saver", "performance"].includes(value) ? value : ""
            if (expired) Live.message("Power profile check timed out. Refresh to try again.")
        }
    }
    Utility {
        id: writePower
        onFinished: ok => {
            if (!ok) Live.message("Couldn't change the power profile.")
            if (!Live.asleep) readPower.run([root.profiles, "get"])
        }
    }
}
