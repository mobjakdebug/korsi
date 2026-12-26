import QtQuick
import QtTest
import "../shell"
import "../shell/models"
import "../forma" as F

Item {
    width: 1280
    height: 800

    Desktop {
        id: desktop
        width: 1280; height: 800
        initialView: "desktop"
    }

    TestCase {
        name: "Desktop"
        when: windowShown

        function init() {
            failOnWarning(/.*/)
            desktop.width = 1280
            desktop.height = 800
            Profiles.persistent = false
            Profiles.saving = false
            Profiles.copies = []
            verify(Profiles.load(Profiles.defaults))
            Session.tasks = ({})
            Session.switchTo(0)
            Session.studioPage = "appearance"
            Session.filesPlace = "wallpapers"
            Session.settingsPage = "system"
            Session.notifications = []
            Session.unread = 0
            Session.powerSaver = true
            Session.dnd = false
            Session.wifi = true
            Session.bluetooth = false
            Session.volume = 64
            Session.brightness = 100
            Session.note = ""
            Session.commands = []
            Session.transcript = ""
            Session.closeAfterSave = false
            desktop.forceActiveFocus()
            settle()
            mouseMove(desktop, 2, 2)
        }

        function settle() {
            // New Grid and Layout delegates need a geometry pass before hit tests.
            verify(waitForPolish(desktop.Window.window))
        }

        function control(name) {
            const item = findChild(desktop, name)
            verify(item && item.visible, "Expected visible control: " + name)
            return item
        }

        function click(name) {
            settle()
            const item = control(name)
            verify(item.enabled, "Expected enabled control: " + name)
            mouseClick(item)
            settle()
        }

        function input(text) {
            for (let i = 0; i < text.length; ++i) keyClick(text[i])
        }

        function test_appearance() {
            click("dock-studio")
            compare(control("apply").text, "Done")
            click("theme-porcelain")
            compare(F.Style.theme, "porcelain")
            compare(control("apply").text, "Apply")
            click("wall-mist")
            compare(Profiles.draft.wallpaper, "mist")
            const background = control("wallpaper")
            tryCompare(background, "status", Image.Ready)
            verify(background.source.toString().endsWith("mist-light.webp"))
            click("variant-dark")
            verify(background.source.toString().endsWith("mist-dark.webp"))
            keySequence("Ctrl+Z")
            compare(Profiles.draft.variant, "auto")
            keySequence("Ctrl+Shift+Z")
            compare(Profiles.draft.variant, "dark")
            click("reset-page")
            verify(!Profiles.dirty)
            click("undo")
            click("apply")
            verify(!Profiles.dirty)
            compare(Profiles.saved.wallpaper, "mist")
            compare(Session.unread, 1)
            click("apply")
            compare(Session.activeId, "")
            click("bar-notifications")
            compare(Session.unread, 0)
            click("clear-alerts")
            compare(Session.notifications.length, 0)
        }

        function test_confirmation_and_tab_order() {
            keySequence("Ctrl+,")
            click("theme-tide")
            click("close-studio")
            compare(Session.panel, "confirm")
            for (const name of ["keep-editing", "discard", "confirm-apply", "keep-editing"]) {
                keyClick(Qt.Key_Tab)
                verify(control(name).activeFocus, name)
            }
            keyClick(Qt.Key_Backtab, Qt.ShiftModifier)
            verify(control("confirm-apply").activeFocus)
            for (const sequence of ["Ctrl+2", "Ctrl+Space", "Ctrl+Tab", "Ctrl+Shift+S", "Ctrl+D", "Ctrl+S"]) {
                keySequence(sequence)
                compare(Session.panel, "confirm", sequence)
                compare(Session.workspace, 0)
                verify(Profiles.dirty)
            }
            keyClick(Qt.Key_Escape)
            verify(Profiles.dirty)
            keySequence("Ctrl+W")
            click("discard")
            verify(!Profiles.dirty && !Session.tasks.studio)
            compare(F.Style.theme, "eclipse")
            click("dock-studio")
            click("theme-tide")
            click("close-studio")
            click("confirm-apply")
            verify(!Profiles.dirty && !Session.tasks.studio)
            compare(Profiles.saved.theme, "tide")
        }

        function test_lahaf_controls_and_copies() {
            mouseClick(desktop, 90, 110, Qt.RightButton)
            click("change-layout")
            click("layout-edge")
            compare(Profiles.draft.layout, "edge")
            compare(Profiles.draft.dock, "off")
            verify(control("task-studio").running)
            click("page-bar")
            click("option-bar-top")
            click("toggle-showDate")
            compare(Profiles.draft.bar, "top")
            verify(!Profiles.draft.showDate)
            click("page-dock")
            click("option-dock-left")
            verify(control("dock").vertical)
            click("slider-dockSize")
            verify(Profiles.draft.dockSize !== Profiles.defaults.dockSize)
            click("page-windows")
            click("toggle-borders")
            verify(!Profiles.draft.borders)
            click("page-motion")
            click("toggle-reduceMotion")
            verify(Profiles.draft.reduceMotion)
            Session.powerSaver = false
            compare(F.Style.normal, 0)
            click("page-profiles")
            click("copy-profile")
            Session.powerSaver = true
            click("default-profile")
            verify(!Profiles.dirty)
            click("use-copy-0")
            compare(Profiles.draft.layout, "edge")
            click("remove-copy-0")
            compare(Profiles.copies.length, 0)
            click("discard-profile")
            verify(!Profiles.dirty)
        }

        function test_launcher_and_local_commands() {
            keySequence("Ctrl+Space")
            const field = control("launcher-search")
            verify(field.activeFocus)
            input("14+7")
            keyClick(Qt.Key_Return)
            compare(field.selectedText, "21")
            input("terminal")
            keyClick(Qt.Key_Return)
            compare(Session.activeId, "terminal")
            verify(control("command-input").activeFocus)
            input("help")
            keyClick(Qt.Key_Return)
            verify(Session.transcript.includes("korsi profile list"))
            input("not-a-command")
            keyClick(Qt.Key_Return)
            verify(Session.transcript.includes("Unknown preview command"))
            keyClick(Qt.Key_Up)
            compare(control("command-input").text, "not-a-command")
            keyClick(Qt.Key_Down)
            compare(control("command-input").text, "")
            input("exit")
            keyClick(Qt.Key_Return)
            compare(Session.activeId, "")
            compare(Session.transcript, "")
            click("bar-launcher")
            input("calendar")
            keyClick(Qt.Key_Return)
            compare(Session.panel, "calendar")
            click("next-month")
            click("prev-month")
            click("calendar-today")
            mouseClick(desktop, 2, 2)
            compare(Session.panel, "")
        }

        function test_launcher_pointer_and_keys() {
            keySequence("Ctrl+Space")
            input("wall")
            settle()
            const option = control("result-2")
            mouseMove(option, 30, 18)
            tryCompare(option, "active", true)
            input("p")
            settle()
            verify(control("result-0").active)
            keyClick(Qt.Key_Down)
            verify(control("result-1").active)
            keyClick(Qt.Key_Return)
            compare(Session.activeId, "files")
        }

        function test_files_image_viewer_and_guide() {
            click("dock-files")
            click("files-brand")
            verify(control("file-korsi").isMark)
            click("files-wallpapers")
            click("file-mist")
            compare(control("viewer").name, "Mist")
            keyClick(Qt.Key_Right)
            compare(control("viewer").name, "Dune")
            click("photo-variant")
            click("use-wallpaper")
            compare(Session.activeId, "studio")
            compare(Profiles.draft.wallpaper, "dune")
            compare(Profiles.draft.variant, "light")
            keySequence("Ctrl+Z")
            verify(!Profiles.dirty)
            click("dock-launcher")
            click("launch-welcome")
            click("welcome-guide")
            click("guide-keys")
            compare(Session.guidePage, "keys")
            click("guide-profiles")
            compare(Session.guidePage, "profiles")
        }

        function test_workspace_and_editor_focus() {
            click("dock-editor")
            input("alpha")
            compare(Session.note, "alpha")
            click("dock-terminal")
            click("dock-editor")
            input("beta")
            compare(Session.note, "alphabeta")
            click("workspace-2")
            compare(Session.activeId, "")
            click("dock-files")
            keySequence("Ctrl+Tab")
            click("overview-editor")
            compare(Session.workspace, 0)
            verify(control("editor-input-edit").activeFocus)
            keySequence("Ctrl+Tab")
            click("move-to-3")
            compare(Session.workspace, 2)
            compare(Session.tasks.editor.workspace, 2)
            keySequence("Ctrl+Shift+1")
            compare(Session.workspace, 0)
            compare(Session.tasks.editor.workspace, 0)
            keySequence("Ctrl+D")
            verify(Session.showingDesktop)
            keySequence("Ctrl+D")
            input("!")
            compare(Session.note, "alphabeta!")
            click("minimize-editor")
            compare(Session.activeId, "terminal")
            verify(control("command-input").activeFocus)
        }

        function test_notes_and_preview() {
            click("dock-studio")
            click("page-layout")
            click("layout-canvas")
            click("preview-desktop")
            verify(Session.previewing)
            click("widget-note-input-edit")
            input("memo")
            compare(Session.note, "memo")
            keyClick(Qt.Key_Escape)
            compare(Session.activeId, "studio")
            verify(!Session.previewing)
            click("bar-launcher")
            click("launch-editor")
            input("s")
            compare(control("widget-note-input-edit").text, "memos")
            verify(Profiles.dirty)
            verify(!JSON.stringify(Profiles.draft).includes("memos"))
        }

        function test_quick_settings() {
            keySequence("Ctrl+Shift+Q")
            click("quick-volume-button")
            compare(Session.volume, 0)
            click("quick-volume-button")
            compare(Session.volume, 64)
            click("quick-brightness-slider")
            verify(Session.brightness < 100)
            click("quick-dnd")
            click("quick-wifi")
            click("quick-bluetooth")
            verify(Session.dnd && !Session.wifi && Session.bluetooth)
            keySequence("Ctrl+Shift+S")
            compare(Session.activeId, "settings")
            verify(control("settings-dnd").value)
            click("settings-connections")
            verify(!control("settings-wifi").value)
            verify(control("settings-bluetooth").value)
            click("settings-wifi")
            verify(Session.wifi)
            click("settings-access")
            click("settings-contrast")
            verify(F.Style.contrast)
            click("settings-contrast")
            verify(!F.Style.contrast)
            click("settings-desktop")
            click("settings-open-layout")
            compare(Session.studioPage, "layout")
        }

        function test_moving_resizing_and_maximizing() {
            click("dock-studio")
            const frame = control("window-studio")
            const start = Qt.rect(frame.x, frame.y, frame.width, frame.height)
            mouseDrag(control("title-studio"), 280, 30, -70, -24)
            verify(frame.x < start.x && frame.y < start.y)
            mouseDrag(control("resize-studio"), 8, 8, -60, -50)
            verify(frame.width < start.width && frame.height < start.height)
            const w = frame.width
            click("maximize-studio")
            verify(Session.maximized && control("dock").tucked)
            compare(frame.width, desktop.fullArea.width)
            mouseMove(desktop, desktop.width / 2, desktop.height - 1)
            tryCompare(control("dock"), "tucked", false)
            click("maximize-studio")
            compare(frame.width, w)
            verify(!Session.maximized)
        }

        function test_dock_reveal_data() {
            const rows = []
            for (const bar of ["top", "bottom"]) {
                for (const dock of ["bottom", "left", "right"])
                    rows.push({tag: bar + "-bar-" + dock + "-dock", bar, dock})
            }
            return rows
        }

        function test_dock_reveal(row) {
            verify(Profiles.edit("bar", row.bar))
            verify(Profiles.edit("dock", row.dock))
            Session.maximize("studio")
            settle()
            const dock = control("dock")
            const frame = control("window-studio")
            verify(dock.tucked && !dock.enabled)
            compare(frame.width, desktop.fullArea.width)
            compare(frame.height, desktop.fullArea.height)
            const x = row.dock === "left" ? 1 : row.dock === "right" ? desktop.width - 1 : desktop.width / 2
            const y = dock.vertical ? desktop.height / 2 : desktop.height - 1
            mouseMove(desktop, x, y)
            tryCompare(dock, "tucked", false)
            verify(dock.enabled)
            const files = control("dock-files")
            mouseMove(files, files.width / 2, files.height / 2)
            tryCompare(files, "hovered", true)
            // Outlast the hide timer with the pointer on a real button.
            wait(360)
            verify(!dock.tucked)
            mouseMove(desktop, desktop.width / 2, desktop.height / 2)
            tryCompare(dock, "tucked", true)
            verify(Profiles.edit("autoHide", false))
            verify(!dock.tucked && dock.enabled)
            compare(frame.width, desktop.normalArea.width)
            compare(frame.height, desktop.normalArea.height)
            click("dock-files")
            compare(Session.activeId, "files")
        }

        function test_small_surface() {
            desktop.width = 720
            desktop.height = 500
            Session.customize()
            verify(Profiles.edit("barHeight", 56))
            verify(Profiles.edit("gap", 32))
            verify(Profiles.edit("dockSize", 60))
            for (const layout of Profiles.layouts) {
                Profiles.preset(layout.id)
                settle()
                const frame = control("window-studio")
                verify(frame.width > 0 && frame.height > 0)
                verify(frame.x + frame.width <= desktop.width && frame.y + frame.height <= desktop.height)
                for (const type of ["overview", "launcher", "quick", "notifications", "calendar", "session"]) {
                    Session.togglePanel(type)
                    settle()
                    const panel = control("panel-" + type)
                    verify(panel.width > 0 && panel.height > 0, type)
                    verify(panel.x >= 0 && panel.x + panel.width <= desktop.width, type)
                    verify(panel.y >= 0 && panel.y + panel.height <= desktop.height, type)
                    keyClick(Qt.Key_Escape)
                }
            }
            const pane = control("studio-pane")
            control("wall-prism").forceActiveFocus(Qt.TabFocusReason)
            tryVerify(() => pane.contentY > 0)
            keyClick(Qt.Key_Space)
            compare(Profiles.draft.wallpaper, "prism")
        }
    }
}
