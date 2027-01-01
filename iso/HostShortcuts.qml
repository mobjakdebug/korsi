import QtQuick

FocusScope {
    id: root
    property bool guideEnabled: false
    property bool keyboardEnabled: false
    signal switchLanguage()
    signal toggleGuide()
    signal testKeyboard()
    signal closeRequested()
    focus: true

    Shortcut { sequence: "Ctrl+L"; autoRepeat: false; onActivated: root.switchLanguage() }
    Shortcut { sequence: "Ctrl+W"; autoRepeat: false; onActivated: root.closeRequested() }
    Shortcut { sequence: "Ctrl+G"; autoRepeat: false; enabled: root.guideEnabled; onActivated: root.toggleGuide() }
    Shortcut { sequence: "Ctrl+K"; autoRepeat: false; enabled: root.keyboardEnabled; onActivated: root.testKeyboard() }

    // With ir,us Qt can match both Ctrl+L and Ctrl+م for one press. Register
    // only the Latin shortcut and handle the ir-only key if it reaches us.
    Keys.onPressed: event => {
        if (event.modifiers !== Qt.ControlModifier || event.isAutoRepeat) return
        if (event.key === "م".charCodeAt(0)) root.switchLanguage()
        else if (event.key === "ص".charCodeAt(0)) root.closeRequested()
        else if (root.guideEnabled && event.key === "ل".charCodeAt(0)) root.toggleGuide()
        else if (root.keyboardEnabled && event.key === "ن".charCodeAt(0)) root.testKeyboard()
        else return
        event.accepted = true
    }
}
