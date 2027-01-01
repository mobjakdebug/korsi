import QtQuick
import QtTest
import "../iso"
import "../forma" as F

Item {
    id: host
    width: 780; height: 630
    Component {
        id: panel
        InstallReview { anchors.fill: parent; account: "aurora"; preview: true; fa: false }
    }
    TestCase {
        id: test
        name: "InstallationReview"
        when: windowShown
        property var view
        SignalSpy { id: requests; signalName: "recordRequested"; target: test.view }
        SignalSpy { id: closed; signalName: "dismiss"; target: test.view }
        function part(name) {
            const control = findChild(view, "review-" + name)
            verify(!!control, name)
            return control
        }
        function init() {
            failOnWarning(/.*/)
            F.Style.reduceMotion = true
            host.width = 780; host.height = 630
            view = createTemporaryObject(panel, host)
            tryVerify(() => part("target").activeFocus)
            requests.clear(); closed.clear()
        }
        function cleanup() { view = null }
        function review() {
            keyClick(Qt.Key_Space)
            verify(view.chosen && !view.reviewing)
            keyClick(Qt.Key_Tab); verify(part("cancel").activeFocus)
            keyClick(Qt.Key_Tab); verify(part("next").activeFocus)
            keyClick(Qt.Key_Space)
            verify(view.reviewing && !view.acknowledged && !part("next").enabled)
            verify(part("back").activeFocus)
        }
        function test_destination_has_no_default_and_protected_disk_is_inert() {
            verify(!view.chosen && !part("next").enabled)
            compare(part("target").Accessible.role, Accessible.CheckBox)
            verify(part("target").Accessible.description.includes("/dev/vda"))
            mouseClick(part("preserved"))
            verify(!view.chosen && !part("next").enabled)
            mouseClick(part("target")); verify(part("next").enabled)
            mouseClick(part("target")); verify(!part("next").enabled)
            view.next(); verify(!view.reviewing)
            keyClick(Qt.Key_Escape); compare(closed.count, 1)
            compare(requests.count, 0)
        }
        function test_back_revokes_acknowledgement_and_preview_cannot_record() {
            review()
            view.next(); compare(requests.count, 0)
            part("acknowledge").click(); verify(part("next").enabled)
            keyClick(Qt.Key_Escape)
            verify(!view.reviewing && !view.acknowledged && part("target").activeFocus)
            part("next").click(); verify(!part("next").enabled)
            part("acknowledge").click(); part("next").click()
            verify(view.done && view.sampleDone)
            verify(part("instructions").text.includes("No VM"))
            keyClick(Qt.Key_Space); compare(closed.count, 1); compare(requests.count, 0)
        }
        function test_live_review_requires_separate_acknowledgement() {
            view.preview = false
            review()
            keyClick(Qt.Key_Tab); verify(part("language").activeFocus)
            keyClick(Qt.Key_Tab); verify(findChild(view, "install-fullscreen").activeFocus)
            keyClick(Qt.Key_Tab); verify(part("acknowledge").activeFocus)
            keyClick(Qt.Key_Space); verify(part("next").enabled)
            compare(requests.count, 0)
            part("next").click(); compare(requests.count, 1)
            verify(!view.acknowledged && !view.done && !part("next").enabled)
            view.outcome = "recorded"
            verify(part("instructions").text.includes("zero writes"))
            part("next").click(); compare(closed.count, 1); compare(requests.count, 1)
        }
        function test_resize_preserves_the_review_and_mirrors_both_disks() {
            host.width = 1280; host.height = 800
            const pane = part("content")
            const art = findChild(view, "install-art")
            for (const fa of [false, true]) {
                view.fa = fa
                waitForPolish(pane.body)
                verify(pane.contentHeight <= pane.height && !view.chosen)
                verify(fa ? art.x >= pane.x + pane.width : art.x + art.width <= pane.x)
                verify(part("target").width > 700 && part("preserved").visible)
            }
            review()
            part("acknowledge").click()
            for (const [w, h] of [[380, 370], [1024, 768], [1920, 1080], [1280, 800]]) {
                host.width = w; host.height = h
                view.fa = !view.fa
                waitForPolish(pane.body)
                verify(view.reviewing && view.acknowledged && part("summary").visible)
                if (w >= 960) verify(pane.contentHeight <= pane.height, `${w}: ${pane.contentHeight} in ${pane.height}`)
            }
            keyClick(Qt.Key_Escape)
            verify(!view.acknowledged && part("target").activeFocus)
            compare(requests.count, 0)
        }
        function test_failed_check_and_cancellation_never_approve() {
            view.preview = false
            review()
            part("cancel").click(); compare(closed.count, 1); compare(requests.count, 0)
            part("acknowledge").click(); part("next").click()
            view.outcome = "failed"
            verify(view.failed && part("instructions").text.includes("Do not press b"))
            verify(!part("acknowledge").visible && !part("back").visible)
            part("next").click(); compare(closed.count, 2); compare(requests.count, 1)
        }
        function test_persian_and_compact_keyboard_review() {
            host.width = 380; host.height = 370
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(view.fa && part("heading").text.includes("مقصد"))
            verify(part("target").Accessible.description.includes("\u2066/dev/vda\u2069"))
            verify(part("language").x < host.width / 2)
            review()
            const pane = part("content")
            tryVerify(() => pane.contentHeight > pane.height)
            keyClick(Qt.Key_PageDown); verify(pane.contentY > 0)
            keyClick(Qt.Key_PageUp); compare(pane.contentY, 0)
            keyClick(Qt.Key_Tab); keyClick(Qt.Key_Tab)
            const box = part("acknowledge")
            verify(box.activeFocus)
            tryVerify(() => pane.contentY > 0 && box.mapToItem(pane, 0, box.height).y <= pane.height + 1)
            keyClick(Qt.Key_Space); verify(view.acknowledged)
            verify(part("next").x + part("next").width <= part("back").x)
            keyClick(Qt.Key_L, Qt.ControlModifier)
            verify(!view.fa && view.acknowledged && view.reviewing)
            keyClick(Qt.Key_W, Qt.ControlModifier)
            compare(closed.count, 1); compare(requests.count, 0)
        }
    }
}
