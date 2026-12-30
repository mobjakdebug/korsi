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
            tryVerify(() => part("review-target").activeFocus)
            printed.clear(); closed.clear()
        }
        function cleanup() { view = null }
        function openLayout() {
            keyClick(Qt.Key_Space)
            keyClick(Qt.Key_Tab); verify(part("plan-cancel").activeFocus)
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
            keyClick(Qt.Key_Escape); compare(closed.count, 1); compare(printed.count, 0)
        }
        function test_return_deselect_and_cancel() {
            openLayout()
            keyClick(Qt.Key_Escape)
            verify(!view.layout && part("review-target").activeFocus)
            keyClick(Qt.Key_Space); verify(!part("plan-next").enabled)
            openLayout(); part("plan-cancel").click()
            compare(closed.count, 1); compare(printed.count, 0)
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
