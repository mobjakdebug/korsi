pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Only for vm_test.py's fixed two-disk layout. No disk access or guest input.
HostShortcuts {
    id: root
    required property string account
    required property bool preview
    property string outcome: ""
    property bool fa: Qt.locale().name.split("_")[0] === "fa"
    readonly property alias chosen: disks.chosen
    property bool reviewing: false
    property bool acknowledged: false
    property bool sampleDone: false
    readonly property bool done: sampleDone || !!outcome
    readonly property bool failed: outcome === "failed"
    readonly property bool compact: width < 560 || height < 480
    signal recordRequested()
    signal dismiss()
    LayoutMirroring.enabled: fa
    LayoutMirroring.childrenInherit: true

    function tr(en: string, persian: string): string { return fa ? persian : en }
    function back() {
        if (!reviewing || done) { dismiss(); return }
        reviewing = false
        acknowledged = false
        pane.contentY = 0
        disks.control.forceActiveFocus(Qt.TabFocusReason)
    }
    function next() {
        if (done) { dismiss(); return }
        if (!chosen) return
        if (!reviewing) {
            reviewing = true
            pane.contentY = 0
            backButton.forceActiveFocus(Qt.TabFocusReason)
        } else if (acknowledged) {
            acknowledged = false
            if (preview) sampleDone = true
            else recordRequested()
        }
    }
    onDoneChanged: if (done) { pane.contentY = 0; proceed.forceActiveFocus(Qt.TabFocusReason) }
    Keys.onEscapePressed: event => { if (!event.isAutoRepeat) root.back() }
    onSwitchLanguage: root.fa = !root.fa
    onCloseRequested: root.dismiss()
    Shortcut { sequence: "PgDown"; onActivated: pane.pageScroll(1) }
    Shortcut { sequence: "PgUp"; onActivated: pane.pageScroll(-1) }

    component Copy: F.Label {
        width: parent.width
        size: mast.roomy ? 17 : mast.wide ? 16 : 14; color: F.Style.muted
        wrapMode: Text.Wrap; elide: Text.ElideNone
        horizontalAlignment: Text.AlignLeft
        lineHeight: 1.14
    }
    component Detail: Item {
        required property string caption
        required property string value
        width: parent.width
        implicitHeight: (root.width < 530 ? title.implicitHeight + 4 + content.implicitHeight
                                          : Math.max(title.implicitHeight, content.implicitHeight)) + 20
        Copy {
            id: title
            anchors { left: parent.left; top: parent.top; topMargin: 10 }
            width: root.width < 530 ? parent.width : 170
            text: parent.caption; size: mast.wide ? 15 : 13
        }
        Copy {
            id: content
            anchors { left: parent.left; leftMargin: root.width < 530 ? 0 : 178; right: parent.right
                      top: parent.top; topMargin: root.width < 530 ? 14 + title.height : 10 }
            text: parent.value; color: F.Style.text; weight: Font.Medium
        }
    }

    Rectangle { anchors.fill: parent; color: F.Style.bg }
    InstallBanner {
        id: mast
        fa: root.fa; compact: root.compact
        steps: [root.tr("Destination", "مقصد نصب"), root.tr("Review", "بازبینی"), root.tr("Result", "نتیجه")]
        step: root.done ? 2 : root.reviewing ? 1 : 0
        subtitle: root.preview ? root.tr("Preview  ·  Sample disks", "پیش‌نمایش  ·  دیسک‌های نمونه")
                               : root.tr("Offline installer  ·  Test VM", "نصب آفلاین  ·  ماشین مجازی آزمایشی")
        onSwitchLanguage: root.fa = !root.fa
    }

    InstallPane {
        id: pane
        objectName: "review-content"
        banner: mast; footer: actions
        // Focus can arrive before the first layout pass or a language change.
        // Reveal the control again once the column has its final geometry.
        function revealFocus() {
            if (checked.activeFocus) reveal(checked)
            else if (disks.control.activeFocus) reveal(disks.control)
        }
        onHeightChanged: Qt.callLater(revealFocus)
        Connections {
            target: pane.body
            function onPositioningComplete() { Qt.callLater(pane.revealFocus) }
        }
        Column {
            width: parent.width; spacing: 8
            Copy {
                objectName: "review-heading"
                Accessible.role: Accessible.Heading
                color: F.Style.text; size: root.compact ? 22 : mast.roomy ? 37 : mast.wide ? 31 : 27; weight: Font.DemiBold
                font.letterSpacing: root.fa ? 0 : -size * 0.025
                text: root.failed ? root.tr("Stop before installing", "نصب را شروع نکنید")
                    : root.sampleDone ? root.tr("Preview complete", "پایان پیش‌نمایش")
                    : root.done ? root.tr("Checks recorded", "بررسی‌ها ثبت شدند")
                    : root.reviewing ? root.tr("Review the installation", "بازبینی نصب")
                    : root.tr("Confirm the destination", "تأیید دیسک مقصد")
            }
            Copy {
                objectName: "review-instructions"
                color: root.failed ? F.Style.danger : F.Style.muted
                text: root.failed ? root.tr("The final check failed. Do not press b. See the host terminal for details.",
                                            "بررسی نهایی ناموفق بود. کلید b را نزنید. جزئیات را در پایانهٔ میزبان ببینید.")
                    : root.sampleDone ? root.tr("No VM was connected. No disk or installation settings changed.",
                                                "ماشین مجازی متصل نبود. هیچ دیسک یا تنظیمی تغییر نکرد.")
                    : root.done ? root.tr("Both disks still had zero writes and discards. Return to the same Anaconda summary. Press b only if you are ready to install.",
                                         "هیچ داده‌ای روی دیسک‌ها نوشته یا از آن‌ها حذف نشده بود. به همان صفحهٔ خلاصه در آناکوندا برگردید. فقط اگر آمادهٔ نصب هستید کلید b را بزنید.")
                    : root.preview ? root.tr("Try the two-disk review with sample data. This preview cannot start an installation.",
                                              "با داده‌های نمونه بازبینی دو دیسک را امتحان کنید. در این پیش‌نمایش امکان نصب وجود ندارد.")
                    : root.reviewing ? root.tr("Compare these choices with Anaconda. Recording the checks leaves installation paused.",
                                                "این گزینه‌ها را با آناکوندا مقایسه کنید. ثبت بررسی‌ها نصب را شروع نمی‌کند.")
                    : root.tr("Select the empty virtual disk you chose in Anaconda. Leave the disk with existing data untouched.",
                              "دیسک مجازی خالی را که در آناکوندا انتخاب کردید برگزینید. دیسک دارای داده را تغییر ندهید.")
            }
        }
        InstallDisks {
            id: disks
            visible: !root.reviewing && !root.done; width: parent.width; spacing: mast.wide ? 14 : pane.spacing
            fa: root.fa; wide: mast.wide; compact: root.compact
        }
        Copy {
            visible: !root.reviewing && !root.done
            text: root.tr("Read each disk row. Anaconda can preselect both disks even when Select all is clear.",
                          "در آناکوندا هر دو ردیف را بررسی کنید. حتی وقتی گزینهٔ «Select all» علامت ندارد، ممکن است هر دو دیسک انتخاب شده باشند.")
            size: mast.wide ? 16 : 13
        }
        Rectangle {
            objectName: "review-summary"
            width: parent.width; height: summary.height + (mast.wide ? 24 : 12); visible: root.reviewing && !root.done
            radius: 14; color: F.Style.panel; border.color: F.Style.border
            Column {
                id: summary
                anchors { left: parent.left; right: parent.right; margins: mast.wide ? 24 : 16; verticalCenter: parent.verticalCenter }
                spacing: mast.roomy ? 5 : 0
                Detail { caption: root.tr("Destination", "مقصد"); value: root.tr("/dev/vda  ·  20 GiB", "\u2066/dev/vda\u2069  ·  ۲۰ گیبی‌بایت") }
                Detail { caption: root.tr("Partitioning", "پارتیشن‌بندی"); value: root.tr("Use Free Space  ·  Btrfs", "استفاده از فضای آزاد  ·  Btrfs") }
                Detail { caption: root.tr("Keep unchanged", "بدون تغییر"); value: root.tr("/dev/vdb  ·  512 MiB", "\u2066/dev/vdb\u2069  ·  ۵۱۲ مِبی‌بایت") }
                Detail { caption: root.tr("Local administrator", "مدیر محلی"); value: "\u2066" + root.account + "\u2069" + root.tr("  ·  Password set", "  ·  گذرواژه تنظیم شده است") }
                Detail { caption: root.tr("Installation source", "منبع نصب"); value: root.tr("Korsi on Fedora 45  ·  Offline ISO", "کرسی روی فدورا ۴۵  ·  ایزوی آفلاین") }
            }
        }
        F.Tile {
            id: checked
            objectName: "review-acknowledge"
            width: parent.width; height: Math.max(46, statement.height + 16)
            visible: root.reviewing && !root.done
            text: root.tr("I checked that only the empty 20 GiB disk is selected.", "بررسی کردم که فقط دیسک خالی ۲۰ گیبی‌بایتی انتخاب شده است.")
            Accessible.role: Accessible.CheckBox
            checked: root.acknowledged
            onClicked: root.acknowledged = !root.acknowledged
            F.Icon {
                anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
                size: 21; symbol: checked.checked ? "check" : "square"; color: F.Style.accent
            }
            Copy {
                id: statement
                anchors { left: parent.left; leftMargin: 40; right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                text: checked.text; color: F.Style.text; weight: Font.Medium
            }
        }
    }
    InstallFooter {
        id: actions
        banner: mast
        F.Action {
            id: cancel
            objectName: "review-cancel"
            visible: !root.done; flat: true; text: root.tr("Cancel", "لغو")
            anchors { left: parent.left; leftMargin: actions.edge - 10; verticalCenter: parent.verticalCenter }
            fontSize: actions.buttonFont; height: actions.buttonHeight
            onClicked: root.dismiss()
        }
        F.Action {
            id: backButton
            objectName: "review-back"
            visible: root.reviewing && !root.done
            anchors { right: proceed.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
            text: root.tr("Back", "بازگشت"); onClicked: root.back()
            fontSize: actions.buttonFont; height: actions.buttonHeight; corners: 10
        }
        F.Action {
            id: proceed
            objectName: "review-next"
            anchors { right: parent.right; rightMargin: actions.edge; verticalCenter: parent.verticalCenter }
            text: root.done ? root.tr("Close", "بستن") : !root.reviewing ? root.tr("Review", "بازبینی")
                : root.preview ? root.tr("Finish preview", "پایان پیش‌نمایش") : root.tr("Check and record", "بررسی و ثبت")
            symbol: root.done || root.reviewing ? "" : root.fa ? "arrow-left" : "arrow-right"
            enabled: root.done || (root.chosen && (!root.reviewing || root.acknowledged))
            primary: enabled; opacity: 1; ink: enabled ? F.Style.accentInk : F.Style.muted
            fontSize: actions.buttonFont; height: actions.buttonHeight; corners: 10
            width: implicitWidth + (mast.wide ? 20 : 0)
            onClicked: root.next()
        }
    }
}
