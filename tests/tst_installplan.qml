import QtQuick
import QtTest
import "../iso"
import "../forma" as F

Item {
    id: host
    width: 780; height: 640
    Component {
        id: panel
        InstallPlan { anchors.fill: parent; sample: true; fa: false }
    }
    TestCase {
        id: test
        name: "InstallationPlan"
        when: windowShown
        property var view
        SignalSpy { id: printed; signalName: "printPlan"; target: test.view }
        SignalSpy { id: closed; signalName: "dismiss"; target: test.view }
        function part(name) {
            const control = findChild(view, name)
            verify(!!control, name)
            return control
        }
        function init() {
            failOnWarning(/.*/)
            F.Style.reduceMotion = true
            host.width = 780; host.height = 640
            view = createTemporaryObject(panel, host)
            tryVerify(() => part("plan-next").activeFocus)
            verify(view.welcome && !part("review-target").visible && !part("review-target").checked)
            keyClick(Qt.Key_Space)
            verify(view.picking && part("review-target").activeFocus)
            printed.clear(); closed.clear()
        }
        function cleanup() { view = null }
        function openLayout() {
            keyClick(Qt.Key_Space)
            keyClick(Qt.Key_Tab); verify(part("plan-cancel").activeFocus)
            keyClick(Qt.Key_Tab); verify(part("plan-back").activeFocus)
            keyClick(Qt.Key_Tab); verify(part("plan-next").activeFocus)
            keyClick(Qt.Key_Space)
            verify(part("plan-back").activeFocus && part("plan-layout").visible)
            verify(part("plan-heading").text.includes("/dev/vda"))
            verify(part("plan-safety").text.includes("/dev/vdb"))
            compare(printed.count, 0)
        }
        function test_protected_disk_cannot_enable_the_layout() {
            verify(part("plan-note").text.includes("sample"))
            mouseClick(part("review-preserved"))
            verify(!part("plan-next").enabled)
            view.next(); verify(!view.layout)
            view.sample = false
            verify(part("plan-note").text.includes("may still contain data"))
            verify(!part("review-target").checked)
            keyClick(Qt.Key_Escape); verify(view.welcome); compare(closed.count, 0)
            keyClick(Qt.Key_Escape); compare(closed.count, 1); compare(printed.count, 0)
        }
        function test_language_choice_and_back_to_welcome_reset_the_destination() {
            keyClick(Qt.Key_Space); verify(part("review-target").checked)
            part("plan-back").click()
            verify(view.welcome && !part("review-target").checked && part("plan-next").activeFocus)
            verify(part("welcome-safety").text.includes("sample disks"))
            keyClick(Qt.Key_K, Qt.ControlModifier)
            verify(view.welcome && !view.testingKeys)
            part("plan-persian").click()
            verify(view.fa && part("plan-persian").checked && !part("plan-english").checked)
            verify(part("welcome-heading").text.includes("کرسی"))
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(!view.fa && part("plan-english").checked)
            part("plan-next").click()
            verify(view.picking && part("review-target").activeFocus && !part("plan-next").enabled)
            part("plan-back").click(); part("plan-cancel").click()
            compare(closed.count, 1); compare(printed.count, 0)
        }
        function test_return_deselect_and_cancel() {
            openLayout()
            keyClick(Qt.Key_Escape)
            verify(!view.layout && part("review-target").activeFocus)
            keyClick(Qt.Key_Space); verify(!part("plan-next").enabled)
            openLayout(); part("plan-cancel").click()
            compare(closed.count, 1); compare(printed.count, 0)
        }
        function test_keyboard_is_optional_and_separate_from_storage() {
            keyClick(Qt.Key_Backtab, Qt.ShiftModifier)
            verify(part("plan-keyboard").activeFocus)
            keyClick(Qt.Key_Space)
            const exercise = part("keyboard-exercise")
            verify(exercise.activeFocus && part("plan-note").text.includes("serial console"))
            verify(!part("review-target").visible && !part("plan-next").visible)
            keyClick("A"); keyClick("a")
            compare(exercise.matched, 2)
            keyClick(Qt.Key_V, Qt.ControlModifier)
            compare(exercise.matched, 2)
            keyClick("2")
            verify(exercise.mismatch && !exercise.matched)
            verify(part("keyboard-status").text.includes("No match"))
            keyClick(Qt.Key_Backspace)
            verify(!exercise.mismatch)
            for (const key of "Aa1!") keyClick(key)
            verify(exercise.complete && part("keyboard-status").text.includes("Match in Forma"))
            keyClick(Qt.Key_Return); keyClick(Qt.Key_Enter); view.next()
            verify(view.testingKeys && !view.layout)
            keyClick(Qt.Key_Escape)
            verify(!exercise.visible && !exercise.matched && !exercise.complete)
            verify(part("review-target").activeFocus && !part("review-target").checked)
            compare(printed.count, 0); compare(closed.count, 0)
            openLayout()
            keyClick(Qt.Key_K, Qt.ControlModifier)
            verify(view.layout && !view.testingKeys && !part("plan-keyboard").visible)
        }
        function test_keyboard_compact_rtl_selection_and_exit() {
            host.width = 380; host.height = 370
            view.sample = false; view.consoleSession = true
            keyClick(Qt.Key_Space)
            keyClick(Qt.Key_K, Qt.ControlModifier)
            const exercise = part("keyboard-exercise")
            verify(exercise.activeFocus && !part("plan-next").enabled)
            exercise.check("س")
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(view.fa && part("plan-note").text.includes("کنسول سریال"))
            compare(exercise.matched, 1)
            for (const letter of "لام") exercise.check(letter)
            verify(exercise.complete && part("keyboard-status").text.includes("درست بود"))
            const pane = part("plan-content")
            tryVerify(() => exercise.mapToItem(pane, 0, 0).y >= 0 &&
                             exercise.mapToItem(pane, 0, exercise.height).y <= pane.height + 1)
            view.next(); verify(view.testingKeys && !view.layout)
            keyClick(Qt.Key_Tab); verify(part("plan-cancel").activeFocus)
            keyClick(Qt.Key_Tab); verify(part("plan-back").activeFocus)
            verify(part("plan-back").x + part("plan-back").width < part("plan-cancel").x)
            keyClick(Qt.Key_Space)
            verify(part("review-target").activeFocus && part("review-target").checked)
            part("plan-keyboard").click()
            verify(exercise.activeFocus && !exercise.matched)
            keyClick(Qt.Key_W, Qt.ControlModifier)
            compare(closed.count, 1); compare(printed.count, 0)
        }
        function test_console_session_explains_the_manual_handoff_in_both_languages() {
            host.width = 380; host.height = 370
            view.sample = false; view.consoleSession = true
            const note = part("plan-safety")
            verify(note.text.includes("Cancel stops"))
            openLayout()
            const next = part("plan-next")
            compare(next.text, "Finish review")
            for (const word of ["serial console", "Anaconda", "Use Free Space", "Btrfs", "no settings"])
                verify(note.text.includes(word))
            verify(part("plan-back").x + part("plan-back").width <= next.x)
            keyClick(Qt.Key_L, Qt.ControlModifier)
            compare(next.text, "پایان بازبینی")
            verify(note.text.includes("کنسول سریال") && note.text.includes("\u2066/dev/vdb\u2069"))
            verify(next.x + next.width <= part("plan-back").x)
            keyClick(Qt.Key_Tab); verify(next.activeFocus)
            keyClick(Qt.Key_Space); compare(printed.count, 1); compare(closed.count, 0)
        }
        function test_console_sizes_data() {
            const cases = []
            for (const [w, h] of [[640, 480], [921, 691], [1024, 768], [1152, 720], [1280, 800], [1920, 1080]]) {
                for (const fa of [false, true]) cases.push({tag: `${w}x${h}-${fa ? 'fa' : 'en'}`, w, h, fa})
            }
            return cases
        }
        function test_console_sizes(data) {
            host.width = data.w; host.height = data.h
            view.sample = false; view.consoleSession = true; view.fa = data.fa
            const pane = part("plan-content")
            const banner = part("install-banner")
            compare(banner.wide, data.w >= 900)
            verify(!part("install-fullscreen").visible)
            function checkText(item) {
                if (!item.visible) return
                if (item instanceof Text)
                    verify(!item.truncated && item.paintedWidth <= item.width + 1, item.text + " exceeds " + item.width)
                for (const child of item.children) checkText(child)
            }
            function fullyVisible(name) {
                const item = part(name)
                const top = item.mapToItem(pane, 0, 0).y
                verify(item.visible && top >= 0 && top + item.height <= pane.height + 1,
                       name + " extends to " + (top + item.height) + " of " + pane.height)
            }
            function page(items) {
                waitForPolish(pane.body)
                checkText(view)
                compare(pane.contentY, 0)
                for (const name of view.welcome ? ["plan-welcome"] : ["plan-heading", "plan-note", ...items, "plan-safety"])
                    fullyVisible(name)
                verify(pane.contentHeight <= pane.height, "Scroll range: " + (pane.contentHeight - pane.height))
                if (banner.wide) {
                    const art = part("install-art")
                    verify(art.width >= host.width * 0.31 && art.height === data.h)
                    verify(view.fa ? art.x >= pane.x + pane.width : art.x + art.width <= pane.x)
                }
            }
            view.back()
            page([])
            keyClick(Qt.Key_Space)
            const disks = ["review-target", "review-preserved"]
            page(disks)
            verify(!part("review-target").checked && !part("plan-next").enabled)
            keyClick(Qt.Key_K, Qt.ControlModifier)
            page(["keyboard-exercise"])
            keyClick(Qt.Key_Escape)
            openLayout()
            page(["plan-layout"])
            verify(part("plan-safety").text.includes("Use Free Space"))
            keyClick(Qt.Key_L, Qt.ControlModifier)
            page(["plan-layout"])
            verify(part("plan-safety").text.includes("Use Free Space"))
            keyClick(Qt.Key_Escape)
            page(disks)
            verify(part("review-target").activeFocus && part("review-target").checked)
            compare(printed.count, 0); compare(closed.count, 0)
        }
        function test_persian_compact_plan_needs_a_second_action() {
            host.width = 380; host.height = 370
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(view.fa && part("plan-heading").text.includes("دیسک"))
            openLayout()
            const pane = part("plan-content")
            tryVerify(() => pane.contentHeight > pane.height)
            keyClick(Qt.Key_PageDown); verify(pane.contentY > 0)
            keyClick(Qt.Key_PageUp); compare(pane.contentY, 0)
            const next = part("plan-next")
            verify(next.x + next.width <= part("plan-back").x)
            keyClick(Qt.Key_Tab); verify(next.activeFocus)
            keyClick(Qt.Key_Space); compare(printed.count, 1); compare(closed.count, 0)
        }
    }
}
