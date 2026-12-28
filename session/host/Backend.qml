pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications
import "../../shell/host"
import "../../shell/models"

Scope {
    id: root
    readonly property bool ready: profile.ready
    readonly property string core: profile.backend
    ProfileBridge {
        id: profile
        nested: true
        onRecovery: text => Live.message(text)
        onReadyChanged: if (ready) styleDelay.restart()
    }
    Connections {
        target: Profiles
        function onDraftChanged() { if (root.ready) styleDelay.restart() }
        function onFinished(success, message) {
            if (!success) Live.panel = "studio"
            else if (Live.closeAfterSave) Live.panel = ""
            Live.closeAfterSave = false
            Live.message(message)
        }
    }
    Connections {
        target: Session
        function onToast(message) { Live.message(message) }
    }
    Timer {
        id: styleDelay
        interval: 150
        onTriggered: {
            if (style.running) restart()
            else style.exec([root.core, "niri", "style", JSON.stringify(Profiles.draft)])
        }
    }
    Process {
        id: style
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.message("Couldn't update Niri's window appearance.")
        }
    }

    Process {
        id: stream
        command: [root.core, "niri", "watch"]
        running: true
        stdout: SplitParser {
            onRead: data => {
                if (!data) return
                try { Live.update(JSON.parse(data)); retry.interval = 400 }
                catch (error) { stream.running = false }
            }
        }
        onRunningChanged: if (!running) {
            Live.disconnect()
            retry.restart()
        }
    }
    Timer {
        id: retry
        interval: 400
        onTriggered: { interval = Math.min(8000, interval * 2); stream.running = true }
    }
    Process {
        id: niri
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.message("Niri couldn't complete that action.")
        }
    }
    Process {
        id: launch
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            if (code || status) Live.message("Couldn't open the selection. Check the installed app.")
        }
    }
    component ReadArray: Process {
        id: task
        signal finished(var values)
        stdout: StdioCollector { id: output }
        onExited: (code, status) => { // qmllint disable signal-handler-parameters
            let data = null
            if (!code && !status) {
                try { data = JSON.parse(output.text) } catch (error) { data = null }
            }
            task.finished(Array.isArray(data) ? data : null)
        }
    }
    ReadArray {
        id: catalog
        command: [root.core, "apps", "list"]
        running: true
        onFinished: data => {
            if (data) Live.updateApplications(data)
            else Live.message("Couldn't read the application list.")
        }
    }
    ReadArray {
        id: pins
        command: [root.core, "apps", "pins"]
        running: !profile.safe
        onFinished: data => {
            Live.pinning = false
            if (data) Live.pins = data
            else Live.message("Couldn't read or save the dock. Check ./korsi apps pins.")
        }
    }
    ReadArray {
        id: recent
        command: [root.core, "recent", "list"]
        onFinished: data => {
            Live.readingDocuments = false
            if (!Live.recent) return
            if (data) Live.documents = data
            else Live.message("Couldn't read recent documents.")
        }
    }
    Connections {
        target: Live
        function onRefreshApps() { if (!catalog.running) catalog.running = true }
        function onReadDocuments() {
            if (recent.running) return
            Live.readingDocuments = true
            recent.running = true
        }
        function onChangePin(appId, add) {
            if (profile.safe) {
                Live.pins = add ? Live.pins.concat([appId]) : Live.pins.filter(id => id !== appId)
                Live.pinning = false
                return
            }
            if (pins.running) { Live.pinning = false; return }
            pins.exec([root.core, "apps", add ? "pin" : "unpin", appId])
        }
        function onCommand(args) {
            const proc = args[0] === "niri" ? niri : launch
            if (proc.running) { Live.message("An action is still in progress."); return }
            // The keyboard page follows the compositor's layout events and
            // stays open so the user can check the result or switch back.
            if (Live.panel !== "settings" || args[1] !== "keyboard") {
                // On a second screen the bar can still be reached while a
                // design is open. Give that draft the same close protection.
                if (Live.editingDesign && (Profiles.dirty || Profiles.busy || Designs.formOpen)) {
                    Live.dismiss()
                    return
                }
                Live.panel = ""
            }
            if (args[0] === "essentials") {
                if (args.length === 2 && ["software", "setup", "apps", "updates", "storage", "network", "mirrors"].includes(args[1]))
                    Quickshell.execDetached([Quickshell.env("KORSI_ROOT") + "/korsi", args[1]])
            } else proc.exec([root.core].concat(args))
        }
    }

    NotificationServer {
        bodySupported: true
        actionsSupported: true
        persistenceSupported: true
        onNotification: notification => {
            const id = notification.id
            notification.tracked = true
            notification.closed.connect(reason => Alerts.closed(id, reason === NotificationCloseReason.Expired))
            // Replacements keep the same D-Bus ID and update several properties.
            const replace = () => {
                if (Alerts.history.some(n => n.id === id && n.source)) Alerts.post(notification)
            }
            const changed = () => Qt.callLater(replace)
            notification.summaryChanged.connect(changed)
            notification.bodyChanged.connect(changed)
            notification.appNameChanged.connect(changed)
            notification.actionsChanged.connect(changed)
            notification.expireTimeoutChanged.connect(changed)
            notification.urgencyChanged.connect(changed)
            notification.transientChanged.connect(changed)
            Alerts.post(notification)
        }
    }
    Component.onCompleted: {
        Live.safe = profile.safe
        Live.hostAccessibility = !!Quickshell.env("AT_SPI_BUS_ADDRESS")
        Live.devicesRequested = !profile.safe && Quickshell.env("KORSI_DEVICES") === "1"
    }
    SessionBridge { python: profile.python; services: profile.services; core: root.core }
    ClipboardBridge {}
    Loader {
        active: Live.devicesRequested
        source: "Devices.qml"
        onLoaded: Live.devices = item
    }
    // The StatusNotifier watcher belongs to the nested session bus only.
    // Some Quickshell packages omit this module; the bar works without it.
    Loader {
        source: "Tray.qml"
        onLoaded: Live.tray = item
    }

    IpcHandler {
        target: "korsi"
        function toggle(name: string): void { if (root.ready) Live.toggle(name) }
        // Keep window titles, document paths, messages and device names private.
        function state(): string {
            return JSON.stringify({connected: Live.connected, panel: Live.panel, interactive: !!Live.panel && Live.interactive,
                workspace: (Live.workspaces.find(w => w.focused) || {}).id || "",
                focused: Live.focused ? Live.focused.id : "", windows: Live.windows.length,
                outputs: Quickshell.screens.length, keyboard: Live.keyboard.current_idx,
                displays: Displays.outputs.length, scaling: !!Displays.trial, confirmingScale: Displays.ready,
                browsing: Designs.browsing, canBrowse: Designs.canBrowse, dialog: Designs.dialogOpen,
                designError: !!Designs.error,
                asleep: Live.asleep, hostAvailable: Live.hostAvailable, requestingLock: Live.requestingLock,
                lockFailed: !!Live.lockError,
                apps: Live.applications.length, pins: Live.pins.length, dock: Live.dock.length,
                tray: Live.tray ? Live.tray.items.length : -1,
                documents: Live.documents.length, recent: Live.recent,
                notifications: Alerts.history.length, groups: Alerts.groups.length, unread: Alerts.unread,
                activeNotifications: Alerts.history.filter(n => !!n.source).length,
                popup: !!Alerts.popup && !Live.status, quiet: Alerts.quiet, status: !!Live.status, devices: !!Live.devices,
                audio: !!Live.devices && !!Live.devices.audio, battery: !!Live.devices && Live.devices.battery >= 0,
                audioOutputs: Live.devices && Live.devices.routing ? Live.devices.routing.outputs.length : 0,
                changingOutput: !!Live.devices && !!Live.devices.routing && Live.devices.routing.changing,
                wifi: !!Live.devices && Live.devices.hasWifi, bluetooth: !!Live.devices && Live.devices.hasBluetooth,
                changingRadio: !!Live.devices && (Live.devices.changingWifi || Live.devices.changingBluetooth),
                wifiConnected: !!Live.devices && Live.devices.wifiConnected, connections: Live.devices ? Live.devices.connections : 0,
                charging: !!Live.devices && Live.devices.charging, persistent: Profiles.persistent,
                brightness: !!Live.devices && Live.devices.brightness >= 0, power: !!Live.devices && !!Live.devices.power,
                refreshing: !!Live.devices && Live.devices.refreshing,
                needsRestart: !!Live.devices && Live.devices.needsRestart,
                layout: Profiles.draft.layout, uiScale: Profiles.draft.uiScale, dirty: Profiles.dirty, saving: Profiles.saving,
                safe: profile.safe, designs: Designs.copies.length, damaged: Profiles.damaged,
                page: Live.panel === "studio" ? Session.studioPage : Live.panel === "settings" ? Session.settingsPage : "",
                measuring: Performance.active,
                measured: Performance.ready, timed: Performance.frameInterval > 0, baseline: !!Performance.baseline})
        }
    }
}
