pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"

Item {
    id: root
    required property real barX
    required property real barWidth
    required property real barY
    required property real barHeight
    readonly property bool centered: ["launcher", "confirm", "overview", "session"].includes(Session.panel)
    readonly property bool modal: Session.panel === "confirm" || Session.panel === "session"
    readonly property int margin: 12
    readonly property real barBound: Session.barTop ? barY + barHeight + 8 : barY - 8
    readonly property real available: height - barHeight - Session.margin - 2 * margin
    readonly property real topEdge: Session.barTop ? barBound : margin
    visible: !!Session.panel

    MouseArea {
        anchors.fill: parent
        visible: root.modal
        acceptedButtons: Qt.AllButtons
        onClicked: if (Session.panel !== "confirm" || !Profiles.busy) Session.panel = ""
    }
    Rectangle {
        anchors.fill: parent
        visible: root.centered
        color: root.modal ? "#79040812" : "#32040812"
    }
    FocusScope {
        id: surface
        focus: root.visible
        objectName: "panel-" + Session.panel
        // The two focus stops below wrap Qt's tab order at the panel edges.
        function moveFocus(forward: bool) {
            const target = (forward ? before : after).nextItemInFocusChain(forward)
            if (target && target !== before && target !== after)
                target.forceActiveFocus(forward ? Qt.TabFocusReason : Qt.BacktabFocusReason)
        }
        Keys.onTabPressed: event => surface.moveFocus(!(event.modifiers & Qt.ShiftModifier))
        Keys.onBacktabPressed: surface.moveFocus(false)
        width: Math.min(content.implicitWidth, root.width - root.margin * 2)
        height: Math.min(content.implicitHeight, root.available)
        x: {
            if (Session.panel === "context") return Math.min(Session.menuX, root.width - width - root.margin)
            if (root.centered || (Session.panel === "calendar" && !Session.edge)) return Math.round((root.width - width) / 2)
            return Math.min(root.barX + root.barWidth - width, root.width - width - root.margin)
        }
        y: {
            if (Session.panel === "context") return Math.min(Math.max(root.topEdge, Session.menuY), root.topEdge + root.available - height)
            if (root.centered) return Math.round(root.topEdge + (root.available - height) * .43)
            return Session.barTop ? root.barBound : root.barBound - height
        }
        F.Shadow { depth: 9; visible: Session.profile.shadows && !F.Style.contrast }
        Rectangle {
            anchors.fill: parent
            radius: Session.profile.panelRadius
            color: F.Style.panel
            border.color: F.Style.border
        }
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
        Item {
            id: before
            activeFocusOnTab: true
            onActiveFocusChanged: if (activeFocus) surface.moveFocus(false)
        }
        Loader {
            id: content
            anchors.fill: parent
            focus: true
            sourceComponent: {
                switch (Session.panel) {
                case "launcher": return launcher
                case "quick": return quick
                case "notifications": return notifications
                case "calendar": return calendar
                case "context": return contextMenu
                case "session": return session
                case "confirm": return confirm
                case "overview": return overview
                default: return null
                }
            }
            onLoaded: {
                surface.forceActiveFocus()
                if (F.Style.transition > 0) enter.restart()
            }
        }
        Item {
            id: after
            activeFocusOnTab: true
            onActiveFocusChanged: if (activeFocus) surface.moveFocus(true)
        }
        ParallelAnimation {
            id: enter
            NumberAnimation { target: surface; property: "scale"; from: .975; to: 1; duration: F.Style.transition; easing.type: F.Style.curve }
            NumberAnimation { target: surface; property: "opacity"; from: 0; to: 1; duration: F.Style.fast }
        }
    }
    Component { id: launcher; Launcher {} }
    Component { id: quick; QuickSettings {} }
    Component { id: notifications; Notifications {} }
    Component { id: calendar; CalendarPanel {} }
    Component { id: contextMenu; ContextMenu {} }
    Component { id: session; SessionMenu {} }
    Component { id: confirm; Confirm {} }
    Component { id: overview; Overview {} }
}
