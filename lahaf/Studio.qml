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
        {id: "profiles", title: "Profiles", symbol: "layers"}
    ]
    readonly property var page: pages.find(p => p.id === Session.studioPage) || pages[0]
    readonly property int inset: width >= 780 ? 24 : 18
    readonly property int railWidth: width >= 780 ? 196 : width >= 610 ? 170 : 58
    readonly property bool tight: height < 420

    Item {
        id: rail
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
            anchors.fill: parent
            anchors.bottomMargin: previewButton.height + 24
            inset: studio.railWidth < 100 ? 5 : 12
            spacing: studio.tight ? 1 : 4
            Repeater {
                model: studio.pages
                F.MenuRow {
                    required property var modelData
                    objectName: "page-" + modelData.id
                    width: navigation.body.width
                    height: studio.tight ? 35 : 40
                    text: studio.railWidth >= 100 ? modelData.title : ""
                    hint: text ? "" : modelData.title
                    symbol: modelData.symbol
                    ink: active ? F.Style.accent : F.Style.alpha(F.Style.text, 0.88)
                    active: studio.page.id === modelData.id
                    onClicked: Session.studioPage = modelData.id
                }
            }
        }
        F.MenuRow {
            id: previewButton
            objectName: "preview-desktop"
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12 }
            text: studio.railWidth >= 190 ? "Preview desktop" : studio.railWidth >= 100 ? "Preview" : ""
            hint: studio.nested ? "Hide Studio · Alt+, to return" : text ? "Hide windows temporarily" : "Preview desktop"
            symbol: "eye"
            size: 13
            ink: F.Style.muted
            onClicked: {
                if (studio.nested) {
                    Live.panel = ""
                    Live.message("Previewing changes · Alt+, to return to Studio")
                } else Session.preview()
            }
        }
    }
    F.ScrollPane {
        id: pane
        objectName: "studio-pane"
        anchors { left: rail.right; right: parent.right; bottom: parent.bottom; top: parent.top }
        inset: studio.inset
        bottomInset: 16
        spacing: 18
        Item {
            width: pane.body.width
            height: 32
            F.Label {
                text: studio.page.title
                size: 25; weight: Font.DemiBold
                font.letterSpacing: -0.7
                anchors.verticalCenter: parent.verticalCenter
            }
            F.Action {
                objectName: "reset-page"
                anchors.right: parent.right
                text: "Reset"; symbol: "rotate-ccw"; flat: true
                hint: "Reset this section to defaults"
                ink: F.Style.muted
                height: 32; iconSize: 15
                visible: studio.page.id !== "profiles"
                onClicked: studio.resetPage()
            }
        }
        Loader {
            id: bodyLoader
            width: pane.body.width
            sourceComponent: studio.page.id === "appearance" ? appearance
                : studio.page.id === "layout" ? layouts
                : studio.page.id === "profiles" ? profiles : properties
        }
    }
    onPageChanged: if (pane) pane.contentY = 0
    Component { id: appearance; Appearance {} }
    Component { id: layouts; LayoutPicker {} }
    Component { id: profiles; ProfilePicker {} }
    Component { id: properties; Properties { page: studio.page.id; nested: studio.nested } }

    function resetPage() {
        const fields = {
            appearance: ["theme", "wallpaper", "variant"],
            bar: ["bar", "barHeight", "showDate", "clock24", "workspaces", "panelRadius", "opacity"],
            dock: ["dock", "dockSize", "autoHide"],
            widgets: ["clock", "notes"],
            windows: ["gap", "windowRadius", "shadows", "borders"],
            motion: ["reduceMotion", "duration", "easing"]
        }
        if (page.id === "layout") Profiles.preset("flow")
        else {
            const next = Object.assign({}, Profiles.draft)
            for (const k of fields[page.id]) next[k] = Profiles.defaults[k]
            Profiles.change(next)
        }
        Session.toast(page.title + " reset to defaults")
    }
}
