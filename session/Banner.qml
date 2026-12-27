import QtQuick
import "../forma" as F
import "../shell/components"
import "../shell/models"

Surface {
    id: root
    required property string output
    required property bool showing
    enabled: showing && Live.desktopEnabled
    readonly property var notice: Live.status ? null : Alerts.popup
    implicitHeight: Math.max(62, details.implicitHeight + 32)
    color: F.Style.panel
    border.color: notice && notice.urgent ? F.Style.danger : F.Style.border
    // Only the output displaying this banner should speak. Moving focus to
    // another monitor must not repeat an old notification. Keep the body in
    // the notification center for the user to read on demand.
    onNoticeChanged: if (notice) Qt.callLater(announce)
    Connections {
        target: Live
        function onStatusPosted() { if (!Live.panel) Qt.callLater(root.announce) }
    }
    function announce() {
        if (!showing || Live.panel || Live.asleep) return
        if (Live.status) title.Accessible.announce(Live.status)
        else if (notice && !Alerts.quiet) title.Accessible.announce(notice.app + ": " + notice.title)
    }
    F.Tile {
        anchors.fill: parent; corners: root.radius
        text: root.notice ? root.notice.title : Live.status
        Accessible.description: root.notice ? root.notice.app : ""
        onClicked: {
            if (!root.notice) { Live.status = ""; return }
            const source = root.notice.source
            const action = source ? source.actions.find(a => a.identifier === "default") : null
            if (action) { Alerts.popup = null; action.invoke() }
            else Live.toggle("notifications", root.output)
        }
    }
    F.Icon { x: 18; y: 20; symbol: root.notice ? "bell" : "info"; color: F.Style.accent; size: 20 }
    Column {
        id: details
        x: 52; width: root.width - 104; spacing: 4; anchors.verticalCenter: parent.verticalCenter
        F.Label { visible: !!root.notice; width: parent.width; text: root.notice ? root.notice.app : ""; size: 12; color: F.Style.accent }
        F.Label {
            id: title
            Accessible.role: Accessible.AlertMessage
            width: parent.width; text: root.notice ? root.notice.title : Live.status; weight: Font.DemiBold
            maximumLineCount: 2; wrapMode: Text.Wrap
        }
        F.Label {
            visible: !!text; width: parent.width; text: root.notice ? root.notice.body : ""; color: F.Style.muted
            maximumLineCount: 2; size: 13; wrapMode: Text.Wrap
        }
    }
    F.Action {
        anchors.right: parent.right; anchors.rightMargin: 10; y: 12
        symbol: "x"; flat: true; hint: "Dismiss"; iconSize: 15
        onClicked: { if (root.notice) Alerts.dismiss(root.notice); else Live.status = "" }
    }
}
