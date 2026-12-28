pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../lahaf"
import "../settings" as Preferences
import "../shell/models"
import "../shell/panels" as Panels

FocusScope {
    id: scene
    readonly property bool centered: Live.editingDesign || ["launcher", "clipboard", "session", "displays", "confirm", "notes"].includes(Live.panel)
    readonly property int reserve: Session.barHeight + Session.margin + 8
    readonly property int available: height - reserve - 12
    focus: true
    // The scene survives while its layer is unmapped. A client may still
    // have an accessible reference to an editor or a confirmation button.
    enabled: !Live.asleep && !Designs.browsing
    Binding {
        target: Live; property: "interactive"
        // Restoring a control after hotplug can give it activeFocus before
        // the compositor returns keyboard focus to the window.
        value: scene.enabled && scene.Window.active && scene.activeFocus && !!content.item && !enter.running
        restoreMode: Binding.RestoreValue
    }
    readonly property var editor: Window.window ? Window.window.activeFocusItem : null
    readonly property bool composing: !!editor && !!editor.preeditText
    // Wayland can deliver the first key along with keyboard enter, before
    // Qt enables window shortcuts. Handle Escape on the focused path itself.
    Keys.onEscapePressed: event => {
        event.accepted = event.modifiers === Qt.NoModifier && !Designs.dialogOpen && !scene.composing
        if (event.accepted && !event.isAutoRepeat) Live.dismiss()
    }
    Shortcut { sequence: "Ctrl+W"; enabled: scene.enabled && !scene.composing; onActivated: Live.dismiss() }
    readonly property bool editing: enabled && Live.editingDesign && !Designs.dialogOpen && !composing
    Shortcut { sequence: "Ctrl+Z"; enabled: scene.editing; onActivated: Profiles.undo() }
    Shortcut { sequences: ["Ctrl+Y", "Ctrl+Shift+Z"]; enabled: scene.editing; onActivated: Profiles.redo() }
    Shortcut { sequence: "Ctrl+S"; enabled: scene.editing; onActivated: Profiles.apply() }
    Rectangle { anchors.fill: parent; color: "#49040812"; visible: scene.centered }
    MouseArea {
        anchors.fill: parent; acceptedButtons: Qt.AllButtons
        onClicked: Live.dismiss()
    }
    FocusScope {
        id: surface
        focus: true
        width: Math.min(content.implicitWidth, scene.width - 24)
        height: Math.min(content.implicitHeight, scene.available)
        x: Live.panel === "context" ? Math.max(12, Math.min(Session.menuX, scene.width - width - 12))
            : scene.centered || (Live.panel === "calendar" && !Session.edge) ? Math.round((scene.width - width) / 2)
            : Math.min(scene.width - 12, (scene.width + (Session.compact ? 920 : scene.width)) / 2) - width
        y: Live.panel === "context" ? Math.max(Session.barTop ? scene.reserve : 12, Math.min(Session.menuY, scene.height - height - (Session.barTop ? 12 : scene.reserve)))
            : scene.centered ? Math.round((Session.barTop ? scene.reserve : 12) + (scene.available - height) * 0.44)
            : Session.barTop ? scene.reserve : scene.height - scene.reserve - height
        F.Shadow { depth: 10; visible: Session.profile.shadows && !F.Style.contrast }
        Rectangle {
            anchors.fill: parent
            color: Live.editingDesign ? F.Style.bg : F.Style.panel
            radius: Session.profile.panelRadius; border.color: F.Style.border
        }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        Loader {
            id: content
            anchors.fill: parent; focus: true
            sourceComponent: {
                switch (Live.panel) {
                case "launcher": return launcher
                case "clipboard": return clipboard
                case "context": return contextMenu
                case "quick": return quick
                case "settings": return settings
                case "calendar": return calendar
                case "notifications": return notifications
                case "tray": return Live.tray ? Live.tray.panel : null
                case "studio": return studio
                case "confirm": return confirm
                case "notes": return notes
                case "session": return sessionMenu
                case "displays": return displays
                default: return null
                }
            }
            // Search is a frequent keyboard action. Map at its final size and
            // opacity so the first keystroke never waits for the entrance.
            onLoaded: {
                if (Live.panel === "launcher" || Live.panel === "clipboard") {
                    enter.stop()
                    surface.scale = 1
                    surface.opacity = 1
                } else if (F.Style.transition > 0) enter.restart()
            }
        }
        ParallelAnimation {
            id: enter
            NumberAnimation { target: surface; property: "scale"; from: 0.975; to: 1; duration: F.Style.transition; easing.type: F.Style.curve }
            NumberAnimation { target: surface; property: "opacity"; from: 0; to: 1; duration: F.Style.fast }
        }
    }
    Rectangle {
        visible: !!Live.status
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 12 }
        color: F.Style.raised; border.color: F.Style.border; radius: 10
        width: Math.min(parent.width - 32, statusText.implicitWidth + 32); height: 38
        F.Label {
            id: statusText
            anchors.centerIn: parent; width: parent.width - 32; size: 13; text: Live.status
            Accessible.role: Accessible.AlertMessage
            Connections {
                target: Live
                function onStatusPosted() { Qt.callLater(statusText.announce) }
            }
            function announce() {
                if (visible && text && !Live.asleep && !Designs.browsing && Live.panel) Accessible.announce(text)
            }
        }
    }
    Component { id: launcher; LiveLauncher {} }
    Component { id: clipboard; ClipboardPanel {} }
    Component { id: contextMenu; Panels.ContextMenu { nested: true } }
    Component { id: quick; LiveSettings {} }
    Component { id: settings; Preferences.Settings { nested: true } }
    Component { id: notifications; AlertCenter {} }
    Component { id: calendar; Panels.CalendarPanel {} }
    Component {
        id: studio
        Item {
            implicitWidth: 1112; implicitHeight: 632
            Image {
                x: 18; y: 14; width: 28; height: 28
                sourceSize: Qt.size(28, 28); source: F.Style.asset("icons/apps/lahaf.svg")
            }
            F.Label { x: 56; y: 0; height: 56; text: "Lahaf Studio"; size: 16; weight: Font.DemiBold }
            Row {
                anchors { right: parent.right; rightMargin: 12; top: parent.top; topMargin: 12 }
                spacing: 6
                F.Action { symbol: "undo-2"; flat: true; hint: "Undo · Ctrl+Z"; enabled: Profiles.past.length > 0; onClicked: Profiles.undo() }
                F.Action { symbol: "redo-2"; flat: true; hint: "Redo · Ctrl+Shift+Z"; enabled: Profiles.future.length > 0; onClicked: Profiles.redo() }
                F.Action {
                    primary: true; symbol: "check"; height: 32
                    text: Profiles.saving ? "Saving…" : Profiles.dirty ? "Apply" : "Done"
                    enabled: !Profiles.busy
                    onClicked: Profiles.dirty ? Profiles.apply() : Live.dismiss()
                }
                F.Action { symbol: "x"; flat: true; hint: "Close Studio"; enabled: !Profiles.busy; onClicked: Live.dismiss() }
            }
            Rectangle { y: 55; height: 1; width: parent.width; color: F.Style.divider }
            Studio { anchors.fill: parent; anchors.topMargin: 56; nested: true; enabled: !Profiles.saving }
        }
    }
    Component { id: confirm; Panels.Confirm { nested: true } }
    Component {
        id: notes
        Item {
            implicitWidth: 548; implicitHeight: 364
            F.Label { x: 22; y: 20; text: "Notes"; size: 20; weight: Font.DemiBold }
            F.Action { anchors.right: parent.right; anchors.rightMargin: 14; y: 14; flat: true; symbol: "x"; hint: "Close notes"; onClicked: Live.dismiss() }
            F.NotePad {
                id: pad
                anchors.fill: parent; anchors.margins: 22; anchors.topMargin: 62; anchors.bottomMargin: 48
                value: Session.note
                onEdited: text => Session.note = text
                Component.onCompleted: pad.editor.forceActiveFocus()
            }
            F.Label { x: 22; y: parent.height - 34; size: 12; color: F.Style.muted; text: "Notes last until the shell closes." }
        }
    }
    Component { id: sessionMenu; SessionPanel {} }
    Component { id: displays; DisplayPanel {} }
}
