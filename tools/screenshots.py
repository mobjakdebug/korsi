#!/usr/bin/env python3
"""Capture the Qt previews or convert screenshots from the disposable Niri test."""
import argparse
import os
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['QT_QUICK_BACKEND'] = 'software'
os.environ['QT_SCALE_FACTOR'] = '1'

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QGuiApplication, QImage, QKeyEvent
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtTest import QTest

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / 'docs/images'


def items(item: QQuickItem):
    if item.isVisible():
        yield item
        for child in item.childItems():
            yield from items(child)


class Preview:
    def __init__(self, scene='Preview.qml'):
        self.engine = QQmlApplicationEngine()
        self.errors = []
        self.engine.warnings.connect(self.errors.extend)
        self.engine.load(str(ROOT / scene))
        self.window: QQuickWindow = self.engine.rootObjects()[0]
        self.window.resize(1440, 900)
        self.window.requestActivate()
        QTest.qWait(800)

    def find(self, name):
        for item in items(self.window.contentItem()):
            if item.objectName() == name:
                return item
        raise RuntimeError(f'No visible {name}')

    def center(self, name):
        item = self.find(name)
        return item.mapToScene(item.boundingRect().center()).toPoint()

    def click(self, *names):
        for name in names:
            QTest.mouseClick(self.window, Qt.LeftButton, Qt.NoModifier, self.center(name))
            QTest.qWait(280)

    def drag(self, name, delta):
        start = self.center(name)
        QTest.mousePress(self.window, Qt.LeftButton, Qt.NoModifier, start)
        for step in range(1, 7):
            QTest.mouseMove(self.window, start + delta * (step / 6), 20)
        QTest.mouseRelease(self.window, Qt.LeftButton, Qt.NoModifier, start + delta)
        QTest.qWait(280)

    def copy(self, label):
        self.click('page-profiles', 'copy-profile')
        self.find('design-field').setProperty('text', label)
        self.click('confirm-design')
        if self.find('use-copy-0').property('text') != label:
            raise RuntimeError(f'Failed to create {label}')

    def save(self, name, *, lossless=False):
        QTest.mouseMove(self.window, QPoint(2, 2))
        QTest.qWait(650)
        if self.errors:
            raise RuntimeError('\n'.join(error.toString() for error in self.errors))
        path = IMAGES / (name + '.webp')
        if not self.window.grabWindow().save(str(path), 'WEBP', 100 if lossless else 96):
            raise RuntimeError(f'Could not save {path}')
        print(path.relative_to(ROOT))


def installer():
    # Use only the two sample windows. No guest, serial transcript or account input.
    view = Preview('iso/PlannerPreview.qml')
    window = view.window

    def capture(name, width=1280, height=800):
        window.resize(width, height)
        view.save('planner-' + name, lossless=True)
        pane = view.find('plan-content')
        if pane.property('contentHeight') > pane.height():
            raise RuntimeError(f'{name} no longer fits at {width} × {height}')

    for lang, choice, example in [('en', 'plan-english', 'Aa1!'), ('fa', 'plan-persian', 'سلام')]:
        view.find(choice).click()
        capture('welcome-' + lang)
        view.find('plan-next').click()
        if view.find('review-target').property('checked'):
            raise RuntimeError('Unexpected preselected disk')
        capture('disk-' + lang)
        if lang == 'fa':
            capture('small-fa', 640, 480)
        QTest.keyClick(window, Qt.Key_K, Qt.ControlModifier)
        for letter in example:
            QGuiApplication.sendEvent(window, QKeyEvent(QEvent.KeyPress, ord(letter), Qt.NoModifier, letter))
        if not view.find('keyboard-exercise').property('complete'):
            raise RuntimeError(f'Keyboard example failed: {lang}')
        capture('keyboard-' + lang)
        QTest.keyClick(window, Qt.Key_Escape)
        QTest.keyClick(window, Qt.Key_Space)
        view.find('plan-next').click()
        view.find('plan-layout')
        capture('layout-' + lang, 1024, 768)
        if lang == 'en':
            capture('large-en', 1920, 1080)
        QTest.keyClick(window, Qt.Key_Escape)
        QTest.keyClick(window, Qt.Key_Escape)
    window.close()

    review = Preview('iso/Review.qml')
    review.window.resize(1280, 800)
    if review.window.title() != 'Korsi · Installation review':
        review.find('review-language').click()
    review.find('review-target').click()
    review.save('review-disk-en', lossless=True)
    review.find('review-next').click()
    review.find('review-language').click()
    review.find('review-summary')
    review.save('review-summary-fa', lossless=True)
    review.window.close()


