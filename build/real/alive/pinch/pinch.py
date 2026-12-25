"""Pinch the Crab as one body: he hangs by one heavy claw, his eyes turn separately on their stalks, his legs run in waves.
crab.py is what he is made of, moves.py is what he does, props.py (below, `Things`) what he uses. Here is how a move becomes a pose:
a move only says what he WANTS at every moment; the body follows on a stiff spring, the limbs follow the body on softer ones,
and eyes and feelers last. So every movement starts in the shell and runs out into the tips, overshoots and settles."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from crab import *
import director
from things import Things
soft_rim(.13)
WET = bpy.data.lights.new('wet', 'SUN'); WET.energy = .42; WET.angle = R(7); w_ = bpy.data.objects.new('wet', WET); S.collection.objects.link(w_); w_.rotation_euler = Vector((.42, 1, -.75)).to_track_quat('-Z', 'Y').to_euler()     # a small bright window: it is what makes the shell look wet
for k, v in (('denoiser', 'OPTIX'), ('denoising_use_gpu', True)):      # the processor is busy with other things
    try: setattr(S.cycles, k, v)
    except Exception as e: print('no', k, e)
N = 192
LAND = 2.                       # `land` is worked out inside two seconds of falling and standing, and only the half second from the first touch on is shown
SOFT = dict(body=(4.6, .62), claw=(3.0, .42), leg=(2.3, .30), eye=(4.2, .36), look=(7.5, .75), open=(9., .6), feel=(2.5, .18), face=(8., .8))
G = V(-4.3, -2.1, 8.9)          # where the rope is held in every rope row


class Pinch:
    FOOT = 5.2; PPU = 9; SAMPLES = 48; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (-.8, -.6, 38, 30.4), 'free': (0, 1.5, 32, 23), 'floor': (0, 5., 40, 21.6)}
    TABLE = {'hang': ('rope', 54, 12), 'climb': ('rope', 24, 0), 'worried': ('rope', 28, 14), 'music': ('rope', 30, 24), 'eat': ('rope', 32, 13), 'nap': ('rope', 22, 7.5), 'idle': ('floor', 40, 10), 'walk': ('floor', 24, 0),
             'greeting': ('rope', 22, 15), 'act-bubbles': ('rope', 56, 13.5), 'act-polish': ('rope', 54, 13), 'act-threat': ('floor', 56, 13), 'act-dig': ('floor', 54, 13), 'land': ('floor', 10, 20)}
    def __init__(self):
        S.cycles_curves.shape = 'RIBBONS'; S.cycles_curves.subdivisions = 2; self.clay = c = Clay(); body(c); c.melt(.118, 4, .5); tuck(c); self.skin = k = self.dress(c); print('SKIN', len(c.co), 'points', flush=True); self.m = k.movers
        lid = plain('lid', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 5.).outputs['Fac'], .3, .7), lin('#b9431f'), lin('#e0643a')), .42, coat=.6, bump=.4, bump_scale=6.); white = eye_look()
        self.eyes = {s: Eye(f'eye{s}', EYE, white, lid, ((-.36, .42, .20), (.30, -.36, .09)), .08) for s in SIDES}
        F = Tree('feeler'); q = attr(F, 'along'); band = F.step(F.math('FRACT', F.mul(q, 9.)), .35, .65); col = F.mix(F.step(q, .1, .9), lin(DEEP, .9), lin('#ffb184')); F.set(Base_Color=F.mix(F.mul(band, .35), col, lin('#8f2f17')), Roughness=.4, Coat_Weight=.5, Coat_Roughness=.15, Subsurface_Weight=.2, Subsurface_Scale=.2)
        self.long = {s: Tube(f'feeler{s}', .20, .06, F.mat) for s in SIDES}; self.short = {s: Tube(f'antenna{s}', .15, .07, F.mat, 12) for s in SIDES}
        self.lash = {s: self.line(f'lash{s}') for s in SIDES}
        self.things = Things(self); self.done = {}; import moves; self.moves = moves.table(self)
    def line(self, name, r=.135, n=33, m=8):
        """The dark line where the lids of a shut eye meet: without it he sleeps with two red balls."""
        a = np.radians(np.linspace(-66, 66, n)); low = np.radians(-25 + 9 * (a / a[-1]) ** 2); d = np.stack([np.sin(a) * np.cos(low), -np.cos(a) * np.cos(low), np.sin(low)], 1); way = np.gradient(d, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]; up = np.cross(way, d); b = np.linspace(0, TAU, m, endpoint=False); fat = r * np.sqrt(np.clip(1 - (a / a[-1]) ** 4, .02, 1))
        co = (d[:, None] * (EYE * 1.10) + fat[:, None, None] * (d[:, None] * np.cos(b)[None, :, None] * .55 + up[:, None] * np.sin(b)[None, :, None])).reshape(-1, 3); f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
        o = mesh(name, co, f, plain(name, '#3a1210', .5, coat=.3)); o.hide_render = True; return o
    def dress(self, c, limbs=True):
        """The skin for a clay body, with its material, mouth and hairs."""
        mv = {'body': Lump(MID, size=4.)}
        for s in SIDES:
            mv['stalk' + side(s)] = Limb(STALK[s], SW[s], SL, .5); mv['palp' + side(s)] = Limb(PALP[s], PW[s], PL, .25)
            if limbs: mv['arm' + side(s)] = Limb(SHO[s], AW[s], ARML, .24); mv['hand' + side(s)] = Lump(WRIST[s]); mv['fing' + side(s)] = Lump(hand(s, *HINGE)); mv.update({f'leg{k}{side(s)}': Limb(HIP[s, k], WAY[s, k], LONG, .20) for k in KS})
        T = Tree('shell', rest=True); mat = material(T); k = Skin('pinch', (c.co, c.f), mat, mv, {n: c.pull(n) for n in mv if n != 'body'}, 3)
        paint(k.o, 'isbody', relax((c.names == 'body').astype(float)[:, None], c.f, 6)[:, 0]); [paint(k.o, a, c.number(a, n)) for a, n in (('along', 1), ('pale', 2), ('tip', 6), ('tooth', 1), ('joint', 3), ('dark', 2), ('cream', 2), ('plate', 1))]; [paint(k.o, a, np.zeros(len(c.co))) for a in ('blush', 'shine')]
        self.mouth = Mouth(k, 0, -1.25, INK, '#6d1f22', '#ff8f7d', lift=.045, line=.20, coat=.5)
        # little hairs: a fringe along the legs, a beard at the arms, a few round the edge of the shell
        tree_names = c.names
        kd = {}; from mathutils import kdtree; tr = kdtree.KDTree(len(c.co)); [tr.insert(p, i) for i, p in enumerate(c.co)]; tr.balance(); own = lambda p: np.array([tr.find(q)[1] for q in p])
        up = k.restn
        def dense(p): i = own(p); n = tree_names[i]; leg = np.char.startswith(n.astype(str), 'leg'); arm = np.char.startswith(n.astype(str), 'arm'); al = c.number('along', 0)[i]; edge = np.abs(up[i, 2]) > .72; r = np.hypot(p[:, 0] / 6.3, (p[:, 1] - .3) / 3.8); rimmed = (n == 'body') * (np.abs(p[:, 2] + .1) < .55) * (r > .93); return leg * edge * (al > .12) * (al < .9) * 1. + arm * .30 + rimmed * .35
        def comb(p): i = own(p); out = np.tile(V(0, 0, -.2), (len(p), 1)); [out.__setitem__(np.char.startswith(tree_names[i].astype(str), f'leg{q[1]}{side(q[0])}'), WAY[q] * .7) for q in (LEGS if limbs else ())]; return out
        self.fur = Fur(k, lambda T: T.mix(attr(T, 'tone'), lin('#8a3d1e'), lin('#e8a066')), .34, 3600 if limbs else 400, .034, comb, 0, .5, .10, dense, seed=3, k=4)
        return k

    # ------------------------------------------------ from a wish to a pose
    def frame(self, a):
        """The body at (x, y, z, roll, yaw, pitch)."""
        turn = ry(a[3]) @ rz(a[4]) @ rx(a[5]); at_ = V(*a[:3]); return turn, at_, (lambda p: at_ + turn @ np.asarray(p, float))
    def held(self, s, a, dz=0., off=0., tilt=0.):
        """A claw closed round the rope, dz above the usual place, or `off` units beside and behind it on its way up, so the legs that hold him meanwhile are seen."""
        turn, at_, b = self.frame(a); sh = b(SHO[s]); g = G + V(s * off, .85 * off, dz); d = unit(unit(g - sh) + V(tilt, 0, .55)); w = g - d * GRIPAT; return np.r_[w, d, V(1., -.18, 0.), sh + V(s * 5.5, 2.5, 3.0)]
    def wish(self, row, t):
        """What the move asks for, with everything it does not mention filled in."""
        o = self.moves[row](t); e = o.get('eyes', {}); lk = o.get('look', (0, 0)); lk = lk if isinstance(lk, dict) else {1: lk, -1: lk}; ld = o.get('lid', 0.); ld = ld if isinstance(ld, dict) else {1: ld, -1: ld}
        w = {'body': V(*o.get('at', (0, 0, 0)), o.get('roll', 0.), o.get('yaw', 0.), o.get('pitch', 0.)), 'raw': o}
        for s in SIDES: up, x, y = e.get(s, (1., 0., 0.)); w['e', s] = V(up - .14 * ld[s], x + .40 * lk[s][0], y); w['look', s] = V(*lk[s], ld[s]); w['open', s] = float(o.get('open', {}).get(s, .1)); w['palp', s] = float(o.get('palp', {}).get(s, .5 + .5 * sin(t, .25 * s, o.get('chew', 9)))); w['feel', s] = V(*o.get('feel', {}).get(s, (0., 0.)))
        w['face'] = V(*o.get('mouth', (1.45, .62, 0.)), o.get('low', .1), o.get('brow', 0.), o.get('blush', 0.), o.get('shine', 0.)); return w
    def limbs(self, row, t, w, a):
        """Where claws, feet, eyes and feelers want to be now that the shell is at `a`."""
        o = w['raw']; turn, at_, b = self.frame(a); out = {}
        for s in SIDES:
            c = o['claws'][s]
            if c[0] == 'hold': out['claw', s] = self.held(s, a, *c[1:])
            else:
                p, d, n, pole = c[1:5]; f = b if c[0] == 'body' else lambda q: np.asarray(q, float); g = turn if c[0] == 'body' else one; out['claw', s] = np.r_[f(p), unit(g @ V(*d)), unit(g @ V(*n)), f(pole)]
            up, x, y = w['e', s]; ax = turn @ (ry(x) @ rx(y)) @ SW[s]; out['e', s] = np.r_[b(STALK[s]) + ax * SL * max(.16, up), ax]
            fx, fz = w['feel', s]; out['long', s] = b(FEEL[s]) + turn @ (V(s * (.55 + fx), -1.0, 5.0 + fz)); out['short', s] = b(ANT[s]) + turn @ V(s * (.55 + .5 * fx), -1.5, 1.7 + .4 * fz)
        for q in LEGS:
            f, toe, pole, *how = o['legs'](*q); g = turn if not how else one; h = b if not how else lambda v: np.asarray(v, float); out['leg', q] = np.r_[h(f), unit(g @ V(*toe)), h(pole)]
        return out
    def track(self, row):
        """The whole row, worked out once: wishes first, then everything that lags behind them."""
        if row in self.done: return self.done[row]
        T_ = {**director.ROWS, **self.TABLE}; T = LAND if row == 'land' else director.seconds(row, T_); ws = [self.wish(row, i / N) for i in range(N)]; o = ws[0]['raw']; soft = {**SOFT, **o.get('soft', {})}; run = lambda x, k: x if soft[k] is None else follow(np.array(x, float), T, *soft[k]).rows; out = {}
        A = run(np.array([w['body'] for w in ws]), 'body'); out['body'] = at(A); lim = [self.limbs(row, i / N, ws[i], A[i]) for i in range(N)]
        for key in lim[0]:
            x = np.array([l[key] for l in lim]); s = key[1]; kind = key[0]; exact = kind == 'claw' and o['claws'][s][0] == 'hold' or kind == 'leg' and (o.get('exact') or s in o.get('tight', ()))
            out[key] = at(x if exact else run(x, dict(claw='claw', leg='leg', e='eye', long='feel', short='feel')[kind]))
        for s in SIDES: L = np.array([w['look', s] for w in ws]); L[:, :2] = run(L[:, :2], 'look'); out['look', s] = at(L); out['open', s] = at(run(np.array([w['open', s] for w in ws]), 'open')); out['palp', s] = at(np.array([w['palp', s] for w in ws]))
        out['face'] = at(run(np.array([w['face'] for w in ws]), 'face')); self.done[row] = out; return out
    def pose(self, row, t):
        if row in director.ENDS: w = self.wish(row, t); s = {'body': w['body'], **self.limbs(row, t, w, w['body']), **{k: v for k, v in w.items() if k[0] in ('look', 'open', 'palp') or k == 'face'}}
        else: u = .45 + t * .25 if row == 'land' else t; s = {k: f(u) for k, f in self.track(row).items()}
        a = self.shape(s); self.things.show(row, t, self); kind = {**director.ROWS, **self.TABLE}[row][0]
        if kind == 'rope': a.update(grip=G, slack=10. if row == 'climb' else 5.4)
        return a
    def shape(self, st, neutral=False):
        """Puts the numbers on the body."""
        turn, at_, b = self.frame(st['body']); m = self.m; m['body'].pose(at_, turn); self.turn, self.at, self.b = turn, at_, b; self.tips = {}; self.grip = {}; self.tipdir = {}
        width, smile, open_, low, brow, blush, shine = st['face']
        for s in SIDES:
            x = side(s)
            if 'arm' + x in m:
                w, d, n, pole = np.split(st['claw', s], 4); d = unit(d); sh = b(SHO[s]); el, w = knee(sh, w, A1, A2, pole); u = unit(n - d * (n @ d)); H = np.stack([d, u, np.cross(d, u)], 1); K = H @ HB[s].T; m['arm' + x].pose([sh, el, w, w + d * .25], turn)
                m['hand' + x].pose(w, K); ax = H[:, 2]; g = -(st['open', s] * 46. - REST_OPEN) * -1; q = K @ HB[s] @ rot((0, 0, 1), g) @ HB[s].T; hin = w + K @ (hand(s, *HINGE) - WRIST[s]); m['fing' + x].pose(hin, q); self.grip[s] = w + d * 4.7; self.tips[s] = w + d * 6.3; self.tipdir[s] = H
            tip, ax = np.split(st['e', s], 2); root = b(STALK[s]); v = tip - root; L = float(np.linalg.norm(v)); mid = root + turn @ SW[s] * L * .42; m['stalk' + x].pose([root, mid, tip], turn); lk = st['look', s]; e = ry(.55 * st['body'][3] + .35 * lk[0]); c = tip + unit(v) * .42 + V(0, -.12, 0); self.eyeat = {**getattr(self, 'eyeat', {}), s: c}; self.eyes[s].pose(c, e, (float(lk[0]), float(lk[1])), .86 * clamp(float(lk[2])), float(low), float(brow) * s)
            self.lash[s].matrix_world = matrix(c, e); self.lash[s].hide_render = bool(lk[2] < .72)
            p = float(st['palp', s]); r = b(PALP[s]); k1 = r + turn @ V(s * (.42 + .10 * p), -.75, -.38 + .30 * p); k2 = k1 + turn @ V(s * lerp(.12, -.62, p), -.42, lerp(-.62, .42, p)); m['palp' + x].pose([r, k1, k2], turn)
            a, c = b(FEEL[s]), st['long', s]; self.long[s].pose(a, a + turn @ V(-s * .25, -1.1, 2.6), c); a, c = b(ANT[s]), st['short', s]; self.short[s].pose(a, a + turn @ V(s * .1, -.7, 1.1), c)
        if 'leg0R' in m:
            for q in LEGS: f, toe, pole = np.split(st['leg', q], 3); toe = unit(toe); hip = b(HIP[q]); kn, an = knee(hip, f - toe * TOE, L1, L2, pole); m[f'leg{q[1]}{side(q[0])}'].pose([hip, kn, an, an + toe * TOE], turn)
        self.skin.pose(); self.mouth.shape(float(width), float(smile), max(0., float(open_))); r = self.skin.rest; on = lambda x, z, rad: np.exp(-(((r[:, 0] - x) ** 2 + (r[:, 2] - z) ** 2) / rad ** 2) ** 1.5) * (r[:, 1] < -1.5) * self.bodyish
        for name, v in (('blush', blush * (on(3.1, -1.0, 1.25) + on(-3.1, -1.0, 1.25))), ('shine', shine * on(2.95, .75, 1.75))): self.skin.o.data.attributes[name].data.foreach_set('value', np.clip(v, 0, 1).astype('f4'))
        return dict(head=(at_[0], at_[2], lean(turn)), carry=self.grip.get(1, at_), shoulder=b(SHO[1]))
    @property
    def bodyish(self):
        if getattr(self, '_who', None) is not self.skin: self._who = self.skin; self._on = (self.skin.W[:, 0] > .5).astype(float)
        return self._on
    def push(self): self.skin.push()
    def rows(self): return self.moves

    # ------------------------------------------------ his face for the notch
    def head(self, OUT):
        import json; self.skin.o.hide_render = self.fur.o.hide_render = True; self.mouth.o.hide_render = True; c = Clay(); body(c, False); c.melt(.09, 4, .5); self.skin = k = self.dress(c, False); self.m = k.movers; self.things.hide(); PPU = 24; W, H = 18.4, 13.4; left, top = frame(0, 1.4, W, H, PPU)
        for lid, n in ((0., 'head'), (1., 'head-shut')):
            st = {'body': np.zeros(6), 'face': V(1.5, .66, 0, .1, 0, 0, 0)}
            for s in SIDES: st['e', s] = np.r_[STALK[s] + SW[s] * SL * (.80 - .15 * lid), SW[s]]; st['look', s] = V(0, 0, lid); st['open', s] = 0.; st['palp', s] = .35; st['long', s] = FEEL[s] + V(-s * .15, -1.2, 3.9); st['short', s] = ANT[s] + V(s * .6, -1.4, 1.5)
            self.shape(st); self.push(); shoot(os.path.join(OUT, n + '.png'), 160)
        for x in bpy.data.objects:
            if not x.hide_render: x.is_holdout = True
        self.things.phones.pose(Lump(MID, size=4.)); self.things.phones.o.is_holdout = False; shoot(os.path.join(OUT, 'headphones.png'), 96); json.dump(dict(left=left, top=top, ppu=PPU), open(os.path.join(OUT, 'heads.json'), 'w'))


def rot(axis, a):
    x, y, z = unit(axis); c, s = math.cos(R(a)), math.sin(R(a)); q = 1 - c; return np.array(((c + x * x * q, x * y * q - z * s, x * z * q + y * s), (y * x * q + z * s, c + y * y * q, y * z * q - x * s), (z * x * q - y * s, z * y * q + x * s, c + z * z * q)))
FEEL = {s: V(1.35 * s, -2.75, 1.75) for s in SIDES}; ANT = {s: V(.55 * s, -3.05, 1.45) for s in SIDES}


if __name__ == '__main__':
    todo, go = (os.path.join(HERE, n) for n in ('todo.txt', 'go.txt'))       # todo: more quick pictures for a run that had to wait for its place; go: the real rows after them, in the same turn on the card
    if 'look' in sys.argv and os.path.exists(todo): sys.argv += open(todo).read().split()
    who = Pinch(); director.run(who)
    if 'look' in sys.argv and os.path.exists(go):
        # row after row, and go.txt is read again after each: rows (row) and quick pictures (row:time) can be added while he is at it, and changes in moves.py and things.py count from the next row on
        import importlib, moves, things; out = os.path.join(HERE, os.environ.get('INTO', 'renders')); cut = sys.argv.index('--') + 1; had = set(); age = lambda: [os.path.getmtime(x.__file__) for x in (moves, things)]; was = age()
        while True:
            rows = [r for r in open(go).read().split() if r not in had]
            if not rows: break
            had.add(rows[0])
            if age() != was:
                was = age()
                try: importlib.reload(moves); who.moves = moves.table(who); who.things.hide(); importlib.reload(things); who.things = things.Things(who); who.done = {}; print('READ AGAIN', flush=True)
                except Exception: import traceback; traceback.print_exc()
            sys.argv = sys.argv[:cut] + (['look', os.path.join(os.path.dirname(HERE), 'tmp', 'more', rows[0].replace(':', '-')), rows[0]] if ':' in rows[0] else ['fill', out, rows[0]]); director.run(who)
        if had and 'INTO' not in os.environ: sys.argv = sys.argv[:cut] + ['head', out]; director.run(who)
