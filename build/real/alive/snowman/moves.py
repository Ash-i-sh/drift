"""How the snowman moves. Every move says what he wants (swing, lift, look, arms); the balls, the twigs, the pompom and the
carrot follow late, each with its own weight, and push against each other on the way."""
from stuff import *
import director
from motion import ease
TABLE = {'hang': ('rope', 48, 12), 'climb': ('rope', 20, 0), 'greeting': ('rope', 22, 15), 'cheer': ('rope', 18, 16), 'worried': ('rope', 36, 11.5), 'music': ('rope', 24, 21), 'work': ('rope', 26, 13), 'eat': ('rope', 34, 12), 'nap': ('rope', 24, 7),
         'drag': ('free', 14, 14), 'air': ('free', 12, 18), 'idle': ('floor', 34, 10.5), 'walk': ('floor', 18, 0), 'land': ('floor', 14, 24), 'pose-cheer': ('floor', 14, 15), 'pose-offer': ('floor', 9, 9), 'pose-reach': ('floor', 9, 9), 'pose-punch': ('floor', 9, 10), 'pose-wind': ('floor', 9, 9.5), 'pose-crouch': ('floor', 8, 8), 'pose-sneak': ('floor', 8, 9),
         'act-shake': ('rope', 42, 16), 'act-sneeze': ('rope', 64, 14), 'act-ball': ('rope', 64, 14), 'act-flake': ('rope', 60, 13), 'bare-hang': ('rope', 12, 9), 'bare-aim': ('rope', 6, 0), 'bare-air': ('free', 8, 14), 'bare-walk': ('floor', 12, 0), 'bare-idle': ('floor', 8, 7.5)}
BACK = {'pose-offer', 'pose-reach', 'pose-punch', 'pose-wind', 'pose-crouch', 'pose-sneak'}; director.ENDS.update({'bare-aim', 'land'} | BACK)
STILL = {'sway', 'aim', 'bare-aim'}
soft = lambda x, k=1.3: k * math.tanh(x / k)
pulse = lambda t, at_, w: math.exp(-(((t - at_ + .5) % 1 - .5) / w) ** 2)


def arm(out, y, up, pole=(1., .5, -.55), way=None, spread=1., curl=0., loose=1., free=False): return dict(to=V(out, y, up), pole=V(*pole), way=way, spread=spread, curl=curl, loose=loose, free=free)
def between(a, b, k): return {q: (lerp(a[q], b[q], k) if q in ('to', 'pole', 'spread', 'curl', 'loose') else (a if k < .5 else b)[q]) for q in a}
def arms(keys, t, loop=True):
    """An arm on its way through several places: (time, arm)."""
    keys = sorted(keys, key=lambda k: k[0])
    if loop: keys = [(keys[-1][0] - 1, keys[-1][1]), *keys, (keys[0][0] + 1, keys[0][1])]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if a <= t <= b: return between(u, v, ease((t - a) / max(1e-6, b - a)))
    return keys[-1][1] if t > keys[-1][0] else keys[0][1]


RESTR = arm(4.3, -1.7, -6.4, (1., .3, .3)); RESTL = arm(4.9, -1.1, -6.0, (1., .3, .3))
REST = dict(swing=0., lift=0., seg=None, roll=(0, 0, 0), yaw=(20., 11., 4.), nod=0., tilt=0., st=(1., 1., 1.), look=(8., 0.), lid=0., low=0., brow=9., mouth=(1.75, 1.05, 0.), R=RESTR, L=RESTL, slide=0., melt=0., nose=None, sq=1., bx=0., shift=0., pom=(0, 0, 0), fold=0., hatup=0.)


def at_end(rows):
    """Like `at`, for a row with two ends."""
    rows = np.asarray(rows, float); n = len(rows) - 1
    def f(t): x = clamp(t) * n; i = min(n - 1, int(x)); return rows[i] + (rows[i + 1] - rows[i]) * (x - i)
    f.rows = rows; return f


def prep(self, row):
    """Works out once, for the whole loop, how the balls trail behind the movement and what the loose ends do."""
    if row in self.table and 'sim' in self.table[row]: return self.table[row]['sim']
    fn, kind = self.table[row]['fn'], self.table[row]['kind']; T = director.seconds(row, {**director.ROWS, **TABLE}) if row not in STILL else 1.; T = self.table[row].get('seconds', T); n = 192; O = []; sim = dict(T=T); still = row in STILL or self.table[row].get('once'); self.dry = True
    for i in range(n): self.row, self.t = row, i / (n - 1 if still else n); O.append({**REST, **fn(self.t)})
    self.dry = False; g = lambda k: np.array([o[k] for o in O], float); at = at_end if row in director.ENDS else globals()['at']
    fol = (lambda x, *a, **k: at(x)) if still else (lambda x, hz, d=.3: follow(x, T, hz, d))
    if kind == 'rope': s1 = g('swing'); s2 = fol(s1, 2.3, .32).rows; s3 = fol(s2, 1.7, .30).rows; l1 = g('lift'); l2 = fol(l1, 3.0, .34).rows; l3 = fol(l2, 2.3, .32).rows
    else: s1 = g('swing'); z_ = self.table[row].get('stiff', 1.); s2 = fol(s1, 2.6 * z_, .34).rows; s3 = fol(s2, 2.2 * z_, .32).rows; l1 = g('lift'); q = g('sq'); d = l1 + 7 * q; l2 = fol(d, 3.2, .34).rows - 7; l3 = fol(l2 + 7, 2.6, .34).rows - 7
    sim['s'] = [at(x) for x in (s1, s2, s3)]; sim['l'] = [at(x) for x in (l1, l2, l3)]; self.table[row]['sim'] = sim
    C = np.array([self.place(row, i / n, O[i]) for i in range(n)]); head = C[:, 0]; mid = C[:, 1]; sim['c'] = [at(C[:, k]) for k in range(3)]      # head, mid, base in x and z
    zero = at(np.zeros((n, 3)))
    if still: sim['arm'] = {s: zero for s in SIDES}; sim['pom'] = zero; sim['nose'] = zero; return sim
    turn = np.radians(np.array([o['yaw'][1] for o in O])); sock = {s: np.stack([mid[:, 0] + 5.2 * s * np.cos(turn), 5.2 * s * np.sin(turn), mid[:, 1]], 1) for s in SIDES}; late = lambda x, hz, d: x - follow(x, T, hz, d).rows
    sim['arm'] = {s: at(np.clip(-late(sock[s], 2.6, .22), -2.4, 2.4)) for s in SIDES}; hy = np.radians(np.array([o['yaw'][0] for o in O])); top = np.stack([head[:, 0], np.zeros(n), head[:, 1]], 1); sim['pom'] = at(np.clip(-late(top, 3.0, .2), -2., 2.)); tip = np.stack([head[:, 0] + 8 * np.sin(hy), -8 * np.cos(hy), head[:, 1] - .10 * g('nod')], 1); sim['nose'] = at(np.clip(-late(tip, 5., .2) * .5, -.7, .7)); return sim


