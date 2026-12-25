"""Thimble's own actions: he knits a scarf, plays yo-yo with a spool, washes his eyes, plays peekaboo. The body, the fur and the
everyday rows are in base.py and are not touched here.

An action is written as keys: what the body, the eyes and each foot want at a moment. Springs carry it out, so everything comes a
little late and swings past: body first, then the back, then the legs nobody uses. The eyes have no spring, they jump ahead."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from base import *
from yarn import *
N = 256
ADD = ('x', 'z', 'roll', 'yaw', 'pitch', 'stretch', 'swell', 'sit', 'wag')           # added to how he hangs
SET = ('lx', 'ly', 'lidl', 'lidr', 'low', 'brow', 'mw', 'ms', 'mo', 'kick', 'curl', 'spread', 'sl', 'sr', 'tongue')     # None = as he hangs
SPRING = dict(x=(3., .45), z=(3.1, .40), roll=(2.7, .42), yaw=(3., .5), pitch=(2.8, .42), stretch=(3.6, .35), swell=(3., .4), sit=(2.3, .30), wag=(2.2, .28), low=(7, .8), brow=(7, .8), mw=(7, .7), ms=(7, .7), mo=(7, .6), kick=(3, .8), curl=(4, .6), spread=(3.4, .4), tongue=(6, .7))
REST = dict(lidl=0., lidr=0., brow=0., spread=0., sl=1., sr=1., tongue=0.)


def bell(t, a, b, c, d): return ease((t - a) / (b - a)) * (1 - ease((t - c) / (d - c)))
def go(keys, t):
    """The value of a foot's keys: (time, weight, place, toe, bend). Each part goes softly from key to key."""
    if t <= keys[0][0]: return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]: k = ease((t - a[0]) / max(1e-6, b[0] - a[0])); return [lerp(np.asarray(x, float), np.asarray(y, float), k) for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


def down(lid, r, count, seed, way_=-1.):
    """Short fur on an eyelid, combed to its edge (the lower one away from it). The dark edge stays bare: that line is the shut eye. Bare lids looked like two buttons as soon as he slept."""
    g = np.random.default_rng(seed); r += .07 * 1.36 - .03; z = g.uniform(.40 if way_ < 0 else .34, .995, count); a = g.uniform(0, TAU, count); q = np.sqrt(1 - z * z); n = np.stack([q * np.cos(a), q * np.sin(a), z], 1); p = n * r; way = np.stack([.5 * n[:, 0], np.zeros(count), way_ * np.ones(count)], 1); way -= n * (way * n).sum(1)[:, None]; way /= np.linalg.norm(way, axis=1)[:, None] + 1e-6
    m = 90; tuft = g.integers(0, m, count); jit = g.normal(size=(count, 3)) * .20; long = (.20 + .16 * g.random(count)) * np.clip((z - .22) * 1.9, .35, 1.); s = np.linspace(0, 1, 4); line = p[:, None] + ((n * .75 + jit)[:, None] * (s * (1 - .55 * s))[None, :, None] + (way * .95 + jit * .6)[:, None] * (s ** 1.6)[None, :, None]) * long[:, None, None]
    colour = lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 5.).outputs['Fac'], .3, .7), lin('#54418a'), lin('#7965b2'))
    cu = bpy.data.hair_curves.new(lid.name + ' down'); cu.add_curves([4] * count); o = bpy.data.objects.new(lid.name + ' down', cu); S.collection.objects.link(o); cu.materials.append(hair('lid down', colour, .4, .62, 1.12, rest=True)); q = cu.attributes.new('radius', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.tile(.024 * (1 - .8 * s ** 1.5), count).astype('f4')); q = cu.attributes.new('rest', 'FLOAT_VECTOR', 'CURVE'); q.data.foreach_set('vector', p.astype('f4').ravel()); cu.attributes['position'].data.foreach_set('vector', line.astype('f4').ravel()); cu.update_tag(); o.parent = lid


