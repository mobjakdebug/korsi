import QtQuick
import QtQuick.Controls.impl as Impl

// Isolate Qt Controls' SVG tinting here. This also works with the software renderer.
Impl.IconImage {
    property string symbol: ""
    property int size: 18
    width: size
    height: size
    sourceSize: Qt.size(size, size)
    source: symbol ? Style.asset("icons/lucide/" + symbol + ".svg") : ""
    color: Style.text
    fillMode: Image.PreserveAspectFit
}
