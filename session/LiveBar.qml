pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"
import "../shell/components"

Item {
    id: bar
    required property string output
    readonly property var devices: Live.devices
    readonly property int target: Math.min(height - 6, 36)
    readonly property bool narrow: width < 820
    readonly property int leftSpan: Session.canvas ? left.width + 16 : width
    readonly property int rightSpan: Session.canvas ? right.width + 16 : 0
    readonly property var spaces: Live.spaces(output)
    readonly property var visibleSpaces: {
        const count = width < 620 ? 3 : narrow ? 5 : 8
        const current = spaces.findIndex(w => w.active)
        const first = Math.max(0, Math.min(spaces.length - count, current - Math.floor(count / 2)))
        return spaces.slice(first, first + count)
    }
    readonly property int taskSize: Math.min(narrow ? 24 : 30, height - 14)
    readonly property int taskStart: left.x + taskRow.x
    readonly property int capacity: Math.max(0, Math.floor(((clock.visible ? clock.x : right.x) - taskStart - 8) / (taskSize + 10)))
    width: Math.min(parent.width - Session.margin * 2, Session.compact ? 920 : parent.width)
    height: Session.barHeight
    x: Math.round((parent.width - width) / 2)
    y: Session.barTop ? Session.margin : parent.height - height - Session.margin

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
        id: left
        x: 8; anchors.verticalCenter: parent.verticalCenter
        F.Tile {
            objectName: "live-launcher"
            width: brand.width + 18; height: bar.target
            hint: "Applications · Alt+Space"; hintBelow: Session.barTop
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
                    hintBelow: Session.barTop; Accessible.checked: modelData.active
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
        Rule { visible: Session.edge }
        Row {
            id: taskRow
            anchors.verticalCenter: parent.verticalCenter
            visible: Session.edge
            // Keep the start position measurable even when no icon fits.
            width: Math.max(1, implicitWidth); height: bar.taskSize + 10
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
        anchors { left: left.right; leftMargin: 14; right: clock.left; rightMargin: 16; verticalCenter: parent.verticalCenter }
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
        x: Session.edge ? right.x - width - 8 : Math.round((bar.width - width) / 2)
        // Leave room for at least two app icons on Edge before adding the date.
        readonly property real available: Session.edge ? right.x - bar.taskStart - 16 - 2 * (bar.taskSize + 10)
            : 2 * Math.min(bar.width / 2 - left.width - 16, right.x - bar.width / 2 - 8)
        TextMetrics { id: fullClock; font: clockText.font; text: Session.dateText + "   ·   " + Session.timeText }
        text: Session.profile.showDate && !bar.narrow && fullClock.advanceWidth + 24 <= available ? fullClock.text : Session.timeText
        onClicked: Live.toggle("calendar", bar.output)
        F.Label { id: clockText; anchors.centerIn: parent; text: clock.text; size: 13; weight: Font.DemiBold }
    }
    Row {
        id: right
        anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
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
            onClicked: Live.command(["niri", "keyboard"])
        }
        F.Action {
            objectName: "live-notifications"
            height: bar.target; width: height; flat: true; symbol: Alerts.quiet ? "bell-off" : "bell"
            hint: "Notifications · Alt+N"; hintBelow: Session.barTop
            onClicked: Live.toggle("notifications", bar.output)
            Rectangle {
                visible: Alerts.unread > 0 && !Alerts.quiet
                x: parent.width / 2 + 3; y: parent.height / 2 - 10
                radius: 4; width: 8; height: 8; color: F.Style.accent; border.color: F.Style.panel
            }
        }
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
        F.Action {
            objectName: "live-session"
            height: bar.target; width: height; flat: true; symbol: "power"
            hint: "Session"; hintBelow: Session.barTop
            onClicked: Live.toggle("session", bar.output)
        }
    }
}
