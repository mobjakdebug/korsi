import QtQuick
import QtTest
import "../shell/models"
import "../shell/models/Calculator.js" as Calculator
import "../shell/models/Geometry.js" as Geometry
import "../themes/Catalog.js" as Catalog
import "../forma" as F

TestCase {
    name: "Models"

    SignalSpy { id: requested; target: Profiles; signalName: "saveRequested" }
    SignalSpy { id: finished; target: Profiles; signalName: "finished" }
    SignalSpy { id: toast; target: Session; signalName: "toast" }
    SignalSpy { id: operations; target: Designs; signalName: "requested" }

    function init() {
        Profiles.persistent = false
        Profiles.saving = false
        Profiles.damaged = false
        Profiles.previous = null
        Designs.copies = []
        Designs.previous = []
        Designs.canRestore = false
        Designs.connected = false
        Designs.damaged = false
        Designs.pending = ""
        Designs.error = ""
        Performance.enabled = false
        Performance.available = false
        Performance.studioVisible = false
        Performance.failed = false
        Performance.baseline = null
        Performance.reset()
        verify(Profiles.load(Profiles.defaults))
        Session.tasks = ({})
        Session.switchTo(0)
        Session.notifications = []
        Session.unread = 0
        Session.dnd = false
        requested.clear()
        finished.clear()
        toast.clear()
        operations.clear()
    }

    function test_validation() {
        for (const p of [null, false, [], {}, {version: 1}]) verify(!Profiles.valid(p))
        for (const pair of [
            ["version", 3], ["theme", "unlisted"], ["layout", ""], ["clock", 1],
            ["dockSize", 40.5], ["gap", -1], ["bar", "side"], ["duration", 401],
            ["wallpaper", "file:///example"], ["easing", ["quad"]], ["extra", "value"],
            ["barOrder", "launcher,launcher,clock,notifications,settings,session"],
            ["barOrder", "workspaces,clock,notifications,settings,session"],
            ["barOrder", "launcher,workspaces,clock,notifications,settings,session,app"],
            ["font", "../font"], ["accent", "#800000"], ["studioKey", "exec"], ["launcherKey", "Alt+Q"]
        ]) verify(!Profiles.edit(pair[0], pair[1]), pair[0])
        compare(Profiles.past.length, 0)
        verify(!Profiles.dirty)
        for (const key of Object.keys(Profiles.ranges)) {
            const range = Profiles.ranges[key]
            verify(Profiles.edit(key, range[0]))
            verify(Profiles.edit(key, range[1]))
            verify(!Profiles.edit(key, range[1] + 1))
        }
        for (const key of Object.keys(Profiles.choices))
            for (const value of Profiles.choices[key]) verify(Profiles.edit(key, value))
    }

    function test_profile_exchange_and_migration() {
        const old = Object.assign({}, Profiles.defaults, {version: 1, theme: "tide", wallpaper: "mist"})
        for (const key of Catalog.data.addedInV2) delete old[key]
        const text = JSON.stringify(old)
        const migrated = Profiles.parse(text)
        verify(Profiles.valid(migrated))
        compare(migrated.version, 2)
        compare(migrated.theme, "tide")
        for (const k of Catalog.data.addedInV2) compare(migrated[k], Profiles.defaults[k])
        const raw = JSON.stringify(migrated)
        for (const bad of ["", "null", "[]", "{", "{}", "true", "1", raw + "{}", raw + " ".repeat(16384),
                           raw.replace("{", '{"version":2,'), raw.replace("{", '{"\\u0074heme":"eclipse",'),
                           raw.replace("{", '{"command":"test",'), raw.replace('"version":2', '"version":2.0'),
                           raw.replace('"version":2', '"version":2e0'), raw.replace('"clockX":0', '"clockX":-0'),
                           text.replace("{", '{"accent":"auto",'), text.replace('"theme":"tide",', "")]) {
            compare(Profiles.parse(bad), null, bad.slice(0, 32))
            verify(!Designs.paste(bad))
            verify(!!Designs.error && !Profiles.dirty)
        }
        verify(Designs.paste(text))
        compare(Profiles.past.length, 1)
        verify(Profiles.equal(Profiles.draft, migrated))
        verify(Profiles.equal(Profiles.parse(JSON.stringify(Profiles.draft, null, 2)), migrated))
        Profiles.undo()
        verify(!Profiles.dirty)
    }

    function test_grouped_movement_and_history() {
        verify(!Profiles.moveModule(-1, 0))
        verify(!Profiles.moveModule(1, 6))
        verify(!Profiles.moveWidget("dock", 90, 10))
        verify(Profiles.moveModule(0, 3))
        compare(Profiles.draft.barOrder, "workspaces,clock,notifications,launcher,settings,session")
        for (let i = 20; i < 130; ++i) verify(Profiles.moveWidget("clock", i + .4, 100 - i, true))
        compare(Profiles.draft.clockX, 100)
        compare(Profiles.draft.clockY, 0)
        compare(Profiles.past.length, 2)
        verify(Profiles.moveWidget("notes", -5, 32.7, true))
        compare(Profiles.draft.notesY, 33)
        compare(Profiles.past.length, 3)
        Profiles.jump(0)
        verify(!Profiles.dirty)
        compare(Profiles.future.length, 3)
        Profiles.jump(2)
        compare(Profiles.draft.clockX, 100)
        compare(Profiles.draft.notesY, 0)
        Profiles.jump(-1)
        Profiles.jump(2.5)
        Profiles.jump(4)
        compare(Profiles.past.length, 2)
        verify(Profiles.edit("accent", "amber"))
        compare(Profiles.future.length, 0)
        compare(Profiles.changes.sort(), ["accent", "barOrder", "clockX"])
    }

    function test_drag_back_to_start_preserves_history() {
        for (let i = 0; i < 68; ++i) verify(Profiles.edit("gap", i % 33))
        compare(Profiles.past.length, 64)
        const oldest = Profiles.past[0]
        verify(Profiles.edit("bar", "bottom", true))
        verify(Profiles.edit("bar", "top", true))
        Profiles.endGesture()
        compare(Profiles.past.length, 64)
        verify(Profiles.equal(Profiles.past[0], oldest))
        Profiles.undo()
        const redo = Profiles.future[0]
        verify(Profiles.moveWidget("clock", 40, 50, true))
        verify(Profiles.moveWidget("clock", 0, 0, true))
        compare(Profiles.future.length, 1)
        compare(Profiles.past.length, 63)
        verify(Profiles.moveWidget("clock", 20, 40, true))
        verify(Profiles.moveWidget("clock", 0, 0, true))
        Profiles.endGesture()
        Profiles.redo()
        verify(Profiles.equal(Profiles.draft, redo))
    }

    function test_widget_fit() {
        const p = Object.assign({}, Profiles.defaults, {clock: true, notes: true})
        for (const [width, height] of [[440, 252], [540, 416], [620, 280], [768, 480], [1280, 720], [2560, 1400]]) {
            for (const size of [75, 100, 135]) {
                p.clockSize = size
                p.notesSize = size
                for (let i = 0; i <= 100; i += 5) {
                    p.clockX = p.notesY = i
                    p.clockY = p.notesX = 100 - i
                    const {clock: c, notes: n} = Geometry.widgets(p, width, height)
                    for (const box of [c, n]) {
                        verify(box.scale > 0 && box.scale <= size / 100)
                        verify(box.x >= 20 && box.x + box.width <= width - 19.999)
                        verify(box.y >= 20 && box.y + box.height <= height - 19.999)
                    }
                    verify(c.x + c.width <= n.x || n.x + n.width <= c.x || c.y + c.height <= n.y || n.y + n.height <= c.y)
                }
            }
        }
    }

    function test_catalog() {
        compare(F.Style.palettes.map(t => t.id), ["eclipse", "porcelain", "tide", "contrast"])
        compare(Profiles.layouts.map(l => l.id), ["flow", "edge", "focus", "canvas"])
        for (const theme of F.Style.palettes) {
            verify(Profiles.edit("theme", theme.id))
            compare(Profiles.lightWallpaper, theme.id === "porcelain")
            for (const layout of Profiles.layouts) {
                verify(Profiles.preset(layout.id))
                compare(Profiles.draft.theme, theme.id)
                for (const key of ["bar", "dock", "clock", "notes"])
                    compare(Profiles.draft[key], layout[key])
            }
        }
        verify(!Profiles.preset("unknown"))
        compare(Profiles.wallpapers.length, 6)
        for (let i = 0; i < Profiles.wallpapers.length; i++) {
            verify(Profiles.edit("wallpaper", Profiles.wallpapers[i].toLowerCase()))
            compare(Profiles.wallpaperIndex, i)
        }
        Profiles.edit("variant", "light")
        verify(Profiles.lightWallpaper)
        Profiles.edit("theme", "porcelain")
        Profiles.edit("variant", "dark")
        verify(!Profiles.lightWallpaper)
    }

    function test_history() {
        for (let i = 41; i <= 56; ++i) verify(Profiles.edit("barHeight", i, true))
        compare(Profiles.past.length, 1)
        Profiles.undo()
        compare(Profiles.draft.barHeight, 40)
        verify(!Profiles.dirty)
        Profiles.redo()
        compare(Profiles.draft.barHeight, 56)
        Profiles.undo()
        Profiles.edit("theme", "tide")
        compare(Profiles.future.length, 0)
        for (let i = 0; i < 100; i++) Profiles.edit("gap", i % 33)
        compare(Profiles.past.length, 64)
        for (let i = 0; i < 70; i++) Profiles.undo()
        compare(Profiles.future.length, 64)
        compare(Profiles.past.length, 0)
        Profiles.discard()
        compare(Profiles.future.length, 0)
        verify(!Profiles.dirty)
    }

    function test_session_copies() {
        Designs.edit("copy", Designs.nextName())
        const first = Designs.copies[0]
        for (let i = 0; i < 14; i++) {
            Profiles.edit("gap", i)
            Designs.edit("copy", Designs.nextName())
        }
        compare(Designs.copies.length, 12)
        compare(first.data.gap, Profiles.defaults.gap)
        verify(Profiles.change(first.data))
        verify(!Profiles.dirty)
    }

    function test_named_copies_and_recovery() {
        for (const bad of ["", " Flow", "EDGE", "x/desk", "test\\new", "x\n", "x\u202e", "t".repeat(41)])
            verify(!Designs.edit("copy", bad), bad)
        verify(Designs.edit("copy", "Desk"))
        verify(!Designs.edit("copy", "DESK"))
        verify(Profiles.preset("canvas"))
        verify(Designs.edit("copy", "خانه"))
        verify(!Designs.edit("rename", "Desk", "خانه"))
        verify(Designs.edit("rename", "Desk", "Quiet"))
        compare(Designs.copies[1].data.layout, "flow")
        verify(Designs.edit("replace", "Quiet"))
        compare(Designs.copies[1].data.layout, "canvas")
        verify(Designs.edit("rename", "Quiet", "Quiet"))
        verify(Designs.edit("replace", "Quiet"))
        verify(Designs.edit("restore"))
        compare(Designs.copies[1].data.layout, "flow")
        verify(Designs.edit("remove", "خانه"))
        compare(Designs.copies.length, 1)
        verify(Designs.edit("restore"))
        compare(Designs.copies[0].name, "خانه")
        compare(Profiles.past.length, 1)
        verify(Profiles.dirty)
    }

    function test_library_failure_and_repair() {
        Designs.connected = true
        Designs.load({revision: "a", canRestore: true, copies: null})
        verify(Designs.damaged && Designs.canRestore)
        verify(!Designs.edit("copy", "Studio"))
        verify(Designs.edit("restore"))
        verify(Profiles.busy && !Profiles.edit("accent", "mint"))
        compare(operations.signalArguments[0][0], ["edit-library", "a", "restore"])
        Designs.finish(false, null)
        verify(Designs.damaged && !!Designs.error && !Profiles.busy)
        verify(Designs.edit("restore"))
        Designs.finish(true, {canRestore: true, copies: [{name: "Winter", data: Profiles.saved}]})
        verify(!Designs.damaged && !Designs.error)
        verify(Designs.edit("copy", "Evening"))
        Designs.finish(false, null)
        compare(Designs.copies.length, 1)
        verify(!Designs.transfer("relative.json", false))
        verify(!Designs.transfer("~/untitled", true))
        verify(Designs.transfer("~/work.json", true))
        compare(operations.signalArguments[3][0][0], "write-file")
        Designs.finish(false, null)
        verify(!Profiles.dirty && !!Designs.error)
        const other = Object.assign({}, Profiles.saved, {accent: "mint"})
        verify(Designs.transfer("/data/desk.json", false))
        Designs.finish(true, other)
        compare(Profiles.draft.accent, "mint")
        verify(!Designs.repair())
        Profiles.damaged = true
        verify(!Designs.repair())
        Profiles.previous = Profiles.defaults
        verify(Designs.repair())
        compare(operations.signalArguments[5][0], ["repair", JSON.stringify(Profiles.previous)])
        Designs.finish(true, Profiles.defaults)
        verify(!Profiles.damaged && Profiles.persistent && !Profiles.dirty)
        Profiles.redo()
        compare(Profiles.draft.accent, "mint")
    }

    function test_competing_editors() {
        Profiles.persistent = true
        Profiles.preset("focus")
        Profiles.apply()
        const winner = Object.assign({}, Profiles.saved, {theme: "tide"})
        const backup = Object.assign({}, Profiles.saved, {wallpaper: "mist"})
        Profiles.complete(false, {conflict: winner, previous: backup})
        compare(Profiles.previous.wallpaper, "mist")
        verify(!Profiles.dirty && !!Profiles.problem && !Profiles.busy)
        compare(Profiles.saved.theme, "tide")
        Profiles.redo()
        compare(Profiles.draft.layout, "focus")
        verify(Profiles.dirty && !Profiles.problem)
        Profiles.undo()
        compare(Profiles.draft.theme, "tide")
    }

    function test_shell_measurement_lifecycle() {
        Performance.enabled = true
        Performance.available = true
        Performance.record({cpu: 8, pssKiB: 1000})
        compare(Performance.samples.length, 0)
        Performance.studioVisible = true
        verify(Performance.active)
        Performance.record({cpu: null, pssKiB: 12345})
        for (const cpu of [9, 3, 100, 0, 6]) Performance.record({cpu, pssKiB: (cpu + 12) * 1024})
        verify(Performance.ready)
        compare(Performance.cpu, 6)
        compare(Performance.memory, 18)
        Performance.frameInterval = 16.5
        Performance.remember()
        Performance.record({cpu: 1, pssKiB: null})
        compare(Performance.cpu, 3)
        compare(Performance.memory, -1)
        compare(Performance.samples.length, 5)
        Profiles.preset("canvas")
        verify(!Performance.ready && Performance.active)
        compare(Performance.frameInterval, 0)
        compare(Performance.baseline.profile.layout, "flow")
        compare(Performance.baseline.frameInterval, 16.5)
        Performance.record({cpu: 14, pssKiB: 128})
        compare(Performance.samples.length, 0)
        Performance.record({cpu: 2, pssKiB: 128})
        compare(Performance.samples.length, 1)
        Performance.studioVisible = false
        verify(!Performance.active && !Performance.samples.length)
        compare(Performance.median([2, 1, 7, 4]), 3)
        compare(Performance.median([4, null]), -1)
    }

    function test_save_and_rollback() {
        Profiles.apply()
        compare(finished.count, 0)
        Profiles.edit("theme", "tide")
        Profiles.apply()
        verify(!Profiles.dirty)
        compare(Profiles.saved.theme, "tide")
        compare(requested.count, 0)
        compare(finished.count, 1)
        Profiles.persistent = true
        Profiles.preset("canvas")
        Profiles.apply()
        verify(Profiles.saving)
        compare(requested.count, 1)
        compare(JSON.parse(requested.signalArguments[0][0]).layout, "canvas")
        verify(!Profiles.edit("theme", "contrast"))
        verify(!Profiles.load(Profiles.defaults))
        Profiles.undo()
        Profiles.discard()
        Profiles.apply()
        compare(requested.count, 1)
        compare(Profiles.draft.layout, "canvas")
        Profiles.complete(false)
        verify(!Profiles.dirty && !Profiles.saving)
        compare(Profiles.draft.layout, "flow")
        compare(Profiles.draft.theme, "tide")
        compare(finished.signalArguments[1][0], false)
        Profiles.preset("edge")
        Profiles.apply()
        Profiles.complete(true)
        compare(Profiles.saved.layout, "edge")
        compare(Profiles.past.length, 0)
        compare(finished.signalArguments[2][0], true)
    }

    function test_tasks() {
        Session.open("unknown")
        compare(Object.keys(Session.tasks).length, 0)
        Session.open("editor")
        Session.open("terminal")
        Session.maximize("terminal")
        verify(Session.maximized)
        Session.toggleApp("terminal")
        verify(!Session.maximized)
        compare(Session.activeId, "editor")
        Session.showDesktop()
        compare(Session.activeId, "")
        Session.showDesktop()
        compare(Session.activeId, "editor")
        verify(Session.tasks.terminal.minimized)
        Session.switchTo(2)
        Session.switchTo(4)
        compare(Session.workspace, 2)
        Session.customize("bar")
        Session.preview()
        compare(Session.activeId, "")
        Session.open("terminal")
        compare(Session.workspace, 0)
        verify(Session.maximized && !Session.previewing)
        Session.close("terminal")
        compare(Session.activeId, "editor")
        Session.open("studio")
        compare(Session.workspace, 2)
        compare(Session.studioPage, "bar")
    }

    function test_notifications() {
        Session.dnd = true
        for (let i = 0; i < 25; i++) Session.notify("Test", String(i), "studio")
        compare(Session.notifications.length, 20)
        compare(Session.notifications[0].message, "24")
        compare(Session.unread, 20)
        compare(toast.count, 0)
        Session.togglePanel("notifications")
        compare(Session.unread, 0)
        Session.dnd = false
        Session.notify("Test", "Already open", "studio")
        compare(Session.unread, 0)
        Session.togglePanel("notifications")
        Session.notify("Test", "New", "studio")
        compare(toast.count, 1)
        compare(Session.unread, 1)
    }

    function test_calculator() {
        compare(Calculator.calculate("= (14 + 7) × 2"), "42")
        compare(Calculator.calculate(".1 + .2"), "0.3")
        compare(Calculator.calculate("−2 + 10 ÷ -4"), "-4.5")
        compare(Calculator.calculate("10 % 3 + 3 * 4"), "13")
        for (const query of ["", "(3", "3)", "2 2", "()", "0/0", "1/0", "1+", "1.2.3", "console.log(1)", "1".repeat(129)])
            compare(Calculator.calculate(query), null, query)
    }
}
