pragma ComponentBehavior: Bound
import QtQuick
import "components"
import "models"
import "panels"
import "../forma" as F

Item {
    id: desktop
    objectName: "desktop"
    property string initialView: "customize"
    scale: Session.scaleFor(parent.width, parent.height)
    transformOrigin: Item.TopLeft
    width: parent.width / scale
    height: parent.height / scale
    readonly property int pad: Session.margin + Session.barHeight + Session.profile.gap
    readonly property int gap: Session.profile.gap
    readonly property int bottomInset: Session.barTop ? gap : pad
    readonly property int topInset: Session.barTop ? pad : gap
    readonly property int reserved: dock.reserve
    readonly property int west: dock.position === "left" ? reserved : 0
    readonly property int east: dock.position === "right" ? reserved : 0
    readonly property int south: dock.position === "bottom" ? reserved : 0
    readonly property rect fullArea: Qt.rect(gap, topInset, width - gap * 2, height - topInset - bottomInset)
    readonly property rect normalArea: Qt.rect(gap + west, topInset, width - gap * 2 - west - east, height - topInset - bottomInset - south)
    clip: true
    focus: true

    Binding { target: F.Style; property: "theme"; value: Session.profile.theme }
    Binding { target: F.Style; property: "accentName"; value: Session.profile.accent }
    Binding { target: F.Style; property: "typeface"; value: Session.profile.font }
    Binding { target: F.Style; property: "duration"; value: Session.profile.duration }
    Binding { target: F.Style; property: "easing"; value: Session.profile.easing }
    Binding { target: F.Style; property: "reduceMotion"; value: Session.profile.reduceMotion || Session.powerSaver }

    Component.onCompleted: {
        if (initialView === "welcome" || initialView === "settings") Session.open(initialView)
        else if (initialView !== "desktop") Session.customize()
    }
    // The Qt and Quickshell hosts both expose the actual preview window here.
    Connections {
        target: desktop.Window.window
        function onClosing(event) {
            if (!Session.acceptClose()) event.accepted = false
        }
    }

    // Consume reserved chords even in a modal: otherwise Ctrl+Space can
    // reach a focused button as Space and apply or discard a draft.
    readonly property var editor: Window.window ? Window.window.activeFocusItem : null
    readonly property bool composing: !!editor && !!editor.preeditText
    component DesktopShortcut: Shortcut {
        signal invoked()
        enabled: !desktop.composing
        onActivated: if (desktop.enabled && !panels.modal) invoked()
    }
    DesktopShortcut { sequence: "Ctrl+" + Session.launcherKey; onInvoked: Session.togglePanel("launcher") }
    DesktopShortcut { sequence: "Ctrl+" + Session.studioKey; onInvoked: Session.customize() }
    DesktopShortcut { sequence: "Ctrl+Shift+S"; onInvoked: Session.settings() }
    DesktopShortcut { sequence: "Ctrl+Shift+Q"; onInvoked: Session.togglePanel("quick") }
    DesktopShortcut { sequence: "Ctrl+D"; onInvoked: Session.showDesktop() }
    DesktopShortcut { sequence: "Ctrl+Tab"; onInvoked: Session.togglePanel("overview") }
    Shortcut { sequence: "Escape"; enabled: desktop.enabled && !Designs.dialogOpen && !desktop.composing; onActivated: desktop.dismissOverlay() }
    Shortcut { sequence: "Ctrl+W"; enabled: desktop.enabled && !desktop.composing; onActivated: desktop.dismissOverlay() }
    Shortcut { sequence: "F11"; enabled: desktop.enabled; onActivated: Session.fullscreenRequested() }
    DesktopShortcut { sequence: "Ctrl+1"; onInvoked: Session.switchTo(0) }
    DesktopShortcut { sequence: "Ctrl+2"; onInvoked: Session.switchTo(1) }
    DesktopShortcut { sequence: "Ctrl+3"; onInvoked: Session.switchTo(2) }
    DesktopShortcut { sequence: "Ctrl+4"; onInvoked: Session.switchTo(3) }
    Instantiator {
        model: 4
        delegate: Shortcut {
            required property int index
            sequence: "Ctrl+Shift+" + (index + 1)
            enabled: desktop.enabled && !desktop.composing && !!Session.activeId && (!Session.panel || Session.panel === "overview")
            onActivated: Session.moveActiveTo(index)
        }
    }
    readonly property bool editing: enabled && !composing && !Session.panel && !widgets.activeFocus
        && (Session.activeId === "studio" || Session.activeId === "settings") && !Designs.dialogOpen
    Shortcut { sequence: "Ctrl+Z"; enabled: desktop.editing; onActivated: Profiles.undo() }
    Shortcut { sequences: ["Ctrl+Shift+Z", "Ctrl+Y"]; enabled: desktop.editing; onActivated: Profiles.redo() }
    Shortcut { sequence: "Ctrl+S"; enabled: desktop.editing; onActivated: Profiles.apply() }

    function dismissOverlay() {
        if (Session.panel === "confirm" && Profiles.busy) return
        if (Session.panel) Session.panel = ""
        else if (Session.previewing) Session.open("studio")
        else if (Session.activeId) Session.close(Session.activeId)
    }

    Rectangle { anchors.fill: parent; color: F.Style.bg }
    Image {
        id: wallpaper
        objectName: "wallpaper"
        anchors.fill: parent
        source: F.Style.wallpaper(Session.profile.wallpaper, Profiles.lightWallpaper)
        sourceSize.width: Math.min(2560, Math.ceil(Math.max(width, height * 16 / 9) * desktop.scale * Screen.devicePixelRatio / 512) * 512)
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        retainWhileLoading: true
        cache: false
    }
    MouseArea {
        objectName: "background"
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: event => {
            desktop.forceActiveFocus()
            if (event.button === Qt.RightButton) {
                Session.menuX = event.x
                Session.menuY = event.y
                Session.panel = "context"
            } else Session.panel = ""
        }
    }
    Widgets {
        id: widgets
        enabled: !panels.modal
        onCalendarRequested: Session.togglePanel("calendar")
        onNotesRequested: Session.open("editor")
        x: desktop.normalArea.x
        y: desktop.normalArea.y
        width: desktop.normalArea.width
        height: desktop.normalArea.height
    }
    Item {
        id: workspace
        // The overlay intercepts pointer events, but a screen reader can
        // still invoke actions on the controls beneath it unless disabled.
        enabled: !panels.modal
        anchors.fill: parent
        Repeater {
            model: Session.apps
            Loader {
                id: windowLoader
                required property var modelData
                readonly property var task: Session.tasks[modelData.id]
                active: !!task
                z: task ? task.z : 0
                sourceComponent: AppWindow {
                    app: windowLoader.modelData
                    workArea: desktop.normalArea
                    maximizedArea: Session.profile.autoHide ? desktop.fullArea : desktop.normalArea
                }
            }
        }
    }
    F.Action {
        objectName: "return-to-studio"
        enabled: !panels.modal
        visible: Session.previewing
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: desktop.bottomInset + desktop.south + 12 }
        primary: true
        text: "Back to Lahaf Studio"; symbol: "arrow-left"; hint: "Esc"
        onClicked: Session.open("studio")
    }
    MouseArea {
        objectName: "outside-panel"
        anchors.fill: parent
        visible: !!Session.panel
        acceptedButtons: Qt.AllButtons
        onPressed: mouse => {
            if (mouse.button === Qt.RightButton && Session.panel === "context") {
                Session.menuX = mouse.x
                Session.menuY = mouse.y
            } else Session.panel = ""
        }
        onWheel: event => event.accepted = true
    }
    Item {
        anchors.fill: parent
        enabled: !panels.modal
        Bar { id: bar; objectName: "bar" }
        Dock { id: dock; objectName: "dock" }
    }
    Panels {
        id: panels
        anchors.fill: parent
        barX: bar.x; barWidth: bar.width
        barY: bar.y; barHeight: bar.height
    }

    Rectangle {
        id: bubble
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: desktop.bottomInset + desktop.south + 12 }
        height: 40; width: Math.min(parent.width - 48, toastText.implicitWidth + 36)
        visible: opacity > 0 && !Session.panel
        opacity: toastTimer.running ? 1 : 0
        color: F.Style.raised
        radius: 12
        border.color: F.Style.border
        Behavior on opacity { NumberAnimation { duration: F.Style.fast } }
        F.Shadow { depth: 4 }
        F.Label {
            id: toastText
            anchors.centerIn: parent; width: parent.width - 36; size: 13; weight: Font.Medium
            Accessible.role: Accessible.AlertMessage
        }
        Timer { id: toastTimer; interval: 2600 }
    }
    Connections {
        target: Session
        function onToast(message) {
            toastText.text = message
            toastTimer.restart()
            if (!Session.panel) toastText.Accessible.announce(message)
        }
    }
    Connections {
        target: Profiles
        function onFinished(success, message) {
            if (Session.panel === "confirm") Session.panel = ""
            if (success && Session.closeAfterSave) Session.close(Session.confirmFrom)
            Session.closeAfterSave = false
            if (success) Session.notify("Lahaf Studio", message, "studio")
            else Session.toast(message)
        }
    }
    Rectangle {
        anchors.fill: parent
        color: "black"
        opacity: (100 - Session.brightness) / 160
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: F.Style.fast } }
    }
}
