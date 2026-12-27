import QtQuick
import QtQuick.Controls.Basic as Controls

// Keep the query and the selected result accessible through the focused
// editor. Debounce announcements so rapid typing doesn't queue stale results.
Controls.TextField {
    id: search
    required property string selectionDescription
    property bool announceResults: true
    // Qt Wayland can retain a cursor attribute after Fcitx commits text.
    // inputMethodComposing then stays true with no preedit left to accept.
    readonly property bool composing: preeditText.length > 0
    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
    height: 48; focus: true; maximumLength: 128
    Accessible.name: "Search the desktop"
    // Qt can install the placeholder as the initial AT-SPI description when
    // the field is created with accessibility enabled. Update it on focus.
    Accessible.description: activeFocus ? selectionDescription : placeholderText
    onSelectionDescriptionChanged: if (activeFocus) announce.restart()
    Timer {
        id: announce
        interval: 180
        onTriggered: if (search.activeFocus && search.announceResults && !search.composing)
            search.Accessible.announce(search.selectionDescription)
    }
    color: Style.text; placeholderTextColor: Style.muted
    selectionColor: Style.accent; selectedTextColor: Style.accentInk
    font.family: /[\u0600-\u06ff]/.test(displayText) ? Style.persian : Style.font
    font.pixelSize: 15; leftPadding: 44; rightPadding: 44
    background: Rectangle {
        radius: 10; color: Style.surface
        border.color: search.activeFocus ? Style.accent : Style.border
    }
    Icon {
        anchors { left: parent.left; leftMargin: 15; verticalCenter: parent.verticalCenter }
        symbol: "search"; size: 19; color: Style.muted
    }
    Action {
        anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
        visible: !!search.text; symbol: "x"; flat: true; hint: "Clear search"
        onClicked: { search.clear(); search.forceActiveFocus() }
    }
}
