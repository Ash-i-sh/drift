"""Films a finished character in the app's own stage, with the app's own physics, and makes its contact sheet.
    make.py film  <who>            dist/alive/characters/<who>/show.mp4: light and dark desktop, real size and 3 times
    make.py film  <who> still 3 9  single moments of the film as pictures, to look at
    make.py sheet <who>            dist/alive/characters/<who>/sheet.png: every row, and at the size it has on the desktop"""
import collections, json, math, os, random, subprocess, sys, time, types
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import where; where.fonts(); KIT = where.WORK.as_posix(); sys.path.insert(0, str(where.APP)); sys.dont_write_bytecode = True
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath
app = QApplication([]); mode, who, *rest = sys.argv[1:]
WIDE, HIGH, FPS = 2400, 298, 30
import native
native.overlay = lambda w: None; native.lift = lambda w: None; native.area = lambda s: QRect(0, 0, WIDE, HIGH + 2); native.tops = lambda *a: []; native.foreground = lambda notice=False: ((0, 0, 0, 0), '', False, 0, False)
import cast, living, plays, real
class Pointer:      # nobody's mouse
    @staticmethod
    def pos(): return QPointF(-9000, -9000).toPoint()
cast.QCursor = plays.QCursor = Pointer; clock = [1000.]; base = time.time(); time.perf_counter = lambda: clock[0]; time.time = lambda: base + clock[0]; random.seed(5)
look = cast.Character(Path(KIT) / 'characters' / who)
if not look.parts or not look.parts.living: raise SystemExit('the app does not take these pictures as a living body')


