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
        'pose-punch': ('floor', 12, 10), 'pose-wind': ('floor', 12, 10), 'pose-crouch': ('floor', 12, 8), 'land': ('floor', 10, 20), 'pose-sneak': ('floor', 8, 8)}
ONCE = {'land'}                # played once and not round and round
PACE = {}
def snap(path, samples):
    """Takes a picture, and finds out by itself whether the graphics card or the processor is quicker when the computer is shared."""
    t = time.time(); shoot(path, samples); d = time.time() - t; now = S.cycles.device; PACE.setdefault(now, []).append(d); print('  %s %.1fs on %s' % (os.path.basename(path), d, now), flush=True)
    if len(PACE) == 1 and now == 'GPU' and len(PACE[now]) >= 2 and d > 14: S.cycles.device = 'CPU'
    elif now == 'CPU' and len(PACE) == 2 and len(PACE['CPU']) == 2 and PACE['CPU'][-1] > PACE['GPU'][-1]: S.cycles.device = 'GPU'
ENDS = {'sway', 'aim'}          # first and last picture are the two ends, not neighbours in a loop
def moment(row, i, table=ROWS): n = table[row][1]; return i / (n - 1) if row in ENDS else i / n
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


def run(who):
    MODE, OUT, *want = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(OUT, exist_ok=True); T0 = time.time(); table = {**ROWS, **getattr(who, 'TABLE', {})}; rows = who.rows()
    print('BUILT %.0fs' % (time.time() - START), flush=True)
    if MODE == 'look':
        for i, spec in enumerate(want):
            row, t = spec.split(':'); who.pose(row, float(t[:-1]) / seconds(row, table) if t[-1] == 's' else float(t)); who.push(); frame(*who.WINDOW.get(row, who.WINDOW[table[row][0]]), getattr(who, 'LOOK', 10)); snap(os.path.join(OUT, f'{i:02d}-{row}-{t}.png'), 24); print('LOOK', spec, '%.1fs' % (time.time() - T0), flush=True)
    elif MODE == 'head': who.head(OUT); print('HEADS %.0fs' % (time.time() - T0))
    else:
        for row in want or list(rows):
            kind, n, fps = table[row]; left, top = frame(*who.WINDOW.get(row, who.WINDOW[kind]), who.PPU); doc = dict(kind=kind, fps=fps, ppu=who.PPU, left=left, top=top, frames=[]); t0 = time.time()
            for i in range(n):
                doc['frames'].append(points(who.pose(row, moment(row, i, table)))); f = os.path.join(OUT, f'{row}-{i:02d}.png')
                if MODE == 'render' or MODE == 'fill' and not os.path.exists(f): who.push(); snap(f, who.SAMPLES)
            json.dump(doc, open(os.path.join(OUT, row + '.json'), 'w')); print('ROW %s %d pictures, %.2fs each' % (row, n, (time.time() - t0) / n), flush=True)
    print('DONE %s in %.0fs' % (MODE, time.time() - T0), flush=True)


START = time.time()
