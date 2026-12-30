pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Only for vm_test.py's fixed two-disk layout. No disk access or guest input.
FocusScope {
    id: root
    required property string account
    required property bool preview
    property string outcome: ""
    property bool fa: Qt.locale().name.split("_")[0] === "fa"
    property bool chosen: false
    property bool reviewing: false
    property bool acknowledged: false
    property bool sampleDone: false
    readonly property bool done: sampleDone || !!outcome
    readonly property bool failed: outcome === "failed"
    readonly property bool compact: width < 560 || height < 480
    readonly property int pad: compact ? 16 : 30
    signal recordRequested()
    signal dismiss()
    focus: true
    LayoutMirroring.enabled: fa
    LayoutMirroring.childrenInherit: true

    function tr(en: string, persian: string): string { return fa ? persian : en }
    function back() {
        if (!reviewing || done) { dismiss(); return }
        reviewing = false
        acknowledged = false
        pane.contentY = 0
        target.forceActiveFocus(Qt.TabFocusReason)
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
    Shortcut { sequence: "Ctrl+L"; onActivated: root.fa = !root.fa }
    Shortcut { sequence: "Ctrl+W"; onActivated: root.dismiss() }
    Shortcut { sequence: "PgDown"; onActivated: pane.scroll(1) }
    Shortcut { sequence: "PgUp"; onActivated: pane.scroll(-1) }

    component Copy: F.Label {
        width: parent.width
        size: 14; color: F.Style.muted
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
            text: parent.caption; size: 13
        }
        Copy {
            id: content
            anchors { left: parent.left; leftMargin: root.width < 530 ? 0 : 178; right: parent.right
                      top: parent.top; topMargin: root.width < 530 ? 14 + title.height : 10 }
            text: parent.value; color: F.Style.text; weight: Font.Medium
        }
    }

    Rectangle { anchors.fill: parent; color: F.Style.bg }
    Item {
        id: banner
        height: root.compact ? 72 : 108
        width: parent.width; clip: true
        Image {
            anchors.fill: parent; source: F.Style.wallpaper("fold", false)
            fillMode: Image.PreserveAspectCrop; sourceSize.width: 1280
            verticalAlignment: Image.AlignVCenter
        }
        Rectangle { anchors.fill: parent; color: "#750C0B24" }
        Image {
            id: mark
            anchors { left: parent.left; leftMargin: root.pad; verticalCenter: parent.verticalCenter }
            width: root.compact ? 36 : 48; height: width
            source: F.Style.asset("brand/korsi.svg"); sourceSize: Qt.size(width, height)
        }
        Column {
            anchors { left: mark.right; leftMargin: 12; verticalCenter: parent.verticalCenter; right: language.left; rightMargin: 8 }
            spacing: 3
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignLeft
                text: root.tr("Korsi Linux", "لینوکس کرسی"); color: "white"
                size: root.compact ? 19 : 23; weight: Font.Bold
            }
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignLeft
                text: root.preview ? root.tr("Preview  ·  Sample disks", "پیش‌نمایش  ·  دیسک‌های نمونه")
                                   : root.tr("Offline installer  ·  Test VM", "نصب آفلاین  ·  ماشین مجازی آزمایشی")
                size: root.compact ? 12 : 14; color: "#E1DDFF"; weight: Font.Medium
            }
        }
        F.Action {
            id: language
            objectName: "review-language"
            anchors { right: parent.right; rightMargin: root.pad; verticalCenter: parent.verticalCenter }
            text: root.tr("فارسی", "English"); hint: "Ctrl+L"; hintBelow: true
            onClicked: root.fa = !root.fa
        }
    }

    F.ScrollPane {
        id: pane
        objectName: "review-content"
        anchors { top: banner.bottom; left: parent.left; right: parent.right; bottom: footer.top }
        inset: root.pad; bottomInset: 12; spacing: root.compact ? 12 : 16
        // Focus can arrive before the first layout pass or a language change.
        // Reveal the control again once the column has its final geometry.
        function revealFocus() {
            if (checked.activeFocus) reveal(checked)
            else if (target.activeFocus) reveal(target)
        }
        onHeightChanged: Qt.callLater(revealFocus)
        Connections {
            target: pane.body
            function onPositioningComplete() { Qt.callLater(pane.revealFocus) }
        }
        function scroll(direction: int) {
            contentY = Math.max(0, Math.min(contentHeight - height, contentY + direction * height * 0.8))
        }
        Column {
            width: parent.width; spacing: 8
            Copy {
                objectName: "review-heading"
                Accessible.role: Accessible.Heading
                color: F.Style.text; size: root.compact ? 22 : 27; weight: Font.DemiBold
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
        F.Tile {
            id: target
            objectName: "review-target"
            visible: !root.reviewing; focus: true
            width: parent.width; height: description.height + 36
            text: root.tr("Empty disk · 20 GiB", "دیسک خالی · ۲۰ گیبی‌بایت")
            idle: F.Style.surface; corners: 12; active: root.chosen; checked: root.chosen
            Accessible.role: Accessible.CheckBox
            Accessible.description: free.text
            onClicked: root.chosen = !root.chosen
            Rectangle {
                anchors.fill: parent; radius: target.corners; color: "transparent"
                border.width: target.visualFocus ? 2 : 1
                border.color: root.chosen || target.visualFocus ? F.Style.accent : F.Style.border
            }
            Rectangle {
                anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter }
                width: 22; height: 22; radius: 6
                color: root.chosen ? F.Style.accent : "transparent"
                border.color: root.chosen ? F.Style.accent : F.Style.muted
                F.Icon { anchors.centerIn: parent; symbol: "check"; color: F.Style.accentInk; visible: root.chosen }
            }
            Column {
                id: description
                anchors { left: parent.left; leftMargin: 54; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                spacing: 6
                Copy { text: target.text; weight: Font.DemiBold; color: F.Style.text; size: 17 }
                Copy { id: free; text: root.tr("/dev/vda  ·  20 GiB free", "\u2066/dev/vda\u2069  ·  ۲۰ گیبی‌بایت فضای آزاد") }
            }
        }
        Rectangle {
            objectName: "review-preserved"
            visible: !root.reviewing; width: parent.width; height: keep.height + 36
            color: F.Style.panel; radius: 12; border.color: F.Style.border
            F.Icon {
                anchors { left: parent.left; leftMargin: 18; verticalCenter: parent.verticalCenter }
                symbol: "lock-keyhole"; color: F.Style.muted
            }
            Column {
                id: keep
                anchors { left: parent.left; leftMargin: 54; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                spacing: 6
                Copy { text: root.tr("Keep unchanged · 512 MiB", "بدون تغییر · ۵۱۲ مِبی‌بایت"); weight: Font.DemiBold; color: F.Style.text; size: 17 }
                Copy { text: root.tr("/dev/vdb  ·  Existing data. Excluded from installation.", "\u2066/dev/vdb\u2069  ·  دارای داده است و از نصب کنار گذاشته شده است.") }
            }
        }
        Copy {
            visible: !root.reviewing
            text: root.tr("Read each disk row. Anaconda can preselect both disks even when Select all is clear.",
                          "در آناکوندا هر دو ردیف را بررسی کنید. حتی وقتی گزینهٔ «Select all» علامت ندارد، ممکن است هر دو دیسک انتخاب شده باشند.")
            size: 13
        }
        Rectangle {
            width: parent.width; height: summary.height + 12; visible: root.reviewing && !root.done
            radius: 12; color: F.Style.panel; border.color: F.Style.border
            Column {
                id: summary
                anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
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
    Rectangle {
        id: footer
        anchors.bottom: parent.bottom; width: parent.width; height: root.compact ? 62 : 76
        color: F.Style.panel
        Rectangle { width: parent.width; height: 1; color: F.Style.divider }
        F.Action {
            id: cancel
            objectName: "review-cancel"
            visible: !root.done; flat: true; text: root.tr("Cancel", "لغو")
            anchors { left: parent.left; leftMargin: root.pad - 10; verticalCenter: parent.verticalCenter }
            onClicked: root.dismiss()
        }
        F.Action {
            id: backButton
            objectName: "review-back"
            visible: root.reviewing && !root.done
            anchors { right: proceed.left; rightMargin: 10; verticalCenter: parent.verticalCenter }
            text: root.tr("Back", "بازگشت"); onClicked: root.back()
        }
        F.Action {
            id: proceed
            objectName: "review-next"
            anchors { right: parent.right; rightMargin: root.pad; verticalCenter: parent.verticalCenter }
            text: root.done ? root.tr("Close", "بستن") : !root.reviewing ? root.tr("Review", "بازبینی")
                : root.preview ? root.tr("Finish preview", "پایان پیش‌نمایش") : root.tr("Check and record", "بررسی و ثبت")
            symbol: root.done || root.reviewing ? "" : root.fa ? "arrow-left" : "arrow-right"
            enabled: root.done || (root.chosen && (!root.reviewing || root.acknowledged))
            primary: enabled; opacity: 1; ink: enabled ? F.Style.accentInk : F.Style.muted; height: 38
            onClicked: root.next()
        }
    }
}
