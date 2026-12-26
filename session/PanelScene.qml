pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../lahaf"
import "../shell/models"
import "../shell/panels" as Panels

FocusScope {
    id: scene
    readonly property bool centered: ["launcher", "studio", "session", "confirm", "notes"].includes(Live.panel)
    readonly property int reserve: Session.barHeight + Session.margin + 8
    readonly property int available: height - reserve - 12
    focus: true
    Binding {
        target: Live; property: "interactive"
        value: scene.activeFocus && !!content.item && !enter.running
        restoreMode: Binding.RestoreValue
    }
    Shortcut { sequence: "Escape"; enabled: !Designs.dialogOpen; onActivated: Live.dismiss() }
    Shortcut { sequence: "Ctrl+W"; onActivated: Live.dismiss() }
    readonly property bool editing: Live.panel === "studio" && !Designs.dialogOpen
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
            color: Live.panel === "studio" ? F.Style.bg : F.Style.panel
            radius: Session.profile.panelRadius; border.color: F.Style.border
        }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        Loader {
            id: content
            anchors.fill: parent; focus: true
            sourceComponent: {
                switch (Live.panel) {
                case "launcher": return launcher
                case "context": return contextMenu
                case "quick": return quick
                case "calendar": return calendar
                case "notifications": return notifications
                case "tray": return Live.tray ? Live.tray.panel : null
                case "studio": return studio
                case "confirm": return confirm
                case "notes": return notes
                case "session": return sessionMenu
                default: return null
                }
            }
            onLoaded: if (F.Style.transition > 0) enter.restart()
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
        F.Label { id: statusText; anchors.centerIn: parent; width: parent.width - 32; size: 13; text: Live.status }
    }
    Component { id: launcher; LiveLauncher {} }
    Component { id: contextMenu; Panels.ContextMenu { nested: true } }
    Component { id: quick; LiveSettings {} }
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
    Component {
        id: confirm
        Item {
            implicitWidth: 454; implicitHeight: 186
            F.Label { x: 24; y: 22; text: "Apply your changes?"; size: 20; weight: Font.DemiBold }
            F.Label {
                x: 24; y: 62; width: parent.width - 48; wrapMode: Text.WordWrap; color: F.Style.muted
                text: Profiles.persistent ? "Apply saves this design for the preview and the Wayland session. Discard restores the last saved design."
                    : "This session is using temporary settings. Discard restores the previous design."
            }
            Row {
                anchors { right: parent.right; bottom: parent.bottom; margins: 20 }
                spacing: 8; enabled: !Profiles.saving
                F.Action { text: "Keep editing"; flat: true; onClicked: Live.dismiss() }
                F.Action { text: "Discard"; destructive: true; onClicked: { Profiles.discard(); Live.panel = "" } }
                F.Action { text: "Apply"; primary: true; enabled: !Profiles.saving; onClicked: { Live.closeAfterSave = true; Profiles.apply() } }
            }
        }
    }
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
    Component {
        id: sessionMenu
        Item {
            implicitWidth: 434; implicitHeight: 216
            Image { x: 24; y: 24; width: 42; height: 42; source: F.Style.asset(F.Style.light ? "brand/korsi-dark.svg" : "brand/korsi.svg") }
            F.Label { x: 80; y: 22; text: "Korsi Desktop"; size: 21; weight: Font.DemiBold }
            F.Label { x: 80; y: 52; text: "Aurora 0.3  ·  Nested Wayland session"; size: 13; color: F.Style.muted }
            F.Label {
                x: 24; y: 90; width: parent.width - 48; wrapMode: Text.WordWrap; color: F.Style.muted
                text: "Save your work before leaving. Niri will ask for confirmation before closing these windows."
            }
            Row {
                anchors { right: parent.right; bottom: parent.bottom; margins: 22 }
                spacing: 10
                F.Action { text: "Cancel"; flat: true; onClicked: Live.dismiss() }
                F.Action { text: "Leave session"; symbol: "log-out"; destructive: true; onClicked: Live.command(["niri", "quit"]) }
            }
        }
    }
}