def convert_session(directory, clipboard=False):
    names = ['settings', 'edge', 'focus', 'canvas', 'launcher', 'notifications', 'banner', 'fractional',
             'performance', 'shortcuts', 'recovery', 'session', 'displays', 'try-scale',
             'preferences', 'preferences-keyboard', 'preferences-access']
    # This capture needs the private two-output server and an AT-SPI client.
    if (directory / 'preferred-sound.png').is_file():
        names.append('preferred-sound')
    if clipboard:
        names = ['clipboard-' + tab for tab in ('start', 'history', 'search', 'pins', 'emoji', 'fa', 'symbols')]
    for name in names:
        image = QImage(str(directory / (name + '.png')))
        if (image.width(), image.height()) != (1280, 800):
            raise RuntimeError(f'Missing or unexpected {name}.png in {directory}')
        if clipboard:
            # Include the wallpaper around the 496 × 568 panel. Keep the
            # labels legible in two-column guides without the rest of Niri.
            image = image.copy(346, 92, 588, 624)
        path = IMAGES / ('live-' + name + '.webp')
        if not image.save(str(path), 'WEBP', 96):
            raise RuntimeError(f'Could not save {path}')
        print(path.relative_to(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument('--session', type=Path, metavar='DIR', help='Convert PNGs from tools/session-check.sh --capture DIR')
    sources.add_argument('--clipboard', type=Path, metavar='DIR', help='Convert the separate --clipboard captures')
    sources.add_argument('--installer', action='store_true', help='Capture the sample disk planner and review in both languages')
    options = parser.parse_args()
    app = QGuiApplication(['korsi', 'customize'])
    IMAGES.mkdir(parents=True, exist_ok=True)
    if options.installer:
        return installer()
    if options.session:
        return convert_session(options.session)
    if options.clipboard:
        return convert_session(options.clipboard, clipboard=True)
    view = Preview()
    frame = view.find('window-studio')
    if frame.mapRectToScene(frame.boundingRect()).getRect() != (164, 118, 1112, 632):
        raise RuntimeError('Studio moved. Update the banner crop in tools/readme_art.py.')
    view.save('lahaf')
    view.click('apply')  # Done closes an unchanged design.
    view.save('flow')
    view.click('dock-terminal')
    view.drag('title-terminal', QPoint(-180, 16))
    view.click('bar-quick')
    view.save('quick')
    view.click('bar-quick', 'close-terminal', 'dock-studio')
    view.copy('Workday')
    view.click('page-appearance')
    view.click('theme-porcelain', 'wall-mist', 'page-layout', 'layout-edge')
    QTest.qWait(700)
    view.save('edge')
    view.copy('Morning')
    view.click('page-appearance', 'theme-contrast', 'wall-prism', 'page-layout', 'layout-focus')
    view.click('apply', 'apply', 'bar-launcher')
    view.save('focus')
    view.click('launch-studio', 'page-appearance', 'theme-tide', 'wall-depth', 'page-layout', 'layout-canvas')
    view.click('page-widgets')
    view.drag('move-clock', QPoint(54, 46))
    view.drag('size-clock', QPoint(20, 8))
    view.drag('move-notes', QPoint(-48, 113))
    view.save('widgets')
    view.click('page-history')
    view.save('history')
    view.copy('Evening')
    QTest.qWait(2300)
    view.save('profiles')
    view.click('page-widgets', 'reset-page')
    view.click('apply', 'apply', 'widget-note-input-edit')
    view.find('widget-note-input-edit').setProperty('text', 'Studio notes\n\nTry Mist with Porcelain.\nKeep the clock on the left.')
    view.click('background')
    QTest.qWait(2100)  # Let the apply notification disappear.
    view.save('canvas')
    view.click('bar-launcher', 'launch-studio', 'page-appearance', 'theme-eclipse', 'wall-fold', 'preset-flow', 'page-bar')
    view.drag('module-notifications', QPoint(-112, 0))
    view.save('bar')
    view.window.close()
    app.processEvents()


if __name__ == '__main__':
    main()
