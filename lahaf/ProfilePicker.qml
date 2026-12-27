pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as Controls
import "../forma" as F
import "../shell/models"

Column {
    id: root
    required property F.ScrollPane inspector
    spacing: 12
    enabled: !Profiles.busy || Designs.browsing
    property string mode: ""
    property string selected: ""
    property Item returnTo: null
    readonly property bool transfer: mode === "import" || mode === "export"
    readonly property bool naming: mode === "copy" || mode === "rename"
    readonly property bool needsField: naming || (transfer && Designs.connected)
    readonly property bool confirming: !!mode && !naming && !transfer
    readonly property bool foreground: visible && (Live.panel === "studio" || (Session.activeId === "studio" && !Session.panel))
    readonly property var titles: ({copy: "Save a copy", rename: "Rename design", replace: "Replace design?",
        remove: "Remove design?", restore: "Restore library?", repair: "Recover desktop?", "import": "Import design", "export": "Export draft"})
    readonly property var actions: ({copy: "Save", rename: "Rename", replace: "Replace", remove: "Remove",
        restore: "Restore", repair: "Recover", "import": "Preview", "export": "Export"})
    Shortcut {
        sequence: "Escape"; enabled: Designs.dialogOpen && root.enabled && !field.preeditText && !json.preeditText
        onActivated: Designs.browsing ? Designs.cancelBrowse() : root.open("")
    }
    Component.onCompleted: Designs.error = ""

    function open(action, name = "", source = null) {
        const previous = returnTo
        returnTo = source
        selected = name
        Designs.error = ""
        mode = action
        if (!mode) {
            // An invisible TextField can still intercept Ctrl+Z. Put keyboard
            // focus back on the invoking action, or a safe fallback if a
            // library reload removed its delegate.
            if (foreground && enabled) {
                const target = previous && previous.visible && previous.enabled ? previous
                    : saveCopy.enabled ? saveCopy : importButton
                target.forceActiveFocus(Qt.TabFocusReason)
            }
            return
        }
        if (needsField) {
            field.text = naming ? name || Designs.nextName() : "~/korsi-design.json"
            field.forceActiveFocus()
            field.selectAll()
        } else if (transfer) {
            json.text = action === "export" ? JSON.stringify(Profiles.draft, null, 2) : ""
            json.forceActiveFocus()
            json.selectAll()
        } else keep.forceActiveFocus(Qt.TabFocusReason)
    }

    function revealActions() {
        if (visible && mode) inspector.reveal(buttons)
    }

    function commit() {
        const text = field.text.trim()
        if (naming && !field.acceptableInput) {
            Designs.fail("Include a letter or number in the name.")
            return
        }
        if (mode === "copy") Designs.edit(mode, text)
        else if (mode === "rename") Designs.edit(mode, selected, text)
        else if (mode === "repair") Designs.repair()
        else if (transfer && Designs.connected) Designs.transfer(text, mode === "export")
        else if (mode === "import") Designs.paste(json.text)
        else if (mode === "export") { json.selectAll(); json.copy(); open(""); Session.toast("Copied the draft as JSON") }
        else if (mode) Designs.edit(mode, selected)
    }

    Connections {
        target: Designs
        function onErrorChanged() {
            if (Designs.error && root.foreground && !Live.asleep) {
                const label = root.mode ? errorText : libraryError
                label.Accessible.announce(Designs.error)
            }
        }
        function onChosen(path) {
            if (!root.transfer || !Designs.connected) return
            if (path) field.text = path
            // A portal reply may arrive after another window or the launcher
            // took focus. Remember the editor inside its own focus scope.
            if (root.foreground) field.forceActiveFocus(Qt.TabFocusReason)
            else field.focus = true
            field.selectAll()
        }
        function onRefreshed() {
            root.open("")
            Designs.error = "The library changed in another editor. Review the updated copies before trying again."
        }
        function onCompleted(action) {
            root.open("")
            const messages = {copy: "Design saved to your library", rename: "Design renamed", replace: "Copy updated",
                remove: "Copy removed", restore: "Library restored", repair: "Recovered your desktop",
                "import": "Previewing the imported design", "export": "Exported your draft"}
            Session.toast(messages[action])
        }
    }
    F.Label {
        id: libraryError
        Accessible.role: Accessible.AlertMessage
        width: parent.width; visible: !root.mode && !!text
        text: Designs.error; color: F.Style.danger; size: 13; wrapMode: Text.Wrap
    }
    F.Label {
        width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted; size: 13
        visible: !root.mode
        text: Profiles.damaged ? "The active profile is damaged. Your file stays untouched until you choose recovery."
            : Designs.connected ? "Copies are saved on this device. Choose one to preview it, then Apply to use it."
                : "Copies last for this session. Export JSON to keep a design."
    }
    F.Action {
        visible: Profiles.damaged && !!Profiles.previous && !root.mode
        objectName: "recover-design"; text: "Recover previous design"; symbol: "history"; width: parent.width
        onClicked: root.open("repair", "", this)
    }
    F.Label {
        width: parent.width; wrapMode: Text.WordWrap; color: F.Style.muted; size: 13
        visible: Profiles.damaged && !Profiles.previous && !root.mode
        text: "No valid backup was found. Keep the damaged files and follow the recovery guide in docs/architecture.md."
    }
    Column {
        id: form
        visible: !!root.mode; width: parent.width; spacing: root.inspector.height < 260 ? 8 : 12
        onPositioningComplete: if (visible) Qt.callLater(root.revealActions)
        F.Label { id: title; text: root.titles[root.mode] || ""; size: 16; weight: Font.DemiBold }
        F.Label {
            id: instructions
            width: parent.width; color: F.Style.muted; wrapMode: Text.Wrap; size: 13
            text: {
                switch (root.mode) {
                case "copy": return "Name this snapshot of your draft. Use up to 40 characters, including a letter or number."
                case "rename": return "Choose a new name for “" + root.selected + "”."
                case "remove": return "Remove “" + root.selected + "” from the library? The active desktop won’t change."
                case "replace": return "Save the current draft over “" + root.selected + "”?"
                case "restore": return "Replace the library with its previous version. This keeps the active desktop and draft."
                case "repair": return "Replace the damaged profile on disk with its validated backup. Your current draft will be available in Redo."
                case "import": return Designs.connected ? "Enter the path to a local .json file. Import previews the design as one undoable edit." : "Paste a Korsi JSON profile. Import previews it as one undoable edit."
                case "export": return Designs.connected ? "Choose a new .json file. Existing files won’t be overwritten." : "Copy this JSON and save it to a file of your choice."
                default: return ""
                }
            }
        }
        Item {
            width: parent.width; height: 42; visible: root.needsField
            Controls.TextField {
                id: field
                objectName: "design-field"
                width: parent.width - (browse.visible ? 44 : 0); height: 42; padding: 10
                enabled: !Designs.browsing
                maximumLength: root.naming ? 40 : 4096
                validator: root.naming ? nameValidator : null
                RegularExpressionValidator { id: nameValidator; regularExpression: /.*[\p{L}\p{N}].*/ }
                Accessible.name: root.naming ? "Design name" : "Local JSON file path"
                Accessible.description: Designs.error || instructions.text
                color: F.Style.text; selectionColor: F.Style.accent; selectedTextColor: F.Style.accentInk
                font.family: /[\u0600-\u06ff]/.test(displayText) ? F.Style.persian : F.Style.font; font.pixelSize: 14
                selectByMouse: true; onAccepted: if (!preeditText) root.commit()
                onTextChanged: Designs.error = ""
                background: Rectangle { radius: 8; color: F.Style.surface; border.color: field.activeFocus ? F.Style.accent : F.Style.border }
            }
            F.Action {
                id: browse
                objectName: "browse-design"; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                visible: root.transfer && Designs.connected && Designs.canBrowse
                enabled: !Designs.browsing; symbol: "file-text"; hint: "Browse local JSON files"
                onClicked: Designs.browse(root.mode === "export")
            }
        }
        Controls.ScrollView {
            visible: root.transfer && !Designs.connected; width: parent.width; clip: true
            // Keep the actions within reach even when the JSON itself scrolls.
            height: Math.max(56, Math.min(190, root.inspector.height - title.height - instructions.height
                - buttons.height - 3 * form.spacing - 24 - (errorText.visible ? errorText.height + form.spacing : 0)))
            contentWidth: availableWidth
            Controls.TextArea {
                id: json
                objectName: "design-json"; Accessible.name: "Profile JSON"; padding: 10
                Accessible.description: Designs.error || instructions.text
                readOnly: root.mode === "export"; textFormat: TextEdit.PlainText; wrapMode: TextEdit.Wrap
                selectByMouse: true; font.family: F.Style.mono; font.pixelSize: 12
                color: F.Style.text; selectionColor: F.Style.accent; selectedTextColor: F.Style.accentInk
                onTextChanged: Designs.error = ""
                Keys.onTabPressed: event => { event.accepted = !preeditText; if (event.accepted) confirm.forceActiveFocus(Qt.TabFocusReason) }
                background: Rectangle { radius: 8; color: F.Style.surface; border.color: json.activeFocus ? F.Style.accent : F.Style.border }
            }
        }
        F.Label {
            id: errorText
            Accessible.role: Accessible.AlertMessage
            visible: !!text; text: Designs.error; width: parent.width; wrapMode: Text.Wrap; size: 13; color: F.Style.danger
        }
        Row {
            id: buttons
            spacing: 8
            // A second Space must never remove a copy or replace saved data.
            // Keep the editor's original field → submit → cancel order for text.
            F.Action {
                id: keep
                objectName: "cancel-confirmation"; visible: root.confirming
                text: "Cancel"; flat: true
                Accessible.description: Designs.error || instructions.text
                onClicked: root.open("")
            }
            F.Action {
                id: confirm
                objectName: "confirm-design"
                Accessible.description: Designs.error || instructions.text
                text: root.mode === "export" && !Designs.connected ? "Copy JSON" : root.actions[root.mode] || ""
                destructive: root.mode === "remove" || root.mode === "replace"; primary: !destructive
                enabled: !Designs.browsing && (!root.needsField || !!field.text.trim())
                KeyNavigation.backtab: json.visible ? json : null
                onClicked: root.commit()
            }
            F.Action {
                objectName: "cancel-design"; text: Designs.browsing ? "Cancel dialog" : "Cancel"; flat: true
                visible: !root.confirming
                onClicked: Designs.browsing ? Designs.cancelBrowse() : root.open("")
            }
        }
    }
    Column {
        width: parent.width; spacing: 9; visible: !root.mode
        Row {
            spacing: 6
            F.Action {
                id: saveCopy
                objectName: "copy-profile"; text: "Save a copy"; symbol: "copy"; iconSize: 15
                enabled: !Designs.damaged && Designs.copies.length < 12
                hint: enabled ? "Save a named snapshot" : Designs.damaged ? "Recover your library first" : "The library holds up to 12 copies."
                onClicked: root.open("copy", "", this)
            }
            F.Action { id: importButton; objectName: "import-design"; text: "Import"; hint: "Preview a JSON profile"; onClicked: root.open("import", "", this) }
            F.Action { objectName: "export-design"; text: "Export"; hint: "Export the current draft"; onClicked: root.open("export", "", this) }
        }
        Item {
            width: parent.width; height: 32
            F.Label {
                anchors.verticalCenter: parent.verticalCenter
                text: "Library  ·  " + Designs.copies.length + "/12"; weight: Font.DemiBold; size: 14
            }
            F.Action {
                objectName: "restore-library"; visible: Designs.canRestore; anchors.right: parent.right; height: 32
                symbol: "history"; iconSize: 15; text: "Restore library"; flat: true; ink: F.Style.muted
                onClicked: root.open("restore", "", this)
            }
        }
        F.Label {
            width: parent.width; visible: Designs.copies.length === 0; color: F.Style.muted; size: 13; wrapMode: Text.WordWrap
            text: Designs.damaged ? (Designs.canRestore ? "The library is damaged. Restore the previous version to recover your copies." : "No valid library backup was found. Check the recovery guide before editing files.")
                : "Save a copy before trying a different look. Copies include your design and shortcuts."
        }
        Repeater {
            model: Designs.copies
            RowLayout {
                id: row
                required property var modelData
                required property int index
                width: root.width; spacing: 3
                F.Tile {
                    id: choose
                    Layout.fillWidth: true; Layout.preferredHeight: 60
                    text: row.modelData.name; objectName: "use-copy-" + row.index
                    hint: choose.text
                    active: Profiles.equal(row.modelData.data, Profiles.draft); checked: active
                    onClicked: Profiles.change(row.modelData.data)
                    F.Thumbnail {
                        id: thumb
                        anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
                        width: 66; height: 42; corners: 6; surround: choose.active ? F.Style.surface : F.Style.bg
                        readonly property var config: row.modelData.data
                        source: F.Style.preview(config.wallpaper, config.variant === "light" || (config.variant === "auto" && config.theme === "porcelain"))
                        selected: choose.active
                    }
                    Column {
                        anchors { left: thumb.right; leftMargin: 10; right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter }
                        spacing: 4
                        F.Label { width: parent.width; text: choose.text; weight: Font.DemiBold; size: 13 }
                        F.Label {
                            width: parent.width; size: 12; color: F.Style.muted
                            text: Profiles.layouts.find(l => l.id === row.modelData.data.layout).name + " · "
                                + F.Style.palettes.find(t => t.id === row.modelData.data.theme).name
                        }
                    }
                }
                F.Action {
                    objectName: "rename-copy-" + row.index; flat: true; symbol: "pencil"; iconSize: 15; hint: "Rename " + row.modelData.name
                    onClicked: root.open("rename", row.modelData.name, this)
                }
                F.Action {
                    objectName: "replace-copy-" + row.index; flat: true; symbol: "save"; iconSize: 16; hint: "Replace with your draft"
                    enabled: !choose.active; onClicked: root.open("replace", row.modelData.name, this)
                }
                F.Action {
                    objectName: "remove-copy-" + row.index; flat: true; symbol: "trash-2"; iconSize: 16; hint: "Remove " + row.modelData.name
                    destructive: hovered; onClicked: root.open("remove", row.modelData.name, this)
                }
            }
        }
        Rectangle { width: parent.width; height: 1; color: F.Style.divider }
        F.Label { text: "Recovery"; weight: Font.DemiBold; size: 14 }
        F.MenuRow {
            objectName: "previous-design"; width: parent.width; height: 36; text: "Previous design"; symbol: "history"
            visible: !!Profiles.previous && !Profiles.damaged
            enabled: visible && !Profiles.equal(Profiles.draft, Profiles.previous)
            onClicked: Profiles.change(Profiles.previous)
        }
        F.MenuRow {
            objectName: "discard-profile"; width: parent.width; height: 36; text: "Revert to applied design"; symbol: "undo-2"; enabled: Profiles.dirty
            onClicked: Profiles.change(Profiles.saved)
        }
        F.MenuRow {
            objectName: "default-profile"; width: parent.width; height: 36; text: "Shipped defaults"; symbol: "rotate-ccw"
            enabled: !Profiles.equal(Profiles.defaults, Profiles.draft); onClicked: Profiles.change(Profiles.defaults)
        }
    }
}
