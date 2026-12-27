import QtQuick
import QtQuick.Templates as T

// A keyboard-operable target for a thumbnail, a menu row or a bar module.
T.AbstractButton {
    id: root
    property string hint: ""
    property bool hintBelow: false
    property int corners: Style.small
    property bool active: false
    property color idle: "transparent"
    property color highlight: Style.hover

    implicitWidth: 36
    implicitHeight: 36
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text || hint
    // Qt reads AbstractButton.checked when accessibility starts. Keep the
    // model in charge of this value even when a service rejects a change.
    Accessible.checked: checked
    // Qt Quick's default accessible Toggle writes the button property without
    // invoking the action. Route it through the same handler as Space instead.
    function accessibleToggleAction() { if (enabled && visible) click() }
    opacity: enabled ? 1 : 0.46
    HoverHandler { cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor }
    background: Rectangle {
        radius: root.corners
        color: root.active || root.down ? Style.selection : root.hovered ? root.highlight : root.idle
        border.color: Style.accent
        border.width: root.visualFocus ? 2 : Style.contrast && root.active ? 1 : 0
        Behavior on color { ColorAnimation { duration: Style.fast } }
    }
    onPressed: tooltip.dismissed = true
    Hint { id: tooltip; text: root.hint; below: root.hintBelow; requested: root.hovered && root.enabled }
}
