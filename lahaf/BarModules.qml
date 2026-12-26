pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: root
    implicitHeight: 182
    readonly property var modules: Profiles.draft.barOrder.split(",")
    readonly property var symbols: ({launcher: "grid-2x2", workspaces: "columns-2", clock: "clock-3", notifications: "bell", settings: "sliders-horizontal", session: "power"})
    readonly property var names: ({launcher: "Launcher", workspaces: "Workspaces", clock: "Clock", notifications: "Notifications", settings: "Quick settings", session: "Session"})
    property string selected: "launcher"
    readonly property int current: modules.indexOf(selected)
    property int from: -1
    property int to: -1
    property real offset: 0
    readonly property real cell: (width - 16) / modules.length

    function move(index, position) {
        selected = modules[index]
        if (Profiles.moveModule(index, position)) tiles.itemAt(position).forceActiveFocus(Qt.TabFocusReason)
    }
    function release() {
        const a = from, b = to
        from = -1
        to = -1
        offset = 0
        if (a !== b) move(a, b)
    }
    F.Label { x: 8; y: 10; text: "Module order"; weight: Font.DemiBold }
    F.Label { x: 8; y: 35; width: parent.width - 16; text: "Drag a tile or use the left and right arrows."; size: 12; color: F.Style.muted }
    Repeater {
        id: tiles
        model: Profiles.modules.length
        F.Tile {
            id: tile
            required property int index
            readonly property string key: root.modules[index]
            readonly property int slot: root.from < 0 || index === root.from ? index
                : index > root.from && index <= root.to ? index - 1
                : index < root.from && index >= root.to ? index + 1 : index
            objectName: "module-" + key
            width: root.cell - 4; height: 50; y: 61
            x: 10 + slot * root.cell + (root.from === index ? root.offset : 0)
            z: root.from === index ? 1 : 0
            text: root.names[key]; active: key === root.selected
            hint: root.from < 0 ? text : ""
            idle: F.Style.surface; corners: 8
            Accessible.name: text + ", position " + (index + 1) + " of 6"
            onClicked: root.selected = key
            onActiveFocusChanged: if (activeFocus) root.selected = key
            Keys.onLeftPressed: root.move(index, index - 1)
            Keys.onRightPressed: root.move(index, index + 1)
            F.Icon { anchors.centerIn: parent; anchors.verticalCenterOffset: -3; size: 19; symbol: root.symbols[tile.key]; color: tile.active ? F.Style.accent : F.Style.text }
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 39; width: 14; height: 2; radius: 1; color: tile.active ? F.Style.accent : F.Style.muted; opacity: .6 }
            MouseArea {
                anchors.fill: parent; preventStealing: true; cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                property real origin
                onPressed: m => {
                    root.selected = tile.key
                    tile.forceActiveFocus(Qt.MouseFocusReason)
                    origin = mapToItem(root, m.x, m.y).x
                    root.from = tile.index
                    root.to = tile.index
                }
                onPositionChanged: m => {
                    if (!pressed) return
                    const x = mapToItem(root, m.x, m.y).x
                    root.offset = Math.max(-tile.index * root.cell, Math.min((5 - tile.index) * root.cell, x - origin))
                    root.to = Math.max(0, Math.min(5, Math.floor((x - 8) / root.cell)))
                }
                onCanceled: { root.to = root.from; root.release() }
                onReleased: root.release()
            }
        }
    }
    F.Label { x: 8; y: 129; text: root.names[root.selected]; weight: Font.Medium; size: 13 }
    F.Label {
        x: 8; y: 149; color: F.Style.muted; size: 12
        text: {
            if (root.selected === "clock" && Session.canvas) return "Hidden on Canvas"
            if (root.selected === "workspaces" && !Profiles.draft.workspaces) return "Indicators hidden"
            const index = root.to >= 0 ? root.to : root.current
            return index < 2 ? "Left" : index === 2 && !Session.edge && !Session.canvas ? "Center" : "Right"
        }
    }
    Row {
        anchors { right: parent.right; rightMargin: 8 }
        y: 130; spacing: 6
        F.Action {
            objectName: "module-earlier"; symbol: "arrow-left"; hint: "Move earlier"; enabled: root.current > 0
            onClicked: root.move(root.current, root.current - 1)
        }
        F.Action {
            objectName: "module-later"; symbol: "arrow-right"; hint: "Move later"; enabled: root.current < 5
            onClicked: root.move(root.current, root.current + 1)
        }
    }
}
