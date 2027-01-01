pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// Compare direct key events with fixed examples. Keep only a count and the
// example index: no editable field, clipboard, input history or disk-plan data.
Rectangle {
    id: root
    required property bool fa
    required property bool wide
    readonly property string latin: "Aa1!"
    readonly property string persian: "سلام"
    property int example: -1
    property int matched: 0
    property bool mismatch: false
    readonly property string target: example === 0 ? latin : example === 1 ? persian : ""
    readonly property bool complete: matched > 0 && matched === target.length
    function tr(en: string, persianText: string): string { return fa ? persianText : en }
    function reset() {
        example = -1
        matched = 0
        mismatch = false
    }
    function check(character: string) {
        if (complete) reset()
        if (!matched) example = character === latin[0] ? 0 : character === persian[0] ? 1 : -1
        if (example === -1 || character !== target[matched]) {
            reset()
            mismatch = true
        } else {
            mismatch = false
            ++matched
        }
    }
    objectName: "keyboard-exercise"
    implicitHeight: content.height + (wide ? 48 : 32)
    color: F.Style.panel; radius: 12
    border.width: activeFocus ? 2 : 1
    border.color: activeFocus ? F.Style.accent : F.Style.border
    activeFocusOnTab: true
    Accessible.role: Accessible.Pane
    Accessible.name: instruction.text + "  " + latin + "  " + persian
    Accessible.description: status.text
    onVisibleChanged: if (!visible) reset()
    TapHandler { onTapped: root.forceActiveFocus(Qt.MouseFocusReason) }
    Keys.onPressed: event => {
        if (event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)) return
        if (event.key === Qt.Key_Backspace) {
            reset()
        } else if (event.text.length === 1 && event.text >= " " && event.text !== "\u007f") {
            if (!event.isAutoRepeat) check(event.text)
        } else {
            return
        }
        event.accepted = true
        if (!event.isAutoRepeat) Accessible.announce(status.text)
    }
    component Sample: Rectangle {
        id: sample
        required property int index
        readonly property bool current: root.example === index
        width: (examples.width - examples.spacing) / 2; height: root.wide ? 108 : 68
        color: current ? F.Style.selection : F.Style.surface; radius: 8
        F.Label {
            anchors.centerIn: parent; size: root.wide ? 36 : 27; weight: Font.DemiBold
            font.family: sample.index === 0 ? F.Style.mono : F.Style.persian
            text: sample.index === 0 ? root.latin : root.persian
            color: sample.current ? F.Style.accent : F.Style.text
        }
        Rectangle {
            LayoutMirroring.enabled: false
            anchors.bottom: parent.bottom
            x: sample.index === 0 ? 0 : parent.width - width
            height: 3; radius: 2; color: F.Style.accent
            width: sample.current ? parent.width * root.matched / root.target.length : 0
        }
    }
    component Copy: F.Label {
        width: parent.width; horizontalAlignment: Text.AlignLeft
        wrapMode: Text.Wrap; elide: Text.ElideNone
    }
    Column {
        id: content
        anchors { left: parent.left; right: parent.right; margins: root.wide ? 24 : 16; verticalCenter: parent.verticalCenter }
        spacing: root.wide ? 18 : 12
        Copy {
            id: instruction
            text: root.tr("Type either example here. Never enter a password.", "یکی از دو نمونه را اینجا بنویسید. هرگز گذرواژه وارد نکنید.")
            size: root.wide ? 17 : 15; weight: Font.DemiBold
        }
        Row {
            id: examples
            width: parent.width; spacing: 12
            Sample { index: 0 }
            Sample { index: 1 }
        }
        Copy {
            id: status
            objectName: "keyboard-status"
            size: root.wide ? 16 : 14
            color: root.mismatch ? F.Style.danger : root.complete ? F.Style.accent : F.Style.muted
            text: !root.activeFocus ? root.tr("Click here or use Tab to focus this box.", "روی این کادر بزنید یا با کلید \u2066Tab\u2069 آن را انتخاب کنید.")
                : root.complete ? root.tr("Match in Forma. Type again to retry.", "نمونه در فورما درست بود. می‌توانید دوباره بنویسید.")
                : root.mismatch ? root.tr("No match. Check the layout and start again.", "مطابقت نداشت. چیدمان را بررسی کنید و از نو بنویسید.")
                : root.matched ? root.tr("%1 of %2 matched", "%1 از %2 نویسه درست است").arg(root.matched).arg(root.target.length)
                : root.tr("Ready for typing in Forma", "آمادهٔ تایپ در فورما")
        }
    }
}
