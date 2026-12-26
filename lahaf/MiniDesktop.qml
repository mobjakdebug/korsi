pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"
import "../shell/models/Geometry.js" as Geometry
import "../session" as Shell

// An independent, interactive scale model. Never load a second shell, launch
// clients or duplicate the user's notes while comparing two designs.
Item {
    id: root
    required property var design
    required property bool editable
    required property bool nested
    readonly property var colors: F.Style.palettes.find(p => p.id === design.theme)
    readonly property color accent: F.Style.accentFor(colors, design.accent)
    readonly property color chrome: F.Style.alpha(colors.panel, design.theme === "contrast" ? 1 : design.opacity / 100)
    readonly property bool light: design.variant === "light" || (design.variant === "auto" && design.theme === "porcelain")
    readonly property bool edge: design.layout === "edge"
    readonly property bool canvas: design.layout === "canvas"
    readonly property bool compact: design.layout === "focus"
    readonly property bool barTop: design.bar === "top"
    readonly property int margin: edge ? 0 : compact ? 8 : 12
    readonly property int barSpace: margin + topBar.height
    readonly property int dockSpace: dockSize + 40
    readonly property int dockSize: Math.min(design.dockSize, Math.floor(((dock.vertical ? screen.height - barSpace : screen.width) - 68) / (apps.length + 1)) - 12)
    readonly property var apps: nested ? Live.dock.slice(0, 12).concat(["studio"]) : Session.dockApps
    readonly property string time: Qt.formatTime(Session.now, design.clock24 ? "HH:mm" : "h:mm AP")
    readonly property string family: design.font === "inter" ? F.Style.inter.name : F.Style.persian
    readonly property bool showWindows: Session.studioPage === "windows" || Session.studioPage === "motion"

    F.Thumbnail {
        anchors.fill: parent; corners: 13
        source: F.Style.preview(root.design.wallpaper, root.light)
    }
    MouseArea {
        anchors.fill: parent; enabled: root.editable
        onClicked: Session.studioPage = "appearance"
    }
    Item {
        id: screen
        width: 1280 * 100 / root.design.uiScale; height: width * .6
        scale: root.width / width; transformOrigin: Item.TopLeft
        Item {
            id: work
            anchors.fill: parent
            anchors.topMargin: (root.barTop ? root.barSpace : 0) + 8
            anchors.bottomMargin: (root.barTop ? 0 : root.barSpace) + (root.design.dock === "bottom" ? root.dockSpace : 0) + 8
            anchors.leftMargin: root.design.dock === "left" ? root.dockSpace : 8
            anchors.rightMargin: root.design.dock === "right" ? root.dockSpace : 8
            readonly property var boxes: Geometry.widgets(root.design, width, height)
            Repeater {
                model: ["clock", "notes"]
                Item {
                    id: widget
                    required property string modelData
                    readonly property bool clock: modelData === "clock"
                    readonly property var box: work.boxes[modelData]
                    visible: root.design[modelData] && !root.showWindows
                    x: box.x; y: box.y; width: box.width; height: box.height
                    Rectangle {
                        anchors.fill: parent; radius: root.design.panelRadius * widget.box.scale
                        color: root.chrome; border.color: move.containsMouse || move.pressed ? root.accent : root.colors.border
                        border.width: move.containsMouse || move.pressed ? 4 : 1
                    }
                    Column {
                        anchors.centerIn: parent; spacing: 5; visible: widget.clock
                        F.Label {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: root.time; size: Math.round(43 * widget.box.scale); weight: Font.DemiBold
                            color: root.colors.text; font.family: root.family
                        }
                        F.Label {
                            anchors.horizontalCenter: parent.horizontalCenter; visible: root.design.showDate
                            text: Qt.formatDate(Session.now, "dddd, MMMM d"); size: Math.round(15 * widget.box.scale)
                            color: root.colors.muted; font.family: root.family
                        }
                    }
                    Column {
                        visible: !widget.clock; width: parent.width - 40; x: 20; y: 18; spacing: 16
                        Row {
                            spacing: 10
                            F.Icon { symbol: "sticky-note"; color: root.accent; size: 22 }
                            F.Label { text: "Notes"; size: 19; weight: Font.DemiBold; color: root.colors.text; font.family: root.family }
                        }
                        Repeater {
                            model: 3
                            Rectangle {
                                required property int index
                                width: parent.width * [0.78, 1, 0.57][index]; height: 7; radius: 3.5
                                color: root.colors.muted; opacity: .46
                            }
                        }
                    }
                    MouseArea {
                        id: move
                        objectName: "move-" + widget.modelData
                        anchors.fill: parent; enabled: root.editable
                        hoverEnabled: true; preventStealing: true; cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                        property point start
                        property point origin
                        onPressed: m => {
                            start = mapToItem(work, m.x, m.y)
                            origin = Qt.point(widget.x - 20, widget.y - 20)
                            Session.studioPage = "widgets"
                        }
                        onPositionChanged: m => {
                            if (!pressed) return
                            const pos = mapToItem(work, m.x, m.y)
                            Profiles.moveWidget(widget.modelData, (origin.x + pos.x - start.x) * 100 / Math.max(1, widget.box.dx),
                                (origin.y + pos.y - start.y) * 100 / Math.max(1, widget.box.dy), true)
                        }
                        onReleased: Profiles.endGesture()
                        onCanceled: Profiles.endGesture()
                    }
                    Rectangle {
                        anchors { right: parent.right; bottom: parent.bottom; margins: -6 }
                        width: 44; height: 44; radius: 14; color: root.accent
                        visible: root.editable && Session.studioPage === "widgets"
                        F.Icon { anchors.centerIn: parent; symbol: "move-diagonal"; size: 30; color: root.colors.onAccent }
                        MouseArea {
                            objectName: "size-" + widget.modelData
                            anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.SizeFDiagCursor; preventStealing: true
                            property point start
                            property int initial
                            onPressed: m => { start = mapToItem(work, m.x, m.y); initial = root.design[widget.modelData + "Size"] }
                            onPositionChanged: m => {
                                if (!pressed) return
                                const pt = mapToItem(work, m.x, m.y)
                                const delta = pt.x - start.x + pt.y - start.y
                                const key = widget.modelData + "Size"
                                Profiles.edit(key, Math.max(Profiles.ranges[key][0], Math.min(Profiles.ranges[key][1], initial + Math.round(delta / 4))), true)
                            }
                            onReleased: Profiles.endGesture()
                            onCanceled: Profiles.endGesture()
                        }
                    }
                }
            }
            Row {
                id: windows
                visible: root.showWindows; anchors.fill: parent; anchors.margins: root.design.gap + 8
                spacing: root.design.gap
                Repeater {
                    model: root.showWindows ? 2 : 0
                    Rectangle {
                        id: windowTile
                        required property int index
                        width: (windows.width - windows.spacing) * (index === 0 ? .6 : .4); height: windows.height
                        color: root.colors.panel; radius: root.design.windowRadius
                        border.width: root.design.theme === "contrast" || root.design.borders ? 4 : 0
                        border.color: index ? root.colors.border : root.accent
                        F.Shadow { visible: root.design.shadows && root.design.theme !== "contrast"; depth: 12 }
                        Image { anchors.centerIn: parent; width: 94; height: width; source: Session.icon(windowTile.index ? "terminal" : "files") }
                        Rectangle { x: 6; y: 52; width: parent.width - 12; height: 2; color: root.colors.border }
                    }
                }
            }
        }

        Item {
            id: topBar
            width: Math.min(parent.width - 2 * root.margin, root.compact ? 920 : parent.width)
            height: root.design.barHeight + (root.edge ? 8 : root.compact ? -4 : 0)
            x: (parent.width - width) / 2; y: root.barTop ? root.margin : parent.height - height - root.margin
            readonly property var slots: Geometry.bar(root.design, width, {launcher: 54, workspaces: root.design.workspaces ? 124 : 0,
                clock: root.canvas ? 0 : timeText.implicitWidth + 24, notifications: 42, settings: 112, session: 42})
            Rectangle { width: topBar.slots.leftSpan; height: parent.height; radius: root.edge ? 0 : root.design.panelRadius; color: root.chrome }
            Rectangle { visible: root.canvas; width: topBar.slots.rightSpan; height: parent.height; anchors.right: parent.right; radius: root.design.panelRadius; color: root.chrome }
            Image {
                x: topBar.slots.pos.launcher + 10; anchors.verticalCenter: parent.verticalCenter
                width: 30; height: 30; sourceSize: Qt.size(30, 30)
                source: F.Style.asset(root.design.theme === "porcelain" ? "brand/korsi-dark.svg" : root.design.theme === "contrast" ? "brand/korsi-light.svg" : "brand/korsi.svg")
            }
            Row {
                x: topBar.slots.pos.workspaces + 8; anchors.verticalCenter: parent.verticalCenter
                visible: root.design.workspaces; spacing: 12
                Repeater {
                    model: 4
                    Rectangle { required property int index; width: index ? 10 : 30; height: 10; radius: 5; color: index ? root.colors.muted : root.accent }
                }
            }
            F.Label {
                id: timeText
                visible: !root.canvas; x: topBar.slots.pos.clock + 12; anchors.verticalCenter: parent.verticalCenter
                text: (root.design.showDate ? Session.dateText + "   ·   " : "") + root.time
                color: root.colors.text; font.family: root.family; size: 19; weight: Font.DemiBold
            }
            F.Icon { x: topBar.slots.pos.notifications + 10; anchors.verticalCenter: parent.verticalCenter; symbol: "bell"; color: root.colors.text; size: 22 }
            Row {
                x: topBar.slots.pos.settings + 12; anchors.verticalCenter: parent.verticalCenter; spacing: 11
                F.Icon { symbol: "wifi"; color: root.colors.text; size: 22 }
                F.Icon { symbol: "volume-2"; color: root.colors.text; size: 22 }
                F.Icon { symbol: "battery-full"; color: root.colors.text; size: 22 }
            }
            F.Icon { x: topBar.slots.pos.session + 10; anchors.verticalCenter: parent.verticalCenter; symbol: "power"; color: root.colors.text; size: 22 }
            AppStrip {
                visible: root.edge; x: topBar.slots.start + 16; anchors.verticalCenter: parent.verticalCenter; iconSize: 32
                entries: root.edge ? (root.nested ? Live.dock : root.apps).slice(0, Math.max(0, Math.floor((topBar.slots.end - x - 8) / 44))) : []
            }
            MouseArea {
                objectName: "move-bar"; anchors.fill: parent; anchors.margins: -8; enabled: root.editable
                cursorShape: Qt.SizeVerCursor; preventStealing: true
                onPressed: Session.studioPage = "bar"
                onPositionChanged: m => {
                    if (pressed) Profiles.edit("bar", mapToItem(screen, m.x, m.y).y < screen.height / 2 ? "top" : "bottom", true)
                }
                onReleased: Profiles.endGesture()
                onCanceled: Profiles.endGesture()
            }
        }
        Rectangle {
            id: dock
            readonly property bool vertical: root.design.dock === "left" || root.design.dock === "right"
            visible: root.design.dock !== "off"
            width: icons.width + 28; height: icons.height + 28
            x: !vertical ? (parent.width - width) / 2 : root.design.dock === "left" ? 16 : parent.width - width - 16
            y: vertical ? (parent.height - height + (root.barTop ? 1 : -1) * root.barSpace) / 2 : parent.height - height - 16 - (root.barTop ? 0 : root.barSpace)
            radius: root.design.panelRadius; color: root.chrome
            F.Shadow { visible: root.design.shadows && root.design.theme !== "contrast"; depth: 6 }
            AppStrip { id: icons; anchors.centerIn: parent; vertical: dock.vertical; launcher: true; iconSize: root.dockSize; entries: root.apps }
            MouseArea {
                objectName: "move-dock"; anchors.fill: parent; anchors.margins: -8; enabled: root.editable
                cursorShape: Qt.SizeAllCursor; preventStealing: true
                onPressed: Session.studioPage = "dock"
                onPositionChanged: m => {
                    if (!pressed) return
                    const pt = mapToItem(screen, m.x, m.y)
                    const bottom = screen.height - pt.y
                    const near = Math.min(pt.x, screen.width - pt.x)
                    Profiles.edit("dock", bottom < near ? "bottom" : pt.x < screen.width / 2 ? "left" : "right", true)
                }
                onReleased: Profiles.endGesture()
                onCanceled: Profiles.endGesture()
            }
        }
    }
    component AppStrip: Grid {
        id: strip
        required property int iconSize
        required property var entries
        property bool vertical: false
        property bool launcher: false
        columns: vertical ? 1 : entries.length + 1; spacing: 12
        Item {
            visible: strip.launcher; width: strip.iconSize; height: width
            Grid {
                anchors.centerIn: parent; columns: 3; spacing: strip.iconSize * .1
                Repeater {
                    model: 9
                    Rectangle { width: strip.iconSize * .15; height: width; radius: 1.5; color: root.colors.text }
                }
            }
        }
        Repeater {
            model: strip.entries
            Loader {
                id: appIcon
                required property var modelData
                width: strip.iconSize; height: width
                sourceComponent: typeof modelData === "string" ? bundled : installed
                Component {
                    id: bundled
                    Image { source: Session.icon(appIcon.modelData); sourceSize: Qt.size(strip.iconSize, strip.iconSize) }
                }
                Component {
                    id: installed
                    Shell.AppIcon { app: appIcon.modelData.app; size: strip.iconSize }
                }
            }
        }
    }
}
