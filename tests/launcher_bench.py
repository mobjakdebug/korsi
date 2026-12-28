"""Compare two source trees in Qt Quick. No compositor, IPC, disk scan or package manager."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import time

os.environ.update(QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')

from PySide6.QtCore import QCoreApplication, QEvent, QUrl, qVersion
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtTest import QTest


SCENE = b'''
import QtQuick
import "session"
import "shell/models"
import "forma" as F
Window {
    id: root
    width: 1280; height: 800; visible: true
    property bool ready: Live.interactive
    property bool reduced: false
    function showMenu() { Live.toggle("launcher") }
    function hideMenu() { Live.dismiss() }
    Binding { target: F.Style; property: "reduceMotion"; value: root.reduced }
    Loader { anchors.fill: parent; active: !!Live.panel; focus: active; sourceComponent: PanelScene {} }
    Component.onCompleted: {
        Live.applications = Array.from({length: 512}, (_, i) => ({
            id: "org.example." + i, name: (i % 32 ? "Utility " : "Journals ") + i,
            generic: "Desktop application", keywords: i % 32 ? "tools folder" : "notes journal",
            icon: "", class: "example"
        }))
    }
}
'''


def create(tree):
    assert (tree / 'session/LiveLauncher.qml').is_file()
    engine = QQmlApplicationEngine()
    engine.loadData(SCENE, QUrl.fromLocalFile(str(tree.resolve() / 'Measure.qml')))
    window, = engine.rootObjects()
    assert isinstance(window, QQuickWindow)
    return engine, window


def measure(window, reduced):
    window.requestActivate()
    assert QTest.qWaitForWindowActive(window, 5000)
    window.setProperty('reduced', reduced)
    QCoreApplication.processEvents()
    start = time.perf_counter_ns()
    window.showMenu()
    while not window.property('ready'):
        assert time.perf_counter_ns() - start < 10_000_000_000, 'menu never became interactive'
        QTest.qWait(1)
    active = window.activeFocusItem()
    assert active.objectName() == 'live-search' and not active.property('text')
    assert not window.grabWindow().isNull()
    opening = time.perf_counter_ns() - start
    # Give both versions the same first character and render the same sixteen
    # results on subsequent edits. Measure the Qt work, without synthetic delays.
    start = time.perf_counter_ns()
    active.setProperty('text', 'jo')
    assert not window.grabWindow().isNull()
    first = time.perf_counter_ns() - start
    cpu = time.process_time_ns()
    start = time.perf_counter_ns()
    for prefix in ['jou', 'jour', 'journ', 'journa', 'journal', 'journals']:
        active.setProperty('text', prefix)
        QCoreApplication.processEvents()
        assert not window.grabWindow().isNull()
        selected = active.property('selectionDescription')
        assert selected == 'Journals 0, 1 of 16', (prefix, selected)
    elapsed = time.perf_counter_ns() - start
    cpu = time.process_time_ns() - cpu
    window.hideMenu()
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    QCoreApplication.processEvents()
    return [round(ns / 1e6, 3) for ns in (opening, first, elapsed, cpu)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path, help='older Korsi source tree')
    parser.add_argument('after', type=Path, nargs='?', default=Path(__file__).resolve().parents[1])
    parser.add_argument('--samples', type=int, default=12)
    args = parser.parse_args()
    assert args.samples > 0
    app = QGuiApplication([])
    scenes = {'before': create(args.before), 'after': create(args.after)}
    report = {'qt': qVersion(), 'platform': app.platformName(), 'entries': 512,
              'columns_ms': ['open_and_grab', 'first_query_and_grab', 'six_edits_and_grabs', 'six_edits_cpu'], 'results': {}}
    for reduced in (False, True):
        group = {key: [] for key in scenes}
        for i in range(args.samples + 2):
            for name in (reversed(scenes) if i % 2 else scenes):
                sample = measure(scenes[name][1], reduced)
                if i >= 2:
                    group[name].append(sample)
        for name, samples in group.items():
            report['results'][name + ('_reduced' if reduced else '_default')] = {
                'median': [round(median(col), 3) for col in zip(*samples)], 'samples': samples}
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
