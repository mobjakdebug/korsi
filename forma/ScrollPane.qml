import QtQuick
import QtQuick.Controls.Basic as Controls

Flickable {
    id: root
    default property alias elements: column.data
    property int inset: 24
    property int topInset: inset
    property int bottomInset: inset
    property alias spacing: column.spacing
    property alias body: column
    clip: true
    contentWidth: width
    contentHeight: column.implicitHeight + topInset + bottomInset
    boundsBehavior: Flickable.StopAtBounds
    flickableDirection: Flickable.VerticalFlick
    Column {
        id: column
        x: root.inset; y: root.topInset
        width: root.width - root.inset * 2
        spacing: 16
    }
    onContentHeightChanged: returnToBounds()
    function pageScroll(direction: int) {
        // Snap to the edge when fractional scaling rounds one page by a subpixel.
        const end = Math.max(0, contentHeight - height)
        const next = contentY + direction * height * 0.8
        contentY = next < 1 ? 0 : next > end - 1 ? end : next
    }
    // Qt's focus chain can reach controls below a clipped viewport. Reveal the
    // newly focused target without disturbing scroll positions in other panes.
    function reveal(item: Item) {
        if (!item || contentHeight <= height) return
        let ancestor = item.parent
        while (ancestor && ancestor !== column) ancestor = ancestor.parent
        if (!ancestor) return
        const top = item.mapToItem(contentItem, 0, 0).y
        if (top < contentY) contentY = Math.max(0, top - 6)
        else if (top + item.height > contentY + height)
            contentY = Math.min(contentHeight - height, top + item.height + 6 - height)
    }
    Connections {
        target: root.Window.window
        function onActiveFocusItemChanged() { root.reveal(root.Window.window.activeFocusItem) }
    }
    Controls.ScrollBar.vertical: Controls.ScrollBar {
        id: scroll
        policy: root.contentHeight > root.height ? Controls.ScrollBar.AsNeeded : Controls.ScrollBar.AlwaysOff
        width: 10
        padding: 3
        contentItem: Rectangle {
            implicitWidth: 4
            radius: 2
            color: Style.alpha(Style.text, scroll.hovered ? 0.42 : 0.24)
        }
    }
}
