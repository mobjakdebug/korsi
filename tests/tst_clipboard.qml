import QtQuick
import QtTest
import "../forma" as F
import "../session"
import "../shell/models"

Item {
    id: host
    width: 1280; height: 800
    Loader { id: panel; anchors.fill: parent; active: !!Live.panel; focus: active; sourceComponent: PanelScene {} }
    TestCase {
        name: "Clipboard"
        when: windowShown
        SignalSpy { id: request; target: Clips; signalName: "requested" }
        readonly property var entries: [
            {id: 41, preview: "<b>Make it yours.</b>", width: -1, height: -1, bytes: 21, pinned: false, time: 1740000000000},
            {id: 18, preview: "پیام فارسی", width: -1, height: -1, bytes: 25, pinned: true, time: 1740000000000},
            {id: 5, preview: F.Style.preview("depth", false), width: 512, height: 288, bytes: 9000, pinned: false, time: 1740000000000}
        ]
        function control(name) {
            const item = findChild(host, name)
            verify(!!item, name)
            return item
        }
        function update(rows, enabled = true, result = "") {
            Clips.receive({generation: Clips.generation, rows, enabled, result})
            verify(waitForPolish(host.Window.window))
            wait(1)
        }
        function init() {
            failOnWarning(/.*/)
            F.Style.reduceMotion = true
            Live.keyboard = {names: ["English", "Persian"], current_idx: 0}
            Clips.available = true
            request.clear()
            Live.toggle("clipboard")
            verify(waitForPolish(host.Window.window))
        }
        function cleanup() {
            F.Style.theme = "eclipse"
            Live.panel = ""
            Live.hostLocked = false
            Live.safe = false
            Live.keyboard = {names: [], current_idx: 0}
            Clips.available = false
            compare(Clips.rows.length, 0)
            host.width = 1280; host.height = 800
        }
        function test_opt_in_and_keyboard() {
            update([], false)
            tryVerify(() => control("clip-enable").activeFocus)
            keyClick(Qt.Key_H, Qt.ControlModifier)
            compare(request.count, 0)
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[0][0].action, "enable")
            update(entries, true, "changed")
            const search = control("clip-search")
            tryVerify(() => search.activeFocus)
            compare(control("clip-row-0").text, "<b>Make it yours.</b>")
            compare(control("clip-thumbnail-2").status, Image.Ready)
            keyClick(Qt.Key_Down)
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[1][0], {action: "copy", id: 18, text: ""})
            keyClick(Qt.Key_Return)
            compare(request.count, 2)
            update(entries, true, "copied")
            compare(Live.panel, "")
        }
        function test_selection_with_new_copy_and_contrast() {
            F.Style.theme = "contrast"
            update(entries)
            const menu = control("clipboard-panel")
            keyClick(Qt.Key_Down)
            compare(menu.current.id, 18)
            update([Object.assign({}, entries[0], {id: 52})].concat(entries))
            compare(menu.current.id, 18)
            compare(menu.selected, 2)
            verify(control("clip-row-2").active)
            keyClick(Qt.Key_P, Qt.ControlModifier)
            compare(request.signalArguments[0][0].id, 18)
            update(entries, true, "changed")
            compare(menu.current.id, 18)
            keyClick(Qt.Key_3, Qt.ControlModifier)
            control("clip-search").text = "heart"
            keyClick(Qt.Key_Down)
            compare(menu.selected, 1)
            keyClick(Qt.Key_Up)
            compare(menu.selected, 0)
        }
        function test_choose_pin_search_remove() {
            update(entries)
            const search = control("clip-search")
            search.text = "تصویر"
            compare(search.parent.results.length, 1)
            keyClick(Qt.Key_P, Qt.ControlModifier)
            compare(request.signalArguments[0][0], {action: "pin", id: 5, text: ""})
            update(entries, true, "limit")
            compare(Clips.error, "limit")
            keyClick(Qt.Key_2, Qt.ControlModifier)
            compare(search.text, "")
            compare(search.parent.current.id, 18)
            keyClick(Qt.Key_Delete, Qt.ControlModifier)
            compare(request.signalArguments[1][0], {action: "delete", id: 18, text: ""})
            update([entries[0]], true, "changed")
            compare(search.parent.current, null)
            keyClick(Qt.Key_Return)
            compare(request.count, 2)
        }
        function test_clear_cancel_and_pause() {
            update(entries)
            mouseClick(control("clip-clear"))
            verify(control("clipboard-panel").confirming)
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "clipboard")
            verify(!control("clipboard-panel").confirming)
            compare(request.count, 0)
            mouseClick(control("clip-pause"))
            compare(request.signalArguments[0][0].action, "pause")
            update(entries, false, "changed")
            mouseClick(control("clip-clear"))
            mouseClick(control("clip-clear-all"))
            compare(request.signalArguments[1][0].action, "clear")
            update([], false, "changed")
            verify(control("clip-enable").visible)
        }
        function test_stale_panel_and_lock() {
            update(entries)
            const generation = Clips.generation
            Live.hostLocked = true
            compare(Live.panel, "")
            compare(Clips.rows.length, 0)
            Clips.request("insert", 0, "!")
            compare(request.count, 0)
            Live.hostLocked = false
            Live.toggle("clipboard")
            Clips.receive({generation, result: "copied", rows: entries, enabled: true})
            compare(Live.panel, "clipboard")
            compare(Clips.rows.length, 0)
            Clips.receive({generation, result: "", rows: entries, enabled: true})
            verify(!Clips.ready)
        }
        function test_emoji_and_symbols_without_history() {
            Clips.available = false
            Live.safe = true
            const menu = control("clipboard-panel")
            const search = control("clip-search")
            keyClick(Qt.Key_3, Qt.ControlModifier)
            compare(menu.results.length, 128)
            verify(search.activeFocus)
            keyClick(Qt.Key_Right)
            compare(menu.current.value, "😂")
            search.text = "قلب آبی"
            compare(menu.results.length, 1)
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[0][0], {action: "insert", id: 0, text: "💙"})
            Clips.busy = false
            keyClick(Qt.Key_4, Qt.ControlModifier)
            compare(menu.results.length, 32)
            search.text = "zwnj"
            keyClick(Qt.Key_Return)
            compare(request.signalArguments[1][0].text, "\u200c")
        }
        function test_compact_persian_and_launcher() {
            Live.panel = ""
            Live.keyboard = {names: ["Persian"], current_idx: 0}
            host.width = 398; host.height = 464
            Live.toggle("launcher")
            verify(waitForPolish(host.Window.window))
            control("live-search").text = "ایموجی"
            keyClick(Qt.Key_Return)
            update(entries)
            const menu = control("clipboard-panel")
            verify(menu.persian)
            compare(menu.width, 374)
            keyClick(Qt.Key_3, Qt.ControlModifier)
            keyClick(Qt.Key_Left)
            compare(menu.current.value, "😂")
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(!menu.persian)
            keyClick(Qt.Key_1, Qt.ControlModifier)
            control("clip-search").text = "پیام"
            compare(menu.current.id, 18)
            keyClick(Qt.Key_Escape)
            compare(Live.panel, "")
        }
    }
}