class Alive(Thimble):
    TABLE = {**Thimble.TABLE, 'act-knit': ('rope', 64, 12), 'act-yoyo': ('rope', 64, 15), 'act-clean': ('rope', 64, 14), 'act-peek': ('rope', 64, 14), 'work': ('rope', 36, 12)}
    WINDOW = {**Thimble.WINDOW, 'act-knit': (1.5, -4.0, 41, 36), 'act-yoyo': (0, -7.5, 34, 40), 'work': (0, -1.5, 38, 33)}

    def __init__(self):
        super().__init__(); self.made = {}; self.hung = {}; self.wool = None
        wet = plain('tongue', '#f0788c', .25, .9, sss=.3); self.tongue = ball('tongue', 1., wet); self.tongue.hide_render = True
        [down(l, 1.36 * 1.05, n, seed, way) for i, (e, _) in enumerate(self.eyes) for l, n, seed, way in ((e.top, 3200, 11 + i, -1.), (e.low, 2000, 21 + i, 1.))]
    def props_(self):
        """Made when the first action needs them."""
        if self.wool is None:
            self.wool = True; self.scarf = Scarf(); self.ball = Ball('#ef4b4f'); self.needles = [Needle(f'needle{s}') for s in SIDES]; self.yarn = Strand('yarn', wool('yarn', '#ef4b4f'), 60, .13); self.spool = Spool(); self.thread = Strand('thread', wool('thread', '#19b8a6', .55, .3), 60, .15)
        for p in (self.scarf, self.ball, *self.needles, self.yarn, self.spool, self.thread): p.hide()
        self.tongue.hide_render = True
    def rows(self):
        table = super().rows(); self.plan = {'act-knit': self.knit, 'act-yoyo': self.yoyo, 'act-clean': self.clean, 'act-peek': self.peek, 'work': self.working}
        table.update({k: (lambda k: lambda t: self.acting(k, t))(k) for k in self.plan}); return table
    def pose(self, row, t):
        if row in self.plan or self.wool: self.props_()
        return super().pose(row, t)

    # ------------------------------------------------ keys and springs
    def prepare(self, row):
        """Works out all channels of an action once."""
        T = director.seconds(row, {**director.ROWS, **self.TABLE}); keys, feet, more = self.plan[row](T); hang = {}
        for i in range(N): b = self.base(i / N, T); hang.setdefault('x', []).append(0.); [hang.setdefault(k, []).append(v) for k, v in dict(z=0., roll=0., yaw=0., pitch=0., stretch=0., swell=0., sit=0., wag=0., lx=b['look'][0], ly=b['look'][1], low=b['low'], mw=b['mouth'][0], ms=b['mouth'][1], mo=b['mouth'][2], kick=b['kick'], curl=b['curl'], **REST).items()]
        ch = {}
        for k in ADD + SET:
            h = np.array(hang[k]); ks = keys.get(k, [(0, None), (1, None)]); raw = np.empty(N)
            for i in range(N): t = i / N; val = lambda v: h[i] if v is None else v; seg = [(a, b) for a, b in zip(ks, ks[1:]) if a[0] <= t <= b[0]]; raw[i] = lerp(val(seg[0][0][1]), val(seg[0][1][1]), ease((t - seg[0][0][0]) / max(1e-6, seg[0][1][0] - seg[0][0][0]))) if seg else val(ks[0][1] if t < ks[0][0] else ks[-1][1])
            if k in more: raw = raw + np.array([more[k](i / N) for i in range(N)])
            ch[k] = follow(raw - h, T, *SPRING[k]).rows + h if k in SPRING else raw
        # The back is heavy and soft: it stays behind when the body goes up, down or round.
        ch['sit'] = ch['sit'] + 9 * (follow(ch['z'], T, 2.1, .22).rows - ch['z']) + 1.0 * (follow(ch['pitch'], T, 2.1, .22).rows - ch['pitch']); ch['wag'] = ch['wag'] + 1.1 * (follow(ch['yaw'], T, 2., .22).rows - ch['yaw']) - .8 * (follow(ch['roll'], T, 2., .22).rows - ch['roll'])
        late = {k: at(follow(ch[k], T, 2.5, .26).rows) for k in ('x', 'z', 'roll', 'yaw')}; limbs = {}
        for q, ks in feet.items():
            ks = [(k[0], k[1], *(k[2:] if len(k) > 2 else (None,) * 3)) for k in ks]; full = [k for k in ks if k[2] is not None]; ks = [(k[0], k[1], *(k[2:] if k[2] is not None else min(full, key=lambda f: abs(f[0] - k[0]))[2:])) for k in ks]
            raw = np.array([np.r_[tuple(np.atleast_1d(v) for v in go(ks, i / N))] for i in range(N)]); limbs[q] = at(np.concatenate([np.clip(follow(raw[:, :1], T, 6., .8).rows, 0, 1), follow(raw[:, 1:4], T, 5.2, .55).rows, follow(raw[:, 4:], T, 5., .7).rows], 1))
        self.made[row] = (T, {k: at(v) for k, v in ch.items()}, late, limbs)
        return self.made[row]
    def bones(self, row, t):
        """Where everything wants to be at t. Cheap: no skin is moved."""
        T, ch, late, limbs = self.made.get(row) or self.prepare(row); b = self.base(t, T); g = lambda k: float(ch[k](t))
        o = dict(at=(g('x'), 0, b['at'][2] + g('z')), roll=b['roll'] + g('roll'), yaw=b['yaw'] + g('yaw'), pitch=b['pitch'] + g('pitch'), stretch=b['stretch'] + g('stretch'), swell=b['swell'] + g('swell'), sit=b['sit'] + g('sit'), wag=b['wag'] + g('wag'), look=(g('lx'), g('ly')), low=g('low'), brow=g('brow'), mouth=(g('mw'), g('ms'), max(0., g('mo'))), kick=g('kick'), curl=g('curl'), spread=g('spread'), lids=(g('lidl'), g('lidr')), sizes=(g('sl'), g('sr')), tongue=g('tongue'))
        # An action goes over into the picture that follows it: at both ends he is where he would be if he had only hung there.
        k = max(1 - ease(t / .035), ease((t - .94) / .05)) if row.startswith('act-') else 0.; calm = director.seconds('hang'); th = (t if t < .5 else t - 1) * T / calm; h = self.base(th, calm)
        if k > 0:
            for n in ('roll', 'yaw', 'pitch', 'stretch', 'swell', 'sit', 'wag'): o[n] = lerp(o[n], h[n], k)
            for n in ('at', 'look', 'mouth'): o[n] = tuple(lerp(p, q, k) for p, q in zip(o[n], h[n]))
        def past(u):
            h = self.base(u, T); v = u + .10; return dict(at=(float(late['x'](v)), 0, h['at'][2] + float(late['z'](v))), roll=h['roll'] + float(late['roll'](v)), yaw=h['yaw'] + float(late['yaw'](v)))
        self.past = past; self.turn = ry(o['roll']) @ rz(o['yaw']) @ rx(o['pitch']); self.at = MID + V(*o['at']); legs = {(s, 3): self.hold((s, 3), self.GRIP[2] - (0 if s > 0 else 1.5)) for s in SIDES}
        for q in LEGS:
            if q in legs: continue
            f, toe, pole = self.loose(t, q, kick=o['kick'], curl=o['curl'], spread=o['spread'])
            if q in limbs:
                v = limbs[q](t); w = float(v[0])
                if w > 0: s = getattr(self, 'stir', {}).get(row); p = v[1:4] + (np.asarray(s(q, t)) if s else 0); f, toe, pole = lerp(f, self.out(p), w), lerp(toe, self.turn @ v[4:7], w), lerp(pole, self.out(v[7:10]), w)
            legs[q] = (f, toe, pole)
        if k > 0:
            self.past = lambda u: self.base(u, calm)
            for q in legs:
                if q[1] < 3: legs[q] = tuple(lerp(p, r, k) for p, r in zip(legs[q], self.loose(th, q)))
            self.past = past
        o['legs'] = legs; return o
    def tips(self, row, t):
        """The tips of the feet at t, without moving the skin: for cloth and threads."""
        o = self.bones(row, t); b = Lump(MID, size=4.6).pose(self.at, self.turn, o['stretch']); out = {}
        for q, (foot, toe, pole) in o['legs'].items(): toe = unit(toe); _, ankle = knee(b(HIP[q]), np.asarray(foot, float) - toe * TOE, L1, L2, np.asarray(pole, float)); out[q] = ankle + toe * TOE
        return out
    def acting(self, row, t):
        o = self.bones(row, t); a = self.place(o); a.update(grip=self.GRIP, slack=7.5); turn, b = self.turn, self.m['body']; look = o['look']
        for (e, c), s, lid, size in zip(self.eyes, SIDES, o['lids'], o['sizes']): e.pose(b(c) - turn @ V(0, 1.36 * (size - 1) * .5, 0), turn @ rz(9 * s), (look[0] - 5 * s, look[1]), max(.10 if size < 1.02 else .0, lid), o['low'] if lid < .9 else max(.42, o['low']), o['brow'] * s, size)
        for (e, c), s, lid in zip(self.little, SIDES, o['lids']): e.pose(b(c), turn @ rz(6 * s), (0, 0), lid, 0)
        for (e, _), lid in zip([*self.eyes, *self.little], (*o['lids'], *o['lids'])):      # no spark on a lid: hidden as soon as the lid has come down over it
            up = rx(lerp(-52, 44, lid)) @ (0, 0, 1); [setattr(q, 'hide_render', bool(lid > .5 or unit(p) @ up > -.10)) for q, p, _ in e.lit]
        k = o['tongue']
        if k > .05: p, m = self.skin.frame(self.skin.spot(.75, -2.45), .10 + .22 * k); self.tongue.hide_render = False; self.tongue.matrix_world = matrix(p - m[:, 2] * .30 * k, m @ ry(-12) @ rx(-24), (.44, .20, .62 * k))
        getattr(self, row.replace('act-', '') + '_things')(t, o); return a

    # ------------------------------------------------ peekaboo
    def peek(self, T):
        S_ = SIDES; feet = {}
        up = {0: lambda s: (V(s * 8.4, -4.8, 6.4), V(s * .35, 0, 1), V(s * 13, -2, -1)), 1: lambda s: (V(s * 11., -1.6, 3.4), V(s * .65, 0, .8), V(s * 13, 0, -4))}; low = lambda s: (V(s * 2.3, -6.6, -4.0), V(-s * .8, -.1, .45), V(s * 11, -6, -5))
        cover = {0: lambda s: (V(s * 1.55, -6.0, -.95), V(-s, -.1, .10), V(s * 11, -7, -8)), 1: lambda s: (V(s * 1.5, -6.1, .95), V(-s, -.1, -.05), V(s * 11, -5, 9))}
        for (s, k), off in {(1, 0): .385, (1, 1): .505, (-1, 0): .565, (-1, 1): .615}.items():
            rest_ = low if k == 0 else (lambda s: (V(s * 6.4, -6., 4.6), V(-s * .1, 0, 1), V(s * 12, -4, 6)))
            feet[s, k] = [(.030, 0), (.080, 1, V(s * (7.6 + 1.6 * k), -5.2, 3.6 - 1.2 * k), V(s * .2, -.2, 1), V(s * 13, -3, 1)), (.125, 1, *cover[k](s)), (off, 1, *cover[k](s)), (off + .035, 1, *rest_(s)), (.650, 1, *rest_(s)), (.695, 1, *up[k](s)), (.835, 1, *up[k](s)), (.945, 0)]
        hide = lambda t: bell(t, .15, .20, .33, .38); joy = lambda t: bell(t, .69, .72, .80, .87)
        self.stir = {**getattr(self, 'stir', {}), 'act-peek': lambda q, t: V(q[0] * .9 * math.sin(TAU * 14 * t + q[1]) * joy(t), 0, .7 * math.sin(TAU * 14 * t + 1.2 * q[1]) * joy(t))}
        keys = dict(z=[(0, 0), (.03, 0), (.075, .9), (.13, -1.1), (.36, -.9), (.60, -.7), (.645, -1.5), (.69, 1.7), (.84, .7), (.95, 0)], pitch=[(0, 0), (.03, 0), (.075, -8), (.135, 10), (.36, 8), (.6, 5), (.645, 11), (.69, -11), (.83, -7), (.94, 0)], roll=[(0, 0), (.13, 0), (.20, 6), (.27, -6), (.33, 5), (.38, 0), (.43, -8), (.49, -7), (.535, 6), (.60, 4), (.645, 0), (1, 0)], yaw=[(0, 0), (.38, 0), (.43, 9), (.49, 8), (.54, -9), (.6, -4), (.65, 0), (1, 0)],
            stretch=[(0, 0), (.03, 0), (.075, .06), (.13, -.09), (.36, -.07), (.60, -.05), (.645, -.10), (.69, .09), (.83, .03), (.94, 0)], swell=[(0, 0), (.13, -.05), (.6, -.04), (.69, .06), (.9, 0)], sit=[(0, 0), (.075, 8), (.13, -10), (.6, -8), (.69, 18), (.84, 6), (.95, 0)],
            lx=[(0, None), (.022, None), (.034, 2), (.40, 2), (.412, 24), (.455, 24), (.470, -24), (.515, -24), (.530, 18), (.575, 14), (.59, 0), (.90, 0), (.95, None)], ly=[(0, None), (.022, None), (.034, 2), (.39, 2), (.412, -12), (.52, -12), (.535, 2), (.69, 4), (.9, 2), (.95, None)],
            lidr=[(0, 0), (.095, 0), (.12, 1), (.375, 1), (.405, .22), (.50, .16), (.525, 0), (.640, 0), (.652, .5), (.675, 0), (.86, 0), (.875, 1), (.888, 1), (.92, 0)], lidl=[(0, 0), (.095, 0), (.12, 1), (.560, 1), (.60, .1), (.640, 0), (.652, .5), (.675, 0), (.86, 0), (.875, 1), (.888, 1), (.92, 0)],
            sl=[(0, 1), (.03, 1), (.06, 1.10), (.10, 1), (.665, 1), (.69, 1.12), (.80, 1.06), (.87, 1)], sr=[(0, 1), (.03, 1), (.06, 1.10), (.10, 1), (.665, 1), (.69, 1.12), (.80, 1.06), (.87, 1)], low=[(0, None), (.03, 0), (.10, .3), (.39, .3), (.42, .05), (.64, .05), (.69, .25), (.84, .3), (.94, None)], brow=[(0, 0), (.40, 0), (.42, 10), (.60, 8), (.65, 0), (1, 0)],
            mw=[(0, None), (.03, 1.), (.07, .6), (.13, .8), (.36, .9), (.60, .75), (.645, .8), (.69, 1.45), (.84, 1.4), (.94, None)], ms=[(0, None), (.03, .5), (.07, .05), (.13, .4), (.36, .55), (.42, .15), (.6, .2), (.69, .45), (.84, .7), (.94, None)], mo=[(0, None), (.03, .1), (.07, .8), (.13, .0), (.62, .0), (.69, 1.5), (.80, 1.2), (.88, .2), (.94, None)],
            kick=[(0, None), (.12, .3), (.64, .3), (.7, 1.8), (.95, None)], curl=[(0, None), (.03, 0), (.13, .9), (.64, .8), (.69, -.1), (.95, None)], spread=[(0, 0), (.03, 0), (.075, .4), (.13, 0), (.65, 0), (.69, .9), (.83, .6), (.95, 0)])
        more = dict(sit=lambda t: 7 * math.sin(TAU * 12 * t) * hide(t), wag=lambda t: 9 * math.sin(TAU * 6 * t) * hide(t), z=lambda t: .42 * abs(math.sin(TAU * 6 * t)) * hide(t) + .42 * math.sin(TAU * 7 * t) * joy(t), roll=lambda t: 2.2 * math.sin(TAU * 8 * t) * hide(t) + 5 * math.sin(TAU * 7 * t + 1) * joy(t)); return keys, feet, more
    def peek_things(self, t, o): pass

    # ------------------------------------------------ washing the eyes
    def clean(self, T):
        near = lambda s, z=-3.9: (V(s * .62, -6.7, z), V(-s * .55, -.2, .75), V(s * 12, -5, -4)); feet = {}
        above = lambda s: (V(s * 2.5, -6.0, 3.3), V(-s * .35, -.15, .9), V(s * 12, -5, 1)); below = lambda s, z=-2.3: (V(s * 1.9, -6.6, z), V(-s * .75, -.2, .55), V(s * 12, -5, 0)); out_ = lambda s: (V(s * 4.6, -7.0, 1.0), V(-s * .3, -.4, .9), V(s * 13, -5, 0)); crown = lambda s, z=3.9: (V(s * 1.2, -5.6, z), V(-s * .5, .1, .85), V(s * 13, -4, 4)); chin = lambda s: (V(s * 1.5, -6.6, -4.4), V(-s * .75, -.2, .5), V(s * 12, -5, -5))
        over = lambda s, k: (V(s * lerp(2.45, 2.0, k), lerp(-5.65, -5.95, k), lerp(1.7, -.7, k)), V(-s * lerp(.45, .65, k), -.12, .8), V(s * 12, -5, 0))
        def wipes(s, a): return [(a, 1, *near(s)), (a + .028, 1, *above(s)), (a + .046, 1, *over(s, 0)), (a + .068, 1, *over(s, 1)), (a + .084, 1, *below(s)), (a + .100, 1, *out_(s)), (a + .114, 1, *above(s)), (a + .130, 1, *over(s, 0)), (a + .152, 1, *over(s, 1)), (a + .166, 1, *below(s, -2.7)), (a + .182, 1, *near(s))]
        for s, a in ((1, .165), (-1, .355)): feet[s, 0] = [(.035, 0), (.075, 1, *near(s)), *([(.13, 1, *near(s))] if s > 0 else [(.34, 1, *near(s))]), *wipes(s, a), (.545, 1, *near(s)), (.580, 1, *crown(s)), (.690, 1, *crown(s)), (.725, 1, *chin(s)), (.885, 1, *chin(s)), (.965, 0)]
        rub = lambda t: bell(t, .07, .09, .145, .165) + .8 * bell(t, .535, .545, .55, .56); comb_ = lambda t: bell(t, .575, .595, .665, .69); lick = lambda t, s: bell(t, .20, .215, .32, .34) if s < 0 else bell(t, .35, .37, .52, .54)
        def stir(q, t):
            s = q[0]; a = TAU * 15 * t; return V(0, -.25 * math.cos(a) * s, 1.15 * s * math.sin(a)) * rub(t) + V(-s * .5 * math.sin(a), -.3 - .4 * math.cos(a) * s, 1.5 * s * math.cos(a) - .5) * comb_(t) + V(0, .25 * math.sin(a), .35 * math.sin(a)) * lick(t, s) if q[1] == 0 else V(0, 0, 0)
        self.stir = {**getattr(self, 'stir', {}), 'act-clean': stir}
        keys = dict(z=[(0, 0), (.08, -.3), (.165, -.2), (.20, .4), (.237, -.6), (.28, .3), (.317, -.7), (.36, .0), (.39, .4), (.427, -.6), (.47, .3), (.507, -.7), (.56, 0), (.60, -.5), (.69, -.6), (.735, -.7), (.755, 1.2), (.82, .5), (.90, .3), (.97, 0)], roll=[(0, 0), (.16, 0), (.20, 11), (.33, 10), (.375, -11), (.52, -10), (.565, 0), (.72, 0), (.755, -6), (.86, -5), (.90, 3), (.97, 0)], yaw=[(0, 0), (.16, 0), (.20, 9), (.33, 8), (.375, -16), (.52, -15), (.57, -4), (.73, -3), (.77, 10), (.80, 9), (.83, -14), (.86, -13), (.90, 0), (1, 0)],
            pitch=[(0, 0), (.075, 8), (.16, 7), (.20, -5), (.237, 6), (.28, -4), (.317, 7), (.36, 2), (.39, -5), (.427, 6), (.47, -4), (.507, 7), (.56, 4), (.60, 12), (.69, 12), (.735, 8), (.757, -7), (.86, -3), (.97, 0)], stretch=[(0, 0), (.16, 0), (.20, .03), (.237, -.04), (.28, .02), (.317, -.05), (.36, 0), (.39, .03), (.427, -.04), (.47, .02), (.507, -.05), (.56, 0), (.60, -.05), (.735, -.06), (.755, .09), (.82, .02), (.97, 0)], sit=[(0, 0), (.08, -6), (.6, -8), (.735, -8), (.757, 12), (.9, 2), (.97, 0)],
            lx=[(0, None), (.02, None), (.03, 0), (.165, 0), (.18, 22), (.33, 20), (.35, -6), (.37, -6), (.72, 0), (.755, 0), (.767, 26), (.800, 26), (.812, -28), (.852, -28), (.865, 0), (.93, 0), (.98, None)], ly=[(0, None), (.02, None), (.03, -24), (.165, -20), (.18, 6), (.33, -4), (.37, -12), (.72, 2), (.93, 2), (.98, None)],
            lidr=[(0, 0), (.022, 0), (.034, .8), (.046, .15), (.058, .8), (.075, .30), (.20, .25), (.218, 1), (.742, 1), (.756, 0), (.862, 0), (.874, .95), (.884, .95), (.905, 0)], lidl=[(0, 0), (.022, 0), (.034, .8), (.046, .15), (.058, .8), (.075, .30), (.17, .1), (.385, .1), (.405, 1), (.840, 1), (.862, 0), (.874, .95), (.884, .95), (.905, 0)], sr=[(0, 1), (.20, 1), (.214, .93), (.232, .93), (.25, 1), (.285, 1), (.298, .93), (.316, .93), (.334, 1), (.742, 1), (.758, 1.20), (.775, 1.07), (.84, 1.05), (.90, 1)], sl=[(0, 1), (.39, 1), (.404, .93), (.422, .93), (.44, 1), (.475, 1), (.488, .93), (.506, .93), (.524, 1), (.845, 1), (.865, 1.10), (.90, 1)],
            low=[(0, None), (.034, .5), (.16, .35), (.36, .3), (.6, .5), (.735, .55), (.755, .05), (.86, .1), (.90, .55), (.96, .4), (1, None)], brow=[(0, 0), (.04, 12), (.16, 0), (.6, 0), (.755, 0), (.77, 10), (.86, 6), (.9, 0)], mw=[(0, None), (.03, .8), (.16, .7), (.36, .7), (.56, .75), (.73, .7), (.757, .55), (.85, .6), (.89, 1.4), (.95, 1.35), (1, None)], ms=[(0, None), (.03, -.1), (.08, .2), (.56, .2), (.60, -.22), (.73, -.2), (.757, .05), (.85, .1), (.89, .9), (.96, .85), (1, None)], mo=[(0, None), (.05, .1), (.53, .1), (.57, 0), (.735, 0), (.757, .7), (.82, .25), (.89, .3), (.95, .1), (1, None)],
            kick=[(0, None), (.1, .6), (.74, .5), (.77, 1.4), (1, None)], curl=[(0, None), (.03, 0), (.1, .35), (.70, .5), (.757, 0), (1, None)], spread=[(0, 0), (.735, 0), (.76, .5), (.86, .2), (.95, 0)])
        more = dict(mo=lambda t: .42 * max(0, math.sin(TAU * 15 * t)) * (bell(t, .07, .09, .15, .17) + bell(t, .20, .22, .50, .53)), roll=lambda t: 3.2 * math.sin(TAU * 15 * t) * comb_(t), z=lambda t: .16 * math.sin(TAU * 15 * t) * rub(t)); return keys, feet, more
    def clean_things(self, t, o): pass

    # ------------------------------------------------ yo-yo with a spool
    D1, D2 = (.172, .245, .335, .402), (.482, .572, .752, .832)     # let go, end of the thread, called back, caught
    def paid(self, t):
        """How much thread is out, and how fast the spool turns round (in turns so far)."""
        most = [(self.D1, 11.5, .8), (self.D2, 15.5, 1.1)]; long = 2.; turned = 0.
        for (a, b, c, d), far, jolt in most:
            down = max(0., min(1., (t - a) / (b - a))); up = max(0., min(1., (t - c) / (d - c)))
            if t > a: long = max(long, 2. + (far - 2.) * (down ** 1.7 if t < b else 1.) * (1 - (up ** 1.35 if t > c else 0)) - (jolt * abs(math.sin((t - b) / (c - b) * math.pi * (2 if far < 13 else 4))) * math.exp(-5 * (t - b) / (c - b)) if b < t < c else 0)); turned += 2.1 * down ** 1.7 + 9. * (1 - math.exp(-1.2 * max(0., min(t, c) - b) / .1)) * .12 * (c - b) / .1 * .6 - 2.4 * up ** 1.35
        return long, turned
    def yoyo(self, T):
        hand = lambda x, z, y=-6.3, tx=.25, tz=-1.: (V(x, y, z), V(tx, -.2, tz), V(13, -2, 5)); back = (V(3.4, 5.6, .2), V(-.8, .3, .3), V(12, 3, 3)); side = (V(9.4, .2, -1.2), V(.3, .2, -1), V(13, 0, 5))
        R0 = [(.0, 0), (.028, .8, *side), (.052, 1, *back), (.082, 1, *side), (.112, 1, *hand(8.4, 1.2)), (.152, 1, *hand(8.6, 5.6)), (.176, 1, *hand(8.3, -2.6)), (.205, 1, *hand(8.2, -1.2)), (.252, 1, *hand(8.2, -1.6)), (.272, 1, *hand(8.2, -3.0)), (.300, 1, *hand(8.2, -1.0)), (.322, 1, *hand(8.2, -2.4)), (.346, 1, *hand(8.3, 2.8)), (.392, 1, *hand(8.3, .2)), (.415, 1, *hand(8.3, -1.4)), (.432, 1, *hand(8.4, 0)), (.460, 1, *hand(8.8, 7.4, -5.6)), (.486, 1, *hand(8.2, -3.6)), (.515, 1, *hand(8.2, -1.2)), (.572, 1, *hand(8.2, -1.2)), (.594, 1, *hand(8.2, -3.6)), (.622, 1, *hand(8.2, -.8)), (.66, 1, *hand(8.2, -1.8)), (.715, 1, *hand(8.2, -1.2)), (.742, 1, *hand(8.2, -3.4)), (.766, 1, *hand(8.4, 3.6)), (.812, 1, *hand(6.6, 0, -7.2)), (.836, 1, *hand(3.6, -6.6, -7.2, -.55, -.3)), (.862, 1, *hand(3.4, -6.7, -7.2, -.55, -.3)), (.888, 1, *hand(3.4, -6.8, -7.2, -.55, -.3)), (.905, 1, *side), (.921, 1, *back), (.944, 0)]
        wow = lambda s, z: (V(s * 10.6, -3.6, z + 1.6), V(s * .45, 0, 1), V(s * 14, -1, -4)); cup = lambda dz=0.: (V(-3.4, -7.2, -6.7 + dz), V(.55, -.2, -.3), V(-13, -4, 0))
        L0 = [(.0, 0), (.12, 0), (.16, .7, *wow(-1, -.5)), (.20, 1, *wow(-1, 1.6)), (.34, 1, *wow(-1, -1.)), (.43, .8, *wow(-1, -1.5)), (.49, 1, *wow(-1, 3.4)), (.58, 1, *wow(-1, 4.2)), (.72, 1, *wow(-1, 3.4)), (.79, 1, *cup(1.)), (.836, 1, *cup(-.8)), (.862, 1, *cup()), (.888, 1, *cup()), (.940, 0)]
        glad = lambda t: bell(t, .585, .61, .70, .74); self.stir = {**getattr(self, 'stir', {}), 'act-yoyo': lambda q, t: V(.4, 0, 1.0) * math.sin(TAU * 13 * t) * glad(t) if q == (-1, 0) else V(0, 0, 0)}
        keys = dict(z=[(0, 0), (.05, -.2), (.11, 0), (.15, .9), (.178, -.5), (.235, .1), (.262, -.9), (.30, .1), (.325, -.5), (.352, .8), (.40, -.3), (.43, 0), (.46, 1.3), (.488, -.8), (.55, .2), (.588, -1.5), (.625, .3), (.665, -.4), (.72, 0), (.745, -.8), (.77, 1.3), (.822, .3), (.842, -.8), (.87, .5), (.92, .3), (1, 0)], roll=[(0, 0), (.05, 5), (.11, 2), (.152, -8), (.18, 8), (.262, 7), (.325, 7), (.352, -6), (.402, 4), (.46, -11), (.49, 9), (.588, 10), (.74, 8), (.772, -8), (.84, 0), (.94, 4), (1, 0)], yaw=[(0, 0), (.05, 14), (.11, 10), (.33, 9), (.43, 9), (.58, 10), (.74, 9), (.83, 0), (.92, 0), (.95, 10), (1, 0)],
            pitch=[(0, 0), (.11, 0), (.152, -8), (.178, 8), (.262, 11), (.322, 9), (.352, -5), (.40, 4), (.46, -11), (.488, 8), (.588, 13), (.735, 11), (.772, -7), (.836, 8), (.866, -8), (.92, -6), (1, 0)], stretch=[(0, 0), (.152, .05), (.18, -.05), (.262, -.03), (.352, .05), (.402, -.05), (.46, .07), (.49, -.06), (.588, -.05), (.625, .02), (.742, -.04), (.772, .07), (.842, -.08), (.87, .05), (.92, .04), (1, 0)], sit=[(0, 0), (.15, 6), (.3, -4), (.46, 8), (.6, -6), (.77, 10), (.87, 6), (1, 0)], swell=[(0, 0), (.85, 0), (.88, .05), (1, 0)],
            lx=[(0, None), (.015, None), (.025, 26), (.09, 24), (.34, 20), (.44, 20), (.75, 20), (.82, 6), (.838, 0), (.852, 0), (.93, 0), (.945, 24), (.975, 22), (1, None)], ly=[(0, None), (.025, -6), (.10, -4), (.14, 20), (.165, 16), (.215, -30), (.335, -30), (.385, -2), (.41, -4), (.448, 24), (.475, 20), (.53, -32), (.755, -32), (.812, -10), (.838, -22), (.856, -22), (.868, 3), (.93, 3), (.95, -6), (1, None)],
            lidr=[(0, 0), (.855, 0), (.864, 1), (.892, 1), (.905, 0), (1, 0)], lidl=[(0, 0), (.855, 0), (.864, 1), (.892, 1), (.905, 0), (1, 0)], low=[(0, None), (.15, .35), (.2, .1), (.35, .3), (.46, .4), (.5, .0), (.6, .15), (.75, .1), (.85, .5), (.88, .6), (.905, .35), (.94, .3), (1, None)], sl=[(0, 1), (.49, 1), (.52, 1.08), (.74, 1.06), (.8, 1)], sr=[(0, 1), (.49, 1), (.52, 1.08), (.74, 1.06), (.8, 1)],
            mw=[(0, None), (.11, 1.1), (.15, .8), (.20, 1.1), (.40, 1.25), (.46, .8), (.51, .95), (.60, 1.25), (.75, 1.1), (.80, .8), (.86, 1.45), (.93, 1.4), (1, None)], ms=[(0, None), (.15, .3), (.20, .4), (.40, .7), (.46, .3), (.52, .1), (.6, .45), (.75, .4), (.86, .95), (.93, .9), (1, None)], mo=[(0, None), (.15, .1), (.20, .7), (.26, .9), (.33, .3), (.40, .5), (.46, .1), (.51, 1.2), (.6, 1.3), (.73, .9), (.79, .5), (.845, .15), (.93, .1), (1, None)], kick=[(0, None), (.2, 1.4), (.9, 1.4), (1, None)], curl=[(0, None), (1, None)], spread=[(0, 0), (.55, 0), (.6, .35), (.74, .2), (.8, 0), (1, 0)])
        return keys, {(1, 0): R0, (-1, 0): L0}, {}
    def held(self, t):
        """Where the spool is and how it is turned: at the foot, between both feet, or down on its thread."""
        k = lambda t: self.tips('act-yoyo', t); f = k(t); r = f[1, 0]; long, turned = self.paid(t); both = bell(t, .815, .838, .898, .912); a = 0.
        c, d = self.D2[1], self.D2[2]
        if c - .05 < t < self.D2[3]: a = 11 * math.sin(TAU * 4.2 * (t - c + .03)) * bell(t, c - .05, c, d, self.D2[3])
        if self.D1[0] < t < self.D1[3]: a = 5 * math.sin(TAU * 4.2 * (t - self.D1[0])) * bell(t, .19, .23, .33, .39)
        p = r + V(math.sin(R(a)), 0, -math.cos(R(a))) * long; mid = (f[1, 0] + f[-1, 0]) / 2 + V(0, -.1, -.35); return r, lerp(p, mid, both), a, long, turned, both
    def yoyo_things(self, t, o):
        if not .055 < t < .934: return
        r, p, a, long, turned, both = self.held(t); full = lerp(1.06, .66, clamp((long - 2) / 15)); turn = ry(-a) @ rz(lerp(-34, -14, both)) @ ry(4); self.spool.pose(p, turn, 360 * turned + 20, full)
        if long > 2.2 and both < .3: hook = p + turn @ V(0, 0, 0) + V(0, -1.45 * full, .1); self.thread.pose(droop(r + V(0, -.62, .25), hook, .0 if long > 4 else .1))

    # ------------------------------------------------ knitting
    ROWS_ = 19.; WORK = (.120, .555); BEAT = 14.
    CLOCK = ((0, 0), (.012, .012), (.032, .036), (.052, .066), (.074, .100), (.105, .138), (.120, .150), (.550, .505), (.870, .818), (.888, .834), (.936, .908), (.962, .940), (1, 1))     # time in the keys, time in the row
    def key_time(self, t): return float(np.interp(t, [b for _, b in self.CLOCK], [a for a, _ in self.CLOCK]))
    def row_time(self, u): return float(np.interp(u, [a for a, _ in self.CLOCK], [b for _, b in self.CLOCK]))
    def rows_done(self, t):
        t = self.key_time(t); a, b = self.WORK; k = clamp((t - a) / (b - a)); steps = 15; k *= steps; k = (math.floor(k) + ease(clamp((k % 1) * 1.8))) / steps if k < steps else 1.; n = lerp(2.4, self.ROWS_, k); return n * (1 - ease((t - .910) / .030))
    def knit(self, T):
        work = lambda s: (V(s * 3.6, -7.6, -5.9), V(-s * .85, -.25, .30), V(s * 13, -4, -1)); under = lambda s: (V(s * 5.2, -1.6, -7.4), V(-s * .4, 0, -.7), V(s * 13, 0, 0)); back = lambda s: (V(s * 3.2, 5.8, -1.0), V(-s * .8, .2, .2), V(s * 12, 4, 0)); side = lambda s, z=-1.: (V(s * 9.6, .4, z), V(s * .2, .2, -1), V(s * 13, 0, 5))
        inner, outer = (V(8.0, -5.8, 6.2), V(.0, -.35, 1), V(10, 4, -3)), (V(12.2, -4.0, 5.2), V(.25, -.3, 1), V(14, 3, -3)); wind = lambda x: (V(x, -7.6, -5.2), V(-.1, -.2, -.6), V(13, -4, 0))
        R0 = [(.0, 0), (.012, 0), (.032, 1, *under(1)), (.052, 1, *back(1)), (.074, 1, *under(1)), (.105, 1, *work(1)), (.575, 1, *work(1)), (.600, 1, *wind(1.0)), (.640, 1, *wind(.4)), (.700, 1, *inner), (.870, 1, *inner), (.895, 1, *side(1, 2)), (.918, 1, *back(1)), (.932, 1, *back(1)), (.962, 0)]
        L0 = [(.0, 0), (.012, 0), (.032, 1, *under(-1)), (.052, 1, *back(-1)), (.074, 1, *under(-1)), (.105, 1, *work(-1)), (.585, 1, *work(-1)), (.625, 1, *side(-1, -2)), (.650, 1, *back(-1)), (.668, 1, *side(-1, 1)), (.700, 1, V(-8.6, -5., 6.4), V(-.35, 0, 1), V(-13, -2, -1)), (.870, 1, V(-8.6, -5., 6.0), V(-.35, 0, 1), V(-13, -2, -1)), (.950, 0)]
        smooth_ = lambda z, x=4.2: (V(x, -7.9, z), V(-.75, -.3, -.55), V(14, -3, -2)); R1 = [(.0, 0), (.12, 0), (.155, 1, *smooth_(-6.6)), (.20, 1, *smooth_(-8.2)), (.23, 1, *smooth_(-7.4, 5.4)), (.27, 1, *smooth_(-6.6)), (.32, 1, *smooth_(-8.6)), (.36, 1, *smooth_(-7.4, 5.6)), (.42, 1, *smooth_(-6.8)), (.48, 1, *smooth_(-8.8)), (.53, 1, *smooth_(-7.6, 5.4)), (.590, 1, *smooth_(-6.4, 5.2)), (.605, 1, *wind(5.6)), (.640, 1, *wind(5.0)), (.700, 1, *outer), (.870, 1, *outer), (.895, 1, *side(1, 1)), (.918, 1, *back(1)), (.930, 1, *back(1)), (.958, 0)]
        tray = lambda z=.4, x=-9.4: (V(x, -3.8, z), V(-.15, -.1, 1), V(-13, -1, -6)); L1_ = [(.0, 0), (.012, 0), (.035, 1, *side(-1)), (.055, 1, *back(-1)), (.080, 1, *side(-1)), (.115, 1, *tray(-1.2)), (.60, 1, *tray(-1.2)), (.645, 1, *tray(-2.4)), (.695, 1, *tray(1.4, -10.6)), (.870, 1, *tray(1.0, -10.6)), (.898, 1, *side(-1)), (.920, 1, *back(-1)), (.932, 1, *back(-1)), (.960, 0)]
        busy = lambda t: bell(t, .112, .135, .545, .565); proud = lambda t: bell(t, .72, .75, .84, .88); a = lambda t: TAU * self.BEAT * t
        def stir(q, t):
            t = self.key_time(t); s, k = q; b = busy(t)
            if k == 0 and b > 0: return V(.45 * math.sin(a(t) + 1.3 * s), .3 * math.cos(a(t)) * s, .85 * s * math.sin(a(t))) * b
            if q == (-1, 1): return V(0, 0, .28 * math.sin(a(t) + 1)) * b
            return V(0, 0, 0)
        self.stir = {**getattr(self, 'stir', {}), 'act-knit': stir}
        keys = dict(x=[(0, 0), (.62, 0), (.70, -1.1), (.88, -1.0), (.95, 0)], z=[(0, 0), (.03, -.3), (.055, .4), (.08, -.2), (.12, .3), (.55, .3), (.575, .8), (.602, .2), (.642, -1.5), (.692, 1.7), (.80, 1.0), (.88, .8), (.93, -.3), (1, 0)], roll=[(0, 0), (.05, 3), (.12, 0), (.55, 0), (.60, 3), (.642, 8), (.692, -10), (.88, -8), (.93, 6), (1, 0)], yaw=[(0, 0), (.12, -2), (.34, -2), (.55, -2), (.60, 4), (.642, 6), (.692, 5), (.735, 9), (.775, -4), (.88, -4), (.93, 10), (1, 0)],
            pitch=[(0, 0), (.03, 8), (.055, -2), (.11, 10), (.325, 11), (.345, 0), (.395, 0), (.415, 11), (.55, 11), (.575, 3), (.642, 12), (.692, -11), (.88, -11), (.93, 0), (1, 0)], stretch=[(0, 0), (.12, -.02), (.55, -.02), (.575, .03), (.642, -.09), (.692, .09), (.76, .05), (.88, .06), (.93, -.02), (1, 0)], swell=[(0, 0), (.64, 0), (.70, .07), (.88, .06), (1, 0)], sit=[(0, 0), (.1, -6), (.55, -6), (.642, -12), (.692, 16), (.88, 8), (1, 0)],
            lx=[(0, None), (.012, None), (.022, -2), (.12, 0), (.325, 0), (.334, 2), (.40, 2), (.408, 0), (.56, 0), (.60, 8), (.64, 6), (.665, 30), (.745, 30), (.757, 0), (.885, 0), (.90, 26), (.95, 20), (1, None)], ly=[(0, None), (.022, -22), (.04, -25), (.325, -25), (.334, 8), (.40, 8), (.408, -25), (.565, -25), (.64, -25), (.665, 14), (.745, 12), (.757, 4), (.885, 4), (.90, 6), (1, None)],
            lidl=[(0, 0), (.31, .12), (.322, .9), (.334, 0), (.395, 0), (.405, .9), (.418, .12), (.55, .12), (.565, .9), (.58, 0), (.752, 0), (.764, 1), (.805, 1), (.822, 0), (1, 0)], lidr=[(0, 0), (.31, .12), (.322, .9), (.334, 0), (.395, 0), (.405, .9), (.418, .12), (.55, .12), (.565, .9), (.58, 0), (.752, 0), (.764, 1), (.805, 1), (.822, 0), (1, 0)], low=[(0, None), (.1, .25), (.325, .25), (.34, .6), (.395, .6), (.41, .25), (.6, .2), (.70, .3), (.75, .5), (.80, .6), (.83, .34), (.88, .34), (.92, .2), (1, None)], sl=[(0, 1), (.65, 1), (.69, 1.08), (.74, 1.06), (.77, 1)], sr=[(0, 1), (.65, 1), (.69, 1.08), (.74, 1.06), (.77, 1)],
            mw=[(0, None), (.1, .8), (.325, .8), (.34, 1.25), (.395, 1.25), (.41, .8), (.56, .8), (.64, .7), (.69, 1.4), (.88, 1.5), (.94, 1.3), (1, None)], ms=[(0, None), (.1, .22), (.325, .22), (.34, .8), (.395, .8), (.41, .22), (.56, .3), (.64, .2), (.69, .5), (.76, .95), (.88, .95), (1, None)], mo=[(0, None), (.1, 0), (.62, 0), (.64, .1), (.69, 1.2), (.74, .9), (.77, .22), (.88, .2), (.93, 0), (1, None)], tongue=[(0, 0), (.12, 0), (.15, 1), (.315, 1), (.33, 0), (.405, 0), (.43, 1), (.55, 1), (.57, 0), (1, 0)], kick=[(0, None), (.12, .7), (.6, .7), (.7, 1.5), (1, None)], curl=[(0, None), (.05, 0), (.12, .25), (.6, .25), (.69, 0), (1, None)], spread=[(0, 0), (.64, 0), (.7, .5), (.88, .4), (.95, 0)])
        more = dict(z=lambda t: .22 * math.sin(2 * a(t)) * busy(t) + .30 * math.sin(TAU * 9 * t) * proud(t), roll=lambda t: 3.4 * math.sin(a(t)) * busy(t) + 2.2 * math.sin(TAU * 9 * t + 1) * proud(t), wag=lambda t: 9 * math.sin(a(t) - .8) * busy(t) + 12 * math.sin(TAU * 9 * t) * proud(t), pitch=lambda t: 1.6 * math.cos(2 * a(t)) * busy(t), lx=lambda t: 7 * math.sin(a(t)) * busy(t) * (1 - bell(t, .32, .33, .40, .41)))
        w, u = self.row_time, self.key_time; return {k: [(w(a), v) for a, v in ks] for k, ks in keys.items()}, {q: [(w(k[0]), *k[1:]) for k in ks] for q, ks in {(1, 0): R0, (-1, 0): L0, (1, 1): R1, (-1, 1): L1_}.items()}, {k: (lambda fn: lambda t: fn(u(t)))(fn) for k, fn in more.items()}
    def stick(self, s, w):
        """Which way the needle in foot s points while he knits, w from -1 to 1."""
        return self.turn @ V(-s * math.cos(R(12 + 13 * w)), -.16 - .12 * s, math.sin(R(12 + 13 * w)))
    def needle(self, t, s, tips):
        """Where a needle is held and which way it points. It comes out from behind him point first. When the scarf is done, both go
        away in the left foot: the right one swings round with its point to the viewer, low, never past his face."""
        t = self.key_time(t); w = s * math.sin(TAU * self.BEAT * t); busy = bell(t, .112, .135, .545, .565); turn = self.turn; foot = tips[s, 0]; out = ease((t - .058) / .040); way = lerp(turn @ V(-s * .3, 1., .15), self.stick(s, w * busy), out); gone = ease((t - .572) / .050)
        if gone > 0:
            foot = lerp(foot, tips[-1, 0] + V(0, -.12 * s, .3 * s), gone); c = math.sin(math.pi * gone)
            way = turn @ (V(-math.cos(math.pi * gone), -.28 * (1 - gone) - c, lerp(.21, .33, gone) - .30 * c) if s > 0 else lerp(V(.98, -.04, .21), V(.96, 0, .23), gone))
        return foot + V(0, -.95, .1), swing((0, 0, 1), unit(way))
    def edge(self, t):
        """The two ends of the row that is on the needles, later the two corners in his feet."""
        f = self.tips('act-knit', t); t = self.key_time(t); l, r = f[-1, 0], f[1, 0]; a, b = l + (r - l) * .19, l + (r - l) * .81; up = self.turn @ V(0, -.35, .35); a, b = a + up, b + up; k = ease((t - .574) / .034); c, d = f[1, 0] + V(0, -1., -.35), f[1, 1] + V(0, -1., -.35); a, b = lerp(a, c, k), lerp(b, d, k)
        m, h = (a + b) / 2, (b - a) / 2; h[1] *= .6; n = np.linalg.norm(h); h = h / n * min(max(n, 1.2), 2.36); tuck = ease((t - .888) / .036); m = lerp(m, self.out((3.0, 6.0, -.5)), tuck); return m - h * (1 - .5 * tuck), m + h * (1 - .5 * tuck)
    def cloth(self, row='act-knit'):
        """Works out the scarf of a row once and gives it to the stitches."""
        if row not in self.hung:
            sc = self.scarf; home = folder('thimble'); n = self.TABLE[row][1]
            if row == 'work':       # three times round, the third one is used: by then it swings the same way every time
                def body(t): self.bones(row, t * 3 % 1); return self.at, V(6.1, 5.3, 4.9)
                self.bones(row, 0); sc.hang(3 * self.made[row][0], 3 * n, lambda t: self.held_row(self.tips(row, t * 3 % 1)), lambda t: self.LONG_, body, lambda t: 99., home); self.hung[row] = sc.P[2 * n:], sc.N[2 * n:]
            else:
                def body(t): self.bones(row, t); return self.at, V(6.1, 5.3, 4.9)
                self.bones(row, 0); sc.hang(self.made[row][0], n, self.edge, self.rows_done, body, lambda t: 99. if not .60 < self.key_time(t) < .878 else min(p[1] for p in self.edge(t)) - .1, home); self.hung[row] = sc.P, sc.N
        self.scarf.P, self.scarf.N = self.hung[row]
    def knit_things(self, t, o):
        frames = self.TABLE['act-knit'][1]; self.cloth(); self.bones('act-knit', t); u = self.key_time(t)
        self.scarf.pose(min(frames, round(t * frames))) if .055 < u < .940 else self.scarf.hide(); tips = self.feet; self.bones('act-knit', t)
        if .055 < u < .665:
            for s, n in zip(SIDES, self.needles): n.pose(*self.needle(t, s, tips))
        if .055 < u < .938:
            k = self.rows_done(min(t, self.row_time(.884))); at_ = tips[-1, 1] + V(0, -.35, 1.45); self.ball.pose(at_, ry(-30 * k) @ rx(24 * k), 1 - .012 * k)
            if .085 < u < .60:
                snap = ease((u - .572) / .025); a = at_ + V(1.1, -.9, .6); e = self.edge(t); b = (e[0] + e[1]) / 2 + V(0, -.5, .35); b = lerp(b, a + V(.6, 0, -1.8), snap); self.yarn.pose(np.concatenate([droop(a, b, lerp(2.4 + .5 * math.sin(TAU * self.BEAT * u), .1, snap))]))

    # ------------------------------------------------ what he does while you work: he knits on, for ever
    LONG_ = 9.; BEATS = 8
    def held_row(self, f):
        """The two ends of the row on the needles, from the tips of the feet."""
        l, r = f[-1, 0], f[1, 0]; up = self.turn @ V(0, -.35, .35); a, b = l + (r - l) * .19 + up, l + (r - l) * .81 + up; m, h = (a + b) / 2, (b - a) / 2; h[1] *= .6; n = np.linalg.norm(h); h = h / n * min(max(n, 1.2), 2.36); return m - h, m + h
    def knitting_now(self, t): return 1 - bell(t, .55, .60, .73, .79)
    def working(self, T):
        """Stitch after stitch, tongue out; once a round he runs short of yarn, looks at the ball and gives it a tug."""
        work = lambda s: (V(s * 3.6, -7.6, -5.9), V(-s * .85, -.25, .30), V(s * 13, -4, -1)); tray = lambda z=-1.2, x=-9.4: (V(x, -3.8, z), V(-.15, -.1, 1), V(-13, -1, -6)); smooth_ = lambda z, x=4.2: (V(x, -7.9, z), V(-.75, -.3, -.55), V(14, -3, -2)); a = lambda t: TAU * self.BEATS * t; busy = self.knitting_now
        feet = {(1, 0): [(0, 1, *work(1)), (1, 1, *work(1))], (-1, 0): [(0, 1, *work(-1)), (.57, 1, *work(-1)), (.64, 1, V(-2.6, -7.8, -5.2), V(.85, -.25, .30), V(-13, -4, -1)), (.72, 1, V(-2.6, -7.8, -5.2), V(.85, -.25, .30), V(-13, -4, -1)), (.80, 1, *work(-1)), (1, 1, *work(-1))],
            (-1, 1): [(0, 1, *tray()), (.56, 1, *tray()), (.595, 1, *tray(-2.2, -9.2)), (.645, 1, *tray(.9, -12.0)), (.70, 1, *tray(-.2, -11.6)), (.79, 1, *tray()), (1, 1, *tray())], (1, 1): [(0, 1, *smooth_(-6.8)), (.10, 1, *smooth_(-9.0)), (.20, 1, *smooth_(-7.6, 5.8)), (.30, 1, *smooth_(-6.6)), (.43, 1, *smooth_(-9.0)), (.55, 1, *smooth_(-7.6, 5.8)), (.80, 1, *smooth_(-6.6, 5.4)), (1, 1, *smooth_(-6.8))]}
        def stir(q, t):
            s, k = q; b = busy(t)
            if k == 0: return V(.45 * math.sin(a(t) + 1.3 * s), .3 * math.cos(a(t)) * s, .95 * s * math.sin(a(t))) * b
            return V(0, 0, .28 * math.sin(a(t) + 1)) * b if q == (-1, 1) else V(0, 0, 0)
        self.stir = {**getattr(self, 'stir', {}), 'work': stir}; still = lambda v: [(0, v), (1, v)]; pause = lambda v, w: [(0, v), (.55, v), (.60, w), (.72, w), (.79, v), (1, v)]; lid = [(0, .12), (.528, .12), (.555, .9), (.583, 0), (.722, 0), (.75, .9), (.778, .12), (1, .12)]
        keys = dict(z=[(0, .3), (.55, .3), (.595, -.5), (.645, 1.1), (.72, .5), (.79, .1), (.86, .3), (1, .3)], roll=[(0, 0), (.56, 0), (.60, 3), (.65, -11), (.72, -8), (.80, 1), (.87, 0), (1, 0)], yaw=pause(-2, -13), pitch=pause(11, -1), stretch=[(0, -.02), (.56, -.02), (.595, -.05), (.65, .05), (.72, .01), (.80, -.03), (1, -.02)], sit=pause(-6, 3), lx=[(0, 0), (.548, 0), (.56, -28), (.735, -26), (.75, 0), (1, 0)], ly=[(0, -25), (.548, -25), (.56, 6), (.735, 4), (.75, -25), (1, -25)], lidl=lid, lidr=lid,
            low=pause(.25, .12), mw=pause(.8, 1.05), ms=pause(.22, .45), mo=pause(0, .35), tongue=[(0, 1), (.53, 1), (.56, 0), (.80, 0), (.85, 1), (1, 1)], kick=still(.7), curl=still(.25), spread=still(0))
        more = dict(z=lambda t: .22 * math.sin(a(t) + .6) * busy(t), roll=lambda t: 3.6 * math.sin(a(t)) * busy(t), wag=lambda t: 9 * math.sin(a(t) - .8) * busy(t), pitch=lambda t: 1.6 * math.cos(a(t)) * busy(t), lx=lambda t: 7 * math.sin(a(t)) * busy(t)); return keys, feet, more
    def work_things(self, t, o):
        self.cloth('work'); self.bones('work', t); tips = self.feet; b = self.knitting_now(t); self.scarf.pose(round(t * self.TABLE['work'][1])); e = self.held_row(tips)
        for s, n in zip(SIDES, self.needles): n.pose(tips[s, 0] + V(0, -.95, .1), swing((0, 0, 1), unit(self.stick(s, s * math.sin(TAU * self.BEATS * t) * b))))
        k = 360 * (.35 * t + .65 * ease((t - .585) / .10)); at_ = tips[-1, 1] + V(0, -.35, 1.45); self.ball.pose(at_, ry(-k)); p = at_ + V(1.1, -.9, .6); self.yarn.pose(droop(p, (e[0] + e[1]) / 2 + V(0, -.5, .35), lerp(.25, 2.2 + .5 * math.sin(TAU * self.BEATS * t), b)))


if __name__ == '__main__': director.run(Alive())
