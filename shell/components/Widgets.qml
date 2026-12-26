pragma ComponentBehavior: Bound
import QtQuick
import "../../forma" as F
import "../models"
import "../models/Geometry.js" as Geometry

FocusScope {
    id: widgets
    readonly property var boxes: Geometry.widgets(Session.profile, width, height)
    signal calendarRequested()
    signal notesRequested()
    Loader {
        active: Session.profile.clock
        x: widgets.boxes.clock.x; y: widgets.boxes.clock.y
        scale: widgets.boxes.clock.scale; transformOrigin: Item.TopLeft
        sourceComponent: Surface {
            objectName: "widget-clock"
            width: 252; height: 132
            Column {
                anchors.centerIn: parent; spacing: 4
                F.Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Session.timeText; size: 43; weight: Font.DemiBold; font.letterSpacing: -1.5
                }
                F.Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    visible: Session.profile.showDate
                    text: Qt.formatDate(Session.now, "dddd, MMMM d")
                    color: F.Style.muted; size: 14; weight: Font.Medium
                }
            }
            F.Tile {
                anchors.fill: parent
                text: "Open calendar"
                corners: Session.profile.panelRadius
                onClicked: widgets.calendarRequested()
            }
        }
    }
    Loader {
        active: Session.profile.notes
        x: widgets.boxes.notes.x; y: widgets.boxes.notes.y
        scale: widgets.boxes.notes.scale; transformOrigin: Item.TopLeft
        sourceComponent: Surface {
            objectName: "widget-notes"
            width: 280; height: 212
            F.Icon { x: 18; y: 18; symbol: "sticky-note"; color: F.Style.accent }
            F.Label { x: 46; y: 18; text: "Notes"; size: 14; weight: Font.DemiBold }
            F.Action {
                anchors { top: parent.top; right: parent.right; margins: 10 }
                flat: true; symbol: "expand"; iconSize: 16; hint: "Expand notes"
                onClicked: widgets.notesRequested()
            }
            F.NotePad {
                anchors { fill: parent; margins: 18; topMargin: 52 }
                objectName: "widget-note-input"
                value: Session.note
                onEdited: text => Session.note = text
            }
        }
    }
}
