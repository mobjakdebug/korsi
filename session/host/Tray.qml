pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as Controls
import Quickshell
import Quickshell.Services.SystemTray
import "../../forma" as F
import "../../shell/models"

Item {
    id: tray
    readonly property var items: SystemTray.items.values
    readonly property bool attention: items.some(item => item.status === Status.NeedsAttention)

    // Keep each parent menu open while its submenu is visible. Quickshell
    // releases the D-Bus menu when the last QsMenuOpener goes away.
    readonly property Component panel: Component {
        Item {
            id: panel
            readonly property var page: pages.currentItem
            implicitWidth: 352
            implicitHeight: Math.min(450, 58 + Math.max(86, page ? page.contentHeight : 0))
            Accessible.role: Accessible.Dialog
            Accessible.name: page ? page.title : "System tray"
            onPageChanged: if (page) Qt.callLater(page.restoreFocus)
            function showMenu(menu, title) {
                if (menu) pages.push(menuPage, {menu, title}, Controls.StackView.Immediate)
            }
            function back() { pages.pop(Controls.StackView.Immediate) }
            Shortcut { sequence: "Backspace"; enabled: pages.depth > 1; onActivated: panel.back() }
            Keys.onLeftPressed: if (pages.depth > 1) panel.back()
            Keys.onUpPressed: if (page) page.move(-1)
            Keys.onDownPressed: if (page) page.move(1)
            Keys.onPressed: event => {
                if (!page || (event.key !== Qt.Key_Home && event.key !== Qt.Key_End)) return
                page.move(event.key === Qt.Key_Home ? 1 : -1, true)
                event.accepted = true
            }

            // Each page keeps its own selection. D-Bus menu entries can arrive
            // after the page opens, and separators and disabled rows are skipped.
            component TrayPage: F.ScrollPane {
                id: section
                required property string title
                required property Repeater rows
                property var selected: null
                function move(step, edge = false) {
                    const start = !edge && selected ? selected.index : step > 0 ? -1 : rows.count
                    for (let i = 1; i <= rows.count; i++) {
                        const next = rows.itemAt((start + step * i + rows.count) % rows.count)
                        if (next && next.enabled && next.visible) {
                            next.forceActiveFocus(Qt.TabFocusReason)
                            return
                        }
                    }
                    const fallback = back.visible ? back : close
                    fallback.forceActiveFocus(Qt.TabFocusReason)
                }
                function restoreFocus() {
                    if (panel.page !== section || !visible || Live.panel !== "tray") return
                    if (selected && selected.enabled && selected.visible) selected.forceActiveFocus(Qt.TabFocusReason)
                    else move(1, true)
                }
                Connections {
                    target: section.rows
                    function onItemAdded(index, item) { if (!section.selected) Qt.callLater(section.restoreFocus) }
                    function onItemRemoved(index, item) {
                        if (section.selected !== item) return
                        section.selected = null
                        Qt.callLater(section.restoreFocus)
                    }
                }
            }
            component Option: F.MenuRow {
                required property int index
                required property var modelData
                required property TrayPage section
                Accessible.role: Accessible.MenuItem
                Accessible.onPressAction: if (visible && enabled) click()
                onActiveFocusChanged: if (activeFocus) section.selected = this
                onEnabledChanged: if (!enabled && section && section.selected === this) Qt.callLater(section.restoreFocus)
                Keys.onReturnPressed: event => { if (!event.isAutoRepeat) click() }
                Keys.onEnterPressed: event => { if (!event.isAutoRepeat) click() }
            }
            F.Action {
                id: back
                x: 12; y: 14; visible: pages.depth > 1
                symbol: "arrow-left"; flat: true; hint: "Back · Backspace"
                onClicked: panel.back()
            }
            F.Label {
                anchors { left: parent.left; leftMargin: back.visible ? 54 : 20; right: close.left; rightMargin: 8 }
                y: 14; height: 32; size: 19; weight: Font.DemiBold
                text: panel.page ? panel.page.title : "System tray"
            }
            F.Action {
                id: close
                anchors.right: parent.right; anchors.rightMargin: 14; y: 14
                flat: true; symbol: "x"; hint: "Close"; onClicked: Live.dismiss()
                Accessible.description: pages.depth === 1 && !tray.items.length ? "No apps in the system tray" : ""
            }
            Rectangle { x: 16; y: 57; width: parent.width - 32; height: 1; color: F.Style.divider }
            Controls.StackView {
                id: pages
                anchors.fill: parent; anchors.topMargin: 58; focus: true
                initialItem: TrayPage {
                    id: apps
                    title: "System tray"; rows: applications
                    inset: 12; spacing: 4
                    F.Label {
                        visible: !tray.items.length; width: apps.body.width; height: 58
                        horizontalAlignment: Text.AlignHCenter; color: F.Style.muted
                        text: "No apps in the system tray"
                    }
                    Repeater {
                        id: applications
                        model: tray.items
                        Option {
                            id: row
                            section: apps
                            width: apps.body.width; height: 46; iconSize: 22
                            text: modelData.title || modelData.tooltipTitle || modelData.id || "Application"
                            image: modelData.icon
                            active: modelData.status === Status.NeedsAttention
                            hint: modelData.tooltipTitle && modelData.tooltipTitle !== text ? modelData.tooltipTitle : ""
                            trailingSpace: modelData.hasMenu ? 34 : 0
                            Accessible.description: modelData.hasMenu ? "Right opens the app menu." : hint
                            function menu() {
                                if (!modelData.hasMenu) return
                                apps.selected = row
                                panel.showMenu(modelData.menu, text)
                            }
                            Keys.onRightPressed: menu()
                            onClicked: {
                                if (modelData.onlyMenu && modelData.hasMenu) menu()
                                else { modelData.activate(); Live.dismiss() }
                            }
                            TapHandler { acceptedButtons: Qt.RightButton; onTapped: row.menu() }
                            TapHandler {
                                acceptedButtons: Qt.MiddleButton
                                onTapped: { row.modelData.secondaryActivate(); Live.dismiss() }
                            }
                            F.Action {
                                visible: row.modelData.hasMenu
                                anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                                flat: true; symbol: "chevron-right"; hint: "Open app menu"
                                Accessible.description: row.text
                                onClicked: row.menu()
                            }
                        }
                    }
                }
            }
            Component {
                id: menuPage
                TrayPage {
                    id: list
                    rows: entries
                    property alias menu: opener.menu
                    inset: 12; spacing: 3
                    QsMenuOpener {
                        id: opener
                        onMenuChanged: if (!menu && pages.currentItem === list) Live.dismiss()
                    }
                    F.Label {
                        visible: !entries.count; width: list.body.width; height: 58; color: F.Style.muted
                        horizontalAlignment: Text.AlignHCenter; text: "No menu items"
                    }
                    Repeater {
                        id: entries
                        model: opener.children
                        Option {
                            id: entry
                            section: list
                            readonly property bool separator: modelData.isSeparator
                            width: list.body.width; height: separator ? 11 : 38
                            enabled: !separator && modelData.enabled
                            text: separator ? "" : modelData.text
                            active: !separator && modelData.checkState === Qt.Checked
                            image: separator || active ? "" : modelData.icon
                            symbol: active ? "check" : ""
                            suffix: !separator && modelData.hasChildren ? "❯" : ""
                            Accessible.ignored: separator
                            Accessible.description: suffix ? "Right opens the submenu." : ""
                            checkable: !separator && modelData.buttonType !== QsMenuButtonType.None
                            checked: active
                            Keys.onRightPressed: if (modelData.hasChildren) click()
                            Rectangle {
                                anchors.centerIn: parent; width: parent.width - 24; height: 1
                                visible: entry.separator; color: F.Style.border
                            }
                            onClicked: {
                                if (modelData.hasChildren) panel.showMenu(modelData, text)
                                else { modelData.triggered(); Live.dismiss() }
                            }
                        }
                    }
                }
            }
        }
    }
}
