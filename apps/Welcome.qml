import QtQuick
import "../forma" as F
import "../shell/models"

Item {
    id: root
    objectName: "welcome"
    readonly property bool shortWindow: height < 340

    // An inset sheet leaves the window's adjustable corner radius unobstructed.
    F.Thumbnail {
        id: cover
        visible: root.height >= 260
        x: 20; y: 20; width: root.width - 40
        height: Math.min(220, Math.max(80, root.height - 208))
        source: F.Style.wallpaper("Fold", false)
        resolution: 1280
    }
    Rectangle {
        anchors.fill: cover; visible: cover.visible; radius: cover.corners
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#c408071b" }
            GradientStop { position: 0.58; color: "transparent" }
        }
    }
    Image {
        visible: root.height >= 260
        anchors { left: parent.left; leftMargin: 44; top: parent.top; topMargin: root.shortWindow ? 34 : 46 }
        width: root.shortWindow ? 136 : 180; height: width * 64 / 206
        source: F.Style.asset("brand/wordmark-light.svg")
        sourceSize.width: Math.round(width)
    }
    F.Label {
        x: 47; y: 110; visible: !root.shortWindow
        text: "Make it yours."; size: 16; color: "#F3F5FA"; weight: Font.Medium
    }
    Column {
        anchors { bottom: actions.top; bottomMargin: root.shortWindow ? 14 : 28; left: parent.left; right: parent.right; leftMargin: 28; rightMargin: 28 }
        spacing: 10
        F.Label { text: "Welcome to Korsi"; weight: Font.DemiBold; size: root.shortWindow ? 20 : 24 }
        F.Label {
            width: parent.width; color: F.Style.muted; wrapMode: Text.WordWrap
            text: "Try a theme, switch layouts or take a look around. This preview runs in its own window. Your apps and system settings stay as they are."
        }
    }
    Row {
        id: actions
        anchors { left: parent.left; bottom: parent.bottom; margins: root.shortWindow ? 18 : 28 }
        spacing: 12
        F.Action { objectName: "welcome-studio"; primary: true; text: "Customize"; symbol: "palette"; onClicked: Session.customize() }
        F.Action {
            objectName: "welcome-guide"; text: "Explore the guide"; symbol: "book-open"
            onClicked: { Session.guidePage = "home"; Session.open("browser") }
        }
    }
    F.Label {
        visible: root.width > 540
        anchors { right: parent.right; rightMargin: 28; verticalCenter: actions.verticalCenter }
        text: "0.5 dev · Essentials"; color: F.Style.muted; size: 12; weight: Font.Medium
    }
}
