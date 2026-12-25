import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: viewer
    objectName: "viewer"
    readonly property string name: Profiles.wallpapers[Session.photo]
    readonly property bool focused: Session.activeId === "photos" && !Session.panel
    function move(delta) {
        const n = Profiles.wallpapers.length
        Session.photo = (Session.photo + n + delta) % n
    }
    Shortcut { sequence: "Left"; enabled: viewer.focused; onActivated: viewer.move(-1) }
    Shortcut { sequence: "Right"; enabled: viewer.focused; onActivated: viewer.move(1) }
    Image {
        anchors.fill: parent; anchors.bottomMargin: 70
        fillMode: Image.PreserveAspectFit
        sourceSize.width: Math.min(2560, Math.ceil(viewer.width / 512) * 512)
        source: F.Style.wallpaper(viewer.name, Session.showLight)
        asynchronous: true; retainWhileLoading: true; cache: false
    }
    Row {
        x: 16; y: parent.height - 50; spacing: 8
        F.Action { objectName: "photo-back"; flat: true; symbol: "chevron-left"; hint: "Previous"; onClicked: viewer.move(-1) }
        F.Label {
            anchors.verticalCenter: parent.verticalCenter; width: 68; horizontalAlignment: Text.AlignHCenter
            text: viewer.name; weight: Font.DemiBold
        }
        F.Action { objectName: "photo-next"; flat: true; symbol: "chevron-right"; hint: "Next"; onClicked: viewer.move(1) }
    }
    Row {
        anchors { right: parent.right; rightMargin: 20; bottom: parent.bottom; bottomMargin: 16 }
        spacing: 12
        F.Action {
            objectName: "photo-variant"; symbol: Session.showLight ? "moon" : "sun"; flat: true
            text: viewer.width > 534 ? (Session.showLight ? "Dark" : "Light") : ""
            hint: "Switch variant"
            onClicked: Session.showLight = !Session.showLight
        }
        F.Action {
            objectName: "use-wallpaper"; primary: true; symbol: "palette"; text: "Try in Lahaf"
            onClicked: {
                Profiles.change(Object.assign({}, Profiles.draft, {
                    wallpaper: viewer.name.toLowerCase(), variant: Session.showLight ? "light" : "dark"
                }))
                Session.customize()
            }
        }
    }
}
