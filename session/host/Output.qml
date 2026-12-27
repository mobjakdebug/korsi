pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Wayland
import "../../forma" as F
import "../../shell/models"
import "../../shell/components"
import ".."

Scope {
    id: root
    required property var monitor
    required property bool ready
    // A removed QScreen can disappear before Variants drops its delegate.
    readonly property string name: monitor ? monitor.name : ""
    readonly property bool current: owns(Live.focusedOutput)
    readonly property bool open: !!Live.panel && owns(Live.output)
    readonly property Item panelArea: area
    readonly property real factor: monitor ? Session.scaleFor(monitor.width, monitor.height) : 1
    readonly property int barReserve: Math.ceil((Session.barHeight + Session.margin) * factor)
    readonly property int dockReserve: Math.ceil(dock.thickness * factor)

    // Layer reservations and input regions use compositor coordinates. Keep
    // the QML children in design pixels and convert at the surface boundary.
    component ScaledArea: Item {
        property int overscan: 0
        transformOrigin: Item.TopLeft
        scale: root.factor
        width: parent.width / scale
        height: (parent.height - overscan) / scale
    }

    function owns(output) {
        if (!monitor) return false
        const screens = Quickshell.screens
        const target = Live.resolveOutput(output)
        if (target) return screens.find(s => s && s.name === target) === monitor
        return screens[0] === monitor
    }

    // Quickshell registers PanelWindow at runtime; its .qmltypes only lists
    // the abstract interface. The Niri integration suite checks every layer.
    component FullLayer: PanelWindow { // qmllint disable uncreatable-type
        id: layer
        screen: root.monitor
        anchors { top: true; left: true; bottom: true; right: true }
        exclusionMode: ExclusionMode.Ignore
        property real mappedScale: 0
        property int overscan: 0
        // Quickshell's QML metadata cannot resolve PanelWindow's Margins type.
        Binding { target: layer; property: "margins.bottom"; value: -layer.overscan }
        onVisibleChanged: if (!visible) { mappedScale = 0; overscan = 0 }
        Connections {
            target: layer.contentItem.Window.window
            enabled: !layer.mappedScale
            function onFrameSwapped() { layer.mappedScale = layer.devicePixelRatio }
        }
        // Qt Wayland 6.9's raster backend reuses same-size buffers even if
        // their pixel ratio changed. Vary the buffer height just beyond the
        // screen edge to force a fresh buffer without dropping keyboard focus.
        onDevicePixelRatioChanged: {
            if (!mappedScale || mappedScale === devicePixelRatio) return
            if (contentItem.GraphicsInfo.api === GraphicsInfo.Software) overscan = overscan ? 0 : 8
            mappedScale = devicePixelRatio
        }
    }
    FullLayer {
        id: backdrop
        WlrLayershell.layer: WlrLayer.Background
        WlrLayershell.namespace: "korsi-wallpaper"
        // Niri focuses a new on-demand layer when it first maps. Enable note
        // editing only after that commit so a shell restart leaves apps focused.
        WlrLayershell.keyboardFocus: mappedScale && Session.profile.notes ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
        visible: true
        color: F.Style.bg
        Image {
            anchors.fill: parent
            anchors.bottomMargin: backdrop.overscan
            source: F.Style.wallpaper(Session.profile.wallpaper, Profiles.lightWallpaper)
            sourceSize.width: Math.min(2560, Math.ceil(Math.max(width, height * 16 / 9) * backdrop.devicePixelRatio / 512) * 512)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true; retainWhileLoading: true; cache: false
        }
        MouseArea {
            anchors.fill: parent
            enabled: Live.desktopEnabled
            acceptedButtons: Qt.RightButton
            onClicked: event => {
                Session.menuX = event.x / root.factor
                Session.menuY = event.y / root.factor
                Live.toggle("context", root.name)
            }
        }
        ScaledArea {
            overscan: backdrop.overscan
            Widgets {
                anchors.fill: parent
                enabled: Live.desktopEnabled
                anchors.topMargin: Session.barTop ? root.barReserve / root.factor + 8 : 8
                anchors.bottomMargin: (Session.barTop ? 8 : root.barReserve / root.factor + 8) + (dock.side === "bottom" ? dock.thickness : 0)
                anchors.leftMargin: dock.side === "left" ? dock.thickness : 8
                anchors.rightMargin: dock.side === "right" ? dock.thickness : 8
                onCalendarRequested: Live.toggle("calendar", root.name)
                onNotesRequested: Live.toggle("notes", root.name)
            }
        }
    }

    PanelWindow { // qmllint disable uncreatable-type
        screen: root.monitor
        anchors { left: true; right: true; top: Session.barTop; bottom: !Session.barTop }
        // Space for Forma hints. The input mask and work area stay bar-sized.
        implicitHeight: root.barReserve + Math.ceil(48 * root.factor)
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: root.barReserve
        WlrLayershell.namespace: "korsi-bar"
        color: "transparent"
        visible: root.ready
        mask: Region {
            x: Math.floor(bar.x * root.factor); y: Math.floor(bar.y * root.factor)
            width: Math.ceil(bar.leftSpan * root.factor); height: Math.ceil(bar.height * root.factor)
            Region {
                x: Math.floor((bar.x + bar.width - bar.rightSpan) * root.factor); y: Math.floor(bar.y * root.factor)
                width: Math.ceil(bar.rightSpan * root.factor); height: Math.ceil(bar.height * root.factor)
            }
            Region { item: lowerEdge }
        }
        ScaledArea { LiveBar { id: bar; output: root.name } }
        // With both controls at the bottom, the bar's exclusive zone moves
        // the dock inward. Keep a hover target on the actual screen edge.
        Item {
            id: lowerEdge
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
            width: !Session.barTop && dock.side === "bottom" && dock.covered ? dock.hitArea.width * root.factor : 0
            height: 4
            HoverHandler { id: edgeHover; enabled: lowerEdge.width > 0 }
        }
    }

    PanelWindow { // qmllint disable uncreatable-type
        screen: root.monitor
        anchors {
            top: dock.vertical; bottom: true
            left: dock.side !== "right"; right: dock.side !== "left"
        }
        implicitHeight: root.dockReserve + (dock.vertical ? 0 : Math.ceil(44 * root.factor))
        implicitWidth: root.dockReserve
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: Session.profile.autoHide ? 0 : root.dockReserve
        WlrLayershell.namespace: "korsi-dock"
        color: "transparent"
        visible: root.ready && dock.side !== "off"
        mask: Region {
            x: Math.floor(dock.hitArea.x * root.factor); y: Math.floor(dock.hitArea.y * root.factor)
            width: Math.ceil(dock.hitArea.width * root.factor); height: Math.ceil(dock.hitArea.height * root.factor)
        }
        ScaledArea {
            LiveDock {
                id: dock
                output: root.name; anchors.fill: parent
                bottomEdgeHovered: edgeHover.hovered
            }
        }
    }

    // This is the only keyboard-exclusive surface. Closing a panel unmaps it
    // entirely, returning keyboard and pointer input to the compositor.
    FullLayer {
        id: overlay
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "korsi-panel"
        WlrLayershell.keyboardFocus: rearm.running ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
        color: "transparent"
        visible: root.open && !Designs.browsing && !Live.asleep
        // Attaching another display can move the seat to its new workspace
        // without returning the keyboard to an existing exclusive layer.
        // Reassert the request once, only after a topology change. The scene
        // and its editor stay mapped, including on fractional-scale outputs.
        Connections {
            target: Quickshell
            function onScreensChanged() { if (overlay.visible) checkFocus.restart() }
        }
        Timer {
            id: checkFocus
            interval: 180
            onTriggered: {
                const window = overlay.contentItem.Window.window
                if (overlay.visible && window && !window.active) rearm.start()
            }
        }
        Timer { id: rearm; interval: 60 }
        ScaledArea {
            id: area
            overscan: overlay.overscan
        }
    }

    PanelWindow { // qmllint disable uncreatable-type
        id: bannerWindow
        screen: root.monitor
        anchors { right: true; top: true }
        implicitWidth: Math.min(Math.ceil(442 * root.factor), root.monitor ? root.monitor.width : 0)
        implicitHeight: Math.ceil((banner.implicitHeight + 24) * root.factor)
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: 0
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "korsi-banner"
        color: "transparent"
        visible: root.current && !Live.asleep && !Live.panel && (!!Live.status || !!Alerts.popup)
        mask: Region {
            x: Math.floor(16 * root.factor); y: Math.floor(12 * root.factor)
            width: Math.ceil(banner.width * root.factor); height: Math.ceil(banner.height * root.factor)
        }
        ScaledArea {
            Banner {
                id: banner
                x: 16; y: 12; width: parent.width - 32
                output: root.name; showing: bannerWindow.visible
            }
        }
    }
}
