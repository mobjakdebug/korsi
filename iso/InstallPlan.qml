pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// A read-only draft. The caller rechecks the lab devices after the window closes.
HostShortcuts {
    id: root
    required property bool sample
    property bool consoleSession: false
    property bool fa: Qt.locale().name.split("_")[0] === "fa"
    enum Page { Welcome, Disks, Keyboard, Layout }
    property int page: InstallPlan.Welcome
    readonly property bool welcome: page === InstallPlan.Welcome
    readonly property bool picking: page === InstallPlan.Disks
    readonly property bool testingKeys: page === InstallPlan.Keyboard
    readonly property bool layout: page === InstallPlan.Layout
    // The installer VM can start at 640 × 480. Show the excluded disk before selection.
    readonly property bool compact: width < 560 || height < 600
    signal printPlan()
    signal dismiss()
    LayoutMirroring.enabled: fa
    LayoutMirroring.childrenInherit: true
    function tr(en: string, persian: string): string { return fa ? persian : en }
    function moveTo(destination: int, control: Item) {
        pane.cancelFlick()
        page = destination
        pane.contentY = 0
        control.forceActiveFocus(Qt.TabFocusReason)
    }
    function testKeys() { if (picking) moveTo(InstallPlan.Keyboard, exercise) }
    function back() {
        if (welcome) { dismiss(); return }
        if (picking) {
            disks.chosen = false
            moveTo(InstallPlan.Welcome, proceed)
        } else moveTo(InstallPlan.Disks, disks.control)
    }
    function next() {
        if (welcome) { moveTo(InstallPlan.Disks, disks.control); return }
        if (testingKeys || !disks.chosen) return
        if (layout) { printPlan(); return }
        moveTo(InstallPlan.Layout, backButton)
    }
    onSwitchLanguage: root.fa = !root.fa
    onCloseRequested: root.dismiss()
    onTestKeyboard: root.testKeys()
    keyboardEnabled: root.picking
    Keys.onEscapePressed: event => { if (!event.isAutoRepeat) root.back() }
    Shortcut { sequence: "PgDown"; onActivated: pane.pageScroll(1) }
    Shortcut { sequence: "PgUp"; onActivated: pane.pageScroll(-1) }
    component Copy: F.Label {
        width: parent.width; color: F.Style.muted; lineHeight: root.compact ? 1 : 1.14
        size: mast.roomy ? 17 : mast.wide ? 16 : 14
        wrapMode: Text.Wrap; elide: Text.ElideNone; horizontalAlignment: Text.AlignLeft
    }
    component Partition: Row {
        id: partition
        required property string filesystem
        required property string mount
        required property string purpose
        width: parent.width; spacing: 14
        Rectangle {
            y: 2; width: mast.wide ? 84 : 68; height: mast.wide ? 36 : 28; radius: 8; color: F.Style.selection
            F.Label {
                anchors.centerIn: parent; text: partition.filesystem
                size: mast.wide ? 15 : 13; weight: Font.DemiBold; color: F.Style.accent
            }
        }
        Column {
            width: parent.width - (mast.wide ? 98 : 82); spacing: root.compact ? 2 : 4
            Copy { text: "\u2066" + partition.mount + "\u2069"; font.family: F.Style.mono; color: F.Style.text }
            Copy { text: partition.purpose; size: mast.wide ? 15 : 13 }
        }
    }
    Rectangle { anchors.fill: parent; color: F.Style.bg }
    InstallBanner {
        id: mast
        fa: root.fa; compact: root.compact; welcome: root.welcome; kiosk: root.consoleSession
        subtitle: root.sample ? root.tr("Offline preview  ·  Sample disks", "پیش‌نمایش آفلاین  ·  دیسک‌های نمونه")
                              : root.tr("Offline installer  ·  Test VM", "نصب آفلاین  ·  ماشین مجازی آزمایشی")
        steps: [root.tr("Language", "زبان"), root.tr("Destination", "مقصد نصب"), root.tr("Disk layout", "طرح دیسک")]
        step: root.welcome ? 0 : root.layout ? 2 : 1
        onSwitchLanguage: root.fa = !root.fa
    }
    InstallPane {
        id: pane
        objectName: "plan-content"
        banner: mast; footer: actions
        function revealTarget() {
            if (root.Window.window) reveal(root.Window.window.activeFocusItem)
        }
        onHeightChanged: Qt.callLater(revealTarget)
        Connections {
            target: pane.body
            function onPositioningComplete() { Qt.callLater(pane.revealTarget) }
        }
        InstallWelcome {
            visible: root.welcome; width: parent.width; sample: root.sample; consoleSession: root.consoleSession
            fa: root.fa; wide: mast.wide; compact: root.compact
            onSelectLanguage: persian => root.fa = persian
        }
        Column {
            visible: !root.welcome
            width: parent.width; spacing: root.compact ? 4 : 8
            Item {
                width: parent.width; height: Math.max(heading.height, keyboard.visible ? keyboard.height : 0)
                Copy {
                    id: heading
                    objectName: "plan-heading"
                    anchors { left: parent.left; verticalCenter: parent.verticalCenter }
                    width: parent.width - (keyboard.visible ? keyboard.width + 12 : 0)
                    Accessible.role: Accessible.Heading
                    color: F.Style.text; size: root.compact ? 22 : mast.roomy ? 37 : mast.wide ? 31 : 27; weight: Font.DemiBold
                    font.letterSpacing: root.fa ? 0 : -size * 0.025
                    text: root.testingKeys ? root.tr("Test your keyboard", "آزمایش صفحه‌کلید")
                        : root.layout ? root.tr("Use free space on /dev/vda", "استفاده از فضای آزاد \u2066/dev/vda\u2069")
                                      : root.tr("Choose a disk", "انتخاب دیسک")
                }
                F.Action {
                    id: keyboard
                    objectName: "plan-keyboard"
                    visible: root.picking
                    anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                    text: root.tr("Test keyboard", "آزمایش صفحه‌کلید"); hint: "Ctrl+K"; hintBelow: true
                    symbol: mast.wide ? "keyboard" : ""; fontSize: mast.wide ? 15 : 13; height: mast.wide ? 42 : 36
                    onClicked: root.testKeys()
                }
            }
            Copy {
                objectName: "plan-note"
                text: root.testingKeys ? root.tr("This checks typing only in this Forma window. The serial console receives input separately.",
                                                  "این آزمایش فقط برای تایپ در همین پنجرهٔ فورماست. ورودی کنسول سریال جداست.")
                    : root.layout ? root.tr("Proposed layout for the 20 GiB test disk. Anaconda determines the partition sizes.",
                                              "طرح دیسک ۲۰ گیبی‌بایتی. اندازهٔ پارتیشن‌ها را آناکوندا تعیین می‌کند.")
                    : root.sample ? root.tr("Choose a sample disk to see where Korsi would go. This preview reads no disk information.",
                                             "یک دیسک نمونه را انتخاب کنید تا محل نصب کرسی را ببینید. این پیش‌نمایش اطلاعات دیسک‌ها را نمی‌خواند.")
                    : root.tr("Choose only a new virtual disk. A disk without partitions may still contain data.",
                              "دیسک آزمایشی را انتخاب کنید. فقط از دیسک مجازی تازه استفاده کنید؛ دیسک بدون پارتیشن هم ممکن است داده داشته باشد.")
            }
        }
        InstallDisks {
            id: disks
            width: parent.width; visible: root.picking; spacing: mast.wide ? 14 : pane.spacing
            fa: root.fa; planning: true; compact: root.compact; wide: mast.wide
        }
        InstallKeyboard { id: exercise; width: parent.width; visible: root.testingKeys; fa: root.fa; wide: mast.wide }
        Rectangle {
            objectName: "plan-layout"
            width: parent.width; height: rows.height + (root.compact ? 20 : mast.wide ? 40 : 32); visible: root.layout
            color: F.Style.panel; radius: 12; border.color: F.Style.border
            Column {
                id: rows
                anchors { left: parent.left; right: parent.right; margins: 16; verticalCenter: parent.verticalCenter }
                spacing: root.compact ? 6 : mast.roomy ? 16 : 12
                Partition {
                    filesystem: "FAT32"; mount: "/boot/efi"
                    purpose: root.tr("UEFI boot files", "فایل‌های راه‌اندازی UEFI")
                }
                Rectangle { width: parent.width; height: 1; color: F.Style.divider }
                Partition {
                    filesystem: "ext4"; mount: "/boot"
                    purpose: root.tr("Linux kernel and startup files", "هستهٔ لینوکس و فایل‌های راه‌اندازی")
                }
                Rectangle { width: parent.width; height: 1; color: F.Style.divider }
                Partition {
                    filesystem: "Btrfs"; mount: "/  ·  /home"
                    purpose: root.tr("The system and your files share the remaining space.", "فضای باقی‌مانده بین سیستم و فایل‌های شما مشترک است.")
                }
            }
        }
        Copy {
            objectName: "plan-safety"
            visible: !root.welcome
            text: root.testingKeys ? root.tr("Use your current layout. Ctrl+L changes the language of the instructions. Backspace resets the test. Nothing you type is saved.",
                                             "با چیدمان فعلی تایپ کنید. با \u2066Ctrl+L\u2069 زبان راهنما را تغییر دهید و با \u2066Backspace\u2069 از نو شروع کنید. آنچه می‌نویسید ذخیره نمی‌شود.")
                : root.layout && root.consoleSession ? root.tr("Continue on the serial console. In Anaconda, select only /dev/vda, uncheck /dev/vdb and choose Use Free Space and Btrfs. This review changes no settings.",
                                                               "در آناکوندا روی کنسول سریال فقط \u2066/dev/vda\u2069 را انتخاب کنید و علامت \u2066/dev/vdb\u2069 را بردارید.\nگزینه‌های \u2066Use Free Space\u2069 و \u2066Btrfs\u2069 را برگزینید. این بازبینی تنظیمات را تغییر نمی‌دهد.")
                : root.consoleSession ? root.tr("Finish the review to open the text installer on the serial console. Cancel stops this test before installation.",
                                                "با پایان بازبینی، نصب‌کنندهٔ متنی در کنسول سریال باز می‌شود. لغو، این آزمایش را پیش از نصب متوقف می‌کند.")
                : root.layout ? root.tr("The plan excludes /dev/vdb. Print it to the terminal for review. Nothing is sent to Anaconda.",
                                        "دیسک \u2066/dev/vdb\u2069 در طرح نیست. برای بازبینی، طرح را در پایانه نمایش دهید. چیزی به آناکوندا فرستاده نمی‌شود.")
                              : root.tr("This planner cannot change a disk or start installation.", "این ابزار نمی‌تواند دیسک را تغییر دهد یا نصب را آغاز کند.")
        }
    }
    InstallFooter {
        id: actions
        banner: mast
        F.Action {
            objectName: "plan-cancel"
            flat: true; text: root.tr("Cancel", "لغو")
            anchors { left: parent.left; leftMargin: actions.edge - 10; verticalCenter: parent.verticalCenter }
            height: actions.buttonHeight; fontSize: actions.buttonFont
            onClicked: root.dismiss()
        }
        F.Action {
            id: backButton
            objectName: "plan-back"
            visible: !root.welcome
            text: root.testingKeys ? root.tr("Back to disks", "بازگشت به دیسک‌ها") : root.tr("Back", "بازگشت")
            anchors { right: root.testingKeys ? parent.right : proceed.left; rightMargin: root.testingKeys ? actions.edge : 10; verticalCenter: parent.verticalCenter }
            height: actions.buttonHeight; fontSize: actions.buttonFont; corners: 10
            onClicked: root.back()
        }
        F.Action {
            id: proceed
            objectName: "plan-next"
            anchors { right: parent.right; rightMargin: actions.edge; verticalCenter: parent.verticalCenter }
            focus: true
            text: root.welcome ? root.tr("Continue", "ادامه") : !root.layout ? root.tr("View layout", "دیدن طرح")
                : root.consoleSession ? root.tr("Finish review", "پایان بازبینی") : root.tr("Print plan", "نمایش در پایانه")
            symbol: root.layout ? "" : root.fa ? "arrow-left" : "arrow-right"
            visible: !root.testingKeys
            enabled: root.welcome || (!root.testingKeys && disks.chosen); primary: enabled; opacity: 1
            height: actions.buttonHeight; fontSize: actions.buttonFont; corners: 10
            width: implicitWidth + (mast.wide ? 20 : 0)
            ink: enabled ? F.Style.accentInk : F.Style.muted
            onClicked: root.next()
        }
    }
}
