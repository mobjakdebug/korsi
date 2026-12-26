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
    Loader { id: panel; anchors.fill: parent; active: !!Live.panel; sourceComponent: PanelScene {} }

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
            Live.pinning = false
            Live.applications = applications
            Live.pins = ["foot", "uninstalled"]
            Live.update({workspaces: spaces, windows: [], keyboard: {names: ["English", "Persian"], current_idx: 0}})
            Alerts.quiet = false
            Alerts.clear()
            request.clear()
            pin.clear()
            read.clear()
        }

        function cleanup() {
            Live.panel = ""
            Live.tray = null
            Live.devices = null
            Live.disconnect()
            Alerts.clear()
            host.width = 1280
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
            for (const name of ["wifi", "bluetooth", "power", "mute", "volume", "brightness"])
                verify(!control("live-" + name).enabled, name)
            compare(control("live-wifi").detail, "Disabled")
            Live.devicesRequested = true
            compare(control("live-wifi").detail, "Unavailable")
            control("live-quiet").click()
            verify(Alerts.quiet)
            Live.toggle("notifications")
            verify(control("alerts-quiet").value)
            control("alerts-quiet").click()
            verify(!Alerts.quiet)
        }

        function test_studio_confirmation() {
            Live.toggle("unsupported")
            compare(Live.panel, "")
            Live.toggle("studio", "Two")
            verify(Profiles.preset("canvas"))
            Live.toggle("launcher")
            compare(Live.panel, "confirm")
            compare(Live.output, "Two")
            Live.dismiss()
            compare(Live.panel, "studio")
            Profiles.persistent = true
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
