import QtQuick
import "../../forma" as F
import "../models"

Rectangle {
    radius: Session.profile.panelRadius
    color: Session.chrome
    border.color: F.Style.divider
    border.width: 1
    F.Shadow {
        depth: 4
        visible: Session.profile.shadows && !F.Style.contrast
        opacity: F.Style.light ? 0.14 : 0.31
    }
}