def place(self, row, t, o):
    """The middles of head, middle and base in the picture, from the swing and the lift."""
    sim = self.table[row]['sim']; kind = self.table[row]['kind']; a1, a2, a3 = (o['seg'] if o['seg'] is not None else [f(t) for f in sim['s']]); l1, l2, l3 = (f(t) for f in sim['l']); S_ = lambda a: math.sin(R(a)); C_ = lambda a: math.cos(R(a))
    if kind == 'rope': hx, hz = GRIP[0] + (D1 - l1) * S_(a1), GRIP[2] - (D1 - l1) * C_(a1); g2, g3 = soft(l1 - l2, 1.1), soft(l2 - l3, 1.2); mx, mz = hx + (D2 + g2) * S_(a2), hz - (D2 + g2) * C_(a2); bx, bz = mx + (D3 + g3) * S_(a3), mz - (D3 + g3) * C_(a3)
    else:
        q = o['sq']; bx = o['bx']; bz = l1 - 7 + 7 * q; g3 = soft(l2 - l1 - 7 * (q - 1), 1.6); g2 = soft(l3 - l2, 1.2); d3 = D3 * (.30 + .70 * q) + g3; d2 = D2 * (.45 + .55 * q) + g2; mx, mz = bx + d3 * S_(a2), bz + d3 * C_(a2); hx, hz = mx + d2 * S_(a3), mz + d2 * C_(a3)
    return (hx + o['shift'], hz), (mx + o['shift'], mz), (bx + o['shift'], bz)


