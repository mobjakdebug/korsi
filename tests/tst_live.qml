import QtQuick
import QtTest
import "../forma" as F
import "../session"
import "../shell/models"

Item {
    id: host
    width: 1280; height: 800
    LiveBar { id: bar; output: "One" }
    LiveDock { id: dock; output: "One"; width: host.width; height: 128; anchors.bottom: parent.bottom }
    Loader { id: panel; anchors.fill: parent; active: !!Live.panel; focus: active; sourceComponent: PanelScene {} }

    TestCase {
        id: test
        name: "Live"
        when: windowShown
        readonly property var applications: [
            {id: "org.example.Editor", name: "Editor", class: "edit", generic: "Text editor", icon: "", keywords: "notes"},
            {id: "foot", name: "Foot", class: "", generic: "Terminal", icon: "", keywords: "console"}
        ]
        readonly property var spaces: [
            {id: "18446744073709551615", index: 1, name: "Main", output: "One", active: true, focused: true},
            {id: "2", index: 2, name: "Extra", output: "One", active: false, focused: false},
            {id: "3", index: 1, name: "Second", output: "Two", active: true, focused: false}
        ]
        SignalSpy { id: request; target: Live; signalName: "command" }
        SignalSpy { id: pin; target: Live; signalName: "changePin" }
        SignalSpy { id: read; target: Live; signalName: "readDocuments" }
        SignalSpy { id: lock; target: Live; signalName: "requestLock" }
        SignalSpy { id: restart; target: Live; signalName: "restartRequested" }
        SignalSpy { id: preview; target: Displays; signalName: "preview" }
        SignalSpy { id: answer; target: Displays; signalName: "answer" }
        SignalSpy { id: browse; target: Designs; signalName: "browseRequested" }
        SignalSpy { id: cancel; target: Designs; signalName: "cancelBrowse" }
        SignalSpy { id: transfer; target: Designs; signalName: "requested" }
        readonly property var monitors: [
            {name: "One", x: -1280, y: 80, width: 1280, height: 800, scale: 1, refresh: 60000},
            {name: "Two", x: 0, y: -200, width: 1920, height: 1080, scale: 1.5, refresh: 144000}
        ]

        function init() {
            failOnWarning(/.*/)
            Profiles.saving = false
            Profiles.persistent = false
            verify(Profiles.load(Profiles.defaults))
            F.Style.reduceMotion = true
            Live.status = ""
            Live.panel = ""
            Live.devices = null
            Live.devicesRequested = false
            Session.settingsPage = "system"
            Live.hostAvailable = false
            Live.lockError = ""
            Live.screenNames = []
            Live.pinning = false
            Live.applications = applications
            Live.pins = ["foot", "uninstalled"]
            Live.update({workspaces: spaces, windows: [], keyboard: {names: ["English", "Persian"], current_idx: 0}})
            Alerts.quiet = false
            Alerts.clear()
            request.clear()
            pin.clear()
            read.clear()
            lock.clear()
            restart.clear()
            preview.clear()
            answer.clear()
            browse.clear()
            cancel.clear()
            transfer.clear()
        }

        function cleanup() {
            Live.panel = ""
            Live.tray = null
            Live.devices = null
            Live.sleeping = false
            Live.hostLocked = false
            Live.lockFailed()
            Displays.finish("")
            Designs.browsing = false
            Designs.canBrowse = false
            Designs.connected = false
            Designs.pending = ""
            Session.studioPage = "appearance"
            Live.disconnect()
            Alerts.clear()
            host.width = 1280
            host.height = 800
        }

        function window(id, app, focused = false) {
            return {id, app, focused, title: "Title " + id, floating: false, workspace: spaces[0].id}
        }

        function control(name) {
            const item = findChild(host, name)
            verify(!!item, name)
            return item
        }

        function notice(id, app = "Files", timeout = 0, temporary = false) {
            return {id, appName: app, summary: "Title " + id, body: "<b>plain text</b>",
                urgency: 1, expireTimeout: timeout, transient: temporary, actions: [],
                expire: () => Alerts.closed(id, true), dismiss: () => Alerts.closed(id, false)}
        }

        function test_compositor_authority() {
            compare(Live.focusedOutput, "One")
            compare(bar.visibleSpaces.length, 2)
            compare(Live.spaces("Two").length, 1)
            Live.switchTo(spaces[0])
            compare(request.signalArguments[0][0], ["niri", "workspace", "18446744073709551615"])
            Live.switchTo({id: "stale"})
            compare(request.count, 1)
            Live.update({keyboard: {names: ["English", "Persian"], current_idx: 1}})
            compare(Live.language, "Persian")
            Live.update({windows: [window("1", "foot", true)]})
            verify(dock.covered)
            verify(Live.focused !== null)
            Live.disconnect()
            verify(!Live.connected && !Live.focused && !dock.covered)
            compare(Live.language, "")
            compare(bar.visibleSpaces.length, 0)
        }

        function test_group_and_cycle() {
            compare(Live.dock.length, 1)
            Live.activate(Live.dock[0])
            compare(request.signalArguments[0][0], ["apps", "launch", "foot"])
            Live.update({windows: [window("1", "FOOT.desktop"), window("2", "edit", true),
                window("9007199254740993", "Editor"), window("4", "other"), window("5", "other"),
                window("6", ""), window("7", "")]})
            compare(Live.dock.length, 5)
            compare(Live.dock[0].windows.length, 1)
            compare(Live.dock[1].windows.length, 2)
            compare(Live.dock[2].windows.length, 2)
            Live.activate(Live.dock[1])
            compare(request.signalArguments[1][0], ["niri", "focus", "9007199254740993"])
            compare(Live.focused.id, "2")
            Live.activate(Live.dock[3])
            compare(request.signalArguments[2][0], ["niri", "focus", "6"])
        }

        function test_session_actions_and_drafts() {
            Live.toggle("session")
            verify(waitForPolish(host.Window.window))
            verify(control("session-displays").activeFocus)
            verify(!control("session-lock").enabled)
            Live.lock()
            compare(lock.count, 0)
            keyClick(Qt.Key_Tab)
            verify(control("session-restart").activeFocus)
            keyClick(Qt.Key_Space)
            verify(control("session-cancel").activeFocus)
            verify(control("session-cancel").Accessible.description.includes("temporary designs will be lost"))
            compare(control("session-confirm").Accessible.description, control("session-cancel").Accessible.description)
            compare(restart.count, 0)
            control("session-cancel").click()
            control("session-restart").click()
            control("session-confirm").click()
            compare(restart.count, 1)
            control("session-cancel").click()
            control("session-confirm").click()
            compare(request.signalArguments[0][0], ["niri", "quit"])
            verify(Profiles.preset("canvas"))
            verify(!control("session-confirm").enabled)
            control("session-restart").click()
            compare(Live.panel, "studio")
            verify(Profiles.dirty)
        }

        function test_background_controls_during_confirmation() {
            const overview = control("live-overview"), launcher = control("live-dock-launcher")
            function blocked() {
                verify(!overview.enabled && !launcher.enabled)
                const panelBefore = Live.panel
                overview.click()
                launcher.accessibleToggleAction()
                compare(request.count, 0)
                compare(Live.panel, panelBefore)
            }
            verify(overview.enabled && launcher.enabled)
            Live.toggle("session", "Two")
            control("session-restart").click()
            blocked()
            Live.dismiss()
            Live.toggle("displays")
            Displays.update(monitors)
            Displays.start(125)
            blocked()
            Displays.started()
            blocked()
            Displays.decide(false)
            Displays.finish("restored")
            Live.dismiss()
            Live.toggle("studio")
            Profiles.preset("canvas")
            Live.dismiss()
            compare(Live.panel, "confirm")
            blocked()
            control("discard").click()
            Live.sleeping = true
            blocked()
            Live.sleeping = false
            verify(overview.enabled && launcher.enabled)
            overview.click()
            compare(request.count, 1)
        }

        function test_host_lock_and_resume() {
            Live.devicesRequested = true
            Live.toggle("session")
            verify(!control("session-lock").enabled)
            Live.hostAvailable = true
            control("session-lock").click()
            Live.lock()
            compare(lock.count, 1)
            verify(Live.requestingLock && !Live.asleep)
            verify(!control("session-confirm").enabled)
            Live.lockFailed()
            verify(!!Live.lockError && !Live.requestingLock)
            control("session-lock").click()
            Live.hostLocked = true
            compare(lock.count, 2)
            verify(!Live.requestingLock && Live.asleep && !Live.lockError)
            compare(Live.panel, "")
            Live.toggle("launcher")
            compare(Live.panel, "")
            Alerts.post(notice(1))
            verify(!Alerts.popup)
            compare(Alerts.unread, 1)
            Live.sleeping = true
            Live.hostLocked = false
            verify(Live.asleep)
            Session.now = new Date(0)
            Live.sleeping = false
            verify(!Live.asleep && Date.now() - Session.now.getTime() < 5000)
            verify(!Alerts.popup)
            Live.toggle("studio")
            verify(Profiles.preset("edge"))
            const tile = control("theme-tide")
            tile.forceActiveFocus(Qt.TabFocusReason)
            Live.sleeping = true
            verify(!tile.enabled)
            tile.accessibleToggleAction()
            keySequence("Ctrl+Z")
            keySequence("Ctrl+W")
            compare(Live.panel, "studio")
            compare(Profiles.draft.theme, "eclipse")
            Live.sleeping = false
            compare(Live.panel, "studio")
            verify(Profiles.dirty && tile.enabled && tile.activeFocus)
            Live.dismiss()
            const discard = control("discard")
            Live.hostLocked = true
            discard.click()
            compare(Live.panel, "confirm")
            verify(Profiles.dirty && !discard.enabled)
            Live.hostLocked = false
            verify(control("keep-editing").activeFocus && discard.enabled)
        }

        function test_session_focus_while_waiting_for_lock() {
            Live.devicesRequested = true
            Live.hostAvailable = true
            Live.toggle("session")
            const target = control("session-lock"), cancel = control("session-cancel")
            keyClick(Qt.Key_Tab)
            verify(target.activeFocus)
            keyClick(Qt.Key_Space)
            verify(Live.requestingLock && !target.enabled)
            cancel.forceActiveFocus(Qt.TabFocusReason)
            Live.lockFailed()
            verify(cancel.activeFocus, "A late lock failure must not move the keyboard back to Lock")
            target.forceActiveFocus(Qt.TabFocusReason)
            Live.hostAvailable = false
            tryVerify(() => control("session-displays").activeFocus)
            Live.hostAvailable = true
            verify(control("session-displays").activeFocus)
            control("session-confirm").forceActiveFocus(Qt.TabFocusReason)
            Live.disconnect()
            tryVerify(() => cancel.activeFocus)
        }

        function test_hotplug_without_focus_theft() {
            Live.screenNames = ["One", "Two"]
            Live.toggle("launcher", "Two")
            const field = control("live-search")
            field.text = "ویرایش"
            Live.screenNames = ["One"]
            compare(Live.output, "One")
            Live.screenNames = ["One", "Two"]
            compare(Live.output, "One")
            compare(field.text, "ویرایش")
            Live.dismiss()
            Live.toggle("launcher")
            compare(control("live-search").text, "")
            Live.dismiss()
            Live.toggle("displays", "gone")
            Displays.update(monitors)
            compare(Displays.selected.name, "One")
            verify(waitForPolish(host.Window.window))
            const left = control("display-0"), right = control("display-1")
            verify(left.x + left.width < right.x && left.y > right.y)
            verify(left.activeFocus)
            keyClick(Qt.Key_Right)
            compare(Displays.selected.name, "Two")
            compare(right.Accessible.checked, true)
            verify(right.activeFocus)
            keyClick(Qt.Key_Space)
            compare(Displays.selected.name, "Two")
            keyClick(Qt.Key_Left)
            verify(left.activeFocus && left.Accessible.checked)
            keyClick(Qt.Key_Left)
            verify(right.activeFocus && right.Accessible.checked)
            verify(!control("move-to-display").enabled)
            const id = "9007199254740993"
            Live.update({workspaces: [Object.assign({}, spaces[0], {activeWindow: id})], windows: [window(id, "edit")]})
            control("focus-display").click()
            control("move-to-display").click()
            compare(request.signalArguments[0][0], ["niri", "monitor", "Two"])
            compare(request.signalArguments[1][0], ["niri", "move-to-monitor", id, "Two"])
            Displays.update([monitors[0]])
            compare(Displays.selected.name, "One")
            tryVerify(() => control("display-0").activeFocus)
            Displays.update(null)
            verify(!Displays.selected && !!Displays.error)
            tryVerify(() => control("display-refresh").activeFocus)
            compare(control("display-refresh").Accessible.description, Displays.error)
            Displays.update(monitors)
            wait(20)
            verify(control("display-refresh").activeFocus)
            verify(Live.interactive)
            keyClick(Qt.Key_Escape, Qt.ShiftModifier)
            compare(Live.panel, "displays")
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "")
        }

        function test_display_confirmation_and_interruption() {
            host.width = 720; host.height = 500
            Live.screenNames = ["One", "Two"]
            Live.toggle("displays")
            Displays.update(monitors)
            verify(!Displays.fits(Displays.selected, 175))
            Displays.start(175)
            Displays.start(100)
            compare(preview.count, 0)
            control("display-scale-125").click()
            compare(Array.from(preview.signalArguments[0]), ["One", "1", "125"])
            Displays.start(150)
            Displays.decide(true)
            compare(preview.count, 1)
            compare(answer.count, 0)
            Displays.started()
            compare(Displays.seconds, 15)
            tryVerify(() => control("display-revert").activeFocus)
            compare(control("display-revert").Accessible.description, "Restore 100% on One.")
            keyClick(Qt.Key_Tab)
            verify(control("display-keep").activeFocus)
            compare(control("display-keep").Accessible.description, "Keep 125% on One until this session ends.")
            keyClick(Qt.Key_Space)
            compare(answer.signalArguments[0][0], true)
            Live.dismiss()
            compare(answer.count, 1)
            Displays.finish("kept")
            verify(!Profiles.dirty)
            tryVerify(() => control("display-0").activeFocus)
            for (const reason of ["escape", "removed", "unreadable", "sleep", "disconnect"]) {
                Live.screenNames = ["One", "Two"]
                Live.panel = "displays"
                Displays.update(monitors)
                Displays.selection = "One"
                Displays.start(125)
                Displays.started()
                if (reason === "escape") keyClick(Qt.Key_Escape)
                else if (reason === "removed") Live.screenNames = ["Two"]
                else if (reason === "unreadable") Displays.update(null)
                else if (reason === "sleep") { Live.sleeping = true; Live.sleeping = false }
                else Live.disconnect()
                verify(Displays.deciding, reason)
                compare(answer.signalArguments[answer.count - 1][0], false)
                Displays.finish("restored")
            }
            compare(answer.count, 6)
            verify(!Displays.trial && !Profiles.dirty)
        }

        function test_pin_limit_and_overflow() {
            Live.pin(applications[1])
            Live.pin(applications[0])
            compare(pin.count, 1)
            compare(Array.from(pin.signalArguments[0]), ["foot", false])
            Live.pinning = false
            Live.applications = Array.from({length: 13}, (_, i) => ({id: "app" + i, name: "App " + i, icon: ""}))
            Live.pins = Live.applications.slice(0, 12).map(a => a.id)
            Live.pin(Live.applications[12])
            verify(!Live.pinning && !!Live.status)
            compare(pin.count, 1)
            Live.update({windows: Array.from({length: 48}, (_, i) => window(String(i), "extra" + i))})
            verify(dock.overflow)
            verify(dock.tasks.length <= dock.capacity)
            verify(Profiles.preset("edge"))
            verify(bar.capacity > 0 && bar.capacity < Live.dock.length)
        }

        function test_bar_with_all_indicators_data() {
            return Profiles.layouts.map(layout => ({tag: layout.id}))
        }

        function test_bar_with_all_indicators(data) {
            Live.devices = {battery: 100, charging: true, hasWifi: true, wifi: true,
                bluetooth: true, power: "balanced", audio: {muted: false, volume: 1}}
            Live.tray = {items: [{}], attention: true}
            Live.update({workspaces: Array.from({length: 15}, (_, i) => ({id: String(i + 1),
                index: i + 1, name: "", output: "One", focused: i === 11, active: i === 11})),
                windows: Array.from({length: 24}, (_, i) => window(String(i), "extra" + i))})
            verify(Profiles.preset(data.tag))
            verify(Profiles.edit("barHeight", 56))
            verify(Profiles.edit("barPadding", 18))
            const left = control("live-launcher").parent
            const clock = control("live-calendar")
            const right = control("live-session").parent
            const groups = {launcher: left, clock, notifications: control("live-notifications").parent,
                settings: control("live-quick").parent, workspaces: control("live-overview").parent, session: right}
            for (const width of [1280, 960, 860, 844, 820, 720, 640, 580, 520, 480]) {
                host.width = width
                verify(waitForPolish(host.Window.window))
                verify(bar.visibleSpaces.some(w => w.active))
                verify(control("live-tray").visible)
                tryVerify(() => left.x + left.width <= (clock.visible ? clock.x : right.x), 300,
                    "Left controls overlap at " + width + ": " + (left.x + left.width) + " > " + clock.x)
                if (clock.visible)
                    verify(clock.x + clock.width <= right.x, "Clock overlaps indicators at " + width)
                if (Session.canvas) verify(bar.leftSpan + bar.rightSpan < bar.width)
                for (let i = 0; i < Profiles.modules.length; ++i) {
                    verify(Profiles.moveModule(0, Profiles.modules.length - 1))
                    let end = Profiles.draft.barPadding
                    for (const name of Profiles.draft.barOrder.split(",")) {
                        const item = groups[name]
                        if (!item.visible || !item.width) continue
                        verify(item.x + .001 >= end, name + " overlap at " + width + " in " + Profiles.draft.barOrder)
                        end = item.x + item.width
                    }
                    verify(end <= bar.width - Profiles.draft.barPadding + .001)
                }
            }
        }

        function test_context_menu_and_gesture() {
            Session.menuX = 1270
            Session.menuY = 790
            Live.toggle("context", "One")
            verify(waitForPolish(host.Window.window))
            const change = control("change-layout")
            const end = change.mapToItem(host, change.width, change.height)
            verify(end.x < host.width && end.y < host.height)
            mouseClick(change)
            compare(Live.panel, "studio")
            compare(Session.studioPage, "layout")
            Live.dismiss()
            mouseDrag(bar, 400, 20, -140, 0)
            compare(request.count, 0)
            verify(Profiles.edit("barSwipe", true))
            mouseDrag(bar, 400, 20, -140, 0)
            compare(request.count, 1)
            compare(request.signalArguments[0][0], ["niri", "workspace", "2"])
            mouseDrag(bar, 400, 20, 140, 0)
            compare(request.count, 1) // No workspace before the first one.
        }

        function test_launcher_opening_position_data() {
            return [{tag: "flow", y: 172}, {tag: "edge", y: 126},
                    {tag: "focus", y: 167}, {tag: "canvas", y: 172}]
        }

        function test_launcher_opening_position(data) {
            verify(Profiles.preset(data.tag))
            verify(waitForPolish(host.Window.window))
            mouseClick(control("live-launcher"))
            compare(Live.output, "One")
            const search = control("live-search")
            const menu = search.parent
            verify(waitForPolish(host.Window.window))
            verify(search.activeFocus)
            compare(menu.mapToItem(host, 0, 0), Qt.point(354, data.y))
            compare(menu.width, 572)
            compare(menu.height, 474)
            search.text = "foot"
            compare(menu.results.length, 1)
            compare(menu.mapToItem(host, 0, 0), Qt.point(354, data.y))

            // A short output still needs space for the bar and both menu edges.
            host.width = 520
            host.height = 500
            verify(waitForPolish(host.Window.window))
            const start = menu.mapToItem(host, 0, 0)
            const end = menu.mapToItem(host, menu.width, menu.height)
            compare(start.x, 12)
            compare(end.x, host.width - 12)
            const barGap = Session.barHeight + Session.margin + 8
            compare(start.y, Session.barTop ? barGap : 12)
            compare(end.y, host.height - (Session.barTop ? 12 : barGap))
            verify(search.activeFocus)
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[0][0], ["apps", "launch", "foot"])
        }

        function test_launcher_selection_survives_identical_catalog_refresh() {
            const catalog = applications.map(app => Object.assign({}, app, {keywords: app.keywords + " desktop-test"}))
            Live.updateApplications(catalog)
            Live.toggle("launcher")
            const search = control("live-search")
            search.text = "desktop-test"
            verify(waitForPolish(host.Window.window))
            compare(search.parent.results.length, 2)
            verify(search.activeFocus)
            keyClick(Qt.Key_Down)
            const selected = control("live-result-1")
            verify(selected.active)

            Live.updateApplications(JSON.parse(JSON.stringify(catalog)))
            verify(waitForPolish(host.Window.window))
            verify(control("live-result-1") === selected)
            verify(selected.active && search.activeFocus)
            compare(search.text, "desktop-test")
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[0][0], ["apps", "launch", "foot"])
        }

        function test_catalog_refresh_publishes_real_changes() {
            for (const field of ["id", "name", "generic", "keywords", "icon", "class"]) {
                const entries = JSON.parse(JSON.stringify(applications))
                entries[0][field] = "changed"
                Live.updateApplications(entries)
                compare(Live.applications[0][field], "changed", field)
                Live.updateApplications(applications)
                compare(Live.applications[0][field], applications[0][field], field)
            }
            Live.updateApplications(applications.slice().reverse())
            compare(Live.applications[0].id, "foot")
            Live.updateApplications([])
            compare(Live.applications.length, 0)
            Live.updateApplications(applications)
            compare(Live.applications.length, 2)
        }

        function test_launcher_reuses_equal_rows_and_invalidates_search_keys() {
            Live.toggle("launcher")
            const search = control("live-search")
            search.text = "console"
            const row = control("live-result-0")
            compare(row.text, "Foot")
            search.text = "Editor notes"
            verify(control("live-result-0") === row)
            compare(row.text, "Editor")
            row.click()
            compare(request.signalArguments[0][0], ["apps", "launch", "org.example.Editor"])
            Live.updateApplications([Object.assign({}, applications[1], {keywords: "notes editor"})])
            compare(row.text, "Foot")
            search.text = "console"
            compare(search.parent.results.length, 0)
            search.text = "آینه"
            search.accepted()
            compare(request.signalArguments[1][0], ["essentials", "mirrors"])
            search.text = "Korsi Storage"
            search.accepted()
            compare(request.signalArguments[2][0], ["essentials", "storage"])
            search.text = "اوبونتو"
            search.accepted()
            compare(request.signalArguments[3][0], ["essentials", "software"])
            for (const term of ["software catalog", "python", "فروشگاه", "راست"]) {
                search.text = term
                compare(search.parent.results[0].utility, "software")
            }
        }

        function test_launcher_keyboard_selection_with_stationary_pointer() {
            // A mouse left over the list must not change what Enter launches
            // as a search rebuilds the delegates under it.
            Live.applications = Array.from({length: 10}, (_, i) => ({id: "org.editor." + i,
                name: "Editor " + i, generic: "Text editor", icon: "", keywords: "notes"}))
            Live.toggle("launcher")
            const search = control("live-search")
            tryVerify(() => !!findChild(host, "live-result-2"))
            const third = control("live-result-2")
            mouseMove(third, 28, 26)
            tryCompare(third, "active", true)
            search.text = "editor"
            verify(waitForPolish(host.Window.window))
            verify(control("live-result-0").active)
            search.forceActiveFocus()
            compare(search.parent.selected, 0)
            keyClick(Qt.Key_Down)
            compare(search.parent.selected, 1)
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[0][0], ["apps", "launch", "org.editor.1"])
            for (let i = 0; i < 8; ++i) keyClick(Qt.Key_Down)
            verify(waitForPolish(host.Window.window))
            const last = control("live-result-9")
            verify(last.active && last.mapToItem(search, 0, 0).y < 400)
            keyClick(Qt.Key_Down)
            verify(waitForPolish(host.Window.window))
            verify(control("live-result-0").active)
            mouseMove(host, 1, 1)
        }

        function test_launcher_search_and_document_lifetime() {
            Live.toggle("launcher")
            compare(Live.output, "One")
            const search = control("live-search")
            compare(read.count, 0)
            search.text = "NOTES editor"
            compare(control("live-result-0").text, "Editor")
            search.text = "(18 + 3) × 2"
            compare(control("live-result-0").text, "42")
            search.accepted()
            compare(search.text, "42")
            compare(request.count, 0)
            Live.recent = true
            compare(read.count, 1)
            Live.documents = [{name: "Trip.txt", path: "/example/Trip.txt"}]
            search.text = "trip"
            search.accepted()
            compare(request.signalArguments[0][0], ["recent", "open", "/example/Trip.txt"])
            Live.dismiss()
            verify(!Live.recent)
            compare(Live.documents.length, 0)
        }

        function test_grouped_history_and_quiet() {
            Alerts.post(notice(1))
            Alerts.post(notice(2, "Mail"))
            Alerts.post(notice(3))
            compare(Alerts.unread, 3)
            compare(Alerts.groups[0].entries.map(n => n.id), [3, 1])
            const replaced = notice(1, "Files")
            replaced.summary = "Saved"
            Alerts.post(replaced)
            compare(Alerts.popup.title, "Saved")
            compare(Alerts.history.length, 3)
            Live.toggle("notifications")
            compare(Alerts.unread, 0)
            verify(!Alerts.popup)
            Alerts.post(notice(4))
            compare(Alerts.unread, 0)
            Alerts.clear("Files")
            compare(Alerts.groups.length, 1)
            compare(Alerts.history[0].app, "Mail")
            Live.dismiss()
            Alerts.quiet = true
            for (let i = 5; i < 44; ++i) Alerts.post(notice(i))
            compare(Alerts.unread, 32)
            compare(Alerts.history.length, 32)
            compare(Alerts.history[0].id, 43)
            verify(!Alerts.popup)
            Alerts.clear()
            compare(Alerts.unread, 0)
        }

        function test_notification_focus_during_updates() {
            host.height = 500
            const files = notice(1)
            let invoked = false
            files.actions = [{identifier: "show", text: "Show folder", invoke: () => { invoked = true }}]
            Alerts.post(files)
            Live.toggle("notifications")
            verify(control("alerts-quiet").activeFocus)
            keyClick(Qt.Key_Tab)
            const action = "notification-action-1-show"
            verify(control(action).activeFocus)
            verify(control(action).Accessible.description.includes("Files: Title 1"))
            // Incoming and expired messages rebuild the groups. Never move a
            // pending keyboard action to a different app's notification.
            Alerts.post(notice(2, "Mail"))
            tryVerify(() => control(action).activeFocus)
            Alerts.closed(2, true)
            tryVerify(() => control(action).activeFocus)
            keyClick(Qt.Key_Space)
            verify(invoked && !Live.panel)
            Live.toggle("notifications")
            keyClick(Qt.Key_Tab)
            verify(control("dismiss-2").activeFocus)
            keyClick(Qt.Key_Tab)
            verify(control(action).activeFocus)
            Alerts.closed(1, true)
            tryVerify(() => control("alerts-quiet").activeFocus)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Tab)
            const dismiss = control("dismiss-1")
            verify(dismiss.activeFocus)
            compare(dismiss.Accessible.name, "Dismiss Title 1")
            compare(dismiss.Accessible.description, "Files: <b>plain text</b>")
            keyClick(Qt.Key_Space)
            tryVerify(() => control("alerts-quiet").activeFocus)
            compare(Alerts.history.map(n => n.id), [2])
            keyClick(Qt.Key_Backtab, Qt.ShiftModifier)
            verify(control("live-clear").activeFocus)
            keyClick(Qt.Key_Space)
            tryVerify(() => control("alerts-quiet").activeFocus)
            compare(Alerts.history.length, 0)
        }

        function test_browse_requires_confirmation() {
            Designs.connected = true
            Session.studioPage = "profiles"
            Live.toggle("studio")
            control("import-design").click()
            const field = control("design-field"), choose = control("browse-design")
            verify(!choose.visible)
            Designs.canBrowse = true
            verify(choose.visible && field.activeFocus)
            field.text = "/keep/my file.json"
            choose.click()
            verify(Designs.browsing && Profiles.busy)
            verify(!bar.enabled && !dock.enabled)
            verify(!control("page-layout").enabled)
            control("page-layout").click()
            compare(Session.studioPage, "profiles")
            compare(browse.signalArguments[0][0], false)
            verify(!control("confirm-design").enabled)
            Live.toggle("studio")
            compare(cancel.count, 1)
            Designs.picked({cancelled: true})
            verify(!bar.enabled && !dock.enabled, "Keep the form safe when a host dialog closes")
            compare(field.text, "/keep/my file.json")
            verify(field.activeFocus && !Designs.error)
            choose.click()
            Designs.picked({path: "https://example.org/design.json"})
            verify(!!Designs.error && !Profiles.busy)
            compare(field.text, "/keep/my file.json")
            choose.click()
            Designs.picked({path: "/home/owner/کرسی ۲.json"})
            compare(field.text, "/home/owner/کرسی ۲.json")
            verify(!Designs.error && !Profiles.dirty && !Profiles.busy)
            compare(transfer.count, 0)
            keyClick(Qt.Key_Return)
            compare(transfer.signalArguments[0][0], ["read-file", field.text])
            Designs.finish(false, null)
            control("cancel-design").click()
            verify(bar.enabled && dock.enabled)
            verify(control("import-design").activeFocus)
            control("export-design").click()
            choose.click()
            compare(browse.signalArguments[3][0], true)
            Designs.picked({path: "/tmp/export.json"})
            compare(transfer.count, 1)
            control("confirm-design").click()
            compare(transfer.signalArguments[1][0].slice(0, 2), ["write-file", "/tmp/export.json"])
            Designs.finish(true, null)
            verify(!Designs.dialogOpen && !Profiles.busy)
            verify(control("export-design").activeFocus)
            control("import-design").click()
            keyClick(Qt.Key_Return)
            Designs.finish(true, Object.assign({}, Profiles.defaults, {uiScale: 110}))
            verify(control("import-design").activeFocus && Profiles.dirty)
            keySequence("Ctrl+Z")
            verify(!Profiles.dirty)
        }

        function test_transient_and_expiration() {
            Alerts.post(notice(1, "Files", 100))
            Alerts.post(notice(2, "Files", 80, true))
            const urgent = notice(3, "Mail", -1)
            urgent.urgency = 2
            Alerts.post(urgent)
            tryCompare(Alerts, "unread", 2)
            tryVerify(() => !Alerts.history[1].source)
            compare(Alerts.history[1].body, "<b>plain text</b>")
            compare(Alerts.history[0].expires, 0)
            verify(Alerts.popup.urgent)
            Alerts.dismiss(Alerts.history[1])
            compare(Alerts.history.length, 1)
            Alerts.quiet = true
            verify(!Alerts.popup)
        }

        function test_unavailable_and_shared_quiet() {
            Live.toggle("quick")
            verify(control("live-quiet").activeFocus)
            for (const name of ["wifi", "bluetooth", "power", "mute", "volume", "brightness"])
                verify(!control("live-" + name).enabled, name)
            compare(control("live-wifi").detail, "Disabled")
            Live.devicesRequested = true
            compare(control("live-wifi").detail, "Unavailable")
            keyClick(Qt.Key_Space)
            verify(Alerts.quiet)
            keyClick(Qt.Key_Tab)
            verify(control("quick-keyboard").activeFocus)
            keyClick(Qt.Key_Space)
            compare(request.signalArguments[0][0], ["niri", "keyboard"])
            keyClick(Qt.Key_Tab)
            verify(control("quick-studio").activeFocus)
            Live.toggle("notifications")
            verify(control("alerts-quiet").value && control("alerts-quiet").activeFocus)
            keyClick(Qt.Key_Space)
            verify(!Alerts.quiet)
        }

        function test_settings_keyboard_and_draft() {
            host.width = 720
            host.height = 500
            Live.toggle("quick", "Two")
            control("quick-settings").click()
            compare(Live.panel, "settings")
            compare(Live.output, "Two")
            verify(control("settings-system").activeFocus)
            verify(!control("live-brightness").enabled && !control("live-power").enabled)
            keyClick(Qt.Key_Right)
            verify(control("settings-displays").activeFocus)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Tab)
            verify(control("live-quiet").activeFocus)
            keyClick(Qt.Key_Space)
            verify(Alerts.quiet && !Profiles.dirty)
            keyClick(Qt.Key_F6)
            verify(control("settings-system").activeFocus)
            keyClick(Qt.Key_End)
            keyClick(Qt.Key_Up)
            verify(control("settings-access").activeFocus)
            keyClick(Qt.Key_Right)
            verify(control("settings-contrast").activeFocus)
            keyClick(Qt.Key_Space)
            compare(Profiles.draft.theme, "contrast")
            verify(control("settings-draft").visible)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Space)
            verify(Profiles.draft.reduceMotion)
            control("settings-scale-up").click()
            compare(Profiles.draft.uiScale, 105)
            keySequence("Ctrl+Z")
            compare(Profiles.draft.uiScale, 100)
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "confirm")
            verify(control("keep-editing").activeFocus)
            keyClick(Qt.Key_Space)
            compare(Live.panel, "settings")
            verify(control("settings-access").activeFocus)
            verify(control("settings-contrast").checked && control("settings-motion").checked)
            keySequence("Ctrl+Shift+Z")
            compare(Profiles.draft.uiScale, 105)
            for (let i = 0; i < 6; ++i) keyClick(Qt.Key_Tab)
            verify(control("settings-review").activeFocus)
            verify(control("settings-pane").contentY > 0)
            keyClick(Qt.Key_Space)
            compare(Live.panel, "studio")
            compare(Live.output, "Two")
            verify(control("page-history").activeFocus && Profiles.dirty)
            Live.toggle("settings", "Two")
            verify(control("settings-access").activeFocus && Profiles.dirty)
            control("settings-draft").click()
            verify(control("page-history").activeFocus && Profiles.dirty)
            keyClick(Qt.Key_Escape)
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "studio")
            keyClick(Qt.Key_Escape)
            control("discard").click()
            compare(Live.panel, "")
            verify(Alerts.quiet && !Profiles.dirty)
            compare(Profiles.draft.uiScale, 100)
            Live.toggle("settings")
            verify(control("settings-access").activeFocus)
            control("settings-motion").click()
            Live.toggle("launcher")
            compare(Live.panel, "confirm")
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "settings")
            control("close-live-settings").click()
            control("discard").click()
            verify(!Profiles.dirty && !Live.panel)
        }

        function test_settings_entry_points_and_layouts() {
            Live.toggle("launcher")
            const search = control("live-search")
            search.text = "accessibility"
            compare(control("live-result-0").text, "Korsi Settings")
            search.accepted()
            compare(Live.panel, "settings")
            verify(control("settings-access").activeFocus)
            keyClick(Qt.Key_Home)
            control("settings-displays").click()
            compare(Live.panel, "displays")
            Live.dismiss()
            Live.toggle("context")
            control("context-settings").click()
            control("settings-session").click()
            compare(Live.panel, "session")
            Live.dismiss()
            Live.toggle("settings")
            control("settings-desktop").click()
            control("settings-open-bar").click()
            verify(control("page-bar").activeFocus)
            Live.toggle("settings")
            control("settings-connections").click()
            for (const name of ["wifi", "bluetooth"]) {
                const radio = control("live-" + name)
                verify(!radio.enabled && !radio.checked)
                compare(radio.Accessible.description, "Disabled")
                radio.accessibleToggleAction()
            }
            control("settings-sound").click()
            verify(!control("live-volume").enabled && !control("live-mute").enabled)
            verify(control("sound-current").text.includes("--devices"))
            control("settings-about").click()
            control("settings-shortcuts").click()
            verify(control("settings-keyboard").activeFocus)
            keyClick(Qt.Key_Right)
            const first = control("settings-keyboard-0"), second = control("settings-keyboard-1")
            verify(first.activeFocus && first.checked && !second.checked)
            keyClick(Qt.Key_Space)
            Live.selectLayout(-1)
            Live.selectLayout(2)
            Live.selectLayout("1")
            compare(request.count, 0)
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Space)
            compare(request.signalArguments[0][0], ["niri", "keyboard", "1"])
            verify(first.checked && !second.checked, "Wait for Niri before moving the selection")
            Live.update({keyboard: {names: ["English", "Persian"], current_idx: 1}})
            verify(second.activeFocus && second.checked)
            Live.sleeping = true
            verify(!second.enabled)
            first.accessibleToggleAction()
            compare(request.count, 1)
            Live.sleeping = false
            verify(second.activeFocus)
            Live.disconnect()
            tryVerify(() => control("settings-keyboard").activeFocus)
            Live.update({workspaces: spaces, keyboard: {names: ["English", "Persian"], current_idx: 0}})
            verify(control("settings-keyboard").activeFocus)
            control("settings-open-shortcuts").click()
            verify(control("page-shortcuts").activeFocus && !Profiles.dirty)
        }

        function test_settings_protect_profile_form() {
            Session.studioPage = "profiles"
            Live.toggle("studio")
            control("copy-profile").click()
            const field = control("design-field")
            field.text = "کرسی"
            field.cursorPosition = 2
            verify(!control("preview-desktop").enabled)
            for (const panel of ["settings", "session", "launcher", "studio"]) {
                Live.toggle(panel)
                compare(Live.panel, "studio")
                verify(!bar.enabled && !dock.enabled && field.activeFocus)
                compare(field.text, "کرسی")
                compare(field.cursorPosition, 2)
            }
            keySequence("Ctrl+W")
            verify(field.activeFocus && Designs.dialogOpen)
            keyClick(Qt.Key_Escape)
            verify(!Designs.dialogOpen && bar.enabled && dock.enabled && control("preview-desktop").enabled)
            Live.toggle("settings")
            verify(control("settings-system").activeFocus)
        }

        Component { id: audioRouting; AudioOutputs {} }
        Component {
            id: sink
            QtObject {
                required property string name
                required property string description
                property bool isSink: true
                property bool isStream: false
                property var audio: ({muted: false, volume: .6})
            }
        }

        function test_output_preference_and_hotplug() {
            const speakers = createTemporaryObject(sink, host, {name: "front", description: "Speakers"})
            const headphones = createTemporaryObject(sink, host, {name: "phones", description: "Headphones"})
            const video = {name: "camera", isSink: true, audio: null}
            const mic = {name: "mic", isSink: false, audio: {}}
            const player = {name: "player", isSink: true, isStream: true, audio: {}}
            const routing = createTemporaryObject(audioRouting, host, {ready: true, nodes: [mic, speakers, headphones, video, player],
                current: speakers, preferred: null})
            verify(routing)
            const calls = []
            routing.requested.connect(node => calls.push(node))
            compare(routing.outputs.length, 2)
            Live.devicesRequested = true
            Live.devices = {routing, audio: speakers.audio, battery: -1, charging: false,
                hasWifi: false, bluetooth: false, refresh: () => {}}
            Session.settingsPage = "sound"
            Live.toggle("settings")
            const target = control("sound-output-1")
            verify(!target.checked && target.enabled, "Ready: " + routing.ready + " available: " + routing.available)
            compare(control("sound-output-0").suffix, "In use")
            target.forceActiveFocus(Qt.TabFocusReason)
            routing.nodes = [speakers, headphones, player]
            verify(target.activeFocus)
            keyClick(Qt.Key_Space)
            compare(calls.length, 1)
            compare(calls[0], headphones)
            verify(routing.changing && !target.enabled && !target.checked)
            routing.select(speakers)
            compare(calls.length, 1)
            routing.preferred = headphones
            verify(routing.changing && target.checked)
            compare(control("sound-current").text, "Current output: Speakers")
            routing.current = null
            wait(1)
            verify(routing.changing && target.focus)
            routing.current = headphones
            verify(!routing.changing && target.activeFocus)
            compare(target.suffix, "In use")
            compare(control("sound-current").text, "Current output: Headphones")
            control("sound-clear").click()
            compare(calls[1], null)
            verify(routing.changing)
            routing.preferred = null
            verify(!routing.changing && !target.checked)
            routing.nodes = [headphones, speakers]
            tryVerify(() => control("sound-output-0").activeFocus)
            routing.current = null
            tryVerify(() => control("settings-sound").activeFocus)
            routing.current = headphones
            verify(control("settings-sound").activeFocus)
            control("sound-output-0").forceActiveFocus(Qt.TabFocusReason)
            const replacement = createTemporaryObject(sink, host, {name: "other", description: "Headphones"})
            routing.nodes = [replacement, speakers]
            tryVerify(() => control("settings-sound").activeFocus)
            routing.current = speakers
            routing.select(headphones)
            routing.select(null)
            routing.select(mic)
            compare(calls.length, 2)
            routing.select(replacement)
            verify(routing.changing)
            routing.nodes = [speakers]
            verify(!routing.changing && Live.status.includes("disconnected"))
            routing.select(speakers)
            verify(routing.changing)
            Live.hostLocked = true
            verify(!routing.changing)
            routing.select(speakers)
            compare(calls.length, 4)
            Live.hostLocked = false
            routing.ready = false
            compare(routing.outputs.length, 0)
            routing.select(speakers)
            compare(calls.length, 4)
            verify(!Profiles.dirty)
        }

        function test_device_focus_during_updates() {
            const devices = {hasWifi: true, wifi: true, wifiDetail: "Studio", hasBluetooth: true,
                bluetooth: true, connections: 1, changingWifi: false, changingBluetooth: false,
                dbus: "gdbus", power: "balanced", changingPower: false, refreshing: false,
                battery: -1, charging: false, brightness: 60, requestedBrightness: 0,
                audio: {volume: .64, muted: false}, outputName: "Speakers", needsRestart: false,
                refresh: () => {}}
            Live.devicesRequested = true
            Live.devices = devices
            Live.toggle("quick")
            const quiet = control("live-quiet")
            verify(quiet.activeFocus)
            for (const [name, pending, missing] of [
                ["wifi", "changingWifi", {hasWifi: false}],
                ["bluetooth", "changingBluetooth", {hasBluetooth: false}],
                ["power", "changingPower", {power: ""}],
                ["volume", "", {audio: null}], ["mute", "", {audio: null}],
                ["brightness", "", {brightness: -1}]]) {
                const target = control("live-" + name)
                target.forceActiveFocus(Qt.TabFocusReason)
                verify(target.activeFocus, name)
                if (pending) {
                    Live.devices = Object.assign({}, devices, {[pending]: true})
                    verify(!target.enabled)
                    Live.devices = devices
                    verify(target.activeFocus, name + " after completion")
                    Live.devices = Object.assign({}, devices, {[pending]: true})
                    quiet.forceActiveFocus(Qt.TabFocusReason)
                    Live.devices = devices
                    verify(quiet.activeFocus, name + " after moving elsewhere")
                    target.forceActiveFocus(Qt.TabFocusReason)
                }
                Live.devices = Object.assign({}, devices, missing)
                verify(!target.enabled)
                tryVerify(() => quiet.activeFocus, 500, name + " after disconnection")
                Live.devices = devices
                verify(quiet.activeFocus, name + " after reconnection")
            }
            const keyboard = control("quick-keyboard")
            keyboard.forceActiveFocus(Qt.TabFocusReason)
            Live.disconnect()
            tryVerify(() => quiet.activeFocus)
        }

        function test_rejected_brightness_change() {
            const devices = {battery: -1, charging: false, brightness: 60, requestedBrightness: 0,
                refresh: () => {}, refreshing: false, hasWifi: false, hasBluetooth: false, power: "",
                wifi: false, bluetooth: false, changingWifi: false, changingBluetooth: false, changingPower: false,
                setBrightness: percent => { Live.devices = Object.assign({}, devices, {requestedBrightness: percent}) }}
            Live.devicesRequested = true
            Live.devices = devices
            Live.toggle("quick")
            const slider = control("live-brightness")
            slider.forceActiveFocus(Qt.TabFocusReason)
            compare(slider.value, 60)
            keyClick(Qt.Key_Right)
            compare(slider.value, 61)
            compare(Live.devices.requestedBrightness, 61)
            // A denied write is followed by a fresh reading of the same value.
            // The thumb and the next key press must start at the device level.
            Live.devices = devices
            compare(slider.value, 60)
            keyClick(Qt.Key_Left)
            compare(Live.devices.requestedBrightness, 59)
            Live.devices = Object.assign({}, devices, {brightness: 59})
            compare(slider.value, 59)
            verify(slider.activeFocus)
        }

        function test_studio_confirmation() {
            Live.toggle("unsupported")
            compare(Live.panel, "")
            Live.toggle("studio", "Two")
            verify(control("page-appearance").activeFocus)
            keyClick(Qt.Key_Down)
            verify(control("page-layout").activeFocus)
            verify(Profiles.preset("canvas"))
            Live.toggle("launcher")
            compare(Live.panel, "confirm")
            compare(Live.output, "Two")
            verify(control("keep-editing").activeFocus)
            verify(control("keep-editing").Accessible.description.includes("until the shell restarts"))
            keyClick(Qt.Key_Space)
            compare(Live.panel, "studio")
            verify(control("page-layout").activeFocus)
            Profiles.persistent = true
            keyClick(Qt.Key_Escape)
            verify(control("keep-editing").Accessible.description.includes("last saved design"))
            keyClick(Qt.Key_Tab)
            verify(control("discard").activeFocus)
            keyClick(Qt.Key_Escape)
            verify(Profiles.dirty)
            Profiles.apply()
            Live.dismiss()
            compare(Live.panel, "studio")
            Profiles.complete(false)
            compare(Profiles.draft.layout, "flow")
            Live.dismiss()
            compare(Live.panel, "")
        }
    }
}
