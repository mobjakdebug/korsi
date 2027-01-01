pragma ComponentBehavior: Bound
import QtQuick
import "../iso"

// preview_plan.py copies this test into a private sample-only preview tree.
InstallPlan {
    id: root
    property int step: -2

    function find(item: Item, name: string): var {
        if (item.objectName === name) return item
        for (const child of item.children) {
            const match = find(child, name)
            if (match) return match
        }
        return null
    }
    function fail(code: int) {
        const pane = find(root, "plan-content")
        console.error("Kiosk sample check", code, "page", page, "content", pane.contentHeight, "viewport", pane.height,
                      "focus", root.Window.window?.activeFocusItem?.objectName)
        Qt.exit(code)
    }
    function advance() {
        if (!sample || !visible) { Qt.exit(1); return }
        if (width !== 1024 || height !== 768) return
        const disk = find(root, "review-target")
        const next = find(root, "plan-next")
        const heading = find(root, "plan-heading")
        const exercise = find(root, "keyboard-exercise")
        const pane = find(root, "plan-content")
        if (!find(root, "install-banner").wide || pane.contentHeight > pane.height + 1) { fail(9); return }
        switch (step++) {
        case -2:
            if (!welcome || disk.visible || !next.enabled || !next.focus || fa) { fail(10); return }
            find(root, "plan-persian").click()
            break
        case -1:
            if (!fa || !find(root, "plan-persian").checked) { fail(11); return }
            find(root, "plan-english").click()
            next.click()
            break
        case 0:
            if (!picking || !disk.focus || disk.checked || next.enabled || layout || fa) { fail(2); return }
            find(root, "plan-keyboard").click()
            break
        case 1:
            if (!exercise.visible || !testingKeys || disk.visible || next.visible) { fail(6); return }
            for (const letter of "سلام") exercise.check(letter)
            break
        case 2:
            if (!exercise.complete) { fail(7); return }
            find(root, "plan-back").click()
            break
        case 3:
            if (exercise.matched || !disk.visible || disk.checked || next.enabled) { fail(8); return }
            disk.click()
            break
        case 4:
            if (!disk.checked || !next.enabled) { fail(3); return }
            next.click()
            break
        case 5:
            if (!layout || !heading.text.includes("Use free space on /dev/vda")) { fail(4); return }
            find(root, "review-language").click()
            break
        case 6:
            if (!fa || !heading.text.includes("فضای آزاد") || !heading.text.includes("/dev/vda")
                    || !find(root, "plan-safety").text.includes("/dev/vdb")
                    || next.x + next.width > find(root, "plan-back").x) { fail(5); return }
            next.click()
            break
        }
    }
    Connections {
        target: root.Window.window
        function onFrameSwapped() { Qt.callLater(root.advance) }
    }
}
