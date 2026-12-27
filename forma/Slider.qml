import QtQuick
import QtQuick.Templates as T

T.Slider {
    id: root
    required property int modelValue
    readonly property int boundedValue: Math.max(from, Math.min(to, modelValue))
    property bool initialized: false
    signal edited(int newValue)
    implicitWidth: 180
    implicitHeight: 32
    from: 0
    to: 100
    stepSize: 1
    snapMode: T.Slider.SnapAlways
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    leftPadding: 0
    rightPadding: 0
    // AT-SPI steps and direct Value writes change value without emitting
    // moved. Compare with the model so updates from Undo, a service or a
    // denied write never generate a new edit. All Forma levels are integers.
    Component.onCompleted: { value = boundedValue; initialized = true }
    onBoundedValueChanged: if (initialized) value = boundedValue
    onValueChanged: {
        if (!initialized || value === boundedValue) return
        if (!enabled || !visible || !Number.isFinite(value)) value = boundedValue
        else if (!Number.isInteger(value)) value = Math.round(value)
        else edited(value)
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        x: root.leftPadding + 6
        y: root.topPadding + Math.round((root.availableHeight - height) / 2)
        width: root.availableWidth - 12
        height: 6
        radius: 3
        color: Style.raised
        border.width: Style.contrast ? 1 : 0
        border.color: Style.border
        Rectangle {
            width: root.visualPosition * parent.width
            height: parent.height
            radius: parent.radius
            color: Style.accent
        }
    }
    handle: Rectangle {
        x: root.leftPadding + root.visualPosition * (root.availableWidth - width)
        y: root.topPadding + (root.availableHeight - height) / 2
        implicitWidth: 16; implicitHeight: 16; radius: 8
        color: Style.accent
        border.width: root.visualFocus ? 2 : 0
        border.color: Style.text
        scale: root.hovered || root.pressed ? 1.13 : 1
        Behavior on scale { NumberAnimation { duration: Style.fast } }
    }
}
