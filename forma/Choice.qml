pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root
    required property var options
    required property string value
    property int cellWidth: 72
    property string label: ""
    signal picked(string value)

    implicitWidth: 6 + options.length * cellWidth
    implicitHeight: 34
    color: Style.surface
    radius: 8
    border.color: Style.border
    border.width: Style.contrast ? 1 : 0
    RowLayout {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 0
        Repeater {
            model: root.options
            delegate: Tile {
                id: option
                required property var modelData
                readonly property bool chosen: root.value === modelData.id
                objectName: root.objectName + "-" + modelData.id
                Layout.fillWidth: true
                Layout.preferredWidth: root.cellWidth
                Layout.fillHeight: true
                text: modelData.name
                hint: modelData.hint || ""
                Accessible.name: root.label + " " + text
                Accessible.role: Accessible.RadioButton
                Accessible.checked: chosen
                idle: chosen ? (Style.contrast ? Style.accent : Style.raised) : "transparent"
                highlight: chosen ? idle : Style.hover
                onClicked: root.picked(modelData.id)
                Row {
                    anchors.centerIn: parent
                    spacing: 6
                    Icon {
                        anchors.verticalCenter: parent.verticalCenter
                        symbol: option.modelData.symbol || ""
                        visible: !!symbol
                        size: 15
                        color: itemText.color
                    }
                    Label {
                        id: itemText
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !option.modelData.iconOnly
                        text: option.modelData.name
                        size: 12
                        weight: Font.DemiBold
                        color: option.chosen ? (Style.contrast ? Style.accentInk : Style.text) : Style.muted
                    }
                }
            }
        }
    }
}
