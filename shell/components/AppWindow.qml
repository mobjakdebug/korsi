pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: frame
    required property var app
    required property rect workArea
    required property rect maximizedArea
    readonly property var task: Session.tasks[app.id] || null
    readonly property bool selected: Session.activeId === app.id
    readonly property bool foreground: selected && !Session.panel && inUse
    readonly property bool maximized: !!task && !!task.maximized
    readonly property bool studio: app.id === "studio"
    readonly property bool inUse: !!task && !Session.hidingWindows && task.workspace === Session.workspace && !task.minimized
    readonly property int corners: maximized && !Session.profile.gap ? 0 : Session.profile.windowRadius
    readonly property int titleHeight: studio ? 56 : 48
    readonly property int w: Math.min(requestedWidth, workArea.width)
    readonly property int h: Math.min(requestedHeight, workArea.height)
    property real requestedWidth: app.w
    property real requestedHeight: app.h
    property real requestedX: NaN
    property real requestedY: NaN

    objectName: "window-" + app.id
    visible: inUse
    width: maximized ? maximizedArea.width : w
    height: maximized ? maximizedArea.height : h
    x: maximized ? maximizedArea.x : isNaN(requestedX) ? Math.round(workArea.x + (workArea.width - w) / 2)
        : Math.round(Math.max(workArea.x, Math.min(requestedX, workArea.x + workArea.width - w)))
    y: maximized ? maximizedArea.y : isNaN(requestedY) ? Math.round(workArea.y + (workArea.height - h) / 2)
        : Math.round(Math.max(workArea.y, Math.min(requestedY, workArea.y + workArea.height - h)))

    onInUseChanged: if (inUse && F.Style.normal > 0) enter.restart()
    onForegroundChanged: if (foreground) focusContent(content.item)

    function focusContent(child: var) {
        if (!child || !foreground) return
        if (typeof child.activate === "function") child.activate()
        else frame.forceActiveFocus()
    }

    ParallelAnimation {
        id: enter
        NumberAnimation { target: frame; property: "scale"; from: 0.982; to: 1; duration: F.Style.normal; easing.type: F.Style.curve }
        NumberAnimation { target: frame; property: "opacity"; from: 0; to: 1; duration: F.Style.fast }
    }
    TapHandler {
        acceptedButtons: Qt.AllButtons
        onPressedChanged: if (pressed && !frame.selected) Session.open(frame.app.id)
    }
    // Prevent clicks on empty portions of a window from reaching the desktop.
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
    F.Shadow { visible: Session.profile.shadows && !F.Style.contrast; depth: 11 }
    Rectangle {
        anchors.fill: parent
        color: F.Style.bg
        radius: frame.corners
    }
    Item {
        width: parent.width
        height: frame.titleHeight
        MouseArea {
            id: drag
            property point origin
            objectName: "title-" + frame.app.id
            anchors.fill: parent
            onDoubleClicked: Session.maximize(frame.app.id)
            onPressed: event => {
                Session.open(frame.app.id)
                origin = Qt.point(event.x, event.y)
            }
            onPositionChanged: event => {
                if (!pressed || frame.maximized) return
                frame.requestedX = frame.x + event.x - origin.x
                frame.requestedY = frame.y + event.y - origin.y
            }
        }
        Row {
            anchors { left: parent.left; leftMargin: 19; verticalCenter: parent.verticalCenter }
            spacing: 10
            Image {
                anchors.verticalCenter: parent.verticalCenter
                source: Session.icon(frame.app.id)
                width: frame.studio ? 27 : 24; height: width
                sourceSize: Qt.size(width, height)
            }
            F.Label {
                anchors.verticalCenter: parent.verticalCenter
                text: frame.app.title
                size: frame.studio ? 16 : 14
                weight: Font.DemiBold
                font.letterSpacing: -0.3
            }
        }
        Row {
            id: windowControls
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 4
            F.Action {
                objectName: "minimize-" + frame.app.id
                flat: true; symbol: "minus"; iconSize: 16; hint: "Minimize"
                onClicked: Session.minimize(frame.app.id)
            }
            F.Action {
                objectName: "maximize-" + frame.app.id
                flat: true; symbol: frame.maximized ? "copy" : "square"; iconSize: 14
                hint: frame.maximized ? "Restore" : "Maximize"
                onClicked: Session.maximize(frame.app.id)
            }
            F.Action {
                objectName: "close-" + frame.app.id
                flat: true; symbol: "x"; hint: "Close"; destructive: hovered
                onClicked: Session.close(frame.app.id)
            }
        }
        Row {
            visible: frame.studio
            spacing: 4
            anchors { right: windowControls.left; rightMargin: 16; verticalCenter: parent.verticalCenter }
            F.Action {
                objectName: "undo"
                symbol: "undo-2"; hint: "Undo · Ctrl+Z"; flat: true
                enabled: Profiles.past.length > 0 && !Profiles.saving
                onClicked: Profiles.undo()
            }
            F.Action {
                objectName: "redo"
                symbol: "redo-2"; hint: "Redo · Ctrl+Shift+Z"; flat: true
                enabled: Profiles.future.length > 0 && !Profiles.saving
                onClicked: Profiles.redo()
            }
            Item { width: 8; height: 32 }
            F.Action {
                objectName: "apply"
                primary: true; symbol: "check"; height: 32; corners: 7
                text: Profiles.saving ? "Saving…" : Profiles.dirty ? "Apply" : "Done"
                hint: Profiles.dirty ? "Apply changes · Ctrl+S" : "Close Lahaf Studio"
                enabled: !Profiles.saving
                onClicked: {
                    if (Profiles.dirty) Profiles.apply()
                    else Session.close("studio")
                }
            }
            Item {
                width: 16; height: 32
                Rectangle { anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; width: 1; height: 20; color: F.Style.border }
            }
        }
        Rectangle { width: parent.width; anchors.bottom: parent.bottom; height: 1; color: F.Style.divider }
    }
    Loader {
        id: content
        anchors.fill: parent
        anchors.topMargin: frame.titleHeight
        // The outer loader destroys a closed task. Keep open windows' text
        // cursors, undo buffers and scroll positions across workspace switches.
        active: !!frame.task
        source: active ? Session.file(frame.app.id) : ""
        onLoaded: frame.focusContent(item)
        onStatusChanged: if (status === Loader.Error) Session.toast("Couldn’t load " + frame.app.title)
    }
    Rectangle {
        anchors.fill: parent
        radius: frame.corners
        color: "transparent"
        border.width: F.Style.contrast ? 2 : Session.profile.borders ? 1 : 0
        border.color: F.Style.contrast && frame.selected ? F.Style.accent : F.Style.alpha(F.Style.text, F.Style.contrast ? 1 : frame.selected ? 0.15 : 0.09)
    }
    MouseArea {
        objectName: "resize-" + frame.app.id
        enabled: !frame.maximized
        width: 16; height: 16
        anchors { bottom: parent.bottom; right: parent.right }
        cursorShape: Qt.SizeFDiagCursor
        property point start
        onPressed: event => {
            frame.requestedX = frame.x
            frame.requestedY = frame.y
            start = Qt.point(event.x, event.y)
        }
        onPositionChanged: event => {
            if (!pressed) return
            const area = frame.workArea
            frame.requestedWidth = Math.min(Math.max(frame.studio ? 620 : 500, frame.width + event.x - start.x), area.x + area.width - frame.x)
            frame.requestedHeight = Math.min(Math.max(320, frame.height + event.y - start.y), area.y + area.height - frame.y)
        }
    }
}
