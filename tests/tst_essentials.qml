import QtQuick
import QtTest
import "../essentials"
import "../forma" as F

Item {
    id: host
    width: 946; height: 778
    Component { id: window; Hub { anchors.fill: parent } }
    TestCase {
        id: test
        name: "Essentials"
        when: windowShown
        property var view
        readonly property var tools: view ? view.tools : null
        readonly property var prefs: ({language: "en", offline: false, mirror: "auto", finished: false})
        readonly property var sources: [
            {id: "iut", host: "repo.iut.ac.ir", country: "IR"},
            {id: "kernel", host: "mirrors.kernel.org", country: "Global"}
        ]
        readonly property var stateData: ({prefs, sources, jalali: [1405, 10, 7], date: "2026-12-28", fedora: true, canApply: true})
        readonly property var pkg: ({name: "foot", arch: "x86_64", version: "1.28.0-1.fc45", repo: "fedora", download: 420237, size: 907934})
        readonly property var routes: ({fedora: "iut", updates: "auto"})
        readonly property var disk: ({available: 10, used: 20, total: 32})
        readonly property var old: ({revision: "1234", files: ["normal/file.png"], bytes: 4096, more: false, skipped: 0})
        readonly property var empty: ({revision: "0000", files: [], bytes: 0, more: false, skipped: 0})
        SignalSpy { id: calls; signalName: "run"; target: test.tools }
        SignalSpy { id: close; signalName: "close"; target: test.tools }
        SignalSpy { id: chooser; signalName: "dismissChooser"; target: test.tools }
        SignalSpy { id: stopped; signalName: "stopRead"; target: test.tools }

        function control(id) {
            const item = findChild(view, id)
            verify(!!item, "Missing " + id)
            return item
        }
        function init() {
            failOnWarning(/.*/)
            F.Style.reduceMotion = true
            host.width = 946
            host.height = 778
            view = createTemporaryObject(window, host)
            tools.portal = true
            tools.backend = true
            tools.start("state")
            tools.complete(stateData)
            tryVerify(() => control("nav-setup").activeFocus)
            close.clear(); calls.clear(); chooser.clear(); stopped.clear()
        }
        function cleanup() { view = null }
        function saved(key, value) {
            compare(tools.pending, "save")
            compare(tools.request.prefs[key], value)
            tools.complete({prefs: tools.request.prefs})
            wait(0)
        }
        function report(held) {
            return {system: disk, home: disk, cachePath: "/home/test/.cache", ready: held ? empty : old,
                held: held ? old : empty, completed: 1, failed: 0}
        }
        function test_offline_start_and_bilingual_navigation() {
            compare(calls.count, 0)
            verify(tools.date.includes("7 Dey 1405"))
            function finishFits() {
                const action = control("finish-setup")
                return action.mapToItem(view, 0, action.height).y <= view.height
            }
            tryVerify(finishFits)
            keyClick(Qt.Key_L, Qt.ControlModifier)
            saved("language", "fa")
            verify(tools.date.includes("۷ دی ۱۴۰۵"))
            verify(control("nav-setup").mapToItem(view, 0, 0).x > host.width / 2)
            tools.go("setup")
            wait(0); verify(finishFits())
            keyClick(Qt.Key_Down)
            compare(tools.page, "network")
            verify(control("nav-network").Accessible.description.includes("چپ"))
            keyClick(Qt.Key_Left)
            verify(control("read-connection").activeFocus)
            keyClick(Qt.Key_Space)
            compare(tools.pending, "connection")
            tools.complete({known: true, connected: true, enabled: true, wifi: true, metered: true, connectivity: "portal"})
            keyClick(Qt.Key_F6)
            keyClick(Qt.Key_Home)
            compare(tools.page, "setup")
            control("finish-setup").click()
            saved("finished", true)
            compare(tools.page, "apps")
            tools.go("setup")
            tools.firstRun = true
            tools.start("state")
            tools.complete(Object.assign({}, stateData, {prefs: tools.prefs}))
            compare(tools.page, "apps")
            compare(tools.fa, true)
        }
        function test_mirrors_test_save_undo_and_offline() {
            keyClick(Qt.Key_3, Qt.ControlModifier)
            compare(tools.page, "mirrors")
            compare(calls.count, 0)
            keyClick(Qt.Key_Right)
            verify(control("compare-mirrors").activeFocus)
            keyClick(Qt.Key_Space)
            compare(tools.pending, "test")
            verify(!control("compare-mirrors").enabled)
            tools.complete({sources: [Object.assign({}, sources[0], {fedora: "current", updates: "mismatch", ms: 238}),
                Object.assign({}, sources[1], {fedora: "offline", updates: "offline", ms: null})]})
            verify(control("mirror-iut").badge.includes("out of sync"))
            verify(!control("mirror-kernel").enabled)
            control("mirror-iut").click()
            saved("mirror", "iut")
            verify(control("mirror-iut").checked)
            control("reset-mirrors").click()
            saved("mirror", "auto")
            tools.go("network")
            control("low-data").accessibleToggleAction()
            saved("offline", true)
            tools.go("mirrors")
            verify(!control("compare-mirrors").enabled)
            calls.clear(); tools.start("test"); compare(calls.count, 0)
        }
        function test_safe_mode_reads_only() {
            tools.start("state")
            tools.complete(Object.assign({}, stateData, {prefs: Object.assign({}, prefs, {offline: true}),
                safe: true, restricted: true, canApply: false}))
            tryVerify(() => control("nav-setup").activeFocus)
            verify(tools.message.includes("Safe mode"))
            calls.clear()
            verify(!control("finish-setup").enabled && !control("language").enabled)
            tools.save("mirror", "iut"); tools.start("test"); tools.start("choose")
            compare(calls.count, 0)
            tools.go("storage"); control("storage-scan").click(); tools.complete(report(true))
            tools.selectBatch("purge"); verify(!tools.review)
            compare(calls.count, 1)
        }
        function test_cancel_slow_checks_without_interrupting_changes() {
            for (const action of ["test", "connection", "details", "updates", "local", "scan"]) {
                stopped.clear()
                tools.start(action)
                verify(tools.message.includes("Esc"))
                verify(control("close-hub").enabled)
                keyClick(Qt.Key_Escape)
                verify(!control("close-hub").enabled)
                tools.cancel()
                compare(stopped.count, 1)
                compare(tools.pending, action)
                tools.complete({package: pkg, routes, installed: [], change: "install"})
                verify(!tools.locked && !tools.review && !tools.stopping)
                verify(tools.message.includes("cancelled"))
            }
            stopped.clear()
            tools.start("details", {name: pkg.name})
            tools.complete({package: pkg, routes, installed: [], change: "install"})
            tools.confirm()
            keyClick(Qt.Key_Escape)
            compare(tools.pending, "apply")
            verify(!control("close-hub").enabled)
            tools.complete({present: true})
            tools.start("scan"); tools.complete(report(true))
            tools.selectBatch("purge"); tools.confirm(); tools.cancel()
            compare(tools.pending, "purge")
            compare(stopped.count, 0)
            compare(close.count, 0)
        }
        function test_catalog_search_persian_and_review() {
            keyClick(Qt.Key_F, Qt.ControlModifier)
            const input = control("catalog-search")
            verify(input.activeFocus)
            input.text = "فايل"; input.textEdited()
            verify(!!control("app-Thunar"))
            verify(!findChild(view, "app-firefox"))
            input.text = "Wayland term"; input.textEdited()
            compare(calls.count, 0)
            keyClick(Qt.Key_Down)
            verify(control("app-foot").activeFocus)
            keyClick(Qt.Key_Return)
            compare(tools.pending, "details")
            compare(tools.request.name, "foot")
            tools.complete({package: pkg, routes, installed: [], change: "install"})
            tryVerify(() => control("cancel-review").activeFocus)
            verify(control("confirm-review").enabled)
            keyClick(Qt.Key_F, Qt.ControlModifier)
            verify(control("cancel-review").activeFocus)
            keyClick(Qt.Key_3, Qt.ControlModifier)
            compare(tools.page, "apps")
            keyClick(Qt.Key_Escape)
            compare(tools.review, null)
            compare(calls.count, 1)
            compare(close.count, 0)
            compare(control("catalog-search").text, "Wayland term")
            keyClick(Qt.Key_F, Qt.ControlModifier)
            compare(control("catalog-search").selectedText, "Wayland term")
            control("app-foot").click()
            tools.complete({package: pkg, routes, installed: [], change: "install"})
            control("confirm-review").click()
            compare(tools.pending, "apply")
            verify(tools.request.approved)
            compare(tools.request.package, pkg)
            compare(tools.request.kind, "install")
            tools.confirm(); compare(calls.count, 3)
            tools.complete({present: false})
            verify(tools.notice.includes("unconfirmed"))
        }
        function test_estimate_uses_review_without_approval_and_requires_separate_confirmation() {
            tools.go("apps")
            control("category-tools").click()
            tools.start("estimate")
            compare(calls.count, 0)
            control("app-foot").click()
            tools.complete({package: pkg, routes, change: "install", installed: []})
            tryVerify(() => control("cancel-review").activeFocus)
            const estimate = control("estimate-total")
            const total = control("estimate-result")
            verify(estimate.visible && !total.visible)
            verify(estimate.Accessible.description.includes("No downloads"))
            compare(calls.count, 1)
            keyClick(Qt.Key_Tab)
            verify(estimate.activeFocus)
            keyClick(Qt.Key_Space)
            compare(tools.pending, "estimate")
            compare(tools.request, {prefs, kind: "install", package: pkg, installed: [], routes})
            verify(tools.canStop && !tools.canConfirm)
            verify(!estimate.enabled && !control("confirm-review").enabled)
            compare(control("close-hub").Accessible.name, "Cancel check")
            tools.confirm(); tools.start("estimate"); tools.save("offline", true)
            compare(calls.count, 2)
            tools.complete({count: 2, bytes: 5242880, disk: 13631488})
            tryVerify(() => estimate.activeFocus && estimate.visualFocus)
            verify(total.visible && total.text.includes("2 packages") && total.text.includes("5 MiB") && total.text.includes("13 MiB"))
            verify(estimate.Accessible.description.includes(total.text))
            verify(tools.canConfirm)
            keyClick(Qt.Key_Tab)
            verify(control("confirm-review").activeFocus)
            keyClick(Qt.Key_Space)
            compare(tools.pending, "apply")
            compare(tools.request.package, pkg)
            verify(tools.request.approved && !tools.request.estimate)
            compare(calls.count, 3)
            tools.complete({present: false})
            verify(!tools.review)
        }
        function test_estimate_cancel_retry_and_unavailable_preserve_review() {
            tools.go("updates")
            const installed = ["1.27.0-1.fc45"]
            control("check-updates").click()
            tools.complete({updates: [pkg], routes, installed: {"foot.x86_64": installed}, changes: ["upgrade"]})
            control("upgrade-foot").click()
            tryVerify(() => control("cancel-review").activeFocus)
            const estimate = control("estimate-total")
            const total = control("estimate-result")
            keyClick(Qt.Key_Tab)
            keyClick(Qt.Key_Space)
            compare(tools.request, {prefs, kind: "upgrade", package: pkg, installed, routes})
            keyClick(Qt.Key_Escape)
            compare(stopped.count, 1)
            tools.complete({count: 1, bytes: 1048576, disk: -1024})
            verify(!total.visible && tools.message.includes("cancelled"))
            tryVerify(() => estimate.activeFocus)
            keyClick(Qt.Key_Space)
            tools.complete({count: 1, bytes: 1048576, disk: -1024})
            verify(total.text.includes("1 package ") && total.text.includes("1 KiB freed"))
            for (const error of ["cache", "timeout", "unavailable", "estimate"]) {
                estimate.click()
                verify(!total.visible)
                tools.complete({error})
                verify(!total.visible && tools.message.includes("No estimate"))
                verify(tools.canConfirm && tools.review.pkg === pkg && !!tools.updates)
            }
            for (const result of [{}, {count: 0, bytes: 1024, disk: 0}, {count: 1, bytes: -1, disk: 1024},
                                  {count: 1, bytes: 1024, disk: "unknown"}]) {
                estimate.click(); tools.complete(result)
                verify(!total.visible && tools.message.includes("No estimate"))
            }
            estimate.click(); tools.complete({error: "changed"})
            verify(!tools.review && !tools.updates && !tools.canConfirm)
            verify(tools.message.includes("changed"))
            tryVerify(() => control("nav-updates").activeFocus)
        }
        function test_estimate_compact_persian_cache_only_and_stale_preferences() {
            host.width = 398; host.height = 380
            tools.prefs = Object.assign({}, prefs, {language: "fa", offline: true})
            tools.go("apps")
            control("category-tools").click()
            control("app-foot").click()
            const cached = {fedora: "cache", updates: "cache"}
            tools.complete({package: pkg, routes: cached, installed: [], change: "install"})
            tryVerify(() => control("cancel-review").activeFocus)
            keyClick(Qt.Key_Tab)
            const estimate = control("estimate-total")
            const total = control("estimate-result")
            verify(estimate.activeFocus && estimate.text.includes("برآورد"))
            verify(waitForPolish(host.Window.window))
            keyClick(Qt.Key_Space)
            compare(tools.request.routes, cached)
            verify(tools.request.prefs.offline)
            verify(waitForPolish(host.Window.window))
            tools.complete({count: 189, bytes: 475004928, disk: 2147483648})
            verify(waitForPolish(host.Window.window))
            tryVerify(() => estimate.activeFocus && estimate.visualFocus)
            verify(total.visible && total.text.includes("۱۸۹ بسته") && total.text.includes("۴۵۳ مبی‌بایت") && total.text.includes("۲ گیبی‌بایت"))
            compare(total.lineCount, 3)
            compare(estimate.Accessible.description, total.Accessible.name)
            verify(!tools.canConfirm && !control("confirm-review").enabled)
            const pane = control("utility-scroll")
            tryVerify(() => estimate.mapToItem(pane, 0, 0).y >= 0 && total.mapToItem(pane, 0, total.height).y <= pane.height)
            verify(total.contentWidth <= total.width + 1 && !total.truncated)
            tools.confirm(); verify(!tools.pending)
            estimate.click(); tools.complete({error: "conflict"})
            verify(!tools.review && !tools.ready && control("reload").visible)
        }
        function test_local_file_chooser_and_signature_failure() {
            tools.go("apps")
            control("app-mode-local").click()
            control("browse-rpm").click()
            compare(tools.pending, "choose")
            keyClick(Qt.Key_Escape)
            compare(chooser.count, 1)
            tools.complete({cancelled: true})
            verify(!control("check-rpm").enabled)
            control("browse-rpm").click()
            tools.complete({path: "/example/test.rpm"})
            compare(control("rpm-path").text, "/example/test.rpm")
            control("check-rpm").click()
            compare(tools.pending, "local")
            tools.complete({error: "signature"})
            compare(tools.review, null)
            verify(tools.message.includes("Signature rejected"))
            tools.prefs = Object.assign({}, prefs, {offline: true})
            control("check-rpm").click()
            tools.complete({package: Object.assign({}, pkg, {repo: "local", sha256: "abc", download: 0}), installed: [], change: "install"})
            verify(!control("estimate-total").visible)
            tools.start("estimate"); verify(!tools.pending)
            verify(tools.canConfirm)
            tools.confirm(); compare(tools.request.path, "/example/test.rpm")
            tools.complete({present: true}); verify(tools.notice.includes("installed"))
        }
        function test_older_and_equivalent_catalog_packages_are_review_only() {
            tools.go("apps")
            control("category-tools").click()
            for (const change of ["older", "installed"]) {
                control("app-foot").click()
                const version = change === "older" ? "1.30.0-1.fc45" : "0:" + pkg.version
                tools.complete({package: pkg, routes, change, installed: [version]})
                verify(control("package-action").text.includes(change === "older" ? "newer" : "already"))
                verify(control("cancel-review").Accessible.description.includes(control("package-action").text))
                verify(!control("confirm-review").enabled)
                verify(!control("estimate-total").visible)
                tools.start("estimate"); verify(!tools.pending)
                tools.confirm(); verify(!tools.pending)
                keyClick(Qt.Key_Escape); verify(!tools.review)
            }
            compare(calls.count, 2)
            control("app-foot").click()
            tools.complete({package: pkg, routes, installed: []})
            verify(!tools.canConfirm); verify(control("package-action").text.includes("unavailable")); tools.cancel()
            control("app-foot").click()
            tools.complete({package: pkg, routes, change: "upgrade", installed: ["1.27.0-1.fc45"]})
            verify(tools.canConfirm); tools.confirm()
            tools.complete({error: "downgrade"})
            verify(tools.message.includes("blocked the downgrade"))
        }
        function test_update_paging_selection_and_limits() {
            tools.go("updates")
            control("check-updates").click()
            const items = []
            for (let i = 0; i < 15; i++) items.push(Object.assign({}, pkg, {name: "pkg" + i}))
            const installed = {"pkg13.x86_64": ["1.27.0-1.fc45"], "pkg0.x86_64": ["1.26.0-2.fc45"],
                               "pkg12.x86_64": ["1.27.0-1.fc45", "1.30.0-1.fc45"]}
            const changes = items.map((item, index) => index === 12 ? "older" : "upgrade")
            tools.complete({updates: items, routes, installed, changes})
            control("upgrade-pkg1").click()
            verify(!tools.canConfirm); verify(control("package-action").text.includes("No installed"))
            tools.cancel()
            control("next-updates").click()
            control("upgrade-pkg12").click()
            verify(!tools.canConfirm); verify(control("package-action").text.includes("newer"))
            tools.confirm(); verify(!tools.pending); tools.cancel()
            control("upgrade-pkg13").click()
            compare(control("installed-versions").text, "Installed: 1.27.0-1.fc45")
            verify(tools.canConfirm)
            tools.confirm()
            compare(tools.request.kind, "upgrade")
            compare(tools.request.package.name, "pkg13")
            compare(tools.request.installed, installed["pkg13.x86_64"])
            tools.complete({error: "changed"})
            compare(tools.updates, null)
            verify(!tools.canConfirm)
            tools.prefs = Object.assign({}, prefs, {offline: true})
            control("check-updates").click(); tools.complete({updates: items, routes, installed, changes})
            control("upgrade-pkg0").click()
            verify(!tools.canConfirm)
            verify(control("cancel-review").Accessible.description.includes("Low-data mode"))
            tools.cancel(); tools.go("apps")
            control("category-tools").click()
            control("app-foot").click(); tools.complete({package: pkg, routes, installed: [], change: "install"})
            verify(!tools.canConfirm)
            tools.info = Object.assign({}, stateData, {canApply: false})
            verify(control("cancel-review").Accessible.description.includes("Wayland, Foot and sudo"))
        }
        function test_storage_two_reviews_recovery_and_conflict() {
            tools.go("storage"); compare(calls.count, 0)
            control("storage-scan").click(); compare(tools.pending, "scan")
            tools.complete(report(false))
            control("review-hold").click(); compare(calls.count, 1)
            verify(!control("estimate-total").visible)
            compare(control("batch-list").text, old.files[0])
            control("confirm-review").click(); compare(tools.pending, "hold")
            compare(tools.request.revision, old.revision)
            tools.complete(report(true)); compare(calls.count, 2)
            control("review-purge").click(); verify(control("confirm-review").destructive)
            tryVerify(() => control("cancel-review").activeFocus)
            keyClick(Qt.Key_Space); compare(calls.count, 2)
            control("review-restore").click(); control("confirm-review").click()
            compare(tools.pending, "restore"); tools.complete(report(false))
            control("review-hold").click(); tools.confirm(); tools.complete({error: "storage"})
            verify(!tools.storage && !tools.review)
            tools.info = Object.assign({}, stateData, {restricted: true})
            control("storage-scan").click(); tools.complete(report(true))
            verify(!control("review-purge").enabled)
            tools.selectBatch("purge"); verify(!tools.review)
        }
        function test_narrow_window_and_stale_preferences() {
            host.width = 398; host.height = 380
            for (const language of ["en", "fa"]) {
                tools.prefs = Object.assign({}, prefs, {language})
                for (const row of tools.pages) {
                    tools.go(row.id); view.focusNav(); wait(0)
                    const target = control("nav-" + row.id)
                    verify(target.activeFocus && !!target.Accessible.name)
                    keyClick(language === "fa" ? Qt.Key_Left : Qt.Key_Right)
                    verify(!target.activeFocus)
                    const active = view.editor
                    const pt = active.mapToItem(view, 0, 0)
                    verify(pt.x >= 0 && pt.x + active.width <= host.width, row.id + " at " + pt.x)
                    verify(pt.y >= 0 && pt.y + active.height <= host.height, row.id + " at " + pt.y)
                }
            }
            control("language").click(); tools.complete({error: "conflict"})
            verify(!tools.ready && control("reload").visible)
            control("reload").click(); tools.complete(stateData)
            verify(tools.ready)
        }
        function test_keyboard_review_large_batch() {
            host.height = 380
            const files = Array.from({length: 128}, (_, i) => "normal/" + String(i).padStart(32, "0") + ".png")
            const state = report(false)
            state.ready = Object.assign({}, state.ready, {files})
            tools.go("storage")
            control("storage-scan").click(); tools.complete(state)
            control("review-hold").click()
            tryVerify(() => control("cancel-review").activeFocus)
            compare(control("batch-list").text.split("\n").length, 4)
            keyClick(Qt.Key_Tab)
            verify(control("expand-batch").activeFocus)
            keyClick(Qt.Key_Space)
            tryVerify(() => control("cancel-review").activeFocus)
            compare(control("batch-list").text, files.join("\n"))
            const pane = control("utility-scroll")
            // The focused button moves before the column's implicit height
            // catches up. PageDown must run against the expanded document.
            tryVerify(() => pane.contentHeight > pane.height * 3)
            verify(waitForPolish(host.Window.window))
            const initial = pane.contentY
            keyClick(Qt.Key_PageDown)
            verify(pane.contentY > initial)
            keyClick(Qt.Key_PageUp)
            fuzzyCompare(pane.contentY, initial, 1)
            keyClick(Qt.Key_Escape)
            verify(!tools.review)
            compare(calls.count, 1)
        }
    }
}
