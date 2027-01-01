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
    Component { id: bootScene; BootReport { fa: false } }
    function bootData(changes) {
        return Object.assign({emergency: false, kernel_panic: false, device_timeouts: 0, failed_units: 0,
                              audit_start_failures: 0, dependency_failures: 0, dracut_generator_error: false,
                              mounts_seen: [], login_prompt: false}, changes)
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
    function test_wide_stage_survives_resize_and_language_switch() {
        view.progress = {phase: "installing", current: 23, total: 494, package: "test.x86_64"}
        const pane = part("content")
        const art = findChild(view.contentItem, "install-art")
        for (const [w, h] of [[1280, 800], [380, 350], [1024, 768], [1920, 1080]]) {
            view.width = w; view.height = h
            for (const lang of [false, true]) {
                view.fa = lang
                verify(waitForPolish(view))
                compare(part("bar").value, 23)
                verify(part("close").visible && !part("count").truncated)
                if (w < 900) {
                    compare(art.width, w)
                } else {
                    compare(art.height, h)
                    verify(lang ? art.x >= pane.x + pane.width : art.x + art.width <= pane.x)
                    verify(pane.contentHeight <= pane.height && part("bar").width > 540)
                    verify(part("heading").size >= 30)
                }
            }
        }
    }
    function test_boot_snapshot_keeps_the_interruption_even_after_login() {
        const report = bootData({emergency: true, device_timeouts: 4, dependency_failures: 9,
                                 audit_start_failures: 1, login_prompt: true, dracut_generator_error: true})
        const boot = createTemporaryObject(bootScene, null, { report: report })
        verify(!!boot)
        tryVerify(() => boot.visible)
        boot.width = 380; boot.height = 350
        function row(name) { return findChild(boot.contentItem, "boot-" + name) }
        for (const fa of [false, true]) {
            boot.fa = fa
            compare(row("heading").text, fa ? "حالت اضطراری ثبت شد" : "Emergency mode recorded")
            verify(row("heading").warning && row("heading").message.includes(row("detail").text))
            verify(row("prompt").text.includes(fa ? "دیده شد" : "seen"))
            verify(row("mounts").text.includes(fa ? "دیده نشد" : "none seen"))
            verify(row("generator").visible && row("generator").text.includes("dracut"))
            verify(row("timeouts").text.endsWith(fa ? "۴" : "4"))
            verify(row("dependencies").text.endsWith(fa ? "۹" : "9"))
            verify(row("units").text.endsWith(fa ? "۰" : "0"))
            verify(row("audit").text.endsWith(fa ? "۱" : "1"))
            for (const key of ["heading", "detail", "prompt", "mounts", "generator", "audit", "scope", "hint"]) {
                const text = row(key)
                verify(!text.truncated, key)
                compare(text.Accessible.name, text.text)
                tryCompare(text, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
            }
            const pane = row("content")
            verify(waitForPolish(boot))
            tryVerify(() => pane.contentHeight > pane.height)
            verify(row("hint").height <= row("hint").parent.height)
            pane.pageScroll(1)
            verify(pane.contentY > 0)
            pane.pageScroll(-1)
            compare(pane.contentY, 0)
            for (let i = 0; i < 4; ++i) pane.pageScroll(1)
            verify(row("scope").mapToItem(pane, 0, row("scope").height).y <= pane.height)
            pane.contentY = 0
        }
        boot.width = 680; boot.height = 680
        for (const lang of [false, true]) {
            boot.fa = lang
            verify(waitForPolish(boot))
            const pane = row("content")
            verify(pane.contentHeight <= pane.height, `${pane.contentHeight} in ${pane.height}`)
        }
        boot.close()
    }
    function test_boot_snapshot_never_infers_success_from_silence_or_a_serial_prompt() {
        const boot = createTemporaryObject(bootScene, null, { report: bootData({}) })
        verify(!!boot)
        const title = findChild(boot.contentItem, "boot-heading")
        const mounts = findChild(boot.contentItem, "boot-mounts")
        compare(title.text, "No serial login prompt recorded")
        verify(!findChild(boot.contentItem, "boot-generator").visible)
        boot.report = bootData({login_prompt: true, mounts_seen: ["/boot", "/boot/efi", "/home"], dracut_generator_error: true})
        compare(title.text, "Serial login prompt recorded")
        verify(title.message.includes("VM display"))
        verify(findChild(boot.contentItem, "boot-generator").visible)
        for (const lang of [true, false]) {
            boot.fa = lang
            verify(mounts.text.endsWith("\u2066/boot, /boot/efi, /home\u2069"))
            verify(!mounts.truncated)
        }
        for (const key of ["device_timeouts", "failed_units", "dependency_failures", "audit_start_failures"]) {
            const fields = {login_prompt: true}
            fields[key] = 1
            boot.report = bootData(fields)
            compare(title.text, "Startup errors recorded")
            verify(title.warning)
        }
        boot.report = bootData({emergency: true, kernel_panic: true})
        compare(title.text, "Kernel panic recorded")
        verify(title.warning && title.message.includes("both disk images"))
        boot.close()
    }
    function test_startup_explains_the_wait_and_never_shows_an_installation_verdict() {
        view.width = 380; view.height = 350
        view.progress = {phase: "startup", task: "waiting"}
        view.startup = true
        const startup = part("startup").item
        const title = findChild(startup, "startup-heading")
        const detail = findChild(startup, "startup-detail")
        const consoleNote = findChild(startup, "startup-console")
        const pane = part("content")
        verify(startup && title && detail && consoleNote)
        for (const fa of [false, true]) {
            view.fa = fa
            const headings = []
            for (const task of ["waiting", "linux", "fedora", "anaconda", "checks", "media", "planner", "reviewed", "stopped", "summary"]) {
                view.progress = {phase: "startup", task: task}
                verify(waitForPolish(view))
                verify(!headings.includes(title.text), title.text)
                headings.push(title.text)
                compare(view.warning, task === "stopped")
                for (const label of [title, detail, consoleNote]) {
                    verify(!!label.text && !label.truncated)
                    compare(label.Accessible.name, label.text)
                    compare(/[\u0600-\u06ff]/.test(label.text), fa)
                    tryCompare(label, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
                }
                verify(!part("bar").visible && !part("guide").active && !part("heading").visible)
            }
            verify(consoleNote.text.includes(fa ? "آزمون کوتاه" : "short trials"))
            compare(title.message, title.text + " " + consoleNote.text)
            const pages = Math.ceil(pane.contentHeight / (pane.height * 0.8))
            for (let i = 0; i < pages; ++i) pane.pageScroll(1)
            verify(consoleNote.mapToItem(pane, 0, consoleNote.height).y <= pane.height + 1)
            for (let i = 0; i < pages; ++i) pane.pageScroll(-1)
            for (const phase of ["attention", "unavailable"]) {
                view.progress = {phase: phase}
                verify(view.warning && !headings.includes(title.text))
            }
            view.progress = {phase: "passed"}
            verify(!view.showGuide && !part("guide").active && !part("heading").visible)
        }
    }
    function test_forma_return_reveals_the_new_heading_without_rewinding_repeated_updates() {
        view.width = 380; view.height = 350
        view.progress = {phase: "startup", task: "planner"}
        view.startup = true
        const pane = part("content")
        const title = findChild(part("startup").item, "startup-heading")
        const detail = findChild(part("startup").item, "startup-detail")
        for (const fa of [false, true]) {
            view.fa = fa
            for (const task of ["planner", "reviewed", "summary", "planner", "stopped"]) {
                view.progress = {phase: "startup", task: task, reason: task === "stopped" ? "no-draft" : ""}
                verify(waitForPolish(view))
                compare(pane.contentY, 0)
                verify(title.mapToItem(pane, 0, 0).y >= 0)
                if (task === "planner" || task === "reviewed") {
                    pane.pageScroll(1)
                    const offset = pane.contentY
                    verify(offset > 0)
                    view.progress = {phase: "startup", task: task}
                    verify(waitForPolish(view))
                    compare(pane.contentY, offset)
                }
            }
            for (const task of ["planner", "reviewed"]) {
                view.progress = {phase: "startup", task: task}
                compare(title.message, title.text + " " + detail.text)
                verify(title.announceOnOpen)
                const terms = task === "planner"
                    ? (fa ? ["پایان بازبینی", "لغو", "دوباره"] : ["Finish review", "Cancel", "do not press"])
                    : (fa ? ["هیچ تنظیمی", "کنسول سریال"] : ["no settings", "serial console"])
                for (const term of terms) verify(detail.text.includes(term), term)
            }
        }
    }
    function test_only_the_first_summary_can_open_the_manual_steps_during_startup() {
        const button = part("toggle-steps")
        const steps = part("steps")
        const pane = part("content")
        view.startup = true
        view.width = 380; view.height = 350
        for (const task of ["waiting", "checks", "planner", "reviewed", "stopped", "error", "summary"]) {
            view.progress = {phase: "startup", task: task}
            compare(button.visible, task === "summary")
            verify(!steps.active && !steps.item && part("startup").visible)
        }
        for (const fa of [false, true]) {
            view.fa = fa
            const label = button.text
            compare(button.Accessible.name, label)
            verify(waitForPolish(view))
            pane.pageScroll(1); verify(pane.contentY > 0)
            button.click()
            verify(waitForPolish(view))
            compare(pane.contentY, 0)
            verify(button.text !== label && steps.item && steps.visible && !part("startup").active)
            verify(!part("heading").visible && !part("bar").visible && !view.showGuide)
            verify(!part("note").visible && !view.warning && !view.standaloneGuide)
            compare(view.progress.task, "summary")
            pane.pageScroll(1); verify(pane.contentY > 0)
            button.click()
            compare(pane.contentY, 0)
            compare(button.text, label)
            verify(!steps.active && !steps.item && part("startup").visible)
        }
        button.click()
        view.progress = {phase: "attention"}
        verify(view.warning && !button.visible && !steps.item && !view.stepsOpen)
        view.progress = {phase: "startup", task: "summary"}
        verify(!view.showSteps)
        view.startup = false
        for (const phase of ["guide", "installing", "finish", "passed", "unavailable"]) {
            view.progress = {phase: phase}
            verify(!button.visible && !steps.active)
        }
    }
    function test_standalone_install_guide_is_bilingual_and_keeps_serial_examples_literal() {
        view.progress = {phase: "steps"}
        view.width = 380; view.height = 350
        const guide = part("steps").item
        const pane = part("content")
        verify(guide && view.showSteps && !part("toggle-steps").visible)
        verify(!part("bar").visible && !part("heading").visible && !part("note").visible)
        verify(!part("guide").active && !part("startup").active && !view.warning)
        const examples = {target: "[x] DISK: 20 GiB (vda)", keep: "[ ] DISK: 512 MiB (vdb)",
                          total: "1 disk selected; 20 GiB capacity; 20 GiB free",
                          check: 'python3 -B iso/vm_test.py check-writes "$work"'}
        const step = name => findChild(guide, "steps-" + name)
        for (const fa of [false, true]) {
            view.fa = fa
            verify(waitForPolish(view))
            for (const name of Object.keys(examples)) {
                const item = step(name)
                compare(item.text, "\u2066" + examples[name] + "\u2069")
                compare(item.Accessible.name, examples[name])
                verify(!item.truncated && item.paintedWidth <= item.width + 1, name)
            }
            for (const name of ["heading", "scope", "disks", "space", "user", "host", "confirm"]) {
                const item = step(name)
                compare(item.Accessible.name, item.text)
                compare(/[\u0600-\u06ff]/.test(item.text), fa)
                tryCompare(item, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
                verify(!item.truncated && item.paintedWidth <= item.width + 1, name)
            }
            verify(step("scope").text.includes(fa ? "آزمون کوتاه" : "short trials"))
            verify(step("disks").text.includes("Select all"))
            for (const label of ["Use All Space", "Use Free Space", "Btrfs"]) verify(step("space").text.includes(label))
            for (const label of ["Create user", "Use password", "Administrator"]) verify(step("user").text.includes(label))
            const last = step("confirm")
            verify(last.text.includes(fa ? "ادامه ندهید" : "Stop if"))
            verify(last.text.includes(fa ? "\u2066b\u2069" : "press b"))
            verify(pane.contentHeight > pane.height)
            const pages = Math.ceil(pane.contentHeight / (pane.height * 0.8))
            for (let i = 0; i < pages; ++i) pane.pageScroll(1)
            verify(last.mapToItem(pane, 0, last.height).y <= pane.height + 1)
            for (let i = 0; i < pages; ++i) pane.pageScroll(-1)
            compare(pane.contentY, 0)
        }
    }
    function test_stopped_review_translates_known_reasons_and_hides_unexpected_text() {
        view.width = 380; view.height = 350
        view.startup = true
        const startup = part("startup").item
        const detail = findChild(startup, "startup-detail")
        const note = findChild(startup, "startup-console")
        for (const fa of [false, true]) {
            view.fa = fa
            view.progress = {phase: "startup", task: "stopped"}
            const legacy = detail.text
            for (const reason of ["no-draft", "session", "account", "console", "runtime", "display", "compositor", "window",
                                   "media", "packages", "offline", "probe", "target", "preservation", "changed", "writes", "draft"]) {
                view.progress = {phase: "startup", task: "stopped", reason: reason}
                verify(waitForPolish(view))
                verify(view.warning && !part("guide").active && !part("bar").visible)
                const heading = findChild(startup, "startup-heading")
                compare(heading.message, heading.text + " " + detail.text + " " + note.text)
                verify(detail.text !== legacy && !detail.truncated, reason)
                compare(/[\u0600-\u06ff]/.test(detail.text), fa)
                tryCompare(detail, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
                verify(note.text.includes(fa ? "ادامه ندهید" : "Do not continue"))
            }
            view.progress = {phase: "startup", task: "stopped", reason: "private text"}
            compare(detail.text, legacy)
            view.progress = {phase: "startup", task: "summary", reason: "writes"}
            verify(!view.warning && detail.text.includes(fa ? "حساب" : "account"))
        }
    }
    function test_accessible_stage_messages_exclude_packages_and_merge_the_instructions() {
        const heading = part("heading")
        const note = part("note")
        const bar = part("bar")
        for (const fa of [false, true]) {
            view.fa = fa
            for (const phase of ["reading", "installing", "configuring", "verified", "finish", "poweroff", "passed", "attention", "unavailable"]) {
                view.progress = {phase: phase, package: "private.name", current: 1, total: 494}
                compare(heading.Accessible.name, heading.text)
                compare(heading.Accessible.role, Accessible.Heading)
                compare(heading.Accessible.ignored, false)
                compare(note.Accessible.name, note.text)
                compare(bar.Accessible.ignored, phase !== "installing")
                const important = ["reading", "finish", "attention", "unavailable"].includes(phase)
                compare(heading.message, heading.text + (important ? " " + note.text : ""))
                verify(!heading.message.includes("private.name"))
            }
        }
        view.startup = true
        verify(heading.Accessible.ignored && note.Accessible.ignored && bar.Accessible.ignored)
    }
    function test_local_copy_explains_the_wait_in_both_languages_without_a_percentage() {
        view.width = 380; view.height = 350
        const heading = part("heading")
        const note = part("note")
        const pane = part("content")
        view.progress = {phase: "reading", current: 93, total: 100, package: "private.name"}
        for (const fa of [false, true]) {
            view.fa = fa
            verify(heading.text.includes(fa ? "آفلاین" : "offline"))
            verify(note.text.includes("Downloading"))
            verify(note.text.includes(fa ? "اینترنت لازم نیست" : "No internet is needed"))
            verify(note.text.includes(fa ? "شمارندهٔ بسته‌ها" : "package count"))
            verify(!/[0-9۰-۹%٪]|private/.test(heading.message))
            tryCompare(note, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
            tryVerify(() => pane.contentHeight <= pane.height)
            verify(!note.truncated && !heading.truncated && !part("bar").visible)
            compare(part("package").text, "")
        }
        view.progress = {phase: "installing", current: 1, total: 494, package: "app.noarch"}
        verify(!note.text.includes("Downloading") && part("bar").visible)
        compare(part("bar").Accessible.name, "بستهٔ ۱ از ۴۹۴")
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
    function test_guide_needs_a_host_pass_and_disappears_if_the_log_changes() {
        const guide = part("guide")
        for (const phase of ["installing", "configuring", "verified", "finish", "poweroff", "attention"]) {
            view.progress = {phase: phase}
            verify(!guide.active && !guide.item)
        }
        view.progress = {phase: "passed"}
        verify(guide.visible && guide.item && !view.standaloneGuide)
        compare(part("heading").text, "Installation checks passed")
        view.progress = {phase: "unavailable"}
        verify(!guide.visible && !guide.item && view.warning)
    }
    function test_standalone_guide_has_no_verdict_and_keeps_literal_keys_in_both_languages() {
        view.width = 380; view.height = 350
        view.progress = {phase: "guide"}
        compare(part("heading").text, "Start your desktop")
        verify(view.standaloneGuide && !part("bar").visible && !view.warning)
        const pane = part("content")
        const guide = part("guide").item
        const commands = ["niri-session", "Super+D", "korsi setup", "korsi session"]
        for (const fa of [false, true]) {
            view.fa = fa
            verify(waitForPolish(view))
            const quit = findChild(guide, "login-quit")
            verify(quit.y > 0 && pane.contentHeight > pane.height)
            for (let i = 0; i < commands.length; ++i) {
                const command = findChild(guide, "login-command-" + (i + 1))
                const detail = findChild(guide, "login-detail-" + (i + 1))
                compare(command.text, "\u2066" + commands[i] + "\u2069")
                compare(command.Accessible.name, commands[i])
                compare(detail.Accessible.name, detail.text)
                compare(detail.Accessible.role, Accessible.StaticText)
                compare(/[\u0600-\u06ff]/.test(detail.text), fa)
                verify(!command.truncated && !detail.truncated)
                tryCompare(command, "effectiveHorizontalAlignment", fa ? Text.AlignRight : Text.AlignLeft)
            }
            verify(findChild(guide, "login-detail-2").text.includes("Foot"))
            verify(findChild(guide, "login-detail-3").text.includes("Ctrl+L"))
            verify(findChild(guide, "login-detail-4").text.includes("Alt+Shift+Space"))
            verify(quit.text.includes("Alt+Shift+E") && quit.text.includes("Super+Shift+E"))
            compare(quit.Accessible.name, quit.text)
            verify(quit.text.includes("Foot") && quit.text.includes(fa ? "\u2066exit\u2069" : "Type exit"))
            verify(!quit.truncated)
            const pages = Math.ceil(pane.contentHeight / (pane.height * 0.8))
            for (let i = 0; i < pages; ++i) pane.pageScroll(1)
            verify(quit.mapToItem(pane, 0, quit.height).y <= pane.height + 1)
            for (let i = 0; i < pages; ++i) pane.pageScroll(-1)
            compare(pane.contentY, 0)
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
