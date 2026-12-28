"""Exercise Qt input-method events and accessible controls without a host IME."""
import os
from pathlib import Path
import sys

os.environ.update(QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAccessible, QGuiApplication, QInputMethodEvent
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest


ROOT = Path(__file__).resolve().parents[1]


def key(window, code, modifiers=Qt.NoModifier):
    QTest.keyClick(window, code, modifiers)
    QTest.qWait(30)


def check(window, live):
    assert isinstance(window, QQuickWindow) and QTest.qWaitForWindowActive(window)
    if not live:
        key(window, Qt.Key_Space, Qt.ControlModifier)
    QTest.qWait(320)
    field = window.activeFocusItem()
    assert field.objectName() == ('live-search' if live else 'launcher-search')
    info = QAccessible.queryAccessibleInterface(field)
    assert info.role() == QAccessible.Role.EditableText
    assert info.text(QAccessible.Text.Name) == 'Search the desktop'
    selected = info.text(QAccessible.Text.Description)
    assert selected.startswith('Lahaf Studio, 1 of '), selected
    key(window, Qt.Key_Down)
    assert info.text(QAccessible.Text.Description) != selected
    key(window, Qt.Key_Up)
    assert info.text(QAccessible.Text.Description) == selected

    # A platform input method can keep several candidate characters pending.
    # No desktop command or result change is allowed during composition.
    phrase = 'کرسی'
    app.sendEvent(field, QInputMethodEvent(phrase, []))
    assert field.property('inputMethodComposing') and not field.property('text')
    assert field.property('preeditText') == phrase and field.property('composing')
    assert field.property('font').family() == 'Vazirmatn'
    key(window, Qt.Key_Down)
    assert info.text(QAccessible.Text.Description) == selected
    key(window, Qt.Key_Escape)
    assert window.activeFocusItem() == field
    commit = QInputMethodEvent()
    commit.setCommitString(phrase)
    app.sendEvent(field, commit)
    assert not field.property('inputMethodComposing') and field.property('text') == phrase
    assert info.text(QAccessible.Text.Description) == 'No results'
    key(window, Qt.Key_A, Qt.ControlModifier)
    key(window, Qt.Key_Backspace)
    assert info.text(QAccessible.Text.Description) == selected
    # Wayland text-input-v3 may send a cursor attribute with an empty preedit
    # after a commit. Qt can still set inputMethodComposing on this event.
    cursor = QInputMethodEvent.Attribute(QInputMethodEvent.AttributeType.Cursor, 0, 1, None)
    app.sendEvent(field, QInputMethodEvent('', [cursor]))
    assert not field.property('composing')
    key(window, Qt.Key_Down)
    assert info.text(QAccessible.Text.Description) != selected
    app.sendEvent(field, QInputMethodEvent('', [cursor]))
    key(window, Qt.Key_Escape)
    QTest.qWait(300)
    assert window.activeFocusItem() != field


def check_close(window):
    key(window, Qt.Key_Comma, Qt.ControlModifier)
    QTest.qWait(280)
    # An editor on another workspace has no active shortcuts, but it can
    # still contain the only copy of a design that hasn't been imported.
    for code in (Qt.Key_End, Qt.Key_Up, Qt.Key_Up, Qt.Key_Right, Qt.Key_Tab, Qt.Key_Space):
        key(window, code)
    field = window.activeFocusItem()
    assert field.objectName() == 'design-json'
    field.setProperty('text', 'partly entered design')
    field.setProperty('cursorPosition', 4)
    key(window, Qt.Key_2, Qt.ControlModifier)
    assert not field.isVisible()
    assert not window.close() and window.isVisible()
    assert window.activeFocusItem().objectName() == 'cancel-exit'
    key(window, Qt.Key_Escape)
    assert not field.isVisible()
    key(window, Qt.Key_1, Qt.ControlModifier)
    assert window.activeFocusItem() == field
    assert field.property('text') == 'partly entered design' and field.property('cursorPosition') == 4
    key(window, Qt.Key_Escape)
    key(window, Qt.Key_F6)
    key(window, Qt.Key_Home)
    assert window.activeFocusItem().objectName() == 'page-appearance'
    # Use the native close path, including a repeated request and an explicit
    # exit. A successful Apply in this host still leaves a temporary design.
    key(window, Qt.Key_Right)
    key(window, Qt.Key_Tab)
    key(window, Qt.Key_Space)
    for _ in range(2):
        assert not window.close() and window.isVisible()
        assert window.activeFocusItem().objectName() == 'cancel-exit'
    key(window, Qt.Key_Escape)
    assert window.activeFocusItem().objectName() == 'page-appearance'
    key(window, Qt.Key_S, Qt.ControlModifier)
    assert not window.close() and window.isVisible()
    key(window, Qt.Key_Tab)
    assert window.activeFocusItem().objectName() == 'quit'
    key(window, Qt.Key_Space)
    assert not window.isVisible()


def essentials(window):
    assert QTest.qWaitForWindowActive(window)
    key(window, Qt.Key_4, Qt.ControlModifier)
    key(window, Qt.Key_Left)
    key(window, Qt.Key_Tab)
    key(window, Qt.Key_Tab)
    field = window.activeFocusItem()
    assert field.objectName() == 'catalog-search', field.objectName()
    info = QAccessible.queryAccessibleInterface(field)
    assert info.role() == QAccessible.Role.EditableText
    assert info.text(QAccessible.Text.Name) == 'جست‌وجو در فدورا'
    assert info.text(QAccessible.Text.Description) == 'انتخاب‌های روزمره'
    phrase = 'فایل'
    app.sendEvent(field, QInputMethodEvent(phrase, []))
    assert field.property('composing') and not field.property('text')
    assert field.property('font').family() == 'Vazirmatn'
    key(window, Qt.Key_Down)
    key(window, Qt.Key_1, Qt.ControlModifier)
    key(window, Qt.Key_F, Qt.ControlModifier)
    key(window, Qt.Key_L, Qt.ControlModifier)
    key(window, Qt.Key_F6)
    assert window.activeFocusItem() == field
    assert field.property('preeditText') == phrase
    commit = QInputMethodEvent()
    commit.setCommitString(phrase)
    app.sendEvent(field, commit)
    assert not field.property('composing') and field.property('text') == phrase
    description = info.text(QAccessible.Text.Description)
    assert description == 'نتیجهٔ جست‌وجو  ·  \u2066۳\u2069', repr(description)
    key(window, Qt.Key_Down)
    assert window.activeFocusItem().objectName() == 'app-Thunar'
    key(window, Qt.Key_F6)
    assert window.activeFocusItem().objectName() == 'nav-apps'


if __name__ == '__main__':
    app = QGuiApplication([sys.argv[0], 'desktop'])
    engine = QQmlApplicationEngine()
    engine.load(str(ROOT / 'Preview.qml'))
    preview = engine.rootObjects()[0]
    check(preview, False)
    check_close(preview)
    # Load the live QML scene without Quickshell or a connection to a real seat.
    engine.loadData(b'''import QtQuick
import "session"
import "shell/models"
Window {
    width: 1280; height: 800; visible: true
    Loader { active: !!Live.panel; anchors.fill: parent; focus: true; sourceComponent: PanelScene {} }
    Component.onCompleted: Live.toggle("launcher")
}''', QUrl.fromLocalFile(str(ROOT / 'InputTest.qml')))
    assert len(engine.rootObjects()) == 2
    check(engine.rootObjects()[1], True)
    engine.loadData(b'''import QtQuick
import "essentials"
Window {
    width: 410; height: 470; visible: true
    Hub {
        id: hub
        anchors.fill: parent
        // This host has no Quickshell process. The ASCII-only release list
        // adds no package rows for this Persian query; show the local cards.
        Connections {
            target: hub.tools
            function onSearchKeyChanged() {
                const key = hub.tools.searchKey
                if (key) hub.tools.receivePage(key, {index: {total: 67222}, count: 0, rows: []})
            }
        }
        Component.onCompleted: {
            tools.prefs = {language: "fa", mirror: "auto", offline: true, finished: false}
            tools.ready = true
        }
    }
}''', QUrl.fromLocalFile(str(ROOT / 'InputEssentials.qml')))
    essentials(engine.rootObjects()[2])
    print('Qt preedit, Persian commit, keyboard navigation, accessible searches in both launchers and Essentials, and preview close confirmation passed.')