class Island:
    name = 'show'; zoom = 1
    def __init__(self): self.scr = app.primaryScreen()
    def island(self): return QRect(WIDE // 2 - 100, 0, 200, 32)
    def placement(self): return ('Top',)
    def isVisible(self): return True
    def card(self, *a, **k): pass


def hub():
    packs = types.SimpleNamespace(now=None, outfit=None, cast={look.id: look}); packs.castmates = lambda l: []; h = types.SimpleNamespace(o=dict(adventure='Never', sceneDialogue=True, react=True, motion=True), packs=packs, words=None, windows={}, quiet=False, idle=0, word=''); h.expression = lambda view='': h.word; h.calm = lambda: False; h.tops = lambda s: []; h.refresh = lambda: None; h.save = lambda: None
    def bad(l, ex, stage=None): raise ex
    h.cast = types.SimpleNamespace(stage=None, unfit=bad, scenes=types.SimpleNamespace(window=None)); return h


def quiet():
    while True: yield 1.


OWN = {k: (v['title'], v['place'], v['times'] * len(look.parts.motion[k]) / look.parts.pace[k]) for k, v in look.parts.own.items()}      # what only this character does: title, where, how long
SCRIPT = []; ACTS = []; end = 0.      # (when it starts, what it is called)
def add(name, long):
    """The next piece of the film."""
    global end
    SCRIPT.append((round(end, 2), name)); end += long
def own(place):
    for k, (title, where_, long) in OWN.items():
        if where_ == place: ACTS.append((end, end + long, k)); add(title, long + .8)
for name, long in (('hanging', 3.4), ('up and down the rope', 3.6), ('pulled aside', 5.6)): add(name, long)      # a hard pull ends an action, so he comes to rest first
own('rope')
for name, long in (('waving', 1.6), ('music', 2.6), ('eating', 2.8), ('working', 2.2), ('napping', 3.6), ('worried', 1.6), ('aiming', 1.6), ('letting go', 1.8), ('standing', 1.8)): add(name, long)
own('floor')
for name, long in (('walking', 3.2), ('offering', 1.), ('glad', 1.4), ('end', 0)): add(name, long)
WHEN = {name: a for a, name in SCRIPT}
class Take:
    def __init__(self):
        self.s = s = cast.Stage(hub(), Island(), look); s.timer.stop(); s.begin(quiet()); s.think = lambda: None; s.len.to = s.want = max(look.length, 84.); self.seen = collections.Counter(); self.x = WIDE / 2
        for _ in range(420): self.step(None)
        self.t = 0.; self.rows = []
    def step(self, t):
        s = self.s; h = s.hero; clock[0] += 1 / 60
        if t is not None:
            at = lambda a: a <= t < a + 1 / 60
            w = WHEN
            if at(w['up and down the rope']): s.len.to = s.want * .4
            if at(w['up and down the rope'] + 1.5): s.len.to = s.want * 1.3
            if at(w['up and down the rope'] + 2.8): s.len.to = s.want
            if at(w['pulled aside']): s.gvx = 560.
            if at(w['pulled aside'] + 1.1): s.gvx += 380.
            for a, b, k in ACTS:
                slot = 'act' if OWN[k][1] == 'floor' else 'doing'
                if at(a): setattr(h, slot, k)
                if at(b): setattr(h, slot, '')
            if at(w['waving']): h.doing = 'greeting'
            if at(w['music']): h.doing = ''
            for name, word in (('music', 'music'), ('eating', 'eat'), ('working', 'code'), ('napping', 'nap'), ('worried', 'worried'), ('aiming', '')):
                if at(w[name]): s.h.word = word
            if w['aiming'] <= t < w['letting go'] - .2: a = math.radians(60 - 50 * math.cos((t - w['aiming']) / 1.4 * math.tau)); h.aim((h.x + 200 * math.sin(a), h.y + 200 * math.cos(a)))
            if at(w['letting go']): h.stand('stand'); s.release((90, -140))
            if h.mode == 'floor':
                if w['walking'] <= t < w['offering']: h.running = True; h.face = 1; h.vx += ((95 if t < w['walking'] + 1.5 else 185) - h.vx) * .1
                if at(w['offering']): h.running = False; h.face = -1; h.stand('pour')
                if at(w['glad']): h.stand('cheer')
        s.advance(1 / 60); self.x += (h.x + h.vx * .02 - self.x) * .13; living.frame(h) if h.mode != 'x' else 0; self.seen[h.moves.name] += 1
    def paint(self, p, w, h, z, dark):
        """What a piece of the desktop w by h pixels shows, z times as big, with the character in its middle."""
        s = self.s; p.save(); p.setClipRect(QRectF(0, 0, w, h)); p.fillRect(QRectF(0, 0, w, h), QColor('#14161c' if dark else '#eef0f4')); p.scale(z, z); off = self.x - w / z / 2; p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 16) if dark else QColor(20, 30, 60, 20))
        for i in range(int(off // 24), int((off + w / z) // 24) + 2):
            for j in range(1, 13): p.drawEllipse(QPointF(i * 24 - off, j * 24), .9, .9)
        p.fillRect(QRectF(0, HIGH, w / z, 6), QColor('#262a35' if dark else '#d4d8e2')); p.translate(-off, 0); p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform); s.paint(p); n = QPainterPath(); r = s.i.island(); n.addRoundedRect(QRectF(r).adjusted(0, -20, 0, 0), 12, 12); p.fillPath(n, QColor('#000000')); p.restore()
    def picture(self, label):
        W, H = 1680, 912; im = QImage(W, H, QImage.Format_RGB32); im.fill(QColor('#000000')); p = QPainter(im)
        for k, dark in enumerate((False, True)):
            p.save(); p.translate(k * W / 2, 0); self.paint(p, 220, 304, 1, dark); p.fillRect(QRectF(0, 304, 220, H - 304), QColor('#14161c' if dark else '#eef0f4')); p.setPen(QColor('#8a90a0')); p.setFont(QFont('Segoe UI', 11)); p.drawText(QRectF(14, 318, 200, 22), 'real size'); p.setPen(QColor('#c9ced8' if dark else '#40465a')); p.setFont(QFont('Segoe UI', 14)); p.drawText(QRectF(14, 344, 200, 28), label); p.translate(221, 0); self.paint(p, W / 2 - 221, 912, 3, dark); p.restore()
        p.end(); return im


def film(stills):
    k = Take(); out = f'{KIT}/characters/{who}/show.mp4'; end = SCRIPT[-1][0]; n = round(end * FPS); pipe = None
    if not stills: pipe = subprocess.Popen([where.ffmpeg(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', '1680x912', '-r', str(FPS), '-i', '-', '-threads', '4', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    order = []
    for f in range(n):
        for _ in range(2): k.step(f / FPS + _ / 60)
        name = k.s.hero.moves.name
        if not order or order[-1][1] != name: order.append((round(f / FPS, 2), name))
        label = [l for a, l in SCRIPT if a <= f / FPS][-1]
        if pipe: shot = k.picture(label); pipe.stdin.write(bytes(shot.constBits()))      # shot must live until it is written
        elif any(abs(f / FPS - float(s)) < .5 / FPS for s in stills): os.makedirs(f'{KIT}/{who}/film', exist_ok=True); k.picture(label).save(f'{KIT}/{who}/film/{f / FPS:05.2f}.png')
    if pipe: pipe.stdin.close(); pipe.wait(); print(out, os.path.getsize(out) // 1024, 'KB')
    print('rows as the app picked them:', ' '.join(f'{a}:{b}' for a, b in order)); lost = set(look.parts.motion) - set(k.seen); print('rows not in the film:', ' '.join(sorted(lost)))


def sheet():
    m = look.parts.motion; u = look.unit; z = 1.35; cols = 10; cw, ch = 30 * u * z * .82, 29 * u * z * .82; left = 96; names = list(m); im = QImage(round(left + cols * cw), round(60 + len(names) * ch + 330), QImage.Format_RGB32); im.fill(QColor('#dfe3ea')); p = QPainter(im); p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform); p.setFont(QFont('Segoe UI', 13)); p.setPen(QColor('#20242e')); p.drawText(QRectF(12, 10, 900, 34), f'{look.name}: every row, ten moments each; at the bottom at real size'); p.setFont(QFont('Segoe UI', 9))
    for r, name in enumerate(names):
        row = m[name]; y = 60 + r * ch; p.setPen(QColor('#20242e')); p.drawText(QRectF(10, y + ch / 2 - 18, left - 12, 40), f'{name}\n{len(row)} pictures')
        for c in range(cols): key = row[round(c * (len(row) - 1) / (cols - 1)) if name in ('sway', 'aim') else int(c * len(row) / cols)]; p.save(); p.translate(left + (c + .5) * cw, y + ch * .52); p.scale(u * z * .82, u * z * .82); look.parts.draw(p, key); p.restore()
    y = 60 + len(names) * ch + 8; W = im.width()
    for k, dark in enumerate((False, True)):
        p.fillRect(QRectF(0, y + k * 160, W, 156), QColor('#14161c' if dark else '#ffffff')); show = [n for n in names if n not in ('aim', 'pose-sneak')]; w = W / 11
        for i, name in enumerate(show[:11] if not dark else show[11:22] + show[:max(0, 22 - len(show))]): row = m[name]; p.save(); p.translate((i + .5) * w, y + k * 160 + 84); p.scale(u, u); look.parts.draw(p, row[len(row) // 3]); p.restore()
    p.end(); out = f'{KIT}/characters/{who}/sheet.png'; im.save(out); print(out, im.width(), im.height())


if __name__ == '__main__':
    if mode == 'film': film(rest[1:] if rest[:1] == ['still'] else [])
    else: sheet()
    sys.stdout.flush(); os._exit(0)
