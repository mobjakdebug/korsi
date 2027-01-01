pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F

// The artwork moves above the page on a small display. Keep the working area
// wide enough for both disk identities and centre it on very large monitors.
Item {
    id: root
    required property bool fa
    required property bool compact
    required property string subtitle
    property bool welcome: false
    property bool kiosk: false
    property list<string> steps: []
    property int step: 0
    // The windowed planner is 921 × 691 on a 1024 × 768 desktop.
    readonly property bool wide: width >= 900 && height >= 640
    readonly property bool roomy: wide && width >= 1200 && height >= 760
    readonly property int rail: wide ? Math.round(width * (welcome ? 0.40 : 0.32)) : 0
    readonly property int gutter: Math.max(0, Math.floor((width - rail - 928) / 2))
    readonly property int pad: compact ? 16 : roomy ? 54 : wide ? 36 : 28
    readonly property int barHeight: compact ? 72 : wide ? (roomy ? 94 : 78) : 98
    readonly property bool full: Window.window?.visibility === Window.FullScreen
    signal switchLanguage()
    anchors.fill: parent
    objectName: "install-banner"

    function toggleScreen() {
        const win = Window.window
        if (!win || kiosk) return
        if (full) win.showNormal()
        else win.showFullScreen()
    }
    Shortcut { sequence: "F11"; enabled: !root.kiosk; autoRepeat: false; onActivated: root.toggleScreen() }

    Item {
        id: art
        objectName: "install-art"
        anchors.left: parent.left
        width: root.wide ? root.rail : parent.width
        height: root.wide ? parent.height : root.barHeight
        readonly property int edge: root.wide ? Math.round(width * 0.1) : root.pad
        clip: true
        Image {
            anchors.fill: parent; source: F.Style.wallpaper("fold", false)
            fillMode: Image.PreserveAspectCrop; sourceSize.width: 1920
            horizontalAlignment: root.wide ? Image.AlignRight : Image.AlignHCenter
            mirror: root.fa
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: root.wide ? "#EB100F24" : "#A00C0B24" }
                GradientStop { position: 0.47; color: root.wide ? "#C411102B" : "#850C0B24" }
                GradientStop { position: 0.70; color: root.wide ? "#2511102B" : "#850C0B24" }
                GradientStop { position: 1; color: root.wide ? "#0011102B" : "#900C0B24" }
            }
        }
        Image {
            id: mark
            anchors { left: parent.left; leftMargin: art.edge; top: parent.top; topMargin: (root.barHeight - height) / 2 }
            width: root.compact ? 36 : root.roomy ? 50 : 42; height: width
            source: F.Style.asset("brand/korsi.svg"); sourceSize: Qt.size(width, height)
        }
        Column {
            anchors { left: mark.right; leftMargin: 12; verticalCenter: mark.verticalCenter; right: parent.right
                      rightMargin: root.wide ? art.edge : buttons.width + root.pad + 8 }
            spacing: 3
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignLeft
                text: root.fa ? "لینوکس کرسی" : "Korsi Linux"; color: "white"
                size: root.compact ? 19 : root.roomy ? 26 : 22; weight: Font.Bold
            }
            F.Label {
                width: parent.width; horizontalAlignment: Text.AlignLeft
                visible: !root.wide; text: root.subtitle
                size: root.compact ? 12 : 14; color: "#E1DDFF"; weight: Font.Medium
            }
        }
        F.Label {
            objectName: "install-motto"
            visible: root.wide && (root.welcome || !root.steps.length)
            anchors { left: parent.left; right: parent.right; margins: art.edge }
            y: Math.round(art.height * 0.24)
            text: root.fa ? "کرسی را\nاز آن خود کنید." : "Make it\nyours."
            horizontalAlignment: Text.AlignLeft
            color: "white"; weight: Font.DemiBold; size: Math.min(86, Math.round(art.width * (root.fa ? 0.106 : 0.155)))
            font.letterSpacing: root.fa ? 0 : -size * 0.035
            lineHeight: root.fa ? 1 : 0.94
        }
        Column {
            visible: root.wide && !root.welcome
            anchors { left: parent.left; right: parent.right; margins: art.edge }
            y: Math.round(art.height * 0.24)
            Repeater {
                model: root.steps
                delegate: Item {
                    id: row
                    required property string modelData
                    required property int index
                    readonly property bool current: index === root.step
                    width: parent.width; height: root.roomy ? 78 : 62
                    Rectangle {
                        visible: row.index + 1 < root.steps.length
                        anchors { horizontalCenter: number.horizontalCenter; top: number.bottom; topMargin: 5 }
                        width: 2; height: row.height - number.height - 10; color: "#61D9D6FF"
                    }
                    Rectangle {
                        id: number
                        anchors.left: parent.left
                        width: root.roomy ? 38 : 32; height: width; radius: width / 2
                        color: row.current ? F.Style.accent : "#45151236"
                        border.color: row.current ? F.Style.accent : "#A9C8C2FF"
                        F.Icon { anchors.centerIn: parent; visible: row.index < root.step; symbol: "check"; color: "white" }
                        F.Label {
                            anchors.centerIn: parent; visible: row.index >= root.step
                            color: row.current ? F.Style.accentInk : "white"; weight: Font.DemiBold; size: 16
                            text: (row.index + 1).toLocaleString(Qt.locale(root.fa ? "fa_IR" : "en_US"), "f", 0)
                        }
                    }
                    F.Label {
                        anchors { left: number.right; leftMargin: 14; right: parent.right; verticalCenter: number.verticalCenter }
                        text: row.modelData; horizontalAlignment: Text.AlignLeft
                        weight: row.current ? Font.Bold : Font.Medium; size: root.roomy ? 20 : 17
                        color: row.current ? "white" : "#DBD8F5"
                    }
                }
            }
        }
    }
    Item {
        anchors { left: parent.left; right: parent.right; leftMargin: root.rail + root.gutter + root.pad
                  rightMargin: root.gutter + root.pad }
        height: root.barHeight
        F.Icon {
            id: offline
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            visible: root.wide; symbol: "wifi-off"; size: 19; color: F.Style.muted
        }
        F.Label {
            anchors { left: offline.right; leftMargin: 10; right: buttons.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
            horizontalAlignment: Text.AlignLeft; visible: root.wide
            text: root.subtitle; size: root.roomy ? 16 : 14; weight: Font.Medium; color: F.Style.muted
        }
        Row {
            id: buttons
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 10
            F.Action {
                objectName: "review-language"
                visible: !root.welcome
                text: root.fa ? "English" : "فارسی"; hint: "Ctrl+L"; hintBelow: true
                height: root.wide ? 42 : 36; fontSize: root.wide ? 16 : 13; corners: 9
                onClicked: root.switchLanguage()
            }
            F.Action {
                objectName: "install-fullscreen"
                visible: !root.kiosk && (root.welcome || root.width >= 530)
                symbol: "fullscreen"; iconSize: 20; selected: root.full; corners: 9
                width: root.wide ? 42 : 36; height: width
                hint: (root.fa ? (root.full ? "خروج از تمام‌صفحه" : "تمام‌صفحه")
                               : (root.full ? "Exit full screen" : "Full screen")) + "  ·  F11"
                hintBelow: true
                onClicked: root.toggleScreen()
            }
        }
    }
}
