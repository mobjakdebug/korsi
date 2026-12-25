import QtQuick
import QtQuick.Controls.Basic as Controls

Controls.ToolTip {
    id: root
    property bool below: false
    property bool dismissed: false
    property bool requested: false
    visible: requested && !!text && !dismissed
    onRequestedChanged: if (!requested) dismissed = false
    delay: 450
    timeout: 3500
    padding: 8
    horizontalPadding: 12
    y: below ? parent.height + 7 : -implicitHeight - 7
    margins: 6
    contentItem: Label { text: root.text; size: 12; weight: Font.Medium }
    background: Rectangle {
        radius: Style.small
        color: Style.raised
        border.color: Style.border
    }
}