def pose(self, row, t):
    self.row = row; self.t = t; sim = self.prep(row); self.row = row; self.t = t; m = self.table[row]; kind = m['kind']; o = {**REST, **m['fn'](t)}; self.o = o; self.row = row; self.t = t; (hx, hz), (mx, mz), (bx, bz) = self.place(row, t, o); rope = kind == 'rope'
    a1, a2, a3 = (o['seg'] if o['seg'] is not None else [f(t) for f in sim['s']]); sign = -1 if rope else 1; l1, l2, l3 = (f(t) for f in sim['l'])
    rb, rm, rh = (sign * a3 if rope else a1 * .5) + o['roll'][2], (sign * (a2 * .6 + a3 * .4) if rope else a2) + o['roll'][1], (sign * (a1 * .5 + a2 * .5) if rope else a3) + o['roll'][0] + o['tilt']
    if rope: g2, g3 = soft(l1 - l2, 1.1), soft(l2 - l3, 1.2); sh, sm, sb = 1 + .035 * g2, 1 + .045 * (g2 + g3), 1 + .055 * g3
    else: q = o['sq']; sb = q * (1 + .02 * soft(l2 - l1 - 7 * (q - 1), 1.6)); sm = (.45 + .55 * q) * (1 + .03 * soft(l3 - l2, 1.2)); sh = .7 + .3 * q
    st = o['st']; yh, ym, yb = o['yaw']; M = self.m; Th, Tm, Tb = ry(rh) @ rz(yh) @ rx(o['nod']), ry(rm) @ rz(ym), ry(rb) @ rz(yb); hy = -.55 * math.sin(R(o['nod'])); M['head'].pose((hx, hy, hz), Th, sh * st[0]); M['mid'].pose((mx, 0, mz), Tm, sm * st[1]); M['base'].pose((bx, 0, bz), Tb, sb * st[2]); k = self.skin; k.pose(); co = k.now
    if kind == 'floor': low = -self.FOOT + max(0., o['lift']); co[:, 2] = np.maximum(co[:, 2], low + .03 * np.sin(co[:, 0] * 3)); k.pose(co)
    self.Th, self.Tm = Th, Tm; head = M['head']; melt_ = o['melt']; self.wet = np.zeros(len(co))
    if melt_:   # water runs down him: smooth and glassy, most of all where it comes from under the hat
        z = k.rest[:, 2]; f = Waves(91, .10, .3); self.wet = np.clip(melt_ * (.75 + .5 * f(k.rest * V(1, 1, .25))) * (.35 + .65 * ss(z, -4., 16.)), 0, 1)
    # ---- the face
    lx, lz = o['look']; fx, fz = .017 * lx, .014 * lz; self.face = o
    for s, e in self.eyes.items():
        at_, ax = k.frame(k.spot(EYE[0] * s + fx, EYE[1] + fz), .04); lid = o['lid'] if np.ndim(o['lid']) == 0 else o['lid'][(s + 1) // 2]; wide = 1 + .12 * max(0, -lid) - .16 * ss(lid, .55, .95); at_ = at_ + ax @ V(0, .22, 0) * float(ss(lid, .55, .95)); e.pose(at_, ax, (lx * .8, lz * .6), clamp(lid) * .93, o['low'], o['brow'] * s, wide); e.top.hide_render = lid <= .04 and abs(o['brow']) < 1; e.low.hide_render = o['low'] < .05 and lid < .3; shut = lid > .72; self.lash[s].show(shut)
        if shut: hap = 1. if o['low'] > .25 else -.8; self.lash[s].pose([at_ + ax @ V(x * .74, -.86 + .30 * x * x, hap * (.20 - .42 * x * x) - .05) for x in (-1, -.5, 0, .5, 1)]); self.lash[s].push()
    w, sm_, op = o['mouth']; op = 1.35 * math.tanh(op / 1.35); mx_, mz_ = fx * .7, fz * .6 + .22 * op; self.mouth.shape(w, sm_, op, mx_, mz_); self.mouth.o.hide_render = op < .06
    for i, b in enumerate(self.bits):
        u = (i - 2) / 2; top = sm_ * u * u - sm_ * .5; q = math.sqrt(max(0, 1 - abs(u) ** 2.4)); at_, ax = k.frame(k.spot(MOUTH_X + mx_ + u * w, MOUTH + mz_ + top - op * q - (.16 if op > .06 else 0) * q), .10); b.matrix_world = matrix(at_, ax @ ry(25 * i + 6 * op), 1. - .08 * abs(u))
    for i, (b, spot) in enumerate(self.buttons): at_, ax = k.frame(spot, .10); b.matrix_world = matrix(at_, ax @ ry(40 * i))
    # ---- the carrot: in his face, loose, or gone
    at_, ax = k.frame(k.spot(*NOSE), -.55); way = unit(ax @ V(.20, -1., .03)); no = o['nose']; self.nose_on = no != 'off'
    if no is None or isinstance(no, dict) and 'at' not in no:      # sits in the face; dict(up=, side=, out=, roll=) for a crooked one
        n_ = no or {}; way = unit(ax @ rz(n_.get('side', 0.)) @ rx(-n_.get('up', 0.)) @ V(.20, -1., .03)); at_ = at_ + way * n_.get('out', 0.); w_ = sim['nose'](t); self.carrot.pose([at_, at_ + way * 2.6 + w_ * .4, at_ + way * 5.2 + V(0, 0, -.12) + w_])
    elif isinstance(no, dict): way = unit(no['way']); self.carrot.pose([V(*no['at']) - way * 2.4, V(*no['at']), V(*no['at']) + way * 2.6])
    self.carrot.show(self.nose_on); self.hole.o.hide_render = not (no == 'off' or isinstance(no, dict) and ('at' in no or no.get('out', 0) > .6)); self.tip = self.carrot.c[-1] if hasattr(self.carrot, 'c') else at_
    # ---- the twigs
    self.hands = {}; self.shoulder = {}
    for s in SIDES:
        a = o['R'] if s > 0 else o['L']; root, n_ = k.place(self.sock[s], -1.3); out, _ = k.place(self.sock[s], .1); loose = sim['arm'][s](t) * a['loose']; T_ = Tm if not a['free'] else one; f = lambda v: T_ @ (v * V(s, 1, 1)); goal = (a['to'] if a['free'] else out[0] + f(a['to'])) + loose; el, end = knee(out[0], goal, UP, LOW, out[0] + f(a['pole']) * 5 + loose * .4); way = a['way']; way = None if way is None else unit(V(*way) * (1 if a['free'] else V(s, 1, 1)))
        self.arms[s].pose(root[0], out[0] + n_[0] * .5, el, end, way, a['spread'], a['curl']); self.shoulder[s] = out[0]; self.hands[s] = self.arms[s].palm
    # ---- the hat: on the rope it carries him, off the rope it falls over
    up = Th @ V(0, 0, 1); slide = o['slide']; brim = head(V(0, .10, HH + 2.80)) - up * slide + Th @ V(0, -.35, 0) * slide * .5 + V(0, 0, o['hatup']); wide = 1 + .035 * slide
    if rope: tip = GRIP.copy(); L = float(np.linalg.norm(tip - brim)); taut = clamp((L - 2.4) / 2.6, .15, 1.); d = unit(V(-.10 * math.sin(R(a1)) * 0, 0, 1) + (tip - brim) / L * .6); fold = clamp((6.0 - L) / 3.2 + o['fold'])
    else: w_ = sim['pom'](t); p_ = np.asarray(o['pom'], float); tip = brim + up * (4.55 + .12 * soft(w_[2] * 2, 1.)) + w_ * V(1.1, 1., .5) + p_; tip[2] = tip[2] if tip[2] < 26.3 else 26.3 + .9 * math.tanh((tip[2] - 26.3) / .9); L = float(np.linalg.norm(tip - brim)); taut = .12; d = unit((tip - brim) + w_ * .8); fold = o['fold']
    self.hat.pose(brim, Th @ ry(o.get('hattilt', 0.)), tip, d, taut, fold, sim['pom'](t) * .8 * (1. if not rope else .25) + V(*o.get('wind', (0, 0, 0))), wide, R(o.get('hatspin', 0.)))
    self.extras(row, t, o)
    out = dict(head=(hx, hz + .3, rh), carry=(self.hands[1] + 0)[[0, 2]], shoulder=self.shoulder[1][[0, 2]])
    if rope: out.update(grip=GRIP[[0, 2]], slack=.3)
    return out


MOUTH_X = 0.


def extras(self, row, t, o):
    """What he holds and what flies about."""
    for p in self.props_: p.hide_render = True
    if row == 'music': self.phones.pose(self.m['head'])
    b = o.get('ball'); puff = o.get('puff', ()); self.puff.pose(puff() if callable(puff) else puff)
    if b is not None and b[3] > .05: self.ball.hide_render = False; q = b[6] if len(b) > 6 else 0.; self.ball.matrix_world = matrix(b[:3], np.diag((1 - .16 * q, 1 + .10 * q, 1 + .06 * q)) @ ry(b[4]) @ rx(b[5]), b[3])
    f = o.get('flake')
    if f is not None and f[3] > .03: self.flake.pose(V(*f[:3]) * (1 - f[7]) + (self.tip + V(.1, -.3, .75)) * f[7], ry(f[4]) @ rz(f[5]) @ rx(f[6]), f[3])
    for d, q in zip(self.drops, o.get('drops', ())):
        if q is None or q[0] != 'on' and q[3] < -10.6: continue      # it has fallen out of the picture
        d.hide_render = False
        if q[0] == 'on': p, ax = self.skin.frame(self.skin.spot(q[1], q[2]), .05); d.matrix_world = matrix(p, ax, (q[3] * .8, q[3] * .55, q[3] * 1.25))
        else: d.matrix_world = matrix(q[1:4], one, (q[4] * .8, q[4] * .8, q[4] * 1.4))
    if row == 'eat':
        h = self.arms[1]; d = unit(V(*o['stick'])); p = h.palm; left = o['left']; tip = p + d * (1.0 + 4.2 * left); self.lstick.pose([p - d * .9, p + d * .3, p + d * 1.5 + d * (.9 if left < .2 else 0)], V(1, 0, 0)); self.lstick.o.hide_render = False
        if left > .12: self.lolly.pose([p + d * 1.0, (p + d * 1.0 + tip) / 2, tip], unit(np.cross(d, (0, -1, 0)))); self.lolly.o.hide_render = False
    if row == 'work':
        c, T_ = self.slab_at; self.slab.hide_render = False; self.slab.matrix_world = matrix(c, T_, (1.45, 1.3, 1.45))
        for i, l in enumerate(self.lines):
            q = o['write'][i]
            if q > .03: l.hide_render = False; l.matrix_world = matrix(c + T_ @ V(-2.55, -.50, 1.5 - 1.45 * i), T_, (2.55 * q * (1., .85, .6)[i], 1.4, 1.5))
        h = self.arms[1]; e = self.nib; d = unit(e - h.palm); self.icicle.pose([e - d * 3.3, e - d * 1.6, e]); self.icicle.o.hide_render = False
    # crumbs: each one is born somewhere, flies and falls
    T = self.table[row]['sim']['T']; P = np.zeros((110, 3)); r_ = np.zeros(110); P[:, 2] = 9
    for i, (t0, p, v, r, life, g) in enumerate(self.crumbs(row)[:110]):
        a = ((t - t0) % 1) * T
        if a < life: P[i] = p + v * a - V(0, 0, .5 * g * a * a); wx, wz, ww, wh = self.WINDOW[self.table[row]['kind']]; r_[i] = r * min(1, (life - a) / (.25 * life)) * clamp((wh / 2 - abs(P[i][2] - wz) - (1.8 if wz + wh / 2 > 30 else .5)) / 1.5) * clamp((ww / 2 - abs(P[i][0] - wx) - .5) / 1.5)
    self.air = P, r_


def world(self, a, s=1, yaw=11):
    """An arm said from the shoulder, as a place in the picture: to go from a rest to something that hangs still in the air."""
    if a['free']: return a
    row, t = self.row, self.t; m = self.table[row]['sim']['c'][1](t) if 'c' in self.table[row].get('sim', {}) else (0, HM); y = R(yaw); c = V(m[0] + 5.2 * s * math.cos(y), -1.5 + 5.2 * s * math.sin(y), m[1] + 1.6); T = rz(yaw); return {**a, 'to': c + T @ (a['to'] * V(s, 1, 1)), 'pole': a['pole'], 'free': True, 'way': None if a['way'] is None else tuple(V(*a['way']) * V(s, 1, 1))}


def crumbs(self, row):
    m = self.table[row]
    if 'crumb_list' not in m: m['crumb_list'] = [c for q in m.get('crumbs', ()) for c in self.burst(row, **q)]
    return m['crumb_list']
def burst(self, row, when, n=5, part='base', speed=6., up=0., size=(.17, .46), life=.7, g=70., side=None, front=.5, spreadt=.0, seed=0, where=None, push=(0, 0, 0)):
    """Crumbs that come off one of the balls. side: the angle in the picture where they leave, 0 = right, 90 = up, -90 = down."""
    r = rng(int(when * 1000) + 17 * seed + num(row) + n); out = []; k = dict(head=0, mid=1, base=2)[part]; rad = (RH, RM, RB)[k]; T = self.table[row]['sim']['T']; c = self.table[row]['sim']['c'][k]
    for _ in range(n):
        tb = (when + spreadt * r.random()) % 1; a = R((r.random() * 360) if side is None else side[0] + (side[1] - side[0]) * r.random()); d = V(math.cos(a), -front * r.random(), math.sin(a)); p = c(tb); v0 = (c(tb + .01) - c(tb - .01)) / (.02 * T); at_ = (V(p[0], 0, p[1]) + unit(d) * rad * .98) if where is None else V(*where) + r.normal(size=3) * .4
        out.append((tb, at_, V(v0[0], 0, v0[1]) * .5 + d * speed * (.5 + .8 * r.random()) + V(0, 0, up * (.5 + .8 * r.random())) + V(*push), size[0] + (size[1] - size[0]) * r.random() ** 2, life * (.7 + .5 * r.random()), g))
    return out


def push(self):
    k = self.skin; paint_(k.o, 'wet', self.wet); k.push(); [a.push() for a in self.arms.values()]; self.hat.push(); self.carrot.push()
    for t in (self.lolly, self.lstick, self.icicle):
        if not t.o.hide_render: t.push()
    p, n = k.place(self.gs, self.gl); r = self.gr * (1 - .7 * np.einsum('ij,ij->i', self.wet[self.gs[0]], self.gs[1]))
    if self.hat.st.o.hide_render is False: r = np.where(self.under, 0, r)
    w, smile, op, dx, dz, _ = self.mouth.now; clear = lambda at_: np.ones(len(at_))
    if op > .06:      # no snow lies on an open mouth
        def clear(at_): u = (at_[:, 0] - MOUTH_X - dx) / (w + .1); z = at_[:, 2] - MOUTH - dz - smile * u ** 2 + smile * .5; deep = op * np.sqrt(np.maximum(0, 1 - np.abs(np.clip(u, -1, 1)) ** 2.4)) + .1; return np.where((np.abs(u) < 1) & (z < .16) & (z > -deep - .05) & (at_[:, 1] < 0), 0., 1.)
    if not hasattr(self, 'grain_at'): self.grain_at, self.flake_at = (np.einsum('ijk,ij->ik', k.rest[i], b) for i, b in (self.gs, self.fs))
    r = r * clear(self.grain_at); self.grain.pose(p, r); self.grain.mark('wet', np.einsum('ij,ij->i', self.wet[self.gs[0]], self.gs[1])); p, n = k.place(self.fs, .05); f = n + self.fn; f /= np.linalg.norm(f, axis=1)[:, None]; glow = np.clip((f @ GLINT - .965) / .03, 0, 1); self.flakes.pose(p, self.fr * clear(self.flake_at) * np.where(glow > .02, .6 + .8 * glow, 0)); self.flakes.mark('glow', glow); p, r = self.air; self.crumb.pose((p[:, None] + self.clump * r[:, None, None]).reshape(-1, 3), (self.clump_r * r[:, None]).ravel())


GLINT = unit(V(-.35, -1., .45))
def paint_(o, name, value): o.data.attributes[name].data.foreach_set('value', np.asarray(value, 'f4'))


def moves(self):
    M = self.table
    def add(row, fn, **k): M[row] = {'fn': fn, 'kind': {**director.ROWS, **TABLE}[row][0], **k}
    breath = lambda t, k=2, lag=.0: .5 - .5 * math.cos(TAU * (k * t - lag))
    def exhale(t, t0, long, k, thick=.75, way=(1., -.35, -.05), n=6):
        """Snow breath: clouds that leave the mouth one after the other, open and thin out. Worked out when the head is in its place."""
        return lambda: clouds(t, t0, long, k, thick, way, n)
    def clouds(t, t0, long, k, thick, way, n):
        out = []
        for i in range(n):
            a = ((t - t0 - i * long * .07) % 1) / long
            if a < 1: p, _ = self.skin.place(self.skin.spot(MOUTH_X + .3, MOUTH - .3), .6); d = unit(self.Th @ V(.3, -1, 0) * V(1, .3, 1) + V(*way) * .6); s = i * 2.4; out.append((p[0] + d * (1. + 6.5 * k * a ** .6) + V(.5 * math.sin(s) * a, -.5, (.8 * math.cos(s) + .9) * a), (.5 + 2.3 * a) * k ** .5, thick * ease(a / .12) * (1 - a) ** 1.3, 40 * i + 60 * a))
        return out
    self.exhale = exhale

    # ---------------------------------------------------------------- on the rope
    def hang(t):
        look = curve([(.05, 8), (.12, 34), (.30, 32), (.37, -30), (.55, -28), (.63, 10), (.95, 8)], t); yaw = curve([(.05, 20), (.17, 38), (.31, 37), (.44, -26), (.56, -25), (.69, 22), (.95, 20)], t); b = breath(t, 2)
        inn = curve([(.58, 0), (.655, -.18), (.765, 1), (.79, 1), (.87, -.42), (.94, .10), (.985, 0)], t); arm_ = curve([(.60, 0), (.675, -.12), (.795, 1), (.815, 1), (.905, -.34), (.965, .06), (1., 0)], t); blow = pulse(t, .835, .045); pend = math.sin(TAU * (t - .07)) + math.sin(TAU * .07)     # in: he grows and the arms go up after it; out: he sinks, they fall past their place
        far = lambda q, s_: {**q, 'to': q['to'] + V(1.5 * pend * s_ + 1.7 * arm_, -.5 * arm_, .35 * b + 3.6 * arm_ + .35 * pend * s_)}
        return dict(swing=5.4 * sin(t, .0), lift=.36 * b + 1.7 * inn, look=(look, 4 * sin(t, .1) - 8 * pulse(t, .47, .05) + 16 * clamp(inn)), yaw=(yaw, 11 + .25 * (yaw - 20), 4 + 5 * sin(t, .18)), tilt=7 * sin(t, .33) + 3 * pulse(t, .2, .08), nod=-9 * inn + 5 * blow, st=(1., 1 + .022 * b + .055 * inn, 1 + .012 * b + .02 * inn), lid=max(blink(t, .335, .60, long=.022), .45 * blow), mouth=(lerp(1.75, .8, blow), lerp(1.05, .2, blow), .70 * blow + .22 * clamp(inn) * (t < .79)),
                    R=far(arms([(0, RESTR), (.25, arm(4.6, -1.6, -5.0, (1, .3, .2))), (.5, RESTR)], t), 1), L=far(arms([(.0, RESTL), (.45, arm(4.9, -1.2, -4.6, (1, .3, .3))), (.70, RESTL)], t), -1), puff=exhale(t, .81, .16, 1.15) if .80 < t < 1 else ())
    add('hang', hang, crumbs=[dict(when=.33, n=4, side=(-120, -60), speed=2, life=.7, size=(.16, .40)), dict(when=.86, n=6, part='mid', side=(-80, 10), speed=3, life=.6, size=(.16, .42))])
    def sway(t): q = 2 * t - 1; a = abs(q); return dict(seg=(7 * q, 17 * q, 27 * q), yaw=(20 - 12 * q, 11 - 8 * q, 4), tilt=-4 * q, lift=-.15 * a, look=(-24 * q, 4 * a), lid=-a * .8, mouth=(1.5 + .2 * a, 1.0, .95 * max(0, a - .25)), R=arm(4.2 + 2.6 * q, -1.4, -5.4 + 4.0 * a + 1.5 * max(0, q), (1, .3, .2), spread=1 + .3 * a), L=arm(4.6 - 2.6 * q, -1.2, -5.0 + 4.0 * a - 1.5 * min(0, q), (1, .3, .3), spread=1 + .3 * a))
    add('sway', sway)
    def climb(t):
        up_ = curve([(.0, 0.), (.12, -.7), (.42, 3.4), (.56, 3.5), (.80, .4), (.90, -.4)], t); w = 3 * sin(t, .1); hold = lambda s: arm(.75, -.2, 8.9 - up_ * 1.05, (1.3, -.1, -.25), way=(-.55, -.25, .85), curl=.55, loose=.15)
        reach = arm(3.0, -1.4, 6.9, (1.2, -.1, -.2), way=(.25, -.2, 1.), spread=1.35, loose=.5); k = [(.0, hold(1)), (.52, hold(1)), (.70, reach), (.88, hold(1))]; return dict(swing=w, lift=up_, yaw=(12, 8, 3), nod=-8 * curve([(.1, 1), (.5, -.3), (.8, 1)], t), look=(4, 26), lid=.45 * curve([(.15, 0), (.3, 1), (.5, 1), (.62, 0)], t), low=.5 * curve([(.15, 0), (.3, 1), (.5, 1), (.62, 0)], t), mouth=(1.3, .5, .25 + .25 * curve([(.2, 0), (.42, 1), (.7, 0)], t)), R=arms(k, t), L=arms(k, (t - .09) % 1), slide=.7 * clamp(up_ / 3.4))
    add('climb', climb, seconds=.55)
    def aim(t, **k): a = lerp(10, 110, t); d = V(math.sin(R(a)), -.10, -math.cos(R(a))); return dict(yaw=(34, 20, 6), tilt=lerp(4, -5, t), look=(26, lerp(-24, 26, t)), swing=-2, mouth=(1.5, .9, .35), lid=.12, R=arm(*(d * 8.6), (d[0] * .5 + .1, .5, d[2] * .5 - .5), way=d, spread=.55, loose=0.), **k)
    add('aim', aim)
    def greeting(t):
        w = math.sin(TAU * 2 * t); v = math.sin(TAU * (2 * t - .10)); return dict(swing=-3.2 * w - 2, lift=.25 * math.sin(TAU * (2 * t + .1)), yaw=(16 + 4 * w, 8, 3), tilt=-7 * w, look=(4, 6), low=.55, lid=.10 + .9 * blink(t, .55, long=.04), mouth=(1.95, 1.15, .75 + .2 * w), R=arm(4.6 + 3.0 * w, -1.8, 7.0 - .5 * w * w, (1.1, -.1, -.3), way=(.15 + .75 * v, -.15, 1.), spread=1.25, loose=.2), L=arm(4.6, -1.2, -4.6 + .6 * v, (1, .3, .4)))
    add('greeting', greeting, crumbs=[dict(when=.1, n=4, part='mid', side=(-40, 60), speed=5, life=.6), dict(when=.6, n=4, part='mid', side=(-40, 60), speed=5, life=.6)])
    def cheer(t):
        u = .5 - .5 * math.cos(TAU * 2 * t); v = .5 - .5 * math.cos(TAU * (2 * t - .12)); return dict(lift=-.5 + 2.3 * u, swing=5 * sin(t), yaw=(14 + 8 * sin(t, .1), 6, 3), tilt=7 * sin(t, .05), look=(6, 12), low=.6, lid=.06, mouth=(2.0, 1.2, .95 + .4 * v), R=arm(3.6 + .6 * v, -1.6, 4.4 + 4.0 * v, (1.2, -.1, -.1), spread=1.3, loose=.3), L=arm(3.4 + .6 * v, -1.4, 4.4 + 4.0 * v, (1.2, -.1, -.1), spread=1.3, loose=.3))
    add('cheer', cheer, crumbs=[dict(when=w, n=7, part=p, speed=8, up=6, life=.6, seed=i) for i, (w, p) in enumerate(((.22, 'base'), (.72, 'base'), (.24, 'mid'), (.74, 'mid')))])
    def worried(t):     # the sun: he goes soft and wet, a drop runs down him, he looks after it, then pulls himself together
        soft_ = curve([(.0, .15), (.50, 1.), (.68, 1.), (.80, -.35), (.90, .05)], t); sh = curve([(.70, 0), (.76, 1), (.84, 1), (.92, 0)], t); tr = sh * math.sin(TAU * 9 * t); z = path([(.06, 18.2), (.20, 15.4), (.34, 12.9), (.42, 10.2), (.54, 4.2), (.62, -5.2)], t); x = path([(.06, 3.1), (.20, 3.5), (.34, 2.3), (.42, 3.3), (.54, 4.0), (.62, 2.6)], t); fall = None if t < .06 else ('on', x, z, .52 + .12 * math.sin(20 * t)) if t < .62 else ('air', 2.8, -4., -6.2 - 60 * ((t - .62) * 3.17) ** 2, .55) if t < .74 else None
        z2 = path([(.30, 17.6), (.60, 11.5)], t); d2 = ('on', -2.9 - .8 * math.sin(9 * t), z2, .40 * ease((t - .28) / .05) * ease((.66 - t) / .05)) if .28 < t < .66 else None
        return dict(melt=clamp(.35 + .75 * soft_) * (1 - .8 * sh), lift=-.9 * soft_ + 1.3 * sh, st=(lerp(1, .90, clamp(soft_)), lerp(1, .85, clamp(soft_)), lerp(1, .80, clamp(soft_)) + .08 * sh), swing=1.6 * sin(t) + 1.2 * tr, yaw=(curve([(.04, 22), (.24, 24), (.42, 32), (.62, 30), (.78, 14)], t), 11 + 6 * tr, 4), nod=curve([(.05, 0), (.30, 8), (.50, 22), (.64, 24), (.76, -6), (.9, 0)], t), tilt=curve([(.1, 4), (.5, 9), (.76, 0)], t), look=(curve([(.05, 6), (.25, 20), (.5, 24), (.66, 16), (.8, 4)], t), curve([(.08, 24), (.25, 8), (.5, -30), (.66, -34), (.78, 6)], t)), brow=-16 * (1 - sh), lid=max(.22 * (1 - sh), .85 * sh, blink(t, .14, long=.022)), mouth=(lerp(1.35, 1.7, sh), lerp(-.85, .2, sh), .16 * (1 - sh)),
                    R=arms([(0, arm(4.2, -1.8, -5.4, (1, .3, -.2))), (.5, arm(3.4, -2.2, -6.6, (1, .3, -.3))), (.66, arm(3.4, -2.2, -6.6, (1, .3, -.3))), (.77, arm(-1.6, -4.4, -2.2, (1.1, -.6, -.5), curl=.4)), (.86, arm(-1.6, -4.4, -2.2, (1.1, -.6, -.5), curl=.4))], t), L=arms([(0, arm(4.2, -1.6, -5.4, (1, .3, -.2))), (.5, arm(3.2, -1.8, -6.6, (1, .3, -.3))), (.66, arm(3.2, -1.8, -6.6, (1, .3, -.3))), (.77, arm(-1.4, -4.6, -3.2, (1.1, -.6, -.5), curl=.4)), (.86, arm(-1.4, -4.6, -3.2, (1.1, -.6, -.5), curl=.4))], t), drops=(fall, d2), slide=.3 * clamp(soft_))
    add('worried', worried, crumbs=[dict(when=.76, n=10, part='base', speed=5, life=.6), dict(when=.80, n=6, part='mid', speed=6, life=.6)])
    def music(t):       # the balls swing against each other like a pile that dances, and he drums on his own belly
        hit = lambda s: abs(math.cos(TAU * (t + (0 if s > 0 else .25)))) ** .7; d = lambda s: arm(.2 + .9 * hit(s), -4.4, -5.2 + 5.0 * hit(s), (1.3, -.3, .3), way=(-.75, -.2, -.7 + 1.5 * hit(s)), spread=.7, curl=.1, loose=0.); return dict(swing=9 * sin(t), lift=.35 + .9 * math.cos(TAU * (2 * t)) * -.5, yaw=(16 + 12 * sin(t, .3), 8 - 10 * sin(t, .1), 4 + 12 * sin(t)), tilt=13 * sin(t, .28), nod=7 * math.cos(TAU * 2 * t), look=(8, 4), lid=curve([(.0, 1), (.30, 1), (.38, .1), (.70, .1), (.80, 1)], t), low=.5, mouth=(1.9, 1.1, .35 + .45 * breath(t, 2, .15)), R=d(1), L=d(-1))
    add('music', music, crumbs=[dict(when=w, n=4, part='mid', where=(x, -6.6, 4.6), speed=6, up=5, life=.35, size=(.1, .26), seed=i) for i, (w, x) in enumerate(((.25, 2.2), (.75, 2.2), (.0, -2.0), (.5, -2.0)))])
    def work(t):        # he carves what there is to write into a slab of ice with an icicle
        i = min(2, int(t / .28)); p = clamp((t / .28 - i) / .80) if t < .84 else 1.; blow = curve([(.80, 0), (.87, 1), (.94, 1), (.99, 0)], t); line = lambda j: 1. if j < i or t >= .84 else p if j == i else 0.; fade = 1. if t < .93 else 0.
        c = V(3.4, -8.2, 6.0 + .15 * math.sin(TAU * 2 * t)); T_ = ry(-7) @ rx(-14) @ rz(-10); self.slab_at = c, T_; tip = c + T_ @ V(-2.55 + 5.1 * p * (1., .85, .6)[i], -.6, 1.5 - 1.45 * i + .16 * math.sin(TAU * 26 * t) * (t < .84)); lift_ = .9 * curve([(.0, 1), (.03, 0), (.225, 0), (.255, 1), (.285, 1), (.31, 0), (.505, 0), (.535, 1), (.565, 1), (.59, 0), (.785, 0), (.83, 1.6), (.96, 1.6)], t); self.nib = tip + T_ @ V(.4 * lift_, -.9 * lift_, .5 * lift_)
        hand = self.nib + V(2.2, -1.2, 2.2); puffed = curve([(.80, 0), (.852, 1), (.90, -.5), (.96, 0)], t); lean_ = curve([(.0, -1.), (.225, 1.), (.285, -1.), (.485, .7), (.565, -1.), (.735, .3), (.82, 0.), (.96, -.6)], t); up2 = max(pulse(t, q, .022) for q in (.255, .535)); rub = math.sin(TAU * 13 * t) * (t < .79)
        return dict(swing=3.4 * lean_ - 2.5 * puffed, lift=.42 * breath(t, 3) + .55 * up2 + 1.0 * puffed, yaw=(26 + 11 * lean_, 14 + 7 * lean_, 4 + 3 * lean_), nod=lerp(16, 20, blow) - 6 * up2 - 9 * clamp(puffed) + 1.3 * rub, st=(1, 1 + .03 * puffed, 1), tilt=5 - 6 * lean_ + 1.2 * rub, look=(lerp(14, 30, p), -26), lid=max(.22, blink(t, .27, .55, long=.03)), mouth=(lerp(1.3, .7, blow), lerp(.7, .1, blow), .55 * blow), write=[line(j) * fade for j in range(3)], R=arm(*hand, (.9, -.2, .3), way=(-.62, .30, -.62), curl=.8, spread=.7, loose=0., free=True), L=arm(*(c + V(-4.7, .3, -.9)), (-.4, -.5, -1.), way=(1., -.1, .15), curl=.3, loose=0., free=True), puff=exhale(t, .85, .16, .8, .6, (.6, -.8, -.9)) if t > .84 else ())
    add('work', work, crumbs=[dict(when=w, n=5, where=(3.4 + (w * 8) % 2, -9.2, 6.8 - 1.4 * i), part='mid', speed=2.5, up=2, life=.5, size=(.09, .2), seed=i) for i, w in enumerate((.08, .18, .36, .46, .64, .74))] + [dict(when=.89, n=10, where=(5., -8., 6.), part='mid', speed=5, push=(7, 0, 0), up=3, life=.5, size=(.09, .24))])
    def eat(t):         # an ice lolly: three bites, a shiver from the cold, a happy sigh
        bites = (.16, .38, .60); near = max(pulse(t, b, .045) for b in bites); left = 1. if t < .16 else .70 if t < .38 else .38 if t < .60 else .0 if t < .90 else ease((t - .90) / .08); cold = curve([(.66, 0), (.70, 1), (.80, 1), (.86, 0)], t); sh = cold * math.sin(TAU * 10 * t); chew = curve([(.18, 0), (.22, 1), (.30, 1), (.34, 0), (.40, 0), (.44, 1), (.52, 1), (.56, 0), (.62, 0), (.65, 1), (.68, 0)], t) * abs(math.sin(TAU * 7 * t)); away = curve([(.72, 0), (.86, 1), (.92, 1), (.99, 0)], t)
        d = unit(V(-.62 * (1 - away), .10, .80)); tip = V(2.5, -6.7, 14.1); at_ = tip - d * (1.0 + 4.2 * max(.12, left if t < .90 else 1.)); w_ = V(-.25, -.15, 1.); grab_ = dict(way=tuple(w_), curl=.7, spread=.7, loose=0., free=True); goal = lambda p: arm(*(p - unit(w_)), (1., -.1, -.8), **grab_); r_ = between(between(goal(V(9.2, -5.6, 8.4)), goal(at_), near), goal(V(10.2, -3.0, 3.6)), away)
        return dict(swing=1.6 * sin(t) + 1.8 * sh, lift=.15 * breath(t, 3) + .55 * cold, yaw=(20 + 6 * near + 5 * sh, 11 + 5 * sh, 4 - 6 * sh), nod=4 + 9 * near - 6 * cold, tilt=5 * sin(t, .2) + 4 * chew, look=(16, lerp(-20, -6, near) + 22 * away * 0), low=max(.5 * chew, .8 * cold), lid=max(.95 * cold, .4 * near, .25 * chew, blink(t, .28, .5, long=.02)), mouth=(lerp(1.6, 1.25, near) + .2 * cold, lerp(.9, .3, near) - .7 * cold, 1.35 * near * (near > .25) + .30 * chew + .12 * cold), R=r_, L=arms([(.0, RESTL), (.62, RESTL), (.70, arm(-1.0, -4.4, -1.6, (1.1, -.5, -.4), curl=.4)), (.80, arm(-1.0, -4.4, -1.6, (1.1, -.5, -.4), curl=.4)), (.92, RESTL)], t), stick=tuple(d), left=left)
    add('eat', eat, crumbs=[dict(when=.72, n=10, part='mid', speed=6, up=3, life=.6), dict(when=.74, n=8, part='base', speed=5, life=.6)])
    def nap(t):         # the hat has slid over his eyes; he sags with every breath and breathes out snow
        b = curve([(.02, 0.), (.40, 1.), (.50, .96), (.86, -.04), (.94, 0.)], t); jerk = pulse(t, .95, .035); return dict(swing=3.4 * sin(t, .1), lift=-1.0 + 1.65 * b - .25 * jerk, st=(1. + .015 * b, 1 + .10 * b, 1 + .05 * b), yaw=(14 + 4 * sin(t, .3), 8, 3), nod=17 - 11 * b + 5 * jerk, tilt=13 - 6 * b, look=(0, -10), lid=1., low=.3, slide=2.72 - .40 * b, mouth=(lerp(1.0, .55, b), .35, .24 + .55 * clamp(1 - b) * (.4 < t < .95) + .2 * b), R=arm(2.6 + .5 * b, -1.5, -6.7 + 1.5 * b, (1, .3, .0)), L=arm(2.8 + .5 * b, -1.2, -6.5 + 1.4 * b, (1, .3, .1)), puff=exhale(t, .52, .42, 1.1, .8, (.8, -.4, -.35)) if .52 < t < .97 else ())
    add('nap', nap)

    # ---------------------------------------------------------------- in the air
    def drag(t):
        w = sin(t); v = sin(t, .12); return dict(lift=.35 * sin(t, .1, 2), sq=1.05 + .03 * sin(t, .1, 2), swing=6 * w, yaw=(16 + 8 * v, 8, 4 + 12 * v), look=(16 * v, -16), lid=-.5, mouth=(1.5, .8, .5 + .2 * sin(t, .1, 2)), R=arm(4.6, -1.4, 4.6 + 2.2 * sin(t, .1, 2), (1.1, 0, -.2), spread=1.25, loose=.5), L=arm(4.6, -1.4, 4.6 - 2.2 * sin(t, .1, 2), (1.1, 0, -.2), spread=1.25, loose=.5), roll=(0, 0, -8 * v))
    add('drag', drag, crumbs=[dict(when=w, n=5, part='base', side=(-140, -40), speed=4, life=.6) for w in (.2, .7)])
    def air(t, **k):
        a = TAU * 2 * t; return dict({**dict(lift=.3 * math.sin(a), sq=1.09 + .02 * math.sin(a), swing=5 * sin(t), yaw=(18 + 8 * sin(t, .1), 8, 8 * sin(t, .2)), look=(8, -30), lid=-1., mouth=(.95, -.2, 1.35 + .2 * math.sin(a)), R=arm(5.6, -1.2, 5.6 + 2.0 * math.sin(a), (1., 0, .1), spread=1.35, loose=0.), L=arm(5.6, -1.2, 5.6 + 2.0 * math.sin(a + 2.2), (1., 0, .1), spread=1.35, loose=0.), hatup=.9 + .25 * math.sin(a + 1), pom=(0, 0, 1.6)), **k})
    up_crumbs = [dict(when=i / 6, n=4, part=('base', 'mid', 'head')[i % 3], side=(20, 160), speed=3, up=22, g=-10, life=.40, seed=i) for i in range(6)]
    add('air', air, crumbs=up_crumbs)

    # ---------------------------------------------------------------- on the floor
    FR = arm(4.4, -1.6, -3.6, (.8, .4, -.8)); FL = arm(4.6, -1.2, -3.2, (.8, .4, -.7))
    def idle(t):
        look = curve([(.05, 8), (.12, 32), (.32, 30), (.39, -28), (.58, -26), (.66, 10), (.95, 8)], t); yaw = curve([(.05, 20), (.17, 38), (.33, 36), (.46, -24), (.59, -23), (.72, 22), (.95, 20)], t); b = breath(t, 2); pat = curve([(.68, 0), (.78, 1), (.90, 1), (.99, 0)], t)
        return dict(sq=1 + .018 * b - .02 * pulse(t, .36, .05), swing=3.2 * sin(t, .05), yaw=(yaw, 11 + .3 * (yaw - 20), 4), tilt=4 * sin(t, .3), look=(look, 4 * sin(t, .1) - 20 * pat), nod=9 * pat, lid=max(blink(t, .35, .62, long=.025), .15 * pat), low=.4 * pat, mouth=(1.75, 1.05, .3 * pat), R=between(FR, arm(.2, -4.6, -2.8 + 1.0 * abs(math.sin(TAU * 6 * t)), (1.2, -.3, -.2), way=(-.8, -.2, -.3), loose=0.), pat), L=arms([(0, FL), (.45, arm(5.0, -1.4, -2.4, (.8, .4, -.6))), (.8, FL)], t))
    add('idle', idle, crumbs=[dict(when=w, n=3, part='mid', where=(3.0, -5.2, 7.4), speed=3, up=2, life=.5, size=(.1, .24), seed=i) for i, w in enumerate((.80, .88))])
    def walk(t, **k):       # one hop a round: lands far in front, squashes, rolls over the spot and pushes off
        c = .36; on = t < c; s = t / c; bx = lerp(4.3, -4.3, s) if on else lerp(-4.3, 4.3, ease((t - c) / (1 - c))); f = (t - c) / (1 - c); hop = 0. if on else 3.1 * 4 * f * (1 - f); sq = path([(.0, 1.02), (.10, .72), (.17, .74), (.33, 1.12), (.44, 1.10), (.62, .98), (.90, 1.07), (1., 1.02)], t); lean_ = 4 - math.degrees(math.asin(clamp(bx / 17., -.5, .5))) * .75; u = math.sin(TAU * (t - .12))
        return dict({**dict(lift=hop, sq=sq, bx=bx, swing=lean_, yaw=(46, 34, 26), look=(18, 2), lid=max(0., .5 * pulse(t, .10, .06)), low=.4, mouth=(1.7, 1.05, .35 + .5 * clamp(hop / 4)), R=arm(4.4, -2.2, -1.8 - 4.6 * u, (.9, .2, -.4), spread=1.15, loose=.35), L=arm(4.4, .4, -1.8 - 4.6 * u, (.9, .3, -.4), spread=1.15, loose=.35), nod=-4 + 10 * pulse(t, .12, .08)), **k})
    add('walk', walk, seconds=.55, stiff=2.4, crumbs=[dict(when=.02, n=9, part='base', side=(-60, 10), speed=9, up=9, g=60, life=.22), dict(when=.02, n=9, part='base', side=(170, 240), speed=9, up=9, g=60, life=.22, seed=1)])
    STAND = [f(0.) for f in self.prep('idle')['s']] + [idle(0.)['tilt']]
    def land(t):
        sq = path([(0, .93), (.13, .66), (.22, .62), (.40, .86), (.55, 1.12), (.72, .95), (.87, 1.025), (1., 1.0)], t); l2 = path([(0, 1.06), (.17, .68), (.27, .60), (.47, .87), (.62, 1.13), (.78, .95), (.91, 1.02), (1., 1.)], t); k = 1 - ease((t - .25) / .5); air_ = 1 - ease(t / .10); hit = ease((t - .04) / .12)
        fl = lambda F, s_: arms([(0, arm(5.6, -1.2, 5.8, (1, 0, .1), spread=1.35, loose=0)), (.10, arm(6.4, -1.4, 5.2, (1, 0, .0), spread=1.35, loose=0)), (.34, arm(6.8, -1.6, -2.4, (.9, .2, .3), spread=1.4, loose=0)), (.56, arm(6.2, -1.6, .6, (1, .2, -.3), spread=1.25, loose=0)), (.80, arm(4.7, -1.5, -4.2, (.8, .4, -.6), loose=0)), (1., F)], t, False)
        e_ = ease((t - .55) / .45); return dict(sq=sq, swing=0, tilt=STAND[3] * e_, seg=(STAND[0] * e_, 2.2 * math.sin(9 * t) * k + STAND[1] * e_, 5 * math.sin(9 * t - .5) * k + STAND[2] * e_), nod=path([(0, -6), (.10, 0), (.26, 20), (.50, -7), (.72, 4), (1., 0)], t), lid=lerp(.98 * hit * k, -1., air_), low=.4 * hit * k, brow=9, mouth=(lerp(1.75, .95, air_), lerp(lerp(1.05, .1, k * hit), -.2, air_), max(1.3 * air_, .45 * hit * k)), R=fl(FR, 1), L=fl(FL, -1), slide=path([(0, 0), (.12, .2), (.28, 1.5), (.55, .3), (1, 0)], t), hatup=path([(0, .9), (.12, .5), (.20, 0)], t), pom=(1.6 * math.sin(9 * t) * k, 0, path([(0, 1.6), (.14, .8), (.30, -2.2), (.50, .9), (.70, -.4), (1, 0)], t)), fold=.6 * hit * k, st=(1 - .10 * (1 - min(1., l2)), 1, 1))
    add('land', land, once=True, crumbs=[dict(when=.05, n=18, part='base', side=(-30, 25), speed=16, up=12, g=70, life=.42, size=(.18, .52)), dict(when=.05, n=18, part='base', side=(155, 210), speed=16, up=12, g=70, life=.42, seed=1, size=(.18, .52)), dict(when=.10, n=10, part='mid', speed=10, up=8, life=.40, size=(.16, .44))])
    def pcheer(t): f = clamp((t - .30) / .55); hop = 2.5 * 4 * f * (1 - f) if .30 < t < .85 else 0.; sq = path([(.0, .80), (.10, .74), (.28, 1.14), (.45, 1.04), (.80, 1.08), (.90, .78), (1., .80)], t); u = clamp(hop / 2.5); return dict(lift=hop, sq=sq, swing=3 * sin(t), yaw=(16, 8, 4), look=(8, 14), low=.6, lid=.05, mouth=(2.0, 1.2, .7 + .7 * u), R=arm(3.8 + .5 * u, -1.6, 3.6 + 4.4 * u, (1.2, -.1, -.1), spread=1.3, loose=.35), L=arm(3.6 + .5 * u, -1.4, 3.6 + 4.4 * u, (1.2, -.1, -.1), spread=1.3, loose=.35), nod=-6 * u)
    add('pose-cheer', pcheer, crumbs=[dict(when=.86, n=9, part='base', side=(-30, 20), speed=9, up=8, life=.35), dict(when=.86, n=9, part='base', side=(160, 210), speed=9, up=8, life=.35, seed=1)])
    q_ = lambda t, **k: dict(dict(sq=1 + .02 * breath(t, 1), R=FR, L=FL), **k)
    # there and back: w(1) is the slow lean, w(2) and w(3) make head, arms and pompom arrive at other moments than the body. pack.py plays them forwards and backwards.
    def there(name, fn):
        def go(t): w = lambda k: math.cos(math.pi * k * t); return fn(w(1), w(2), w(3), ease((t - .80) / .20))
        add(name, go, once=True)
    there('pose-offer', lambda a, b, c, shut: q_(0, sq=1.02 + .028 * b, seg=(4 + 1.2 * a, 5.5 + 2.6 * a - .8 * b, 7 + 3.6 * a + 1.3 * c), yaw=(36 + 9 * a, 22 + 3 * a, 10), look=(22 + 8 * a, -8 - 10 * b), nod=2 - 5 * b, low=.4, lid=shut, mouth=(1.8, 1.1, .32 + .14 * a), tilt=-4 + 6 * a + 1.5 * c, pom=(-.9 * c, 0, .4 * b), R=arm(8.0, -2.6, -.3 + .45 * a - .25 * b, (.6, .3, -.9), way=(1., -.1, .18 + .10 * a), spread=1.2 + .15 * b, curl=-.12, loose=0.), L=arm(5.0 + .5 * b, -1.4, -2.6 + 1.3 * a - .5 * c, (.8, .4, -.6), spread=1.15, loose=0.)))
    there('pose-reach', lambda a, b, c, shut: q_(0, sq=1.06 + .045 * a, seg=(3 + 1.0 * a, 4.5 + 2.4 * a, 6 + 3.4 * a + 1.4 * c), tilt=3 * a - 3 * c, yaw=(31 + 5 * b, 16, 6), nod=-14 - 4 * a, look=(18, 28 + 6 * a), lid=max(-.3, shut), mouth=(1.4, .8, .5 + .2 * a), pom=(-.8 * c, 0, .5 * a), R=arm(3.5 + .35 * c, -1.6, 7.8 + .7 * a, (1.2, 0, .1), way=(.15 + .22 * c, 0, 1), spread=1.25 + .35 * b, loose=0.), L=arm(5.1 + .4 * a, -1., -2.0 + 1.4 * a - .6 * c, (.8, .4, -.5), spread=1.25, loose=0.)))
    there('pose-punch', lambda a, b, c, shut: q_(0, sq=.96 + .035 * a, seg=(7 + 1.6 * a, 11 + 2.6 * a, 13 + 3.2 * a + 1.2 * c), bx=-1., yaw=(40 + 4 * b, 34, 14), look=(24, 2 * a), brow=14, lid=.24, mouth=(1.5, .2, .5 + .12 * b), pom=(-.9 * c, 0, .3 * b), R=arm(8.4 + .4 * a, -1.8, .8 + .5 * a - .3 * c, (.6, .2, -.6), way=(1, 0, 0), curl=.95, spread=.8, loose=0.), L=arm(3.0 + .3 * b, 2.0, -2.4 + 1.2 * a - .5 * c, (1., .8, -.2), curl=.9, loose=0.)))
    there('pose-wind', lambda a, b, c, shut: q_(0, sq=.94 + .035 * b, seg=(-6 - 1.6 * a, -9 - 2.8 * a, -11 - 3.6 * a - 1.2 * c), bx=.8, yaw=(26 + 4 * b, -8 - 4 * a, 0), look=(24, 4), brow=12, lid=max(.2, .9 * shut), mouth=(.9, -.1, .3 + .12 * a), tilt=2 * c, pom=(.9 * c, 0, .3 * b), R=arm(3.2 + .7 * a, 1.2, 4.8 + .8 * b, (1.3, .6, .2), way=(-.4 - .15 * a, .1, .9), curl=.9, spread=.8, loose=0.), L=arm(6.2, -2.6, .6 + 1.1 * a - .4 * c, (.7, -.1, -.7), spread=1.2, loose=0.)))
    there('pose-crouch', lambda a, b, c, shut: q_(0, sq=.77 + .022 * b, seg=(1.5 * a, 3 * a, 4.5 * a + 1.2 * c), yaw=(22 + 15 * a, 12 + 5 * a, 4), nod=-8 + 3 * b, look=(26 * a, 16), lid=shut, mouth=(1.6, 1., .15), tilt=4 * a, pom=(-.8 * c, 0, .3 * b), R=arm(5.0, -1.8, -2.0 + .9 * a - .3 * c, (.9, .3, -.5), spread=1.15, loose=0.), L=arm(5.0, -1.4, -2.0 - .9 * a + .3 * c, (.9, .3, -.5), spread=1.15, loose=0.), fold=.25))
    there('pose-sneak', lambda a, b, c, shut: q_(0, sq=.86 + .05 * b, seg=(4 + 2.2 * a, 7 + 4.2 * a, 9 + 5.2 * a + 1.5 * c), bx=-.4 * a, yaw=(42 + 10 * b, 30, 16), nod=6 - 3 * b, look=(24 + 6 * b, -4), lid=.30, brow=6, mouth=(1.1, .9, 0.), pom=(-1. * c, 0, .3 * b), R=arm(3.6 + 1.5 * a, -3.4, .3 + .6 * b, (1., .2, -.9), way=(.4, -.2, -.8), curl=.5, loose=0.), L=arm(3.6 - 1.5 * a, -3.2, .3 - .6 * b, (1., .2, -.9), way=(.4, -.2, -.8), curl=.5, loose=0.)))
    self.own()
    # ---------------------------------------------------------------- without the carrot, for the trick in which he loses it
    def lost(t): p = .5 + .5 * math.sin(TAU * 2 * t); feel = lambda s: arm(.2 - 2.3 * (p if s > 0 else 1 - p), -5.4, 4.7 + .6 * (p if s > 0 else 1 - p), (1.2, -.3, -.2), way=(-.75, .3, .4), spread=1.1, curl=.2, loose=0.); return dict(nose='off', swing=2.5 * sin(t), lift=.2 * math.sin(TAU * 2 * t), yaw=(14 + 16 * sin(t), 8, 3), tilt=6 * sin(t, .1), look=(22 * sin(t, -.06), -14), lid=-.8, brow=-12, mouth=(.95, -.45, .85 + .2 * p), R=feel(1), L=feel(-1))
    add('bare-hang', lost); add('bare-aim', lambda t: aim(t, nose='off')); add('bare-air', lambda t: air(t, nose='off'), crumbs=up_crumbs); add('bare-walk', lambda t: walk(t, nose='off', brow=-8, mouth=(1.1, -.2, .7)), seconds=.55, stiff=2.4)
    add('bare-idle', lambda t: q_(t, nose='off', swing=3 * sin(t), yaw=(14 + 26 * sin(t), 8 + 8 * sin(t, .1), 4), nod=8, look=(26 * sin(t, -.06), -18), brow=-12, lid=0, mouth=(1.1, -.5, .45), R=arm(5.6, -2.4, -1.4 + .6 * sin(t, 0, 2), (.8, .2, -.8), way=(1, -.3, .4), spread=1.3, loose=0.), L=arm(5.6, -2.0, -1.4 - .6 * sin(t, 0, 2), (.8, .2, -.8), way=(1, -.3, .4), spread=1.3, loose=0.)))


from acts import own
