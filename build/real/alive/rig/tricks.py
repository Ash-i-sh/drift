"""Plays every trick, story and game of a finished character in the app's own stage, and says which rows were asked for and what broke.
    make.py tricks <who> [trick ...]      writes dist/alive/<who>/film/tricks.png: nine moments of each"""
import collections, os, sys, traceback
who = sys.argv[1]; only = sys.argv[2:]; sys.argv = ['show.py', 'film', who]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import show
from show import *
import screen_play, stories
W, H = 250, 300; names = only or [*look.tricks, 'fetch', 'bubbles', *(stories.ALL if stories.available(look) else ())]; strips = []; broken = 0
for trick in names:
    k = Take(); s = k.s; del s.think; seen = collections.Counter(); gap = 0.; shots = []; error = ''
    try:
        if not s.perform(trick): print(f'{trick}: the stage does not want it'); continue
        f = 0
        while s.performing and f < 60 * 16:
            clock[0] += 1 / 60; s.advance(1 / 60); h = s.hero; living.frame(h); seen[h.moves.name] += 1; f += 1; k.x = h.x
            if h.mode == 'rope' and not h.hidden: q = h.picture_transform().map(QPointF(*h.art_point('grip'))); gap = max(gap, math.hypot(q.x() - s.gx, q.y() - s.gy))
            if f % 40 == 20: im = QImage(W, H, QImage.Format_RGB32); p = QPainter(im); k.paint(p, W, H, 1, len(shots) % 2 == 1); p.end(); shots.append(im)
    except Exception: error = traceback.format_exc().strip().splitlines()[-1]; broken += 1
    print(f'{trick:14s} {f / 60:5.1f} s  ' + ' '.join(f'{a}:{b / 60:.1f}' for a, b in seen.most_common()) + (f'  fist off the rope by {gap:.2f} px' if gap > .5 else '') + ('  BROKE: ' + error if error else ''), flush=True); strips.append((trick, shots[::max(1, len(shots) // 9)][:9]))
im = QImage(100 + 9 * W, len(strips) * H, QImage.Format_RGB32); im.fill(QColor('#30343f')); p = QPainter(im); p.setPen(QColor('white'))
for r, (t, shots) in enumerate(strips): p.drawText(8, r * H + 40, t); [p.drawImage(100 + c * W, r * H, i) for c, i in enumerate(shots)]
p.end(); os.makedirs(f'{KIT}/{who}/film', exist_ok=True); im.save(f'{KIT}/{who}/film/tricks.png'); print(f'{KIT}/{who}/film/tricks.png', im.width(), im.height(), 'broken:', broken); sys.stdout.flush(); os._exit(0)
