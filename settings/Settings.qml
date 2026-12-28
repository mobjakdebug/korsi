pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../lahaf" as Lahaf
import "../session" as Wayland
import "../shell/models"
import "../shell/components" as Shell

Item {
    id: settings
    objectName: "settings"
    property bool nested: false
    implicitWidth: 792; implicitHeight: 558
    Accessible.role: nested ? Accessible.Dialog : Accessible.Pane
    Accessible.name: "Korsi Settings"
    readonly property var pages: nested ? Session.settingsPages : Session.previewPages
    readonly property var page: pages.find(p => p.id === Session.settingsPage) || pages[0]
    readonly property int sidebar: width < 590 ? 58 : 178
    onPageChanged: if (pane) pane.contentY = 0
    function activate() { nav.activate() }
    function restoreKeyboardFocus() {
        if (!visible || !enabled || Live.panel !== "settings" || page.id !== "keyboard" || !Window.window) return
        const item = Window.window.activeFocusItem
        if (!item || !item.enabled || !item.visible || !item.activeFocusOnTab) activate()
    }
    function customize(page = "") {
        if (!nested) { Session.customize(page); return }
        if (Profiles.busy || Live.asleep || Live.panel !== "settings") return
        if (page) Session.studioPage = page
        Live.toggle("studio", Live.output)
    }
    Component.onCompleted: if (nested) activate()
    Keys.onPressed: event => {
        if (event.key !== Qt.Key_F6) return
        if (nav.currentTab && nav.currentTab.activeFocus) nav.focusSection()
        else activate()
        event.accepted = true
    }
    Item {
        id: header
        width: parent.width; height: settings.nested ? 54 : 0; visible: settings.nested
        Image {
            x: 18; y: 13; width: 28; height: 28; sourceSize: Qt.size(28, 28)
            source: Session.icon("settings")
        }
        F.Label { x: 56; height: parent.height; text: "Korsi Settings"; size: 16; weight: Font.DemiBold }
        Row {
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 8
            F.Action {
                objectName: "settings-draft"; visible: Profiles.dirty; enabled: !Profiles.busy
                text: Profiles.saving ? "Saving…" : "Review draft"; symbol: "sliders-horizontal"; height: 32
                Accessible.description: "Open the current design in Lahaf Studio."
                onClicked: settings.customize("history")
            }
            F.Action {
                objectName: "close-live-settings"; flat: true; symbol: "x"; hint: "Close Settings"; enabled: !Profiles.busy
                onClicked: Live.dismiss()
            }
        }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: F.Style.divider }
    }
    Rectangle {
        anchors { left: parent.left; leftMargin: 1; top: header.bottom; bottom: parent.bottom; bottomMargin: 1 }
        width: settings.sidebar - 1; bottomLeftRadius: settings.nested ? Session.profile.panelRadius : Session.profile.windowRadius
        color: F.Style.panel
    }
    F.PageList {
        id: nav
        objectName: "settings-nav"; Accessible.name: "Settings pages"
        anchors { top: header.bottom; bottom: parent.bottom }
        width: settings.sidebar
        prefix: "settings-"; pages: settings.pages; pageId: settings.page.id
        section: sectionLoader; tight: height < 332
        onSelected: pageId => Session.settingsPage = pageId
    }
    Rectangle {
        anchors { top: header.bottom; bottom: parent.bottom }
        x: settings.sidebar - 1; width: 1; color: F.Style.divider
    }
    F.ScrollPane {
        id: pane
        objectName: "settings-pane"
        anchors { left: nav.right; right: parent.right; top: header.bottom; bottom: parent.bottom }
        spacing: 18
        Item {
            width: pane.body.width; height: 32
            F.Label { text: settings.page.title; size: 24; weight: Font.DemiBold; font.letterSpacing: -0.6 }
            Wayland.BatteryIndicator {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                visible: settings.nested && settings.page.id === "system" && level >= 0
            }
        }
        Explanation {
            objectName: "settings-warning"
            visible: !!text; color: F.Style.danger; Accessible.role: Accessible.AlertMessage
            text: Profiles.problem || (Profiles.damaged ? "Your saved design couldn’t be read. Changes are temporary. Open Profiles in Lahaf Studio for recovery." : "")
        }
        Loader {
            id: sectionLoader
            width: pane.body.width
            sourceComponent: {
                switch (settings.page.id) {
                case "desktop": return design
                case "access": return accessibility
                case "connections": return settings.nested ? radios : connections
                case "sound": return sound
                case "keyboard": return keyboard
                case "about": return about
                default: return settings.nested ? liveSystem : system
                }
            }
        }
    }
    component Explanation: F.Label {
        width: pane.body.width
        wrapMode: Text.WordWrap; color: F.Style.muted; lineHeight: 1.25; size: 13
    }
    component Divider: Rectangle { width: pane.body.width; height: 1; color: F.Style.divider }
    component LiveSwitch: Wayland.DeviceSwitch {
        width: pane.body.width
        onLostFocusTarget: if (visible && Live.panel === "settings") settings.activate()
    }
    component Restart: F.MenuRow {
        objectName: "settings-reconnect"
        width: pane.body.width; visible: !!Live.devices && Live.devices.needsRestart
        text: "Restart shell to reconnect devices"; symbol: "rotate-ccw"; suffix: "Session"
        onVisibleChanged: if (!visible && focus && settings.visible && Live.panel === "settings") settings.activate()
        onClicked: Live.toggle("session", Live.output)
    }
    Component {
        id: liveSystem
        Column {
            spacing: 12
            F.MenuRow {
                objectName: "settings-displays"; width: parent.width; text: "Displays"; symbol: "monitor"
                suffix: "Alt+D"; Accessible.description: "Monitor focus, window placement and display scale. Alt+D."
                onClicked: Live.toggle("displays", Live.output)
            }
            F.MenuRow {
                objectName: "settings-session"; width: parent.width; text: "Session"; symbol: "power"
                suffix: "Alt+Shift+S"; Accessible.description: "Host lock request, shell restart and exit. Alt+Shift+S."
                onClicked: Live.toggle("session", Live.output)
            }
            LiveSwitch { setting: "quiet" }
            Divider {}
            Item {
                width: parent.width; height: 32
                F.Label { height: parent.height; text: "Power and brightness"; size: 16; weight: Font.DemiBold }
                F.Action {
                    objectName: "settings-refresh"; anchors.right: parent.right; flat: true
                    symbol: "rotate-ccw"; hint: "Refresh brightness and power profile"
                    visible: !!Live.devices; enabled: !!Live.devices && !Live.devices.refreshing
                    onClicked: Live.devices.refresh()
                }
            }
            Explanation {
                text: Live.devicesRequested ? "Backlight and power changes affect your whole computer."
                    : "Start Korsi with --devices to control your computer’s brightness and power profile."
            }
            Wayland.DeviceLevel {
                width: parent.width; sound: false
                onLostFocusTarget: if (visible && Live.panel === "settings") settings.activate()
            }
            LiveSwitch { setting: "power" }
            Restart {}
        }
    }
    Component {
        id: radios
        Column {
            spacing: 14
            Explanation {
                text: Live.devicesRequested ? "Turning off a radio disconnects devices across your whole computer. Use your host desktop to join a network or pair a device."
                    : "Wi-Fi and Bluetooth stay with your host desktop. Start Korsi with --devices to enable these controls."
            }
            LiveSwitch { setting: "wifi" }
            Divider {}
            LiveSwitch { setting: "bluetooth" }
            Restart {}
        }
    }
    Component {
        id: sound
        Sound { onLostFocusTarget: if (visible && Live.panel === "settings") settings.activate() }
    }
    Component {
        id: keyboard
        Column {
            spacing: 12
            Explanation {
                text: Live.keyboard.names.length ? "Choose the keyboard layout for this Niri session. Alt+Shift+Space cycles through the layouts."
                    : "Waiting for Niri to report the keyboard layouts."
            }
            Repeater {
                model: Live.keyboard.names.length
                onCountChanged: Qt.callLater(settings.restoreKeyboardFocus)
                F.MenuRow {
                    required property int index
                    objectName: "settings-keyboard-" + index; width: pane.body.width
                    text: Live.keyboard.names[index] || ""; symbol: "keyboard"
                    active: index === Live.keyboard.current_idx; checked: active
                    enabled: Live.connected
                    suffix: active ? "Current" : ""
                    Accessible.role: Accessible.RadioButton
                    onClicked: Live.selectLayout(index)
                }
            }
            Divider {}
            F.MenuRow {
                objectName: "settings-open-shortcuts"; width: parent.width
                text: "Launcher and Studio shortcuts"; symbol: "sliders-horizontal"; suffix: "Lahaf Studio"
                Accessible.description: suffix
                onClicked: settings.customize("shortcuts")
            }
            Explanation { text: "Use Alt+Shift+/ for Niri’s shortcut list. Your host desktop may reserve some keys." }
        }
    }
    Component {
        id: system
        Column {
            spacing: 13
            Explanation { text: "These controls affect the preview window. They leave your device settings unchanged." }
            F.Label { text: "Volume"; size: 14; weight: Font.DemiBold }
            Shell.Level { objectName: "settings-volume"; width: parent.width }
            F.Label { text: "Brightness"; size: 14; weight: Font.DemiBold }
            Shell.Level { objectName: "settings-brightness"; width: parent.width; audio: false }
            Divider {}
            F.Toggle {
                objectName: "settings-power"
                width: parent.width; text: "Power saver"; description: "Pause transitions in the preview."
                value: Session.powerSaver; symbol: "leaf"
                onEdited: value => Session.powerSaver = value
            }
            F.Toggle {
                objectName: "settings-dnd"
                width: parent.width; text: "Do not disturb"; value: Session.dnd; symbol: "bell-off"
                onEdited: value => Session.dnd = value
            }
        }
    }
    Component {
        id: connections
        Column {
            spacing: 12
            Explanation { text: "Try the indicators in the bar and Quick settings. This preview doesn’t scan for devices or connect to a network." }
            F.Toggle {
                objectName: "settings-wifi"
                width: parent.width; text: "Wi-Fi"; symbol: "wifi"; value: Session.wifi
                onEdited: value => Session.wifi = value
            }
            Divider {}
            F.Toggle {
                objectName: "settings-bluetooth"
                width: parent.width; text: "Bluetooth"; symbol: "bluetooth"; value: Session.bluetooth
                onEdited: value => Session.bluetooth = value
            }
        }
    }
    Component {
        id: design
        Column {
            spacing: 12
            Explanation { text: "Choose a setting to edit it in Lahaf Studio. Apply your design there when it’s ready." }
            Repeater {
                model: [
                    {page: "appearance", name: "Appearance", icon: "palette", value: F.Style.palette.name},
                    {page: "layout", name: "Layout", icon: "layout-dashboard", value: Profiles.layouts.find(l => l.id === Session.profile.layout).name},
                    {page: "bar", name: "Bar", icon: "panel-top", value: Session.profile.bar},
                    {page: "dock", name: "Dock", icon: "dock", value: Session.profile.dock},
                    {page: "widgets", name: "Widgets", icon: "grid-2x2", value: ""},
                    {page: "profiles", name: "Profiles", icon: "layers", value: ""}
                ]
                F.MenuRow {
                    required property var modelData
                    objectName: "settings-open-" + modelData.page
                    width: pane.body.width; text: modelData.name; symbol: modelData.icon; suffix: modelData.value
                    Accessible.description: suffix
                    onClicked: settings.customize(modelData.page)
                }
            }
        }
    }
    Component {
        id: accessibility
        Column {
            spacing: 16
            Explanation {
                text: Profiles.persistent ? "Changes appear immediately. Ctrl+S applies the whole design to the preview and Wayland session."
                    : "Changes appear immediately. Ctrl+S applies the whole design for this session only."
            }
            F.Toggle {
                objectName: "settings-contrast"
                width: parent.width; text: "High contrast"; symbol: "contrast"; value: Session.profile.theme === "contrast"
                enabled: !Profiles.busy
                onEdited: enabled => Profiles.edit("theme", enabled ? "contrast" : Session.previousTheme)
            }
            F.Toggle {
                objectName: "settings-motion"
                width: parent.width; text: "Reduce motion"; value: Session.profile.reduceMotion; symbol: "wind"
                enabled: !Profiles.busy
                onEdited: value => Profiles.edit("reduceMotion", value)
            }
            Lahaf.InterfaceScale { width: parent.width; prefix: "settings-scale-"; enabled: !Profiles.busy }
            Explanation { text: "Interface scale changes Korsi controls. Small screens may limit enlargement." }
            Divider {}
            Explanation {
                visible: settings.nested
                text: Live.hostAccessibility ? "Host assistive tools can access this session through AT-SPI."
                    : "Start Korsi with --accessibility to connect your host’s screen reader."
            }
            F.Action {
                objectName: "settings-review"; text: "Review in Lahaf"; symbol: "sliders-horizontal"; enabled: !Profiles.busy
                onClicked: settings.customize(settings.nested ? "history" : "")
            }
        }
    }
    Component {
        id: about
        Column {
            spacing: 18
            Image {
                width: 160; height: 50; sourceSize.width: 160
                source: F.Style.asset(F.Style.light ? "brand/wordmark-dark.svg" : "brand/wordmark-light.svg")
            }
            F.Label { text: "Korsi Desktop 0.5 dev · Essentials"; weight: Font.DemiBold; size: 17 }
            Explanation {
                text: settings.nested ? "A nested Wayland desktop with Niri and Quickshell. Applications run as your user. Your login choices stay in place."
                    : "An interactive preview of Forma and Lahaf Studio. Settings, apps and workspaces run inside this window."
            }
            Explanation { text: Profiles.persistent ? "Quickshell · Local Rust profile storage" : "Session profiles · Temporary changes" }
            F.Label { text: "کرسی"; size: 20; weight: Font.Medium; color: F.Style.accent }
            F.Action {
                objectName: "settings-shortcuts"; text: "Keyboard shortcuts"; symbol: "keyboard"
                onClicked: {
                    if (settings.nested) { Session.settingsPage = "keyboard"; settings.activate() }
                    else { Session.guidePage = "keys"; Session.open("browser") }
                }
            }
        }
    }
}
