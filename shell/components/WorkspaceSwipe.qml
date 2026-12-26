import QtQuick
import "../models"

DragHandler {
    id: swipe
    target: null
    enabled: Session.profile.barSwipe
    yAxis.enabled: false
    dragThreshold: 14
    property bool moved: false
    signal step(int direction)
    onActiveChanged: moved = false
    onActiveTranslationChanged: {
        if (!active || moved || Math.abs(activeTranslation.x) < 56) return
        moved = true
        step(activeTranslation.x < 0 ? 1 : -1)
    }
}
