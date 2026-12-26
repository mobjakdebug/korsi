//@ pragma AppId org.korsi.Desktop
pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import "shell/models"
import "session/host"
import "forma" as F

ShellRoot {
    id: root
    readonly property bool nested: !!Quickshell.env("KORSI_SESSION_DIR") && !!Quickshell.env("NIRI_SOCKET")
    Component.onCompleted: {
        if (!nested) { console.error("Start the Wayland shell with ./korsi session"); Qt.quit() }
    }
    LazyLoader {
        active: root.nested
        component: Scope {
            Backend { id: backend }
            Binding { target: F.Style; property: "theme"; value: Profiles.draft.theme }
            Binding { target: F.Style; property: "accentName"; value: Profiles.draft.accent }
            Binding { target: F.Style; property: "typeface"; value: Profiles.draft.font }
            Binding { target: F.Style; property: "duration"; value: Profiles.draft.duration }
            Binding { target: F.Style; property: "easing"; value: Profiles.draft.easing }
            Binding { target: Session; property: "powerSaver"; value: !!Live.devices && Live.devices.power === "power-saver" }
            Binding { target: F.Style; property: "reduceMotion"; value: Profiles.draft.reduceMotion || Session.powerSaver }
            Variants {
                model: Quickshell.screens
                delegate: Output {
                    required property var modelData
                    monitor: modelData
                    ready: backend.ready
                }
            }
        }
    }
}
