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
        if want and want[0].startswith('@'): want = open(want[0][1:]).read().split()      # the list is read when the graphics card is free
        for i, spec in enumerate(want):
            row, t = spec.split(':'); t, _, ppu = t.partition('@'); who.pose(row, float(t)); who.push(); w_ = who.WINDOW.get(row, who.WINDOW[table[row][0]]); w_ = who.WINDOW['close'] if ppu.endswith('c') else w_; frame(*w_, float(ppu.rstrip('c') or getattr(who, 'LOOK', 10))); shoot(os.path.join(OUT, f'{i:02d}-{row}-{t}.png'), 24); print('LOOK', spec, '%.1fs' % (time.time() - T0), flush=True)
    elif MODE == 'sketch':      # no rendering: the points of the body, shaded, a hundredth of a second each; for looking at movement without the graphics card
        import sketch
        for spec in want:
            row, _, n = spec.partition(':'); n, _, z = n.partition('@'); n = int(n or table[row][1]); f = [];
            for i in range(n): who.pose(row, moment(row, i, {**table, row: (table[row][0], n, table[row][2])})); who.push(); f.append(sketch.take(who.WINDOW.get(row, who.WINDOW[table[row][0]]), float(z or 7)))
            np.save(os.path.join(OUT, row + '.npy'), np.array(f)); print('SKETCH', row, n, '%.1fs' % (time.time() - T0), flush=True)
    elif MODE == 'halves':      # pictures with half-shut eyes: the names of those whose glint changed when the rule did
        for row in rows:
            for i in range(table[row][1]):
                o = rows[row]['fn'](moment(row, i, table)); a, b = o.get('lid', 0.), o.get('low', 0.); a = max(a) if isinstance(a, tuple) else a
                if a + b > .52 and not (a > .5 or b > .75) and max(a, b) <= .8: print('HALF %s-%02d' % (row, i))
    elif MODE == 'armed':       # the names of the pictures in which an arm is out
        with open(os.path.join(OUT, 'armed.txt'), 'w') as f:
            for row in want or [r for r in rows if r != 'still']:
                for i in range(table[row][1]):
                    who.pose(row, moment(row, i, table))
                    if who.arm_look: f.write('%s-%02d\n' % (row, i))
                print('ARMED', row, flush=True)
    elif MODE == 'extent':      # does every row stay inside its window? every second picture, only sizes
        for row in want or list(rows):
            w = who.WINDOW.get(row, who.WINDOW[table[row][0]]); lo, hi = np.full(2, 99.), np.full(2, -99.)
            for i in range(0, table[row][1], 2):
                who.pose(row, moment(row, i, table)); who.push()
                for o in bpy.data.objects:
                    if o.type != 'MESH' or o.hide_render: continue
                    n = len(o.data.vertices); c = np.empty(n * 3, 'f4'); o.data.vertices.foreach_get('co', c); m = np.array(o.matrix_world); c = (c.reshape(-1, 3)[::max(1, n // 6000)] @ m[:3, :3].T + m[:3, 3])[:, (0, 2)]; lo = np.minimum(lo, c.min(0)); hi = np.maximum(hi, c.max(0))
            room = (lo[0] - w[0] + w[2] / 2, w[0] + w[2] / 2 - hi[0], lo[1] - w[1] + w[3] / 2, w[1] + w[3] / 2 - hi[1]); print('EXTENT %-14s x %.1f %.1f  z %.1f %.1f  room left %.1f right %.1f under %.1f over %.1f%s' % (row, lo[0], hi[0], lo[1], hi[1], *room, '   TOO SMALL' if min(room) < .15 else ''), flush=True)
    elif MODE == 'draft':       # the whole pack from sketches, to try it in the app before anything is rendered
        import sketch
        for row in want or [r for r in rows if r != 'still']:
            kind, n, fps = table[row]; w = who.WINDOW.get(row, who.WINDOW[kind]); doc = dict(kind=kind, fps=fps, ppu=who.PPU, left=w[0] - w[2] / 2, top=-(w[1] + w[3] / 2), frames=[]); f = []
            for i in range(n): doc['frames'].append(points(who.pose(row, moment(row, i, table)))); who.push(); f.append(sketch.take(w, who.PPU, True))
            np.save(os.path.join(OUT, row + '.npy'), np.array(f)); json.dump(doc, open(os.path.join(OUT, row + '.json'), 'w')); print('DRAFT', row, n, '%.0fs' % (time.time() - T0), flush=True)
        if not want:
            for name, lid in (('head', 0.), ('head-shut', 1.)): who.lid = lid; who.pose('still', 0.); who.push(); np.save(os.path.join(OUT, name + '.npy'), np.array([sketch.take((0, .9, 17, 18), 20, True)]))
            np.save(os.path.join(OUT, 'headphones.npy'), np.zeros((1, 360, 420, 4), 'u1') + 128); json.dump({k: dict(left=-x / 2, top=-9.9, ppu=20) for k, x in (('head', 17), ('head-shut', 17), ('headphones', 21))}, open(os.path.join(OUT, 'heads.json'), 'w'))
    elif MODE == 'head': who.head(OUT); print('HEADS %.0fs' % (time.time() - T0))
    else:
        for row in want or [r for r in rows if r != 'still']:
            kind, n, fps = table[row]; left, top = frame(*who.WINDOW.get(row, who.WINDOW[kind]), who.PPU); doc = dict(kind=kind, fps=fps, ppu=who.PPU, left=left, top=top, frames=[]); t0 = time.time()
            for i in range(n):
                doc['frames'].append(points(who.pose(row, moment(row, i, table)))); f = os.path.join(OUT, f'{row}-{i:02d}.png')
                if MODE == 'render' or MODE == 'fill' and not os.path.exists(f): who.push(); shoot(f, who.SAMPLES)
            json.dump(doc, open(os.path.join(OUT, row + '.json'), 'w')); print('ROW %s %d pictures, %.2fs each' % (row, n, (time.time() - t0) / n), flush=True)
    print('DONE %s in %.0fs' % (MODE, time.time() - T0), flush=True)


START = time.time()
