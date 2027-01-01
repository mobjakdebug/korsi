import QtQuick
import "../forma" as F

F.ScrollPane {
    id: pane
    required property InstallBanner banner
    required property Item footer
    anchors {
        top: parent.top; bottom: footer.top; left: parent.left; right: parent.right
        leftMargin: banner.rail + banner.gutter; rightMargin: banner.gutter
        topMargin: banner.barHeight + (banner.wide ? Math.max(0, Math.floor((footer.y - banner.barHeight - contentHeight) / 2)) : 0)
    }
    inset: banner.pad
    topInset: banner.wide ? 16 : inset
    bottomInset: banner.wide ? 16 : 12
    spacing: banner.roomy ? 24 : banner.compact ? 8 : 16
}
