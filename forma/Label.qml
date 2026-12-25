import QtQuick

Text {
    property int size: 14
    property int weight: Font.Normal
    color: Style.text
    font.family: /[\u0600-\u06ff]/.test(text) ? Style.persian : Style.font
    font.pixelSize: size
    font.weight: weight
    font.variableAxes: ({"wght": weight})
    textFormat: Text.PlainText
    verticalAlignment: Text.AlignVCenter
    elide: Text.ElideRight
}
