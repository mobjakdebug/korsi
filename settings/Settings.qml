pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"
import "../shell/components" as Shell

Item {
    id: settings
    objectName: "settings"
    readonly property var pages: [
        {id: "system", title: "System", symbol: "monitor"},
        {id: "desktop", title: "Desktop", symbol: "layout-dashboard"},
        {id: "connections", title: "Connectivity", symbol: "wifi"},
        {id: "access", title: "Accessibility", symbol: "accessibility"},
        {id: "about", title: "About", symbol: "info"}
    ]
    readonly property var page: pages.find(p => p.id === Session.settingsPage) || pages[0]
    readonly property int sidebar: width < 590 ? 60 : 178
    onPageChanged: if (pane) pane.contentY = 0
    F.ScrollPane {
        id: nav
        width: settings.sidebar; height: parent.height
        inset: settings.sidebar === 60 ? 7 : 12; spacing: 4
        Repeater {
            model: settings.pages
            F.MenuRow {
                required property var modelData
                objectName: "settings-" + modelData.id
                width: nav.body.width
                text: settings.sidebar === 60 ? "" : modelData.title
                hint: text ? "" : modelData.title
                symbol: modelData.symbol
                active: settings.page.id === modelData.id
                onClicked: Session.settingsPage = modelData.id
            }
        }
    }
    Rectangle { x: settings.sidebar - 1; height: parent.height; width: 1; color: F.Style.divider }
    F.ScrollPane {
        id: pane
        anchors { left: nav.right; right: parent.right; top: parent.top; bottom: parent.bottom }
        spacing: 18
        F.Label { text: settings.page.title; size: 24; weight: Font.DemiBold; font.letterSpacing: -0.6 }
        Loader {
            width: pane.body.width
            sourceComponent: {
                switch (settings.page.id) {
                case "desktop": return design
                case "access": return accessibility
                case "connections": return connections
                case "about": return about
                default: return system
                }
            }
        }
    }
    component Explanation: F.Label {
        width: pane.body.width
        wrapMode: Text.WordWrap; color: F.Style.muted; lineHeight: 1.25; size: 13
    }
    component Divider: Rectangle { width: pane.body.width; height: 1; color: F.Style.divider }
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
                    onClicked: Session.customize(modelData.page)
                }
            }
        }
    }
    Component {
        id: accessibility
        Column {
            spacing: 16
            Explanation { text: "Changes appear immediately. Use Apply in Lahaf to keep them." }
            F.Toggle {
                objectName: "settings-contrast"
                width: parent.width; text: "High contrast"; symbol: "contrast"; value: F.Style.contrast
                onEdited: enabled => Profiles.edit("theme", enabled ? "contrast" : Session.previousTheme)
            }
            F.Toggle {
                objectName: "settings-motion"
                width: parent.width; text: "Reduce motion"; value: Session.profile.reduceMotion; symbol: "wind"
                onEdited: value => Profiles.edit("reduceMotion", value)
            }
            Divider {}
            F.Action { objectName: "settings-review"; text: "Review in Lahaf"; symbol: "sliders-horizontal"; onClicked: Session.customize() }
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
            F.Label { text: "Korsi Desktop 0.4 dev · Aurora"; weight: Font.DemiBold; size: 17 }
            Explanation { text: "An interactive preview of Forma and Lahaf Studio. Settings, apps and workspaces run inside this window." }
            Explanation { text: Profiles.persistent ? "Quickshell · Local Rust profile storage" : "Session profiles · Temporary changes" }
            F.Label { text: "کرسی"; size: 20; weight: Font.Medium; color: F.Style.accent }
            F.Action { text: "Keyboard shortcuts"; symbol: "keyboard"; onClicked: { Session.guidePage = "keys"; Session.open("browser") } }
        }
    }
}
