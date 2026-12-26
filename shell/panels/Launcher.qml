pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import "../../forma" as F
import "../models"
import "../models/Calculator.js" as Calculator

Item {
    id: root
    implicitWidth: 572
    implicitHeight: 444
    readonly property string query: search.text.trim().toLowerCase()
    readonly property var actions: [
        {id: "overview", title: "Overview", symbol: "columns-2", keywords: "workspaces windows"},
        {id: "quick", title: "Quick settings", symbol: "sliders-horizontal", keywords: "volume brightness wifi audio"},
        {id: "calendar", title: "Calendar", symbol: "calendar", keywords: "today date"},
        {id: "notifications", title: "Notifications", symbol: "bell", keywords: "messages"},
        {id: "session", title: "Preview session", symbol: "power", keywords: "exit fullscreen"}
    ]
    readonly property var results: {
        if (!query) return Session.apps
        const calc = Calculator.calculate(query)
        if (calc !== null) return [{id: "calculator", title: calc, symbol: "calculator"}]
        const photos = Profiles.wallpapers.map((title, index) => ({id: "photo-" + index, title, keywords: "wallpaper", photo: index}))
        const options = Session.apps.concat(actions, photos)
        return options.filter(item => query.split(/\s+/).every(term => (item.title + " " + item.keywords).toLowerCase().includes(term)))
    }
    property int selected: 0
    onQueryChanged: selected = 0
    function select(delta) {
        const n = results.length
        if (n) selected = (selected + n + delta) % n
        if (query) list.positionViewAtIndex(selected, ListView.Contain)
    }
    function activate(entry) {
        if (!entry) return
        if (entry.id === "calculator") {
            search.text = entry.title
            search.forceActiveFocus()
            search.selectAll()
        } else if (entry.photo !== undefined) Session.showPhoto(entry.photo)
        else if (entry.symbol) Session.togglePanel(entry.id)
        else Session.open(entry.id)
    }
    Controls.TextField {
        id: search
        objectName: "launcher-search"
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 18 }
        height: 48
        focus: true
        maximumLength: 128
        placeholderText: "Search apps, wallpapers, actions or calculate…"
        Accessible.name: "Search the desktop"
        color: F.Style.text
        placeholderTextColor: F.Style.muted
        selectionColor: F.Style.accent
        selectedTextColor: F.Style.accentInk
        font.family: F.Style.font; font.pixelSize: 15
        leftPadding: 44; rightPadding: 42
        background: Rectangle {
            radius: 9; color: F.Style.surface
            border.color: search.activeFocus ? F.Style.accent : F.Style.border
        }
        F.Icon {
            anchors { left: parent.left; leftMargin: 15; verticalCenter: parent.verticalCenter }
            symbol: "search"; size: 19; color: F.Style.muted
        }
        F.Action {
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
            visible: !!search.text; symbol: "x"; flat: true; iconSize: 15; hint: "Clear search"
            onClicked: { search.clear(); search.forceActiveFocus() }
        }
        Keys.onDownPressed: root.select(root.query ? 1 : 4)
        Keys.onUpPressed: root.select(root.query ? -1 : -4)
        Keys.onLeftPressed: event => { if (!root.query) root.select(-1); else event.accepted = false }
        Keys.onRightPressed: event => { if (!root.query) root.select(1); else event.accepted = false }
        onAccepted: root.activate(root.results[root.selected])
    }
    F.Label {
        x: 24; y: 86
        text: root.query ? "Results" : "Applications"
        size: 14; weight: Font.DemiBold
    }
    F.Label {
        anchors { right: parent.right; rightMargin: 24 }
        y: 87
        text: "↑ ↓   Navigate      ↵   Open"; size: 12; color: F.Style.muted
    }
    Grid {
        id: grid
        visible: !root.query
        x: 18; y: 114; width: root.width - 36; height: root.height - y - 74
        columns: 4
        Repeater {
            model: Session.apps
            F.Tile {
                id: tile
                required property var modelData
                required property int index
                width: grid.width / 4; height: grid.height / 2; corners: 10
                objectName: "launch-" + modelData.id
                active: root.selected === index && search.activeFocus
                text: modelData.title
                onClicked: root.activate(modelData)
                onHoveredChanged: if (hovered) root.selected = index
                Column {
                    anchors.centerIn: parent
                    spacing: 8
                    Image {
                        anchors.horizontalCenter: parent.horizontalCenter
                        source: Session.icon(tile.modelData.id)
                        width: Math.min(52, tile.height - 36); height: width
                        sourceSize: Qt.size(width, width)
                    }
                    F.Label { text: tile.modelData.id === "browser" ? "Firefox" : tile.text; size: 13; weight: Font.Medium }
                }
            }
        }
    }
    ListView {
        id: list
        visible: !!root.query
        clip: true
        x: grid.x; y: grid.y; width: grid.width; height: grid.height
        model: root.query ? root.results : []
        boundsBehavior: Flickable.StopAtBounds
        spacing: 2
        F.ListHover { view: list; onMoved: index => root.selected = index }
        delegate: F.MenuRow {
            required property var modelData
            required property int index
            objectName: "result-" + index
            width: list.width; height: 48
            text: modelData.title
            symbol: modelData.symbol || ""
            image: modelData.icon ? Session.icon(modelData.id) : modelData.photo !== undefined ? F.Style.preview(modelData.title, Profiles.lightWallpaper) : ""
            iconSize: modelData.symbol ? 21 : 32
            suffix: modelData.id === "calculator" ? "Enter to select result" : modelData.symbol ? "Action" : modelData.icon ? "Application" : "Wallpaper"
            active: root.selected === index
            onClicked: root.activate(modelData)
        }
        F.Label {
            anchors.centerIn: parent
            visible: !root.results.length
            text: "No matches. Try an app name or 42 × 3."
            color: F.Style.muted
        }
    }
    Rectangle { anchors.bottom: parent.bottom; anchors.bottomMargin: 60; width: parent.width; height: 1; color: F.Style.divider }
    Row {
        x: 16; y: root.height - 48; spacing: 4
        F.Action { text: "Customize"; symbol: "palette"; flat: true; onClicked: Session.customize() }
        F.Action { text: "Overview"; symbol: "columns-2"; flat: true; onClicked: Session.togglePanel("overview") }
    }
    F.Action {
        anchors { bottom: parent.bottom; right: parent.right; margins: 14 }
        symbol: "power"; flat: true; hint: "Session"
        onClicked: Session.togglePanel("session")
    }
}
