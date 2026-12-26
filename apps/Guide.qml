pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: guide
    objectName: "guide"
    readonly property var pages: [
        { id: "home", title: "First steps", symbol: "house", heading: "Make it yours.",
          intro: "This is the offline guide for Korsi Desktop 0.3. The browser, Files and Terminal windows are local previews. They can’t browse the web, read your home folder or run shell commands.",
          sections: [
            ["Open Lahaf Studio", "Right-click the wallpaper and choose Customize. Drag your bar, dock and widgets in the live preview. View desktop hides the windows until you press Esc."],
            ["Find an app", "Click the K in the bar or press Ctrl+" + Session.launcherKey + ". Type an app name, a wallpaper like Mist, or a calculation such as (14 + 7) × 2."],
            ["Explore workspaces", "Use the dots on the bar to switch workspaces. Open Overview with Ctrl+Tab to see minimized windows or move the active window to another workspace."]
          ], action: "Customize", target: "studio" },
        { id: "keys", title: "Shortcuts", symbol: "keyboard", heading: "Keyboard shortcuts",
          intro: "These shortcuts work when the Korsi preview has focus. Your host desktop may reserve some combinations.",
          sections: [
            ["Launcher", "Ctrl+" + Session.launcherKey], ["Lahaf Studio", "Ctrl+" + Session.studioKey], ["Settings", "Ctrl+Shift+S"],
            ["Quick settings", "Ctrl+Shift+Q"], ["Overview", "Ctrl+Tab"], ["Workspace 1–4", "Ctrl+1…4"],
            ["Move window to workspace", "Ctrl+Shift+1…4"],
            ["Show or restore desktop", "Ctrl+D"], ["Close panel or preview window", "Esc or Ctrl+W"],
            ["Undo or redo in Lahaf", "Ctrl+Z or Ctrl+Shift+Z"], ["Apply in Lahaf", "Ctrl+S"], ["Full screen", "F11"]
          ], action: "Try the launcher", target: "launcher" },
        { id: "profiles", title: "Profiles", symbol: "layers", heading: "Keep a design",
          intro: "Use Save a copy to keep up to twelve named designs. Pick one to preview it. With Quickshell and the Rust helper your copies survive a restart. Notes stay in memory.",
          sections: [
            ["Apply", "With Quickshell and the Rust backend, Apply saves one active profile and keeps the previous one. In the standalone Qt host, Apply lasts for this session."],
            ["Export or recover", "In Profiles, export your draft as JSON or import a design to try it. Previous design previews your last save. Undo and Redo also work from History."],
            ["Start clean", "Run ./korsi safe-mode to try the shipped defaults without reading or saving your custom profile."]
          ], action: "View profiles", target: "profiles" }
    ]
    readonly property var page: pages.find(p => p.id === Session.guidePage) || pages[0]
    Rectangle {
        anchors { top: parent.top; left: parent.left; right: parent.right }
        height: 50; color: F.Style.panel
        Row {
            anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 4
            Repeater {
                model: guide.pages
                F.Action {
                    required property var modelData
                    objectName: "guide-" + modelData.id
                    text: modelData.title; symbol: modelData.symbol; flat: true; selected: modelData.id === guide.page.id
                    onClicked: { Session.guidePage = modelData.id; scroll.contentY = 0 }
                }
            }
        }
        F.Label {
            visible: guide.width > 568
            anchors { right: parent.right; rightMargin: 24; verticalCenter: parent.verticalCenter }
            text: "Offline guide"; size: 12; color: F.Style.muted
        }
    }
    F.ScrollPane {
        id: scroll
        anchors.fill: parent; anchors.topMargin: 50
        spacing: 20
        inset: Math.max(28, Math.round((width - 680) / 2))
        F.Label { text: guide.page.heading; size: 27; weight: Font.DemiBold; font.letterSpacing: -0.7 }
        F.Label {
            width: scroll.body.width; wrapMode: Text.WordWrap; lineHeight: 1.3
            text: guide.page.intro; color: F.Style.muted
        }
        Repeater {
            model: guide.page.sections
            Item {
                id: section
                required property var modelData
                readonly property bool shortcuts: guide.page.id === "keys"
                width: scroll.body.width
                height: description.y + description.implicitHeight
                F.Label {
                    id: heading
                    text: section.modelData[0]; size: 14; weight: Font.DemiBold
                }
                F.Label {
                    id: description
                    y: section.shortcuts ? 0 : heading.height + 6
                    width: parent.width; wrapMode: Text.WordWrap
                    horizontalAlignment: section.shortcuts ? Text.AlignRight : Text.AlignLeft
                    font.family: section.shortcuts ? F.Style.mono : F.Style.font
                    text: section.modelData[1]; color: section.shortcuts ? F.Style.accent : F.Style.muted
                    lineHeight: 1.3
                }
            }
        }
        F.Action {
            text: guide.page.action; primary: true; symbol: "arrow-right"
            onClicked: {
                if (guide.page.target === "launcher") Session.togglePanel("launcher")
                else Session.customize(guide.page.target === "profiles" ? "profiles" : "appearance")
            }
        }
    }
}
