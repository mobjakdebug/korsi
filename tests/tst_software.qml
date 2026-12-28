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
        name: "Software"
        when: windowShown
        property var view
        readonly property var tools: view ? view.tools : null
        readonly property var prefs: ({language: "en", offline: false, mirror: "auto", finished: true})
        readonly property var runtimes: ({appimage: true, wine: true, deb: true, flatpakref: true})
        readonly property var stateData: ({prefs, sources: [], fedora: true, canApply: true, runtimes})
        readonly property var image: ({name: "بسته.AppImage", kind: "appimage", sha256: "a".repeat(64), bytes: 31000})
        SignalSpy { id: calls; signalName: "run"; target: test.tools }
        function control(name) {
            const child = findChild(view, name)
            verify(!!child, name)
            return child
        }
        function init() {
            failOnWarning(/.*/)
            F.Style.reduceMotion = true
            host.width = 946; host.height = 778
            view = createTemporaryObject(window, host)
            tools.software = true; tools.page = "install"; tools.portal = true
            tools.start("state"); compare(tools.request.software, true)
            tools.complete(stateData)
            tryVerify(() => control("nav-install").activeFocus)
            calls.clear()
        }
        function cleanup() { view = null }
        function inspect(file) {
            tools.installer = "/home/کاربر/" + file.name
            control("review-installer").click()
            compare(tools.pending, "inspect"); compare(tools.request.path, tools.installer)
            tools.complete({file})
            tryVerify(() => control("cancel-review").activeFocus)
            verify(control("file-digest").text.includes(file.sha256))
            verify(!tools.estimable)
            tools.start("estimate"); verify(!tools.pending)
        }
        function test_picker_drop_and_rpm() {
            for (const list of [[], ["file:///one", "file:///two"], ["https://example.org/a.exe"],
                               ["file://remote/one.deb"], ["file:///tmp/a%00.exe"], ["file:///tmp/%ff"]])
                verify(!tools.acceptDrop(list))
            verify(tools.acceptDrop(["file:///tmp/%D8%A8%20%23.AppImage"]))
            compare(control("installer-path").text, "/tmp/ب #.AppImage"); compare(calls.count, 0)
            keyClick(Qt.Key_O, Qt.ControlModifier)
            compare(tools.pending, "choose"); verify(tools.request.installer)
            tools.complete({cancelled: true}); compare(tools.installer, "/tmp/ب #.AppImage")
            control("browse-installer").click(); tools.complete({path: "/tmp/example.RPM"})
            control("review-installer").click(); compare(tools.pending, "local")
            tools.complete({error: "signature"}); verify(!tools.review)
            verify(tools.message.includes("Signature rejected"))
        }
        function test_drop_never_negotiates_a_move_or_starts_an_install() {
            const area = control("installer-drop")
            const event = {hasUrls: true, urls: ["file:///tmp/Demo%20file.exe"],
                           supportedActions: Qt.MoveAction, accepted: true, action: null,
                           accept: function(action) { this.action = action; this.accepted = true }}
            area.offer(event); verify(!event.accepted)
            area.offer(event, true); compare(event.action, null); compare(tools.installer, "")
            event.supportedActions = Qt.MoveAction | Qt.CopyAction
            area.offer(event); compare(event.action, Qt.CopyAction); compare(tools.installer, "")
            area.offer(event, true); verify(event.accepted); compare(tools.installer, "/tmp/Demo file.exe")
            event.urls.push("file:///tmp/second.exe")
            area.offer(event, true); verify(!event.accepted); compare(tools.installer, "/tmp/Demo file.exe")
            compare(tools.error, "fileDrop"); compare(calls.count, 0)
        }
        function test_signed_local_downgrade_is_read_only_in_both_languages() {
            const pkg = {name: "korsi", arch: "x86_64", version: "0.4.0~dev.3-1.fc45", repo: "local", sha256: "b".repeat(64)}
            for (const language of ["en", "fa"]) {
                tools.prefs = Object.assign({}, prefs, {language, offline: true})
                tools.installer = "/home/کاربر/کرسی.rpm"
                control("review-installer").click(); compare(tools.pending, "local")
                tools.complete({package: pkg, change: "older", installed: ["0.5.0~dev.1-1.fc45"]})
                tryVerify(() => control("cancel-review").activeFocus)
                verify(control("package-action").text.includes(language === "en" ? "newer" : "جدیدتری"))
                if (language === "fa") verify(control("installed-versions").text.includes("\u20660.5.0~dev.1-1.fc45\u2069"))
                verify(!control("confirm-review").enabled)
                verify(!control("estimate-total").visible)
                tools.confirm(); verify(!tools.pending)
                verify(control("cancel-review").Accessible.description.includes("DNF5"))
                keyClick(Qt.Key_Space); verify(!tools.review)
            }
            compare(calls.count, 2)
        }
        function test_missing_wine_estimate_does_not_authorize_or_drop_an_installer() {
            const pkg = {name: "wine", arch: "x86_64", version: "11.0-3.fc44", repo: "fedora", download: 11885, size: 0}
            const routes = {fedora: "auto", updates: "auto"}
            const path = "/home/example/نمونه.exe"
            tools.installer = path
            tools.info = Object.assign({}, stateData, {runtimes: {}})
            control("format-wine").click()
            compare(tools.pending, "details")
            compare(tools.request.name, "wine")
            tools.complete({package: pkg, routes, installed: [], change: "install"})
            tryVerify(() => control("cancel-review").activeFocus)
            keyClick(Qt.Key_Tab); keyClick(Qt.Key_Space)
            compare(tools.pending, "estimate")
            compare(tools.request, {prefs, kind: "install", package: pkg, routes, installed: []})
            verify(!tools.acceptDrop(["file:///tmp/another.rpm"]))
            tools.confirm(); compare(calls.count, 2)
            tools.complete({count: 189, bytes: 475004928, disk: 2147483648})
            const result = control("estimate-result")
            tryVerify(() => control("estimate-total").visualFocus)
            verify(result.visible && result.text.includes("189 packages") && result.text.includes("453 MiB"))
            verify(!tools.available("exe") && tools.canConfirm)
            keyClick(Qt.Key_Escape)
            tryVerify(() => control("nav-install").activeFocus)
            compare(control("installer-path").text, path)
            compare(calls.count, 2)
        }
        function test_image_add_open_remove() {
            tools.prefs = Object.assign({}, prefs, {offline: true})
            inspect(image); verify(tools.canConfirm)
            compare(control("review-file-name").text, "\u200e" + image.name)
            compare(tools.fileLabel("Demo.exe"), "Demo.exe")
            compare(tools.fileLabel("/خانه/پوشه/نمونه.msi").replace(/\u200e/g, ""), "/خانه/پوشه/نمونه.msi")
            verify(!tools.acceptDrop(["file:///tmp/second.deb"]))
            keyClick(Qt.Key_Escape); compare(calls.count, 1); verify(!tools.review)
            inspect(image); control("confirm-review").click()
            compare(tools.pending, "install"); verify(tools.request.approved)
            compare(tools.request.path, "/home/کاربر/" + image.name)
            keyClick(Qt.Key_Escape); compare(tools.pending, "install")
            tools.complete({items: [image], skipped: 0}); compare(tools.page, "library")
            control("library-open").click(); tools.confirm(); compare(tools.request.operation, "open")
            compare(JSON.parse(JSON.stringify(tools.request.file)), image)
            tools.complete({started: true}); verify(tools.notice.includes("Launch"))
            control("library-remove").click(); verify(control("confirm-review").destructive)
            tools.confirm(); compare(tools.pending, "manage"); compare(tools.request.operation, "remove")
            tools.complete({items: [], skipped: 0}); compare(tools.library.items.length, 0)
        }
        function test_curated_development_and_rtl_navigation() {
            tools.go("apps")
            verify(control("app-firefox").visible && control("developer-collection").visible)
            control("developer-collection").click()
            verify(control("app-python3").activeFocus)
            keyClick(Qt.Key_Right); verify(control("app-rust").activeFocus)
            keyClick(Qt.Key_Down); verify(control("app-nodejs").activeFocus)
            tools.prefs = Object.assign({}, prefs, {language: "fa"})
            keyClick(Qt.Key_Left); verify(control("app-java-25-openjdk-devel").activeFocus)
            host.width = 398; host.height = 380
            tools.filter = "پايتون"; wait(0)
            verify(control("app-python3").visible && control("app-python3-pip").visible)
            verify(control("app-python3-pip").y > control("app-python3").y)
            compare(calls.count, 0)
            control("app-python3").click(); compare(tools.pending, "details")
            compare(tools.request.name, "python3"); verify(!tools.request.approved)
        }
        function test_package_paging_keyboard_late_results_and_review() {
            tools.go("apps"); control("category-all").click()
            const first = tools.searchKey
            const index = {total: 25, date: "2026-12-28"}
            const rows = Array.from({length: 24}, (_, i) => ({id: "lib" + i}))
            tools.receivePage(first, {index, count: 25, rows})
            verify(control("catalog-search").activeFocus)
            keyClick(Qt.Key_Down); verify(control("package-lib0").activeFocus)
            keyClick(Qt.Key_PageDown); compare(tools.packageOffset, 24)
            verify(control("catalog-search").activeFocus)
            tools.receivePage(first, {index, count: 25, rows}); compare(tools.hits, null)
            const row = {id: "lib24", version: "1.0-1", arch: "noarch", repo: "updates", bytes: 2048, summary: "Example"}
            tools.receivePage(tools.searchKey, {index, count: 25, rows: [row]})
            verify(control("package-lib24").Accessible.description.includes("2 KiB"))
            keyClick(Qt.Key_PageUp); compare(tools.packageOffset, 0)
            tools.filter = "foo"; const stale = tools.searchKey
            tools.filter = "lib24"; tools.receivePage(stale, {index, count: 0, rows: []})
            compare(tools.hits, null)
            tools.receivePage(tools.searchKey, {index, count: 1, rows: [row]})
            verify(!control("custom-package").visible)
            compare(calls.count, 0)
            keyClick(Qt.Key_Down); keyClick(Qt.Key_Return)
            compare(tools.pending, "details"); compare(tools.request, {prefs, name: "lib24"})
            tools.complete({error: "missing"}); compare(tools.review, null)
            compare(tools.filter, "lib24")
        }
        function test_catalog_refresh_cancel_stale_search_and_safe_mode() {
            tools.go("apps"); tools.filter = "new-pkg"
            const first = tools.searchKey
            tools.receivePage(first, {index: {total: 67222}, count: 0, rows: []})
            verify(control("custom-package").visible)
            control("refresh-catalog").click(); compare(tools.pending, "refresh")
            verify(tools.canStop); tools.cancel(); tools.complete({index: {total: 1}})
            compare(tools.catalog.total, 67222); compare(tools.searchKey, first)
            const routes = {fedora: "cache", updates: "cache"}
            tools.prefs = Object.assign({}, prefs, {offline: true})
            compare(control("refresh-catalog").text, "Read cache")
            control("refresh-catalog").click(); verify(tools.request.prefs.offline)
            tools.complete({index: {total: 67223, routes}})
            verify(tools.notice.includes("Local cache")); verify(tools.searchKey !== first)
            tools.receivePage(first, {index: {total: 1}, count: 0, rows: []})
            compare(tools.catalog.total, 67223); compare(tools.hits, null)
            tools.info = Object.assign({}, stateData, {safe: true, restricted: true})
            verify(!control("refresh-catalog").visible)
            tools.start("refresh"); compare(calls.count, 2)
            tools.info = Object.assign({}, stateData, {fedora: false})
            tools.filter = "rust"; control("app-rust").click()
            compare(calls.count, 2); verify(tools.notice.includes("rust"))
        }
        function test_ubuntu_setup_both_tools_and_fresh_file_review() {
            const file = Object.assign({}, image, {name: "سلام.deb", kind: "deb"})
            const box = {name: "distrobox", arch: "noarch", version: "1-2", repo: "fedora"}
            const engine = {name: "podman", arch: "x86_64", version: "5-3", repo: "updates"}
            tools.info = Object.assign({}, stateData, {runtimes: {}})
            inspect(file); verify(!tools.canConfirm && control("setup-runtime").visible)
            const path = tools.installer
            control("setup-runtime").click(); compare(tools.review, null)
            compare(tools.request, {prefs, name: "distrobox", ubuntu: true})
            tools.complete({package: box, companion: engine, routes: {fedora: "auto", updates: "auto"}, installed: [], change: "install"})
            verify(control("cancel-review").Accessible.description.includes("distrobox + podman"))
            control("estimate-total").click(); compare(tools.request.companion, engine)
            verify(!tools.request.approved); tools.complete({count: 24, bytes: 28311552, disk: 90177536})
            tools.confirm(); compare(tools.pending, "apply"); compare(tools.request.companion, engine)
            verify(!tools.request.path && !tools.request.file)
            tools.complete({present: true, runtimes: {deb: true, podman: true, distrobox: true}})
            compare(tools.page, "install"); compare(tools.installer, path); compare(calls.count, 4)
            verify(!tools.canConfirm && tools.available("deb"))
            control("review-installer").click(); compare(tools.pending, "inspect")
            tools.complete({file}); verify(tools.canConfirm && !control("setup-runtime").visible)
            tools.cancel(); tools.info = Object.assign({}, stateData, {runtimes: {distrobox: true}})
            control("format-deb").click(); compare(tools.request, {prefs, name: "podman", ubuntu: false})
        }
        function test_compatibility_gates() {
            for (const kind of ["msi", "exe", "deb", "flatpakref"]) {
                const file = Object.assign({}, image, {kind, name: "Demo." + kind})
                inspect(file); verify(tools.canConfirm)
                if (kind === "flatpakref") verify(control("file-explanation").text.includes("remain after cancellation or removal"))
                tools.prefs = Object.assign({}, prefs, {offline: true}); verify(!tools.canConfirm)
                verify(control("file-blocked").text.includes("Low-data"))
                verify(control("cancel-review").Accessible.description.includes(control("file-blocked").text))
                tools.prefs = prefs; tools.info = Object.assign({}, stateData, {runtimes: {}})
                verify(!tools.canConfirm); verify(control("file-blocked").text.includes("Requires") || control("file-blocked").text.includes("Wine"))
                tools.info = Object.assign({}, stateData, {restricted: true}); verify(!tools.canConfirm)
                verify(control("cancel-review").Accessible.description.includes("disabled in this session"))
                tools.info = stateData; tools.cancel()
            }
            tools.info = Object.assign({}, stateData, {safe: true, restricted: true})
            inspect(image); verify(!tools.canConfirm); tools.confirm(); verify(!tools.pending)
        }
        function test_catalog_and_narrow_rtl() {
            tools.info = Object.assign({}, stateData, {runtimes: {}})
            keyClick(Qt.Key_1, Qt.ControlModifier); compare(tools.page, "apps")
            tools.filter = "wine"; compare(control("catalog-search").text, "wine"); verify(control("app-wine").visible)
            compare(calls.count, 0); keyClick(Qt.Key_3, Qt.ControlModifier)
            compare(tools.pending, "library"); tools.complete({items: [], skipped: 0})
            tools.go("install"); host.width = 398; host.height = 380
            tools.prefs = Object.assign({}, prefs, {language: "fa"}); wait(0)
            verify(control("nav-install").mapToItem(view, 0, 0).x > 300)
            inspect(image); verify(control("file-explanation").text.includes("کتابخانه"))
            keyClick(Qt.Key_PageDown); verify(control("utility-scroll").contentY > 0)
            keyClick(Qt.Key_Escape); verify(!tools.review)
            keyClick(Qt.Key_F, Qt.ControlModifier); verify(control("catalog-search").activeFocus)
        }
    }
}
