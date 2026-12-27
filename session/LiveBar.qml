pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"
import "../shell/models/Geometry.js" as Geometry
import "../shell/components"

Item {
    id: bar
    enabled: Live.desktopEnabled
    required property string output
    readonly property var devices: Live.devices
    readonly property int target: Math.min(height - 6, 36)
    readonly property bool narrow: width < 820
    readonly property var slots: Geometry.bar(Session.profile, width, {
        launcher: launcher.width, workspaces: workspaceGroup.width, clock: clock.visible ? clock.width : 0,
        notifications: notices.width, settings: settings.width, session: power.width
    })
    readonly property int leftSpan: slots.leftSpan
    readonly property int rightSpan: slots.rightSpan
    readonly property var spaces: Live.spaces(output)
    readonly property var visibleSpaces: {
        const count = width < 620 ? 3 : narrow ? 5 : 8
        const current = spaces.findIndex(w => w.active)
        const first = Math.max(0, Math.min(spaces.length - count, current - Math.floor(count / 2)))
        return spaces.slice(first, first + count)
    }
    readonly property int taskSize: Math.min(narrow ? 24 : 30, height - 14)
    readonly property int taskStart: slots.start + 12
    readonly property int capacity: Math.max(0, Math.floor((slots.end - taskStart - 8) / (taskSize + 10)))
    width: Math.min(parent.width - Session.margin * 2, Session.compact ? 920 : parent.width)
    height: Session.barHeight
    x: Math.round((parent.width - width) / 2)
    y: Session.barTop ? Session.margin : parent.height - height - Session.margin

    WorkspaceSwipe {
        onStep: direction => {
            const index = bar.spaces.findIndex(w => w.active)
            if (index >= 0) Live.switchTo(bar.spaces[index + direction])
        }
    }

    component Rule: Item {
        width: 12; height: bar.target
        Rectangle { anchors.centerIn: parent; width: 1; height: 17; color: F.Style.border }
    }
    Surface {
        width: bar.leftSpan; height: bar.height
        radius: Session.edge ? 0 : Session.profile.panelRadius
        border.width: Session.edge ? 0 : 1
    }
    Surface { visible: Session.canvas; width: bar.rightSpan; height: bar.height; anchors.right: parent.right }
    Row {
        id: launcher
        x: bar.slots.pos.launcher; anchors.verticalCenter: parent.verticalCenter
        F.Tile {
            objectName: "live-launcher"
            width: brand.width + 18; height: bar.target
            hint: "Applications · Alt+" + Session.launcherKey; hintBelow: Session.barTop
            onClicked: Live.toggle("launcher", bar.output)
            Row {
                id: brand
                anchors.centerIn: parent; spacing: 6
                Image {
                    width: 23; height: 23; sourceSize: Qt.size(width, height)
                    source: F.Style.asset(F.Style.light ? "brand/korsi-dark.svg" : F.Style.contrast ? "brand/korsi-light.svg" : "brand/korsi.svg")
                }
                F.Label {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !bar.narrow && !Session.edge && !Session.canvas && !Session.compact
                    text: "Korsi"; size: 15; weight: Font.DemiBold; font.letterSpacing: -0.35
                }
            }
        }
    }
    Row {
        id: workspaceGroup
        x: bar.slots.pos.workspaces; anchors.verticalCenter: parent.verticalCenter
        Rule { visible: bar.width >= 560 }
        F.Action {
            objectName: "live-overview"
            visible: bar.width >= 560
            height: bar.target; width: height; flat: true; symbol: "columns-2"
            hint: "Overview · Alt+O"; hintBelow: Session.barTop
            onClicked: Live.command(["niri", "overview"])
        }
        Row {
            visible: Session.profile.workspaces && bar.width >= 500
            Repeater {
                model: bar.visibleSpaces
                F.Tile {
                    id: dot
                    required property var modelData
                    readonly property bool occupied: Live.windows.some(w => w.workspace === modelData.id)
                    objectName: "live-workspace-" + modelData.index
                    width: modelData.active ? 32 : 20; height: bar.target
                    hint: "Workspace " + (modelData.name || modelData.index) + (modelData.index <= 4 ? " · Alt+" + modelData.index : "")
                    hintBelow: Session.barTop; checked: modelData.active
                    onClicked: Live.switchTo(modelData)
                    Rectangle {
                        anchors.centerIn: parent
                        radius: 4; height: 7; width: dot.modelData.active ? 23 : 7
                        color: dot.modelData.urgent ? F.Style.danger : dot.modelData.active ? F.Style.accent
                               : dot.occupied || dot.hovered ? F.Style.text : F.Style.alpha(F.Style.text, 0.36)
                        Behavior on width { NumberAnimation { duration: F.Style.fast } }
                    }
                }
            }
        }
    }
    Row {
        x: bar.slots.start; anchors.verticalCenter: parent.verticalCenter
        visible: Session.edge && bar.capacity > 0
        Rule {}
        Row {
            anchors.verticalCenter: parent.verticalCenter
            height: bar.taskSize + 10
            Repeater {
                model: Session.edge ? Live.dock.slice(0, bar.capacity) : []
                TaskButton {
                    required property var modelData
                    task: modelData; size: bar.taskSize; hintBelow: Session.barTop
                }
            }
        }
    }
    F.Label {
        x: bar.slots.start + 14; width: Math.max(0, bar.slots.middle - x - 16)
        anchors.verticalCenter: parent.verticalCenter
        visible: width > 100 && !Session.canvas && !Session.edge && !Session.compact
        color: F.Style.muted; size: 13
        text: !Live.connected ? "Connecting to Niri…" : Live.focusedOutput === bar.output && Live.focused ? Live.focused.title : ""
    }
    F.Tile {
        id: clock
        objectName: "live-calendar"
        visible: !Session.canvas && bar.width >= 560
        anchors.verticalCenter: parent.verticalCenter
        width: clockText.implicitWidth + 24; height: bar.target
        x: bar.slots.pos.clock
        // Leave room for at least two app icons on Edge before adding the date.
        readonly property real available: bar.width - Session.profile.barPadding * 2 - launcher.width - workspaceGroup.width
            - notices.width - settings.width - power.width - (Session.edge ? 20 + 2 * (bar.taskSize + 10) : 16)
        TextMetrics { id: fullClock; font: clockText.font; text: Session.dateText + "   ·   " + Session.timeText }
        text: Session.profile.showDate && !bar.narrow && fullClock.advanceWidth + 24 <= available ? fullClock.text : Session.timeText
        onClicked: Live.toggle("calendar", bar.output)
        F.Label { id: clockText; anchors.centerIn: parent; text: clock.text; size: 13; weight: Font.DemiBold }
    }
    Row {
        id: notices
        x: bar.slots.pos.notifications; anchors.verticalCenter: parent.verticalCenter
        F.Action {
            objectName: "live-tray"
            visible: !!Live.tray && Live.tray.items.length > 0
            height: bar.target; width: height; flat: true; symbol: "grid-2x2"; iconSize: 16
            hint: "System tray · Alt+T"; hintBelow: Session.barTop
            onClicked: Live.toggle("tray", bar.output)
            Rectangle {
                visible: !!Live.tray && Live.tray.attention
                x: parent.width / 2 + 3; y: parent.height / 2 - 10
                radius: 4; width: 8; height: 8; color: F.Style.danger; border.color: F.Style.panel
            }
        }
        F.Action {
            objectName: "live-keyboard"
            visible: !!Live.language && bar.width >= 610
            width: 38; height: bar.target; flat: true; fontSize: 12
            text: Live.language.startsWith("Persian") ? "FA" : Live.language.slice(0, 2).toUpperCase()
            hint: Live.language + " · Alt+Shift+Space"; hintBelow: Session.barTop
            Accessible.description: hint
            onClicked: Live.command(["niri", "keyboard"])
        }
        F.Action {
            objectName: "live-notifications"
            height: bar.target; width: height; flat: true; symbol: Alerts.quiet ? "bell-off" : "bell"
            hint: "Notifications · Alt+N"; hintBelow: Session.barTop
            Accessible.description: Alerts.unread + " unread" + (Alerts.quiet ? ", Do not disturb" : "")
            onClicked: Live.toggle("notifications", bar.output)
            Rectangle {
                visible: Alerts.unread > 0 && !Alerts.quiet
                x: parent.width / 2 + 3; y: parent.height / 2 - 10
                radius: 4; width: 8; height: 8; color: F.Style.accent; border.color: F.Style.panel
            }
        }
    }
    Row {
        id: settings
        x: bar.slots.pos.settings; anchors.verticalCenter: parent.verticalCenter
        Rule {}
        F.Tile {
            objectName: "live-quick"
            height: bar.target; width: indicators.width + 18
            hint: "Quick settings · Alt+S"; hintBelow: Session.barTop
            onClicked: Live.toggle("quick", bar.output)
            Row {
                id: indicators
                anchors.centerIn: parent; spacing: 12
                F.Icon {
                    visible: !!bar.devices && bar.devices.hasWifi && !bar.narrow
                    symbol: bar.devices && bar.devices.wifi ? "wifi" : "wifi-off"
                }
                F.Icon {
                    visible: !!bar.devices && bar.devices.bluetooth && !bar.narrow
                    symbol: "bluetooth"
                }
                F.Icon {
                    visible: !!bar.devices && !!bar.devices.audio && !bar.narrow
                    symbol: !bar.devices || !bar.devices.audio || bar.devices.audio.muted ? "volume-x" : bar.devices.audio.volume < 0.45 ? "volume-1" : "volume-2"
                }
                BatteryIndicator {
                    visible: !!bar.devices && bar.devices.battery >= 0 && !bar.narrow
                }
                F.Icon { symbol: "sliders-horizontal" }
            }
        }
    }
    Row {
        id: power
        x: bar.slots.pos.session; anchors.verticalCenter: parent.verticalCenter
        F.Action {
            objectName: "live-session"
            height: bar.target; width: height; flat: true; symbol: "power"
            hint: "Session · Alt+Shift+S"; hintBelow: Session.barTop
            onClicked: Live.toggle("session", bar.output)
        }
    }
}
