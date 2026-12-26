import QtQuick

// Rebuilding or scrolling a list can move a delegate under a stationary
// pointer. Only a pointer movement should replace the keyboard selection.
HoverHandler {
    required property ListView view
    signal moved(int index)
    parent: view
    property point previous: Qt.point(-1, -1)
    onPointChanged: {
        if (point.scenePosition.x === previous.x && point.scenePosition.y === previous.y) return
        previous = point.scenePosition
        const index = view.indexAt(point.position.x + view.contentX, point.position.y + view.contentY)
        if (index >= 0) moved(index)
    }
}
