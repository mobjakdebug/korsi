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
            function showMenu(menu, title) {
                if (menu) pages.push(menuPage, {menu, title}, Controls.StackView.Immediate)
            }
            function back() { pages.pop(Controls.StackView.Immediate) }
            Shortcut { sequence: "Backspace"; enabled: pages.depth > 1; onActivated: panel.back() }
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
            }
            Rectangle { x: 16; y: 57; width: parent.width - 32; height: 1; color: F.Style.divider }
            Controls.StackView {
                id: pages
                anchors.fill: parent; anchors.topMargin: 58; focus: true
                initialItem: F.ScrollPane {
                    id: apps
                    readonly property string title: "System tray"
                    inset: 12; spacing: 4
                    F.Label {
                        visible: !tray.items.length; width: apps.body.width; height: 58
                        horizontalAlignment: Text.AlignHCenter; color: F.Style.muted
                        text: "No apps in the system tray"
                    }
                    Repeater {
                        model: tray.items
                        F.MenuRow {
                            id: row
                            required property var modelData
                            width: apps.body.width; height: 46; iconSize: 22
                            text: modelData.title || modelData.tooltipTitle || modelData.id || "Application"
                            image: modelData.icon
                            active: modelData.status === Status.NeedsAttention
                            hint: modelData.tooltipTitle && modelData.tooltipTitle !== text ? modelData.tooltipTitle : ""
                            trailingSpace: modelData.hasMenu ? 34 : 0
                            function menu() { if (modelData.hasMenu) panel.showMenu(modelData.menu, text) }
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
                                onClicked: row.menu()
                            }
                        }
                    }
                }
            }
            Component {
                id: menuPage
                F.ScrollPane {
                    id: list
                    required property string title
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
                        F.MenuRow {
                            id: entry
                            required property var modelData
                            readonly property bool separator: modelData.isSeparator
                            width: list.body.width; height: separator ? 11 : 38
                            enabled: !separator && modelData.enabled
                            text: separator ? "" : modelData.text
                            active: !separator && modelData.checkState === Qt.Checked
                            image: separator || active ? "" : modelData.icon
                            symbol: active ? "check" : ""
                            suffix: !separator && modelData.hasChildren ? "❯" : ""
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
