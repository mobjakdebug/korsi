pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: studio
    property bool nested: false
    objectName: "lahaf-studio"
    readonly property var pages: [
        {id: "appearance", title: "Appearance", symbol: "palette"},
        {id: "layout", title: "Layout", symbol: "layout-dashboard"},
        {id: "bar", title: "Bar", symbol: "panel-top"},
        {id: "dock", title: "Dock", symbol: "dock"},
        {id: "widgets", title: "Widgets", symbol: "grid-2x2"},
        {id: "windows", title: "Windows", symbol: "app-window"},
        {id: "motion", title: "Animations", symbol: "wind"},
        {id: "shortcuts", title: "Shortcuts", symbol: "keyboard"},
        {id: "profiles", title: "Profiles", symbol: "layers"},
        {id: "history", title: "History", symbol: "history"},
        {id: "performance", title: "Performance", symbol: "activity"}
    ]
    readonly property var page: pages.find(p => p.id === Session.studioPage) || pages[0]
    readonly property var currentTab: tabs.count ? tabs.itemAt(pages.indexOf(page)) : null
    readonly property bool wide: width >= 920
    readonly property int inset: width >= 1040 ? 20 : 16
    readonly property int railWidth: width >= 1000 ? 176 : width >= 610 ? 158 : 58
    readonly property int inspectorWidth: wide ? Math.min(450, Math.round(width * .36)) : width - railWidth
    readonly property bool tight: height < 516
    property bool solo: false
    readonly property bool hasNotice: !!Profiles.problem || Profiles.damaged || Designs.damaged
    readonly property var host: Window.window
    readonly property ProfilePicker picker: bodyLoader.item as ProfilePicker
    // Keep these bindings on the owner of the page loader. Navigating away
    // from Profiles must release both the form and its keyboard shortcuts.
    Binding { target: Designs; property: "formOpen"; value: !!studio.picker && !!studio.picker.mode }
    Binding { target: Designs; property: "dialogOpen"; value: Designs.formOpen && !!studio.picker && studio.picker.foreground }
    Binding {
        target: Performance; property: "studioVisible"
        value: studio.visible && !!studio.host && studio.host.visible && studio.host.visibility !== Window.Minimized
        restoreMode: Binding.RestoreValue
    }
    // Both hosts enter Studio on the selected page. Keep the list a single
    // Tab stop; the arrow keys move through pages without editing the draft.
    function activate() {
        // The Loader remembers the focused control while a preview window or
        // workspace covers the editor. Reactivate it without selecting its text.
        if (picker && picker.mode) {
            solo = false
            bodyLoader.forceActiveFocus()
        } else if (currentTab) currentTab.forceActiveFocus(Qt.TabFocusReason)
    }
    function selectPage(index) {
        solo = false
        Session.studioPage = pages[(index + pages.length) % pages.length].id
        activate()
    }
    function focusSection() {
        if (solo || !bodyLoader.item) return
        const first = bodyLoader.nextItemInFocusChain(true)
        // An empty or disabled page must never send focus outside Studio.
        for (let item = first; item; item = item.parent) {
            if (item === bodyLoader) { first.forceActiveFocus(Qt.TabFocusReason); return }
        }
    }
    Component.onCompleted: if (nested) activate()
    Keys.onPressed: event => {
        if (event.key !== Qt.Key_F6 || Designs.dialogOpen || Profiles.busy) return
        if (currentTab && currentTab.activeFocus && !solo) focusSection()
        else activate()
        event.accepted = true
    }
    Component.onDestruction: {
        Profiles.endGesture()
        Designs.formOpen = false
        Designs.dialogOpen = false
        Performance.enabled = false
        Performance.baseline = null
        Performance.reset()
    }
    onWideChanged: solo = false
    onPageChanged: {
        if (pane) pane.contentY = 0
        Profiles.endGesture()
        if (wide) solo = false
    }

    Item {
        id: rail
        // Loading another page would destroy the form awaiting a reply.
        // Leave the inspector available to cancel the portal dialog.
        enabled: !Profiles.busy
        width: studio.railWidth
        height: parent.height
        Rectangle {
            anchors.fill: parent
            anchors.leftMargin: 1
            anchors.bottomMargin: 1
            bottomLeftRadius: Session.profile.windowRadius
            color: F.Style.panel
        }
        Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: F.Style.divider }
        F.ScrollPane {
            id: navigation
            objectName: "studio-nav"
            Accessible.role: Accessible.PageTabList
            Accessible.name: "Lahaf Studio pages"
            anchors.fill: parent
            anchors.bottomMargin: previewButton.height + 20
            inset: studio.railWidth < 100 ? 5 : 10
            spacing: studio.tight ? 1 : 3
            Repeater {
                id: tabs
                model: studio.pages
                F.MenuRow {
                    required property var modelData
                    required property int index
                    objectName: "page-" + modelData.id
                    width: navigation.body.width
                    height: studio.tight ? 34 : 39
                    size: studio.railWidth >= 170 ? 14 : 13
                    inset: studio.railWidth >= 170 ? 12 : 8
                    text: studio.railWidth >= 100 ? modelData.title : ""
                    hint: text ? "" : modelData.title
                    symbol: modelData.symbol
                    ink: active ? F.Style.accent : F.Style.alpha(F.Style.text, 0.88)
                    active: !studio.solo && studio.page.id === modelData.id
                    activeFocusOnTab: activeFocus || studio.page.id === modelData.id
                    Accessible.role: Accessible.PageTab
                    Accessible.selected: active
                    Accessible.onPressAction: if (visible && enabled) studio.selectPage(index)
                    Accessible.description: "Up or Down changes page. Right enters the controls. F6 returns here."
                    Keys.onUpPressed: studio.selectPage(index - 1)
                    Keys.onDownPressed: studio.selectPage(index + 1)
                    Keys.onPressed: event => {
                        if (event.key !== Qt.Key_Home && event.key !== Qt.Key_End) return
                        studio.selectPage(event.key === Qt.Key_Home ? 0 : studio.pages.length - 1)
                        event.accepted = true
                    }
                    Keys.onRightPressed: { studio.solo = false; studio.focusSection() }
                    onClicked: { studio.solo = false; Session.studioPage = modelData.id }
                }
            }
        }
        F.MenuRow {
            id: previewButton
            objectName: "preview-desktop"
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 10 }
            inset: studio.railWidth >= 170 ? 12 : 8
            text: studio.railWidth >= 100 ? "View desktop" : ""
            hint: studio.nested ? "Hide Studio · Alt+" + Session.studioKey + " to return" : "Hide windows temporarily"
            symbol: "eye"
            size: 13
            ink: F.Style.muted
            onClicked: {
                if (studio.nested) {
                    Live.panel = ""
                    Live.message("Previewing changes · Alt+" + Session.studioKey + " to return to Studio")
                } else Session.preview()
            }
        }
    }
    Rectangle {
        id: notice
        x: rail.width; width: studio.width - x
        height: visible ? Math.max(48, warning.implicitHeight + 16) : 0
        color: F.Style.surface; visible: studio.hasNotice
        F.Label {
            id: warning
            anchors { left: parent.left; leftMargin: 18; right: help.left; rightMargin: 6; verticalCenter: parent.verticalCenter }
            text: Profiles.problem || (Profiles.damaged ? "Your saved design couldn’t be read. Changes are temporary." : "Your library couldn’t be read. The active design is still available.")
            color: F.Style.danger; size: 13; wrapMode: Text.WordWrap
        }
        F.Action {
            id: help
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            text: Profiles.problem ? "Redo" : "Recovery"
            onClicked: {
                if (Profiles.problem) Profiles.redo()
                else { studio.solo = false; Session.studioPage = "profiles" }
            }
        }
    }
    Loader {
        id: stage
        enabled: !Profiles.busy
        anchors { left: rail.right; top: notice.bottom; bottom: parent.bottom }
        width: studio.width - studio.railWidth - (studio.wide ? studio.inspectorWidth : 0)
        active: studio.wide || studio.solo
        sourceComponent: Stage {
            compact: !studio.wide
            nested: studio.nested
            pageTitle: studio.page.title
            onReturnRequested: studio.solo = false
        }
    }
    Rectangle {
        anchors { top: notice.bottom; bottom: parent.bottom; right: pane.left }
        width: 1; color: F.Style.divider; visible: studio.wide
    }
    F.ScrollPane {
        id: pane
        objectName: "studio-pane"
        anchors { right: parent.right; bottom: parent.bottom; top: notice.bottom }
        visible: !studio.solo
        width: studio.inspectorWidth
        inset: studio.inset
        bottomInset: 16
        spacing: 14
        Item {
            width: pane.body.width
            height: 32
            F.Label {
                text: studio.page.title
                size: 21; weight: Font.DemiBold
                font.letterSpacing: -0.5
                anchors.verticalCenter: parent.verticalCenter
            }
            F.Action {
                objectName: "show-stage"
                enabled: !Profiles.busy
                anchors { right: reset.visible ? reset.left : parent.right; rightMargin: 6 }
                visible: !studio.wide
                symbol: "monitor"; hint: "Show the live preview"
                onClicked: studio.solo = true
            }
            F.Action {
                id: reset
                objectName: "reset-page"
                anchors.right: parent.right
                text: "Reset"; symbol: "rotate-ccw"; flat: true
                hint: "Reset this section to defaults"
                ink: F.Style.muted
                height: 32; iconSize: 15
                visible: !["profiles", "performance", "history"].includes(studio.page.id)
                onClicked: studio.resetPage()
            }
        }
        Loader {
            id: bodyLoader
            width: pane.body.width
            sourceComponent: studio.page.id === "appearance" ? appearance
                : studio.page.id === "layout" ? layouts
                : studio.page.id === "profiles" ? profiles
                : studio.page.id === "history" ? history
                : studio.page.id === "performance" ? performance : properties
        }
    }
    Component { id: appearance; Appearance {} }
    Component { id: layouts; LayoutPicker {} }
    Component { id: profiles; ProfilePicker { inspector: pane } }
    Component { id: history; History {} }
    Component { id: performance; PerformancePanel {} }
    Component { id: properties; Properties { page: studio.page.id; nested: studio.nested } }

    function resetPage() {
        const fields = {
            appearance: ["theme", "accent", "wallpaper", "variant", "font", "uiScale"],
            bar: ["bar", "barHeight", "barOrder", "barPadding", "showDate", "clock24", "workspaces", "panelRadius", "opacity"],
            dock: ["dock", "dockSize", "autoHide"],
            widgets: ["clock", "clockSize", "clockX", "clockY", "notes", "notesSize", "notesX", "notesY"],
            windows: ["gap", "windowRadius", "shadows", "borders"],
            motion: ["reduceMotion", "duration", "easing"],
            shortcuts: ["launcherKey", "studioKey", "barSwipe"]
        }
        if (page.id === "layout") Profiles.preset("flow")
        else {
            const next = Object.assign({}, Profiles.draft)
            const layout = Profiles.layouts.find(l => l.id === next.layout)
            for (const k of fields[page.id]) next[k] = k in layout ? layout[k] : Profiles.defaults[k]
            Profiles.change(next)
        }
        Session.toast(page.title + " reset to defaults")
    }
}
