"""Clipboard history: text and screenshots from other apps, private copies left out, copies the system never announced,
no doubles, and copying a picture back. A stand-in clipboard is used, so the real one and the Windows history stay untouched."""
import sys, os, json, time, tempfile
from pathlib import Path
sys.path.insert(0, 'app')
from drift import *
native.media=lambda *a:{}   # Never the real player, whatever state Windows is in.
from PySide6.QtGui import QImage, QColor

app = QApplication.instance() or QApplication([]); app.setQuitOnLastWindowClosed(False)
folder = tempfile.TemporaryDirectory(); path = Path(folder.name) / 'c.json'
path.write_text(json.dumps(dict(character='None', pet=False, season='Off', clipboard=True, claude=False, themeSync=False, updates='Off', motion=False)))

class Board(QObject):
    """Stands in for the system clipboard."""
    dataChanged = Signal()
    def __init__(self): super().__init__(); self.words, self.picture, self.seq = '', QImage(), 0
    def text(self): return self.words
    def image(self): return QImage(self.picture)
    def setText(self, text): self.copy(text)
    def setImage(self, image): self.copy('', image)
    def copy(self, text='', image=QImage(), announce=True):
        self.words, self.picture = text, image; self.seq += 1
        if announce: self.dataChanged.emit()

board = Board(); marks = {}; source = ['notepad.exe']
app.clipboard = lambda: board
clips.QApplication = type('Stand', (), {'clipboard': staticmethod(lambda: board)})
native.clip_seq = lambda: board.seq
native.has_format = lambda name: name in marks
native.clip_marker = lambda name: marks.get(name)
native.clip_source = lambda: source[0]
h = Hub(app, path)
failed = 0

def check(name, ok):
    global failed
    print(('ok   ' if ok else 'FAIL ') + name); failed += not ok

def wait(seconds=.3):
    end = time.time() + seconds
    while time.time() < end: app.processEvents(); time.sleep(.02)

def red():
    image = QImage(40, 30, QImage.Format_RGB32); image.fill(QColor(230, 40, 40)); return image

texts = lambda: [r[0] for r in h.clips if not clips.picture(r)]
board.copy('first text'); wait()
check('text from another app is kept', texts() == ['first text'])
marks['CanIncludeInClipboardHistory'] = 1; board.copy('allowed text'); wait(); marks.clear()
check('a copy marked for the history is kept', 'allowed text' in texts())
marks['CanIncludeInClipboardHistory'] = 0; board.copy('left out'); wait(); marks.clear()
check('a copy kept out of the history is skipped', 'left out' not in texts())
marks['CanIncludeInClipboardHistory'] = None; board.copy('unreadable'); wait(); marks.clear()
check('a marker that cannot be read is treated as private', 'unreadable' not in texts())
marks['ExcludeClipboardContentFromMonitorProcessing'] = 1; board.copy('secret'); wait(); marks.clear()
check('a private copy is skipped', 'secret' not in texts())
source[0] = 'KeePassXC.exe'; board.copy('password'); wait(); source[0] = 'notepad.exe'
check('a copy from a password manager is skipped', 'password' not in texts())
board.copy('quiet text', announce=False); wait(1.6)
check('a copy the system did not announce is still picked up', texts()[:1] == ['quiet text'])
source[0] = 'SnippingTool.exe'; board.copy(image=red()); wait(); source[0] = 'notepad.exe'
check('a screenshot is kept', len(h.clips) == 4 and clips.picture(h.clips[0]))
check('its label says what it is', h.clips[0][0].startswith('Screenshot') and '40 × 30' in h.clips[0][0])
check('it is stored compressed', clips.picture(h.clips[0]) and len(h.clips[0][3].png) < 4000)
first = h.clips[0][3]; board.copy(image=red()); wait()
check('the same picture again is not doubled', len(h.clips) == 4 and h.clips[0][3] is first)
i = next(iter(h.windows.values()))
def drawn():
    # An open panel closes when the pointer is elsewhere, so look right after opening it.
    i.showpanel('Clipboard'); app.processEvents()
    image = i.grab().toImage(); ratio = image.devicePixelRatio()
    return any(c.red() > 180 and c.green() < 90 for c in (image.pixelColor(int(x * ratio), int(y * ratio)) for x, y in ((i.width() / 2 - 168, 106), (i.width() / 2 - 164, 108))))
check('the panel shows the picture', any(drawn() for _ in range(3)))
i.activate('row:copy:Clipboard:0'); wait()
check('copying it back puts the picture on the clipboard', board.picture.width() == 40 and board.picture.height() == 30)
check('copying it back does not double it', len(h.clips) == 4)
board.copy('first text'); wait()
check('text copied again moves to the top', h.clips[0][0] == 'first text' and len(h.clips) == 4)
print('All clipboard checks passed' if not failed else f'{failed} clipboard checks failed')
sys.stdout.flush(); os._exit(1 if failed else 0)
