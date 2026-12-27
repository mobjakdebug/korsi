import QtQuick
import QtTest
import "../forma" as F

Item {
    width: 520
    height: 540
    visible: true
    F.ScrollPane {
        anchors.fill: parent
        F.Label { text: "Korsi · کرسی" }
        F.Action { id: button; text: "Test"; hint: "Action"; symbol: "check" }
        F.Choice {
            id: picker
            objectName: "choice"
            label: "Palette"
            options: [{id:"a", name:"A"}, {id:"b", name:"B"}]
            value: "a"
            onPicked: value => picker.value = value
        }
        F.Toggle { id: toggle; width: 280; text: "Reduce motion"; value: false; onEdited: value => toggle.value = value }
        F.Slider { id: slider; modelValue: 20; onEdited: newValue => slider.modelValue = newValue }
        F.MenuRow { text: "About"; symbol: "info" }
        F.Thumbnail { width: 160; height: 90; source: F.Style.wallpaper("fold", false); caption: "Fold" }
    }
    TestCase {
        name: "Forma"
        when: windowShown
        SignalSpy { id: clicks; target: button; signalName: "clicked" }
        SignalSpy { id: edits; target: slider; signalName: "edited" }

        function test_slider_updates() {
            slider.modelValue = 20
            edits.clear()
            slider.modelValue = 50
            compare(slider.value, 50)
            slider.modelValue = 120
            compare(slider.value, 100)
            slider.enabled = false
            slider.value = 30
            compare(slider.value, 100)
            slider.enabled = true
            slider.modelValue = 20
            compare(edits.count, 0)
            slider.value = 44.6
            compare(slider.modelValue, 45)
            compare(slider.value, 45)
            compare(edits.count, 1)
            slider.forceActiveFocus()
            keyClick(Qt.Key_Left)
            compare(slider.modelValue, 44)
            compare(edits.count, 2)
            slider.modelValue = 20
            compare(slider.value, 20)
            compare(edits.count, 2)
        }
        function test_interaction() {
            mouseClick(button)
            compare(clicks.count, 1)
            mouseClick(findChild(picker, "choice-b"))
            compare(picker.value, "b")
            toggle.forceActiveFocus()
            keyClick(Qt.Key_Space)
            verify(toggle.value)
            slider.forceActiveFocus()
            keyClick(Qt.Key_Right)
            compare(slider.value, 21)
        }
        function test_fonts() {
            compare(F.Style.inter.status, FontLoader.Ready)
            compare(F.Style.jetbrains.status, FontLoader.Ready)
            compare(F.Style.vazirmatn.status, FontLoader.Ready)
        }
    }
}
