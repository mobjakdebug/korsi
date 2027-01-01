pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Use translated headings only. Package counters, filenames and console text
// must never become live announcements when the underlying log changes.
F.Label {
    required property bool compact
    required property bool warning
    property string instructions: ""
    property bool announceOnOpen: false
    readonly property string message: instructions ? text + " " + instructions : text
    width: parent.width; wrapMode: Text.Wrap; elide: Text.ElideNone
    horizontalAlignment: Text.AlignLeft; lineHeight: 1.14
    size: compact ? 22 : width >= 720 ? 36 : width >= 560 ? 30 : 27; weight: Font.DemiBold
    color: warning ? F.Style.danger : F.Style.text
    Accessible.role: Accessible.Heading
    Accessible.name: text
    Accessible.ignored: !visible

    // A new report or Ctrl+L can change both labels in one event loop turn.
    // Announce the final translation once and leave keyboard focus in place.
    property string previous: ""
    Component.onCompleted: {
        if (announceOnOpen) Qt.callLater(announceStage)
        else previous = message
    }
    onMessageChanged: Qt.callLater(announceStage)
    function announceStage() {
        if (!visible || !text || previous === message) return
        previous = message
        Accessible.announce(message, warning ? Accessible.Assertive : Accessible.Polite)
    }
}
