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
    readonly property string name: monitor.name
    readonly property bool current: owns(Live.focusedOutput)
    readonly property bool open: !!Live.panel && owns(Live.output)
    readonly property int barReserve: Session.barHeight + Session.margin

    function owns(output) {
        const screens = Quickshell.screens
        if (screens.some(s => s.name === output)) return name === output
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
            acceptedButtons: Qt.RightButton
            onClicked: Live.toggle("studio", root.name)
        }
        Widgets {
            anchors.fill: parent
            anchors.topMargin: Session.barTop ? root.barReserve + 8 : 8
            anchors.bottomMargin: backdrop.overscan + (Session.barTop ? 8 : root.barReserve + 8)
            anchors.leftMargin: Session.profile.dock === "left" ? dock.thickness : 8
            anchors.rightMargin: Session.profile.dock === "right" ? dock.thickness : 8
            onCalendarRequested: Live.toggle("calendar", root.name)
            onNotesRequested: Live.toggle("notes", root.name)
        }
    }

    PanelWindow { // qmllint disable uncreatable-type
        screen: root.monitor
        anchors { left: true; right: true; top: Session.barTop; bottom: !Session.barTop }
        // Space for Forma hints. The input mask and work area stay bar-sized.
        implicitHeight: root.barReserve + 48
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: root.barReserve
        WlrLayershell.namespace: "korsi-bar"
        color: "transparent"
        visible: root.ready
        mask: Region {
            x: bar.x; y: bar.y; width: bar.leftSpan; height: bar.height
            Region { x: bar.x + bar.width - bar.rightSpan; y: bar.y; width: bar.rightSpan; height: bar.height }
            Region { item: lowerEdge }
        }
        LiveBar { id: bar; output: root.name }
        // With both controls at the bottom, the bar's exclusive zone moves
        // the dock inward. Keep a hover target on the actual screen edge.
        Item {
            id: lowerEdge
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
            width: !Session.barTop && dock.side === "bottom" && dock.covered ? dock.hitArea.width : 0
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
        implicitHeight: dock.thickness + (dock.vertical ? 0 : 44)
        implicitWidth: dock.thickness
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: Session.profile.autoHide ? 0 : dock.thickness
        WlrLayershell.namespace: "korsi-dock"
        color: "transparent"
        visible: root.ready && dock.side !== "off"
        mask: Region { item: dock.hitArea }
        LiveDock {
            id: dock
            output: root.name; anchors.fill: parent
            bottomEdgeHovered: edgeHover.hovered
        }
    }

    // This is the only keyboard-exclusive surface. Closing a panel unmaps it
    // entirely, returning keyboard and pointer input to the compositor.
    FullLayer {
        id: overlay
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "korsi-panel"
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
        color: "transparent"
        visible: root.open
        Loader {
            active: root.open
            anchors.fill: parent
            anchors.bottomMargin: overlay.overscan
            focus: true
            sourceComponent: PanelScene {}
        }
    }

    PanelWindow { // qmllint disable uncreatable-type
        screen: root.monitor
        anchors { right: true; top: true }
        implicitWidth: Math.min(442, root.monitor.width)
        implicitHeight: banner.implicitHeight + 24
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: 0
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "korsi-banner"
        color: "transparent"
        visible: root.current && !Live.panel && (!!Live.status || !!Alerts.popup)
        mask: Region { item: banner }
        Banner { id: banner; x: 16; y: 12; width: parent.width - 32; output: root.name }
    }
}
