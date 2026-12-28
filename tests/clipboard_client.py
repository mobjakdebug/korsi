"""A real Wayland copy/paste target for the disposable nested shell test."""
import json
import os
from pathlib import Path
import sys

from PySide6.QtCore import QMimeData, QSocketNotifier, QTimer, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QWidget

assert os.environ.get('KORSI_TEST_XVFB') == '1' and os.environ.get('QT_QPA_PLATFORM') == 'wayland'
app = QApplication([])
clip = app.clipboard()
image = QImage('assets/wallpapers/previews/depth-dark.webp')
assert not image.isNull()
result = Path(os.environ['HOME']) / 'clipboard-target.json'


class Target(QWidget):
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_V and event.modifiers() == Qt.ControlModifier:
            value = clip.mimeData()
            if value.hasImage():
                same = clip.image().convertToFormat(QImage.Format_RGBA8888) == image.convertToFormat(QImage.Format_RGBA8888)
                content = {'picture': same, 'size': [clip.image().width(), clip.image().height()]}
            else:
                content = {'text': clip.text()}
            result.write_text(json.dumps(content))


def command():
    line = sys.stdin.readline()
    if not line:
        app.quit()
        return
    data = json.loads(line)
    if 'image' in data:
        clip.setImage(image)
    elif 'sensitive' in data:
        offer = QMimeData()
        offer.setText(data['sensitive'])
        offer.setData('x-kde-passwordManagerHint', b'secret')
        clip.setMimeData(offer)
    else:
        clip.setText(data['text'])
    QTimer.singleShot(280, lambda: print('sent', flush=True))


window = Target()
window.setWindowTitle('Korsi clipboard target')
window.resize(520, 340)
window.show()
reader = QSocketNotifier(0, QSocketNotifier.Read)
reader.activated.connect(command)
QTimer.singleShot(300, lambda: print('ready', flush=True))
sys.exit(app.exec())
