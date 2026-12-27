pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

F.ScrollPane {
    id: root
    implicitWidth: 556; implicitHeight: testing ? 402 : multiple ? 468 : 426
    inset: 22; spacing: 13
    readonly property var screenInfo: Displays.selected
    readonly property var outputs: Displays.outputs
    readonly property bool testing: !!Displays.trial
    readonly property bool multiple: outputs.length > 1
    readonly property bool elsewhere: !!screenInfo && screenInfo.name !== Live.focusedOutput
    readonly property var choices: Displays.scales.filter(n => Displays.fits(screenInfo, n))
    readonly property int percent: screenInfo ? Math.round(screenInfo.scale * 100) : 0
    Accessible.role: Accessible.Dialog
    Accessible.name: "Displays"
    onTestingChanged: if (!testing) Qt.callLater(restoreFocus)
    onOutputsChanged: Qt.callLater(restoreFocus)

    // A snapshot can remove the focused monitor or the entire row of actions.
    // Let the delegates settle and keep focus on any control that survived.
    function restoreFocus() {
        if (Live.panel !== "displays" || !visible || testing || !Window.window) return
        if (!screenInfo && !Displays.error) return  // Still waiting for the initial snapshot.
        const current = Window.window.activeFocusItem
        if (current && current.enabled && current.visible && current.activeFocusOnTab) return
        const target = screenInfo ? map : refresh
        target.forceActiveFocus(Qt.TabFocusReason)
    }

    function cycle(direction, moveFocus = false) {
        if (!multiple || testing) return
        const index = outputs.findIndex(d => d.name === Displays.selection)
        const next = (index + direction + outputs.length) % outputs.length
        Displays.selection = outputs[next].name
        if (moveFocus && monitors.itemAt(next)) monitors.itemAt(next).forceActiveFocus(Qt.TabFocusReason)
    }

    Item {
        width: root.body.width; height: 32
        F.Label { text: "Displays"; size: 21; weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        Row {
            anchors.right: parent.right; spacing: 6
            F.Action {
                id: refresh
                objectName: "display-refresh"; Accessible.description: Displays.error
                symbol: "rotate-ccw"; hint: "Refresh displays"; flat: true; enabled: !root.testing
                onClicked: Displays.refresh()
            }
            F.Action { symbol: "x"; hint: root.testing ? "Revert scale" : "Close"; flat: true; onClicked: Live.dismiss() }
        }
    }
    FocusScope {
        id: map
        focus: true
        width: root.body.width; height: root.height < 400 ? 104 : 146
        Rectangle { anchors.fill: parent; radius: 12; color: F.Style.bg; border.color: F.Style.divider }
        readonly property real originX: root.outputs.length ? Math.min(...root.outputs.map(d => d.x)) : 0
        readonly property real originY: root.outputs.length ? Math.min(...root.outputs.map(d => d.y)) : 0
        readonly property real span: root.outputs.length ? Math.max(...root.outputs.map(d => d.x + d.width)) - originX : 1
        readonly property real rise: root.outputs.length ? Math.max(...root.outputs.map(d => d.y + d.height)) - originY : 1
        readonly property real factor: Math.min((width - 32) / span, (height - 26) / rise)
        Repeater {
            id: monitors
            model: root.outputs
            F.Tile {
                id: target
                required property var modelData
                required property int index
                objectName: "display-" + index
                x: Math.round((map.width - map.span * map.factor) / 2 + (modelData.x - map.originX) * map.factor) + 2
                y: Math.round((map.height - map.rise * map.factor) / 2 + (modelData.y - map.originY) * map.factor) + 2
                width: Math.max(4, Math.floor(modelData.width * map.factor) - 4)
                height: Math.max(4, Math.floor(modelData.height * map.factor) - 4)
                enabled: !root.testing; opacity: 1
                text: modelData.name + ", " + modelData.width + " by " + modelData.height + ", " + Math.round(modelData.scale * 100) + "%"
                active: Displays.selection === modelData.name
                focus: active
                Accessible.role: Accessible.RadioButton; checked: active
                onClicked: Displays.selection = modelData.name
                Keys.onLeftPressed: root.cycle(-1, true)
                Keys.onRightPressed: root.cycle(1, true)
                F.Thumbnail {
                    anchors.fill: parent; anchors.margins: 3
                    visible: width > 16 && height > 16
                    source: F.Style.preview(Session.profile.wallpaper, Profiles.lightWallpaper)
                    surround: F.Style.bg; selected: target.active; showCheck: false; highlighted: target.hovered
                    caption: width > 124 && height > 62 ? target.modelData.name : ""
                }
                Rectangle {
                    visible: target.width >= 40 && target.height >= 40
                    x: 10; y: 10; width: 25; height: 25; radius: 7
                    color: target.active ? F.Style.accent : F.Style.panel
                    F.Label {
                        anchors.centerIn: parent; text: target.index + 1; size: 13; weight: Font.Bold
                        color: target.active ? F.Style.accentInk : F.Style.text
                    }
                }
                Rectangle {
                    anchors.fill: parent; radius: 10; visible: target.visualFocus
                    color: "transparent"; border.color: F.Style.text; border.width: 2
                }
            }
        }
        F.Label {
            anchors.centerIn: parent; width: parent.width - 32; horizontalAlignment: Text.AlignHCenter
            visible: !root.outputs.length; wrapMode: Text.WordWrap; color: F.Style.muted
            text: Displays.error || "Looking for active displays…"
        }
    }
    Item {
        width: root.body.width; height: 42; visible: !!root.screenInfo
        Column {
            anchors { left: parent.left; right: navigation.left; verticalCenter: parent.verticalCenter }
            spacing: 4
            F.Label {
                width: parent.width; weight: Font.DemiBold; size: 15
                text: !root.screenInfo ? "" : root.screenInfo.name + (root.elsewhere ? "" : "  ·  Focused")
            }
            F.Label {
                width: parent.width; size: 12; color: F.Style.muted
                text: !root.screenInfo ? "" : root.screenInfo.width + " × " + root.screenInfo.height + " logical pixels   ·   "
                    + root.percent + "%" + (root.screenInfo.refresh ? "   ·   " + Math.round(root.screenInfo.refresh / 1000) + " Hz" : "")
            }
        }
        Row {
            id: navigation
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            visible: root.multiple && !root.testing; spacing: 4
            F.Action { symbol: "chevron-left"; hint: "Previous display"; onClicked: root.cycle(-1) }
            F.Action { symbol: "chevron-right"; hint: "Next display"; onClicked: root.cycle(1) }
        }
    }
    Rectangle { width: root.body.width; height: 1; color: F.Style.divider }
    Column {
        width: root.body.width; spacing: 10; visible: !root.testing && !!root.screenInfo
        F.Label { text: "Display scale"; weight: Font.DemiBold }
        F.Choice {
            objectName: "display-scale"; label: "Try display scale"
            width: parent.width; visible: root.choices.length > 0
            value: String(root.percent)
            options: root.choices.map(n => ({id: String(n), name: n + "%"}))
            onPicked: value => Displays.start(Number(value))
        }
        F.Label {
            width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted; size: 13
            text: root.choices.length > 1 ? "Try a scale for 15 seconds. It affects apps on this display for this session. Lahaf’s interface scale stays separate."
                : "Larger scales need at least 720 × 500 logical pixels. Enlarge the Niri window to see more options."
        }
        Row {
            visible: root.multiple; spacing: 8
            F.Action {
                objectName: "focus-display"; text: "Focus display"; symbol: "monitor"; enabled: root.elsewhere
                onClicked: Live.command(["niri", "monitor", root.screenInfo.name])
            }
            F.Action {
                objectName: "move-to-display"; text: "Move window here"; symbol: "move"; enabled: root.elsewhere && !!Live.activeWindow
                onClicked: Live.command(["niri", "move-to-monitor", Live.activeWindow.id, root.screenInfo.name])
            }
        }
    }
    Column {
        width: root.body.width; spacing: 12; visible: root.testing
        F.Label {
            width: parent.width; size: 15; weight: Font.DemiBold; wrapMode: Text.WordWrap
            text: !Displays.trial ? "" : Displays.deciding ? "Checking display…" : !Displays.ready ? "Trying scale…"
                : "Keep " + Displays.trial.percent + "%?  Reverting in " + Displays.seconds + " s"
        }
        Rectangle {
            width: parent.width; height: 4; radius: 2; color: F.Style.raised
            Rectangle { height: parent.height; width: parent.width * Displays.seconds / 15; radius: 2; color: F.Style.accent }
        }
        Row {
            spacing: 10; enabled: Displays.ready && !Displays.deciding
            F.Action {
                id: revert
                objectName: "display-revert"; text: "Revert"; symbol: "rotate-ccw"
                Accessible.description: Displays.trial ? "Restore " + Math.round(Displays.trial.before * 100) + "% on " + Displays.trial.name + "." : ""
                onClicked: Displays.decide(false)
                onEnabledChanged: if (enabled && visible && Displays.trial) {
                    forceActiveFocus(Qt.TabFocusReason)
                    Accessible.announce("Keep " + Displays.trial.percent + "% on " + Displays.trial.name + "? Reverting in 15 seconds.")
                }
            }
            F.Action {
                objectName: "display-keep"; text: "Keep scale"; primary: true
                Accessible.description: Displays.trial ? "Keep " + Displays.trial.percent + "% on " + Displays.trial.name + " until this session ends." : ""
                onClicked: Displays.decide(true)
            }
        }
    }
}
