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
            compare(control("catalog-search").text, "wine")
            control("custom-package").click()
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
            tryVerify(() => control("nav-apps").activeFocus)
            compare(control("catalog-search").text, "wine")
            tools.go("install")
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
            control("format-wine").click(); compare(tools.page, "apps")
            compare(control("catalog-search").text, "wine"); verify(control("custom-package").visible)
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
