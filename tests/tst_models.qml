import QtQuick
import QtTest
import "../shell/models"
import "../shell/models/Calculator.js" as Calculator
import "../forma" as F

TestCase {
    name: "Models"

    SignalSpy { id: requested; target: Profiles; signalName: "saveRequested" }
    SignalSpy { id: finished; target: Profiles; signalName: "finished" }
    SignalSpy { id: toast; target: Session; signalName: "toast" }

    function init() {
        Profiles.persistent = false
        Profiles.saving = false
        Profiles.copies = []
        verify(Profiles.load(Profiles.defaults))
        Session.tasks = ({})
        Session.switchTo(0)
        Session.notifications = []
        Session.unread = 0
        Session.dnd = false
        requested.clear()
        finished.clear()
        toast.clear()
    }

    function test_validation() {
        for (const p of [null, false, [], {}, {version: 1}]) verify(!Profiles.valid(p))
        for (const pair of [
            ["version", 2], ["theme", "unlisted"], ["layout", ""], ["clock", 1],
            ["dockSize", 40.5], ["gap", -1], ["bar", "side"], ["duration", 401],
            ["wallpaper", "file:///example"], ["easing", ["quad"]], ["extra", "value"]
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
        Profiles.duplicate()
        const first = Profiles.copies[0]
        for (let i = 0; i < 14; i++) {
            Profiles.edit("gap", i)
            Profiles.duplicate()
        }
        compare(Profiles.copies.length, 12)
        compare(first.data.gap, Profiles.defaults.gap)
        verify(Profiles.change(first.data))
        verify(!Profiles.dirty)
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
