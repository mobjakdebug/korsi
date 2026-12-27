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
            Profiles.previous = null
            Profiles.damaged = false
            Designs.copies = []
            Designs.previous = []
            Designs.connected = false
            Designs.browsing = false
            Designs.canBrowse = false
            Designs.damaged = false
            Designs.pending = ""
            Designs.canRestore = false
            Designs.error = ""
            Performance.available = false
            Performance.enabled = false
            Performance.failed = false
            Performance.baseline = null
            Performance.reset()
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
            Session.confirmFrom = "studio"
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

        function drag(name, dx, dy) {
            settle()
            const item = control(name)
            // The miniature is scaled, and the actual Studio window can move
            // when its dock or bar changes. Move the pointer in desktop space.
            const pt = item.mapToItem(desktop, item.width / 2, item.height / 2)
            mouseDrag(desktop, pt.x, pt.y, dx, dy)
            settle()
        }

        function test_interactive_preview_and_comparison() {
            click("dock-studio")
            const mini = control("mini-desktop")
            drag("move-bar", 0, 220)
            compare(Session.studioPage, "bar")
            compare(Profiles.draft.bar, "bottom")
            compare(Profiles.past.length, 1)
            click("undo")
            drag("move-dock", -219, -135)
            compare(Session.studioPage, "dock")
            compare(Profiles.draft.dock, "left")
            compare(Profiles.past.length, 1)
            click("preset-canvas")
            compare(Profiles.draft.layout, "canvas")
            click("compare-design")
            compare(mini.design.layout, "flow")
            verify(!mini.editable)
            compare(Profiles.draft.layout, "canvas")
            click("compare-design")
            verify(mini.editable)
            drag("move-clock", 89, 80)
            compare(Session.studioPage, "widgets")
            verify(Profiles.draft.clockX > 10 && Profiles.draft.clockY > 12)
            compare(Profiles.past.length, 3)
            drag("size-clock", 23, 14)
            verify(Profiles.draft.clockSize > 100)
            compare(Profiles.past.length, 4)
            click("undo")
            compare(Profiles.draft.clockSize, 100)
            drag("move-notes", -38, 95)
            verify(Profiles.draft.notesX < 100 && Profiles.draft.notesY > 0)
            drag("size-notes", -20, -10)
            verify(Profiles.draft.notesSize < 100)
            compare(Profiles.past.length, 5)
            click("compare-design")
            click("apply")
            verify(mini.editable && !Profiles.dirty)
            compare(mini.design.layout, "canvas")
            compare(Profiles.saved.notesSize, Profiles.draft.notesSize)
        }

        function test_bar_drag_keyboard_and_swipe() {
            click("dock-studio")
            click("page-bar")
            drag("module-launcher", 176, 0)
            compare(Profiles.draft.barOrder.split(",")[3], "launcher")
            const brand = control("bar-launcher")
            verify(brand.mapToItem(desktop, 0, 0).x > desktop.width / 2)
            verify(control("module-launcher").activeFocus)
            keyClick(Qt.Key_Left)
            settle()
            compare(Profiles.draft.barOrder.split(",")[2], "launcher")
            const center = brand.mapToItem(desktop, brand.width / 2, brand.height / 2)
            verify(Math.abs(center.x - desktop.width / 2) < 2)
            click("module-later")
            compare(Profiles.draft.barOrder.split(",")[3], "launcher")
            click("reset-page")
            compare(Profiles.draft.barOrder, Profiles.defaults.barOrder)
            mouseDrag(control("bar"), 440, 20, -120, 0)
            compare(Session.workspace, 0)
            click("page-shortcuts")
            click("toggle-barSwipe")
            mouseDrag(control("bar"), 440, 20, -120, 0)
            compare(Session.workspace, 1)
            mouseDrag(control("bar"), 440, 20, 120, 0)
            compare(Session.workspace, 0)
            verify(Session.activeId === "studio")
        }

        function test_shortcuts_accent_font_and_scale() {
            click("dock-studio")
            click("accent-rose")
            compare(F.Style.accent.toString(), "#ffadc8")
            click("theme-porcelain")
            compare(F.Style.accent.toString(), "#a11b52")
            click("theme-contrast")
            compare(F.Style.accent.toString(), "#ffe453")
            verify(!control("accent-amber").enabled)
            click("theme-tide")
            click("option-font-vazirmatn")
            compare(F.Style.font, F.Style.persian)
            control("scale-up").forceActiveFocus(Qt.TabFocusReason)
            keyClick(Qt.Key_Space)
            compare(Profiles.draft.uiScale, 105)
            compare(desktop.scale, 1.05)
            compare(Session.scaleFor(720, 500), 1)
            keySequence("Ctrl+Z")
            compare(desktop.scale, 1)
            click("page-shortcuts")
            click("option-launcherKey-k")
            click("option-studioKey-u")
            keySequence("Ctrl+S")
            click("apply")
            keySequence("Ctrl+U")
            compare(Session.activeId, "studio")
            keySequence("Ctrl+K")
            compare(Session.panel, "launcher")
            keyClick(Qt.Key_Escape)
            click("page-shortcuts")
            click("reset-page")
            compare(Session.launcherKey, "Space")
            compare(Session.studioKey, ",")
        }

        function test_named_designs_and_json() {
            click("dock-studio")
            click("theme-tide")
            click("page-profiles")
            click("copy-profile")
            const name = control("design-field")
            verify(name.activeFocus && Designs.dialogOpen)
            keyClick(Qt.Key_Escape)
            verify(!name.visible && !Designs.dialogOpen && !Session.panel)
            verify(control("copy-profile").activeFocus)
            click("copy-profile")
            name.text = "✦"
            click("confirm-design")
            verify(!!Designs.error && !Designs.copies.length)
            name.forceActiveFocus()
            name.selectAll()
            input("flow")
            keyClick(Qt.Key_Return)
            verify(!!Designs.error && !Designs.copies.length)
            keySequence("Ctrl+A")
            input("desk")
            keyClick(Qt.Key_Return)
            settle()
            compare(Designs.copies[0].name, "desk")
            verify(!Designs.dialogOpen)
            click("remove-copy-0")
            verify(control("cancel-confirmation").activeFocus)
            verify(control("cancel-confirmation").Accessible.description.includes("desk"))
            keyClick(Qt.Key_Space)
            verify(!Designs.dialogOpen && !Session.panel && Designs.copies.length === 1)
            verify(control("remove-copy-0").activeFocus)
            click("rename-copy-0")
            input("work")
            click("confirm-design")
            compare(Designs.copies[0].name, "work")
            click("export-design")
            const json = control("design-json").text
            compare(Profiles.parse(json).theme, "tide")
            click("cancel-design")
            click("discard-profile")
            click("replace-copy-0")
            verify(control("cancel-confirmation").activeFocus)
            keyClick(Qt.Key_Tab)
            verify(control("confirm-design").activeFocus)
            keyClick(Qt.Key_Space)
            compare(Designs.copies[0].data.theme, "eclipse")
            click("restore-library")
            verify(control("cancel-confirmation").activeFocus)
            click("confirm-design")
            compare(Designs.copies[0].data.theme, "tide")
            click("import-design")
            const inputArea = control("design-json")
            inputArea.text = '{"command":"not allowed"}'
            click("confirm-design")
            verify(!!Designs.error && !Profiles.dirty)
            inputArea.text = json
            click("confirm-design")
            verify(!Designs.dialogOpen && Profiles.dirty)
            compare(Profiles.draft.theme, "tide")
            keySequence("Ctrl+Z")
            verify(!Profiles.dirty)
        }

        function test_library_conflict() {
            Designs.connected = true
            Designs.load({revision: "before", copies: [{name: "Day", data: Profiles.defaults}]})
            click("dock-studio")
            click("theme-tide")
            click("page-profiles")
            click("remove-copy-0")
            click("confirm-design")
            verify(Profiles.busy && Designs.dialogOpen)
            Designs.finish(true, {conflict: {revision: "newer", copies: [{name: "Night", data: Profiles.defaults}]}})
            settle()
            verify(!Profiles.busy && !Designs.dialogOpen && !!Designs.error)
            compare(control("use-copy-0").text, "Night")
            compare(Designs.revision, "newer")
            compare(Profiles.draft.theme, "tide")
            verify(Profiles.dirty)
        }

        function test_compact_json_keyboard() {
            desktop.width = 720
            desktop.height = 500
            Profiles.edit("gap", 32)
            Profiles.edit("barHeight", 56)
            Profiles.edit("dockSize", 60)
            Session.customize("profiles")
            settle()
            const pane = control("studio-pane")
            const inView = item => item.mapToItem(pane, 0, 0).y >= 0
                && item.mapToItem(pane, 0, item.height).y <= pane.height
            click("import-design")
            const editor = control("design-json")
            const preview = control("confirm-design")
            verify(editor.activeFocus)
            tryVerify(() => inView(editor) && inView(preview))
            keyClick(Qt.Key_Tab)
            verify(preview.activeFocus)
            compare(editor.text, "")
            keyClick(Qt.Key_Space)
            settle()
            verify(!!Designs.error && inView(preview))
            keyClick(Qt.Key_Backtab, Qt.ShiftModifier)
            verify(editor.activeFocus)
            editor.text = JSON.stringify(Profiles.defaults, null, 2)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Space)
            verify(!Designs.dialogOpen && !Profiles.dirty)
            settle()
            click("export-design")
            verify(control("design-json").activeFocus)
            tryVerify(() => inView(control("cancel-design")))
            keyClick(Qt.Key_Tab)
            verify(control("confirm-design").activeFocus)
            keyClick(Qt.Key_Escape)
            verify(!Designs.dialogOpen)
        }

        function test_review_and_recovery() {
            click("dock-studio")
            click("theme-tide")
            click("wall-depth")
            click("review-changes")
            compare(Session.studioPage, "history")
            click("history-step-0")
            verify(!Profiles.dirty && Profiles.future.length === 2)
            click("history-step-1")
            compare(Profiles.draft.theme, "tide")
            compare(Profiles.draft.wallpaper, "fold")
            click("history-revert")
            verify(!Profiles.dirty && !Profiles.future.length)
            click("undo")
            Profiles.persistent = true
            click("apply")
            verify(Profiles.saving)
            Profiles.complete(false)
            verify(!Profiles.dirty && !!Profiles.problem)
            click("redo")
            compare(Profiles.draft.theme, "tide")
            verify(!Profiles.problem)
        }

        function test_performance_panel() {
            Performance.available = true
            Session.powerSaver = false
            click("dock-studio")
            tryCompare(control("window-studio"), "opacity", 1)
            click("page-performance")
            verify(!Performance.active)
            click("measure-frames")
            tryVerify(() => Performance.frameInterval > 0, 4000)
            const measured = Performance.frameInterval
            click("measure-shell")
            verify(Performance.active)
            for (let i = 0; i < 6; ++i) Performance.record({pssKiB: (20 + i) * 1024, cpu: i})
            click("remember-performance")
            compare(Performance.baseline.cpu, 3)
            compare(Performance.baseline.frameInterval, measured)
            for (let i = 0; i < 5; ++i) Performance.record({pssKiB: 23 * 1024 + 42, cpu: 2.99})
            compare(control("difference-cpu").text, "0.0 pp")
            compare(control("difference-memory").text, "0.0 MiB")
            click("remember-performance")
            for (let i = 0; i < 5; ++i) Performance.record({pssKiB: 23 * 1024 + 56, cpu: 2.94})
            compare(control("difference-cpu").text, "-0.1 pp")
            compare(control("difference-memory").text, "+0.1 MiB")
            click("page-appearance")
            click("theme-tide")
            verify(Performance.active && !Performance.ready)
            click("page-performance")
            control("reduce-effects").forceActiveFocus(Qt.TabFocusReason)
            keyClick(Qt.Key_Space)
            verify(!Profiles.draft.shadows && Profiles.draft.reduceMotion && Profiles.draft.opacity === 100)
            verify(!control("measure-frames").enabled)
            click("undo")
            verify(Profiles.draft.shadows && !Profiles.draft.reduceMotion && Profiles.draft.opacity === 94)
            click("preview-desktop")
            verify(!Performance.active)
            keyClick(Qt.Key_Escape)
            tryCompare(Performance, "active", true)
            click("apply")
            click("apply")
            tryVerify(() => !Performance.enabled && !Performance.baseline)
        }

        function test_compact_preview() {
            desktop.width = 720
            desktop.height = 500
            click("dock-studio")
            click("show-stage")
            verify(control("studio-preview").compact)
            click("move-bar")
            compare(Session.studioPage, "bar")
            compare(control("hide-stage").text, "Bar")
            click("hide-stage")
            click("option-bar-bottom")
            compare(Profiles.draft.bar, "bottom")
            control("page-performance").forceActiveFocus(Qt.TabFocusReason)
            keyClick(Qt.Key_Space)
            compare(Session.studioPage, "performance")
            verify(control("studio-nav").contentY > 0)
            verify(!findChild(desktop, "mini-desktop"))
        }

        function test_page_defaults_follow_layout() {
            click("dock-studio")
            click("preset-canvas")
            click("page-widgets")
            click("toggle-clock")
            verify(!Profiles.draft.clock)
            click("reset-page")
            verify(Profiles.draft.clock && Profiles.draft.notes)
            click("preset-edge")
            click("page-dock")
            click("option-dock-left")
            compare(Profiles.draft.dock, "left")
            click("reset-page")
            compare(Profiles.draft.dock, "off")
            click("page-bar")
            click("option-bar-top")
            click("reset-page")
            compare(Profiles.draft.bar, "bottom")
            click("undo")
            compare(Profiles.draft.bar, "top")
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
            verify(control("notifications-dnd").activeFocus)
            keyClick(Qt.Key_Backtab, Qt.ShiftModifier)
            verify(control("clear-alerts").activeFocus)
            keyClick(Qt.Key_Space)
            compare(Session.notifications.length, 0)
            verify(control("notifications-dnd").activeFocus)
        }

        function test_studio_by_keyboard_data() {
            return [{tag: "wide", width: 1440, height: 900}, {tag: "compact", width: 720, height: 500}]
        }

        function test_studio_by_keyboard(data) {
            desktop.width = data.width
            desktop.height = data.height
            keySequence("Ctrl+,")
            settle()
            verify(control("page-appearance").activeFocus)
            keyClick(Qt.Key_Up)
            verify(control("page-performance").activeFocus)
            keyClick(Qt.Key_Down)
            verify(control("page-appearance").activeFocus)
            keyClick(Qt.Key_Right)
            verify(control("theme-eclipse").activeFocus)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Space)
            compare(Profiles.draft.theme, "porcelain")
            keyClick(Qt.Key_F6)
            keyClick(Qt.Key_End)
            keyClick(Qt.Key_Up)
            keyClick(Qt.Key_Up)
            settle()
            const tab = control("page-profiles"), nav = control("studio-nav")
            verify(tab.activeFocus && tab.Accessible.selected)
            compare(tab.Accessible.role, Accessible.PageTab)
            verify(tab.mapToItem(nav, 0, tab.height).y <= nav.height)
            keyClick(Qt.Key_F6)
            verify(control("copy-profile").activeFocus)
            keyClick(Qt.Key_Space)
            keyClick(Qt.Key_F6)
            verify(control("design-field").activeFocus && Designs.dialogOpen)
            keyClick(Qt.Key_Escape)
            verify(control("copy-profile").activeFocus)
            keyClick(Qt.Key_F6)
            keyClick(Qt.Key_Home)
            verify(control("page-appearance").activeFocus)
            verify(control("page-appearance").mapToItem(nav, 0, 0).y >= 0)
            keySequence("Ctrl+Z")
            verify(!Profiles.dirty)
        }

        function test_confirmation_and_tab_order() {
            keySequence("Ctrl+,")
            click("theme-tide")
            click("close-studio")
            compare(Session.panel, "confirm")
            for (const name of ["theme-eclipse", "apply", "dock-launcher", "bar-session"])
                verify(!control(name).enabled, "Control behind confirmation: " + name)
            control("theme-eclipse").accessibleToggleAction()
            compare(Profiles.draft.theme, "tide")
            verify(control("keep-editing").activeFocus)
            verify(control("keep-editing").Accessible.description.includes("preview session"))
            for (const name of ["discard", "confirm-apply", "keep-editing"]) {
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
            verify(control("theme-eclipse").enabled && control("bar-session").enabled)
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

        SignalSpy { id: exits; target: Session; signalName: "exitRequested" }

        function test_exit_preview() {
            exits.clear()
            verify(Session.acceptClose())
            Session.customize("windows")
            const gap = control("slider-gap")
            const original = gap.value
            gap.value += 2
            verify(Profiles.dirty)
            verify(!Session.acceptClose())
            compare(Session.panel, "session")
            verify(control("cancel-exit").activeFocus)
            verify(!Session.acceptClose())
            gap.value += 4
            compare(gap.value, original + 2)
            compare(Profiles.draft.gap, original + 2)
            click("review-design")
            compare(Session.panel, "")
            compare(Session.studioPage, "windows")
            verify(gap.enabled)
            Profiles.persistent = true
            Profiles.apply()
            verify(!Session.acceptClose())
            verify(!control("quit").enabled)
            Session.exitPreview()
            compare(exits.count, 0)
            Profiles.complete(false)
            verify(control("quit").enabled)
            keyClick(Qt.Key_Escape)
            verify(!Session.acceptClose(), "Keep a failed save available in Redo")
            click("review-design")
            Profiles.redo()
            Profiles.apply()
            Profiles.complete(true)
            verify(Session.acceptClose(), "A saved design alone needs no warning")
            Session.note = "remember"
            verify(!Session.acceptClose())
            keyClick(Qt.Key_Space)
            compare(Session.panel, "")
            compare(Session.note, "remember")
            Session.note = ""
            verify(Designs.edit("copy", "Temporary"))
            verify(!Session.acceptClose())
            keyClick(Qt.Key_Tab)
            verify(control("quit").activeFocus)
            keyClick(Qt.Key_Space)
            compare(exits.count, 1)
        }

        function test_resume_profile_editor() {
            Session.customize("profiles")
            click("copy-profile")
            const name = control("design-field")
            input("desk")
            name.cursorPosition = 2
            keySequence("Ctrl+Space")
            verify(control("launcher-search").activeFocus)
            keyClick(Qt.Key_Escape)
            tryVerify(() => name.activeFocus)
            compare(name.cursorPosition, 2)
            keySequence("Ctrl+2")
            keySequence("Ctrl+1")
            tryVerify(() => name.activeFocus)
            keySequence("Ctrl+Shift+S")
            compare(Session.activeId, "settings")
            keySequence("Ctrl+,")
            compare(Session.studioPage, "profiles")
            tryVerify(() => name.activeFocus)
            input("x")
            compare(name.text, "dexsk")
            keyClick(Qt.Key_Escape)
            verify(control("copy-profile").activeFocus)
            click("import-design")
            const json = control("design-json")
            input("json")
            keySequence("Ctrl+D")
            keySequence("Ctrl+D")
            tryVerify(() => json.activeFocus)
            compare(json.text, "json")
            keyClick(Qt.Key_Escape)
            verify(control("import-design").activeFocus)
        }

        function test_exit_with_background_form() {
            Session.customize("profiles")
            click("import-design")
            const json = control("design-json")
            input("partly edited")
            json.cursorPosition = 6
            keySequence("Ctrl+2")
            verify(!json.visible && !Designs.dialogOpen)
            verify(!Session.acceptClose(), "Closing would lose text on the other workspace")
            verify(control("cancel-exit").activeFocus)
            keyClick(Qt.Key_Escape)
            compare(Session.workspace, 1)
            verify(!Session.acceptClose())
            click("review-design")
            compare(Session.workspace, 0)
            tryVerify(() => json.activeFocus)
            compare(json.text, "partly edited")
            compare(json.cursorPosition, 6)
            keyClick(Qt.Key_Escape)
            verify(Session.acceptClose())
            click("copy-profile")
            const name = control("design-field")
            input("my desk")
            name.cursorPosition = 2
            for (const hide of ["Ctrl+Space", "Ctrl+Shift+S", "Ctrl+D", "minimize"]) {
                if (hide === "minimize") click("minimize-studio")
                else keySequence(hide)
                verify(!Designs.dialogOpen && Designs.formOpen, hide)
                verify(!Session.acceptClose(), hide)
                verify(control("cancel-exit").activeFocus)
                click("review-design")
                tryVerify(() => name.activeFocus)
                compare(name.text, "my desk")
                compare(name.cursorPosition, 2)
            }
            click("page-layout")
            verify(!Designs.dialogOpen)
            verify(Session.acceptClose(), "Leaving the form must clear the close warning")
            click("page-profiles")
            click("import-design")
            input("unfinished")
            keySequence("Ctrl+2")
            verify(!Session.acceptClose())
            exits.clear()
            click("quit")
            compare(exits.count, 1)
        }

        function test_background_profile_response() {
            Designs.connected = true
            Designs.canBrowse = true
            Session.customize("profiles")
            click("import-design")
            const field = control("design-field")
            field.text = "/tmp/typed.json"
            click("browse-design")
            verify(Designs.browsing)
            verify(control("cancel-design").enabled)
            verify(!control("page-appearance").enabled)
            Session.customize("layout")
            compare(Session.studioPage, "profiles")
            keySequence("Ctrl+Space")
            const search = control("launcher-search")
            input("te")
            Designs.picked({path: "/tmp/chosen.json"})
            verify(search.activeFocus, "A chooser reply must not take over a search")
            input("rm")
            compare(search.text, "term")
            keyClick(Qt.Key_Escape)
            tryVerify(() => field.activeFocus)
            compare(field.text, "/tmp/chosen.json")
            keyClick(Qt.Key_Return)
            compare(Designs.pending, "import")
            verify(!control("page-layout").enabled)
            keySequence("Ctrl+Space")
            Designs.finish(true, Object.assign({}, Profiles.draft, {theme: "tide"}))
            verify(control("launcher-search").activeFocus, "An import must not take over a search")
            keyClick(Qt.Key_Escape)
            verify(Profiles.dirty)
            verify(control("page-layout").enabled)
            Profiles.persistent = true
            keySequence("Ctrl+S")
            verify(Profiles.saving)
            keySequence("Ctrl+Space")
            Profiles.complete(true)
            verify(control("launcher-search").activeFocus, "A save must not dismiss the launcher")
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
            control("toggle-showDate").forceActiveFocus(Qt.TabFocusReason)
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
            click("confirm-design")
            Session.powerSaver = true
            click("default-profile")
            verify(!Profiles.dirty)
            click("use-copy-0")
            compare(Profiles.draft.layout, "edge")
            click("remove-copy-0")
            click("confirm-design")
            compare(Designs.copies.length, 0)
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
            verify(control("quick-dnd").activeFocus)
            keyClick(Qt.Key_Space)
            verify(Session.dnd)
            click("quick-volume-button")
            compare(Session.volume, 0)
            click("quick-volume-button")
            compare(Session.volume, 64)
            click("quick-brightness-slider")
            verify(Session.brightness < 100)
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

        function test_settings_page_navigation() {
            desktop.width = 720
            desktop.height = 500
            keySequence("Ctrl+Shift+S")
            verify(control("settings-system").activeFocus)
            keyClick(Qt.Key_End)
            verify(control("settings-about").activeFocus)
            keyClick(Qt.Key_Up)
            verify(control("settings-access").activeFocus)
            keyClick(Qt.Key_Right)
            verify(control("settings-contrast").activeFocus)
            keyClick(Qt.Key_Space)
            verify(F.Style.contrast && Profiles.dirty)
            keyClick(Qt.Key_Tab)
            verify(control("settings-motion").activeFocus)
            click("settings-scale-up")
            compare(Session.profile.uiScale, 105)
            keySequence("Ctrl+Z")
            compare(Session.profile.uiScale, 100)
            keySequence("Ctrl+Shift+Z")
            compare(Session.profile.uiScale, 105)
            keyClick(Qt.Key_F6)
            verify(control("settings-access").activeFocus)
            keyClick(Qt.Key_Home)
            keyClick(Qt.Key_Right)
            verify(control("settings-volume-button").activeFocus)
            keyClick(Qt.Key_Space)
            compare(Session.volume, 0)
            keyClick(Qt.Key_F6)
            keyClick(Qt.Key_Down)
            keyClick(Qt.Key_Right)
            verify(control("settings-open-appearance").activeFocus)
            keyClick(Qt.Key_Space)
            verify(control("page-appearance").activeFocus)
            keySequence("Ctrl+Z")
            compare(Session.profile.uiScale, 100)
            keySequence("Ctrl+Z")
            verify(!F.Style.contrast && !Profiles.dirty)
            compare(Session.volume, 0)
        }

        function test_settings_search_and_apply() {
            for (const [query, page] of [["reduce motion", "access"], ["network", "connections"], ["sound", "system"], ["high contrast", "access"]]) {
                keySequence("Ctrl+Space")
                input(query)
                keyClick(Qt.Key_Return)
                compare(Session.activeId, "settings")
                verify(control("settings-" + page).activeFocus, query)
            }
            keyClick(Qt.Key_Right)
            keyClick(Qt.Key_Space)
            keySequence("Ctrl+S")
            verify(!Profiles.dirty && F.Style.contrast)
            compare(Profiles.saved.theme, "contrast")
            keyClick(Qt.Key_Escape)
            keySequence("Ctrl+Shift+S")
            verify(control("settings-access").activeFocus)
        }

        function test_settings_confirmation_and_conflict() {
            Session.customize("layout")
            Session.settings("access")
            click("settings-contrast")
            click("close-settings")
            compare(Session.panel, "confirm")
            verify(control("keep-editing").activeFocus)
            const motion = control("settings-motion")
            verify(!motion.enabled)
            motion.accessibleToggleAction()
            verify(!Profiles.draft.reduceMotion)
            keyClick(Qt.Key_Space)
            verify(control("settings-access").activeFocus && Profiles.dirty)
            keySequence("Ctrl+W")
            click("discard")
            verify(!Session.tasks.settings && !Profiles.dirty && !Session.panel)
            verify(control("page-layout").activeFocus)

            Profiles.persistent = true
            Session.settings()
            click("settings-motion")
            keyClick(Qt.Key_Escape)
            click("confirm-apply")
            verify(Profiles.saving && !control("discard").enabled)
            keyClick(Qt.Key_Escape)
            compare(Session.panel, "confirm")
            const newer = Object.assign({}, Profiles.saved, {theme: "tide"})
            Profiles.complete(false, {conflict: newer})
            verify(control("settings-access").activeFocus && !Profiles.dirty)
            verify(control("settings-warning").text.includes("newer design"))
            compare(Profiles.draft.theme, "tide")
            keySequence("Ctrl+Shift+Z")
            verify(Profiles.dirty && Profiles.draft.reduceMotion && !Profiles.problem)
            keyClick(Qt.Key_Escape)
            click("confirm-apply")
            Profiles.complete(true)
            verify(!Session.tasks.settings && Profiles.saved.reduceMotion && !Session.panel)
            verify(control("page-layout").activeFocus && !Profiles.dirty)
        }

        function test_settings_link_preserves_open_form() {
            Session.customize("profiles")
            click("copy-profile")
            const name = control("design-field")
            input("desk")
            name.cursorPosition = 2
            Session.settings("desktop")
            click("settings-open-layout")
            verify(name.activeFocus && Designs.dialogOpen)
            keySequence("Ctrl+W")
            verify(name.activeFocus && Designs.dialogOpen)
            compare(name.text, "desk")
            compare(name.cursorPosition, 2)
            keyClick(Qt.Key_Escape)
            Session.settings()
            click("settings-open-layout")
            verify(control("page-layout").activeFocus && !Designs.formOpen)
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
