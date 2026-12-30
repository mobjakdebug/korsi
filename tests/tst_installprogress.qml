import QtQuick
import QtTest
import "../iso"

TestCase {
    id: test
    name: "InstallationProgress"
    when: windowShown
    property var view
    Component {
        id: scene
        Progress { fa: false; progress: ({phase: "preparing"}) }
    }
    function init() {
        failOnWarning(/.*/)
        view = createTemporaryObject(scene, null)
        verify(!!view)
        tryVerify(() => view.visible)
    }
    function cleanup() {
        view.close()
        view = null
    }
    function part(name) {
        const item = findChild(view.contentItem, "progress-" + name)
        verify(!!item, name)
        return item
    }
    function test_only_installation_uses_the_bar_and_last_package_is_not_success() {
        const bar = part("bar")
        for (const phase of ["preparing", "storage", "reading"]) {
            view.progress = {phase: phase}
            verify(!bar.visible && !view.warning)
        }
        view.progress = {phase: "installing", package: "foot.x86_64", current: 494, total: 494}
        verify(bar.visible)
        compare(bar.position, 1)
        compare(bar.Accessible.name, "Package 494 of 494")
        verify(part("note").text.includes("final checks follow"))
        for (const phase of ["configuring", "verified", "finish", "poweroff", "passed", "attention", "unavailable"]) {
            view.progress = {phase: phase}
            verify(!bar.visible)
            compare(part("package").text, "")
            compare(part("heading").text.includes("passed"), phase === "passed")
            compare(view.warning, phase === "attention" || phase === "unavailable")
        }
    }
    function test_final_configuration_replaces_the_count_and_clears_stale_names() {
        view.progress = {phase: "configuring", package: "grub2-common.noarch"}
        verify(!part("bar").visible && part("configuring").visible)
        compare(part("configuring").text, "\u2066grub2-common.noarch\u2069")
        verify(part("note").text.includes("after the last package"))
        view.fa = true
        verify(part("note").text.includes("آخرین بسته"))
        view.progress = {phase: "configuring"}
        verify(!part("configuring").visible)
        compare(part("configuring").text, "")
        view.progress = {phase: "verified"}
        verify(!part("configuring").visible && !part("bar").visible)
    }
    function test_setup_headings_change_in_both_languages_and_never_show_raw_tasks() {
        view.width = 380; view.height = 350
        for (const persian of [false, true]) {
            view.fa = persian
            const headings = []
            for (const task of ["system", "bootloader", "certificates", "network", "users", "addons", "scripts", "initramfs"]) {
                view.progress = {phase: "configuring", task: task}
                const title = part("heading").text
                verify(!headings.includes(title), title)
                headings.push(title)
                compare(/[\u0600-\u06ff]/.test(title), persian)
                verify(!part("configuring").visible && !part("bar").visible)
                compare(part("note").text.includes("initramfs"), task === "initramfs")
            }
            view.progress = {phase: "configuring", task: "unexpected message"}
            compare(part("heading").text, headings[0])
        }
    }
    function test_compact_persian_progress_is_mirrored_with_a_literal_package_name() {
        view.width = 380; view.height = 350
        const rpm = "google-noto-sans-arabic-vf-fonts.noarch"
        view.progress = {phase: "installing", package: rpm, current: 123, total: 494}
        view.fa = true
        const pane = part("content")
        tryVerify(() => pane.height > 0 && pane.contentHeight > pane.height)
        verify(part("heading").text.includes("نصب"))
        verify(part("count").text.includes("۱۲۳"))
        compare(part("package").text, "\u2066" + rpm + "\u2069")
        const bar = part("bar")
        verify(bar.mirrored)
        verify(part("close").x < view.width / 2)
        pane.pageScroll(1); verify(pane.contentY > 0)
        pane.pageScroll(-1); compare(pane.contentY, 0)
        view.fa = false
        compare(part("count").text, "Package 123 of 494")
        verify(!bar.mirrored)
        part("close").click()
        verify(!view.visible)
    }
}
