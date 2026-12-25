"""Runs a character's moves. Each character has one script that ends with  director.run(who).

    blender --background --factory-startup -t 4 --python <who>.py -- look OUT hang:.2 idle:0 ...   quick pictures, no pack
    blender ... -- render OUT hang idle ...     the real pictures of these rows (all of them when none is named)
    blender ... -- fill OUT hang idle ...       the same, but only pictures that are not there yet (after a stop)
    blender ... -- points OUT hang idle ...     only the points for the app, seconds instead of minutes
    blender ... -- head OUT                     the face for the notch, and the headphones

`who` gives: FOOT (kinds.FOOT of its body), PPU, SAMPLES, WINDOW, rows() and pose(row, t). pose() moves everything and gives
back its points in the scene (x right, z up); here they are turned into Drift's (y down)."""
import json, os, sys, time
from studio import *
# row: (kind, pictures, pictures a second). 0 = the app picks the picture from the rope, the angle or the ground.
ROWS = {'hang': ('rope', 40, 11), 'sway': ('rope', 13, 0), 'climb': ('rope', 20, 0), 'aim': ('rope', 10, 0), 'greeting': ('rope', 20, 15), 'cheer': ('rope', 20, 16), 'worried': ('rope', 28, 14), 'music': ('rope', 28, 25), 'work': ('rope', 28, 12),
        'eat': ('rope', 28, 12), 'nap': ('rope', 20, 6), 'drag': ('free', 16, 14), 'air': ('free', 14, 18), 'idle': ('floor', 28, 8), 'walk': ('floor', 16, 0), 'pose-cheer': ('floor', 14, 14), 'pose-offer': ('floor', 12, 8), 'pose-reach': ('floor', 12, 8),
        'pose-punch': ('floor', 12, 10), 'pose-wind': ('floor', 12, 10), 'pose-crouch': ('floor', 12, 8), 'pose-sneak': ('floor', 8, 8)}
ENDS = {'sway', 'aim'}          # first and last picture are the two ends, not neighbours in a loop
def moment(row, i, table=ROWS, ends=()): n = table[row][1]; return i / (n - 1) if row in ENDS or row in ends else i / n
def seconds(row, table=ROWS):
    """How long one loop lasts on the screen. Rows driven by the rope or the ground: at a normal pace."""
    kind, n, fps = table[row]; return n / fps if fps else .4


def points(p):
    out = {}
    for k, v in p.items():
        if k == 'head': out.update({'head-x': v[0], 'head-y': -v[1], 'head-a': v[2]})
        elif k == 'slack': out['slack'] = v
        elif v is not None: out.update({k + '-x': v[0], k + '-y': -v[-1]})
    return {k: round(float(v), 3) for k, v in out.items()}


HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def orders(who):
    """Between two pictures: does what stands in do.py (then calls it done), so a colour or a pose can be changed without waiting for the graphics card again. True: stop."""
    import traceback; f = os.path.join(HOME, 'do.py')
    if os.path.exists(f):
        n = 1
        while os.path.exists(f'{f}.{n}.done'): n += 1
        text = open(f, encoding='utf-8').read(); os.rename(f, f'{f}.{n}.done')
        try: exec(compile(text, f'do.py.{n}.done', 'exec'), {**globals(), 'who': who, 'look': lambda *a, **k: look(who, *a, **k)}); print('ORDER', n, 'done', flush=True)
        except Exception: print('ORDER', n, 'FAILED', flush=True); traceback.print_exc(file=sys.stdout); sys.stdout.flush()
    return os.path.exists(os.path.join(HOME, 'stop'))


def look(who, OUT, want, samples=None, ppu=None):
    os.makedirs(OUT, exist_ok=True); table = {**ROWS, **getattr(who, 'TABLE', {})}; t0 = time.time()
    for i, spec in enumerate(want):
        row, t = spec.split(':'); who.pose(row, float(t)); who.push(); frame(*(who.WINDOW.get(row) or who.WINDOW[table[row][0]]), ppu or getattr(who, 'LOOK', 10)); shoot(os.path.join(OUT, f'{i:02d}-{row}-{t}.png'), samples or int(os.environ.get('LOOKS', 24))); print('LOOK', spec, '%.1fs' % (time.time() - t0), flush=True)


def rows_(who, MODE, OUT, want, until=None):
    os.makedirs(OUT, exist_ok=True); table = {**ROWS, **getattr(who, 'TABLE', {})}
    for row in want:
        kind, n, fps = table[row]; doc = dict(kind=kind, fps=fps, ppu=who.PPU, frames=[]); t0 = time.time(); made = 0
        for i in range(n):
            if MODE != 'points' and (orders(who) or until and time.time() > until): print('STOPPED in', row, i, flush=True); return False
            left, top = frame(*(who.WINDOW.get(row) or who.WINDOW[kind]), who.PPU); doc.update(left=left, top=top); f = os.path.join(OUT, f'{row}-{i:02d}.png'); need = MODE == 'render' or MODE == 'fill' and not os.path.exists(f); doc['frames'].append(points(who.pose(row, moment(row, i, table, getattr(who, 'ENDS', ())))))
            if need: who.push(); shoot(f + '.part.png', who.SAMPLES); os.replace(f + '.part.png', f); made += 1
        json.dump(doc, open(os.path.join(OUT, row + '.json'), 'w')); print('ROW %s %d pictures, %.2fs each' % (row, made, (time.time() - t0) / max(1, made)), flush=True)
    return True


def run(who):
    """look OUT row:t ... , and when GO names a folder the real rows follow in it at once (as `fill`), for MINUTES at the most, so that others get their turn."""
    MODE, OUT, *want = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(OUT, exist_ok=True); T0 = time.time(); rows = who.rows(); until = T0 + 60 * float(os.environ.get('MINUTES', 45))
    print('BUILT %.0fs' % (time.time() - START), flush=True)
    if MODE == 'look':
        import traceback
        for job in (lambda: look(who, OUT, want), *(() if os.environ.get('NOHEAD') else (lambda: who.head(OUT),))):
            keep = dict(who.__dict__)
            try: job()
            except Exception: print('FAILED', flush=True); traceback.print_exc(file=sys.stdout); sys.stdout.flush(); who.__dict__.clear(); who.__dict__.update(keep)
        print('HEADS %.0fs' % (time.time() - T0), flush=True)
        g = os.path.join(HOME, 'go.txt')
        if os.path.exists(g): folder, *order = open(g).read().split(); rows_(who, 'fill', os.path.join(HOME, folder), order or list(rows), until)
    elif MODE == 'head': who.head(OUT); print('HEADS %.0fs' % (time.time() - T0))
    else: rows_(who, MODE, OUT, want or list(rows), until if MODE == 'fill' else None)
    print('DONE %s in %.0fs' % (MODE, time.time() - T0), flush=True)


START = time.time()
