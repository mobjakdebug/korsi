import QtQuick
import "../forma" as F
import "../shell/models"
import "../themes/Catalog.js" as Catalog

Item {
    id: root
    objectName: "terminal"
    property int historyIndex: Session.commands.length
    property bool showHeader: true
    readonly property string prompt: "korsi@aurora  ~  ›  "
    readonly property string info: [
        "Korsi Desktop 0.4 · Development",
        "─────────────────",
        "Edition     Aurora preview",
        "Theme       " + F.Style.palette.name,
        "Layout      " + Session.profile.layout,
        "Wallpaper   " + Profiles.wallpapers[Profiles.wallpaperIndex],
        "Interface   Qt Quick · Forma"
    ].join("\n")

    function run(raw) {
        const command = raw.trim()
        const lower = command.toLowerCase()
        if (!command.length) return
        Session.commands = Session.commands.concat([command]).slice(-50)
        historyIndex = Session.commands.length
        input.clear()
        let result = ""
        switch (lower) {
        case "clear":
            Session.transcript = ""
            showHeader = false
            return
        case "help":
            result = "help · info · clear · date · exit\nkorsi profile list · korsi customize · korsi settings"
            break
        case "info": case "korsi info": case "fastfetch": result = info; break
        case "date": result = new Date().toLocaleString(); break
        case "korsi profile list": result = Profiles.layouts.map(l => l.id).concat(Designs.copies.map(c => c.name)).join("\n"); break
        case "korsi customize": Session.customize(); break
        case "korsi settings": Session.settings(); break
        case "exit": Session.close("terminal"); return
        default: result = "Unknown preview command. Type help to see the available commands."
        }
        Session.transcript = (Session.transcript + prompt + command + "\n" + (result ? result + "\n" : "")).slice(-8192)
        scrollToEnd()
    }

    function recall(delta) {
        historyIndex = Math.max(0, Math.min(Session.commands.length, historyIndex + delta))
        input.text = Session.commands[historyIndex] || ""
        input.cursorPosition = input.length
    }
    function scrollToEnd() { viewport.contentY = Math.max(0, viewport.contentHeight - viewport.height) }
    function activate() { input.forceActiveFocus() }

    component Mono: F.Label {
        font.family: F.Style.mono
        size: 13
        elide: Text.ElideNone
        lineHeight: 1.18
    }

    MouseArea { anchors.fill: parent; onClicked: input.forceActiveFocus() }
    Flickable {
        id: viewport
        anchors { fill: parent; margins: 20; bottomMargin: 50 }
        contentHeight: output.height
        contentWidth: width
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        onContentHeightChanged: root.scrollToEnd()
        Column {
            id: output
            width: viewport.width
            spacing: 8
            Row {
                visible: root.showHeader
                spacing: 24
                Mono {
                    text: Catalog.terminalMark.replace(/\s+$/, "")
                    color: F.Style.accent
                    lineHeight: 1.02
                    size: root.width > 540 ? 15 : 13
                }
                Mono { text: root.info; anchors.verticalCenter: parent.verticalCenter }
            }
            Mono {
                visible: root.showHeader
                text: "Preview only. No shell access. Type help to get started."
                color: F.Style.muted; wrapMode: Text.Wrap; width: parent.width
            }
            Mono {
                width: parent.width
                text: Session.transcript.replace(/\s+$/, "")
                wrapMode: Text.Wrap
                visible: !!text
            }
            Row {
                width: parent.width
                Mono { id: promptText; text: root.prompt; color: F.Style.accent }
                TextInput {
                    id: input
                    objectName: "command-input"
                    width: parent.width - promptText.width - 4
                    color: F.Style.text
                    font.family: F.Style.mono; font.pixelSize: 13
                    font.variableAxes: ({"wght": 450})
                    maximumLength: 128
                    clip: true
                    Accessible.name: "Preview command"
                    selectByMouse: true
                    selectionColor: F.Style.accent; selectedTextColor: F.Style.accentInk
                    Keys.onUpPressed: event => { event.accepted = !preeditText; if (event.accepted) root.recall(-1) }
                    Keys.onDownPressed: event => { event.accepted = !preeditText; if (event.accepted) root.recall(1) }
                    onAccepted: if (!preeditText) root.run(text)
                    onTextEdited: root.scrollToEnd()
                }
            }
        }
    }
    Rectangle { x: 20; y: parent.height - 40; width: parent.width - 40; height: 1; color: F.Style.divider }
    F.Label { x: 20; y: parent.height - 28; text: "Local command preview"; color: F.Style.muted; size: 12 }
    F.Label { anchors.right: parent.right; anchors.rightMargin: 20; y: parent.height - 28; text: "JetBrains Mono"; font.family: F.Style.mono; size: 11; color: F.Style.muted }
}
