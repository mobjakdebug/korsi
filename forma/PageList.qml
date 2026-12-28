pragma ComponentBehavior: Bound
import QtQuick

// The page list has one Tab stop. The owner keeps the page ID so closing a
// panel or moving it to another screen doesn't reset the selected page.
ScrollPane {
    id: root
    required property var pages
    required property string pageId
    required property string prefix
    required property Item section
    property bool showingPage: true
    property bool tight: false
    property bool rightToLeft: false
    readonly property var currentTab: tabs.count ? tabs.itemAt(pages.findIndex(p => p.id === pageId)) : null
    signal selected(string pageId)

    Accessible.role: Accessible.PageTabList
    inset: width < 100 ? 5 : 10
    spacing: tight ? 1 : 3

    function activate() {
        if (currentTab) currentTab.forceActiveFocus(Qt.TabFocusReason)
    }
    function select(index) {
        selected(pages[(index + pages.length) % pages.length].id)
        activate()
    }
    function focusSection() {
        if (!section || !section.visible || !section.enabled) return
        const first = section.nextItemInFocusChain(true)
        // An empty or disabled page must not move focus into a different window.
        for (let item = first; item; item = item.parent) {
            if (item === section) { first.forceActiveFocus(Qt.TabFocusReason); return }
        }
    }
    Repeater {
        id: tabs
        model: root.pages
        MenuRow {
            required property var modelData
            required property int index
            objectName: root.prefix + modelData.id
            width: root.body.width
            height: root.tight ? 34 : 39
            size: root.width >= 170 ? 14 : 13
            inset: root.width >= 170 ? 12 : 8
            text: root.width >= 100 ? modelData.title : ""
            hint: text ? "" : modelData.title
            symbol: modelData.symbol
            ink: active ? Style.accent : Style.alpha(Style.text, 0.88)
            active: root.showingPage && root.pageId === modelData.id
            activeFocusOnTab: activeFocus || root.pageId === modelData.id
            Accessible.role: Accessible.PageTab
            Accessible.selected: active
            Accessible.onPressAction: if (visible && enabled) root.select(index)
            Accessible.description: root.rightToLeft ? "با بالا و پایین صفحه را عوض کنید. با کلید چپ وارد صفحه شوید و با F6 برگردید." : "Up or Down changes page. Right enters the controls. F6 returns here."
            Keys.onUpPressed: root.select(index - 1)
            Keys.onDownPressed: root.select(index + 1)
            Keys.onPressed: event => {
                if (event.key !== Qt.Key_Home && event.key !== Qt.Key_End) return
                root.select(event.key === Qt.Key_Home ? 0 : root.pages.length - 1)
                event.accepted = true
            }
            Keys.onRightPressed: event => {
                event.accepted = !root.rightToLeft
                if (event.accepted) { root.selected(modelData.id); root.focusSection() }
            }
            Keys.onLeftPressed: event => {
                event.accepted = root.rightToLeft
                if (event.accepted) { root.selected(modelData.id); root.focusSection() }
            }
            onClicked: root.selected(modelData.id)
        }
    }
}
