"""What lies on the sheet after the cloth has been worked out: the long soft folds of a heavy old sheet that hangs from one
point, the small gathers round that point, and the hood she pulls over her eyes. Only needs numpy."""
import math, numpy as np
from cloth import M, N, TAU, TH, ZROW, REST, ACROSS, HANDS, ss
R = math.radians; Z = ZROW[:, None]; T = TH[None]
FACE = (REST[..., 1] < 0) * np.exp(-(np.hypot(REST[..., 0] / 4.5, (REST[..., 2] - 1.9) / 3.5)) ** 4)      # there she stays smooth enough to look at you
SEWN = sum(np.exp(-(np.hypot(REST[..., 0] - x_, REST[..., 2] - z_) / 1.9) ** 4) for x_, z_ in ((3.0, -4.3), (-3.3, -5.0))) * (REST[..., 1] < 0)      # a sewn-on patch stiffens the sheet
MIT = np.zeros((M, N))
for _h in HANDS.values(): MIT[_h.i, _h.j] = np.maximum(MIT[_h.i, _h.j], _h.w)


def normals(x):
    d = np.empty_like(x); d[1:-1] = x[2:] - x[:-2]; d[0] = x[1] - x[0]; d[-1] = x[-1] - x[-2]; a = np.roll(x, -1, 1) - np.roll(x, 1, 1); n = np.cross(d, a); n /= np.linalg.norm(n, axis=2)[..., None] + 1e-9; return n


def outward(x, turn): n = normals(x); return n * (1 if n[30, 0] @ (turn @ np.array((0, -1., 0))) > 0 else -1)


def heights(t):
    """How far every point of the sheet stands out, at the time t of a loop: the folds wander a little, they are never still."""
    w = .42 * np.sin(2 * T + .7 + .26 * Z) + .30 * np.sin(3 * T - .37 * Z + 2.) + .16 * np.sin(5 * T + .5 * Z)
    a = 9 * T + 2.7 * w + .38 * math.sin(TAU * t) * np.sin(2 * T + .2 * Z) ; long = (.5 + .5 * np.cos(a)) ** 1.7; begin = 4.3 + 1.7 * np.sin(4 * T + 1.) + 1.1 * np.sin(7 * T + .3); grow = ss(-Z, -begin, -begin + 5.5); each = .62 + .38 * np.sin(4 * T + 2.4 + .1 * Z)
    b = 19 * T + 3.4 * np.sin(3 * T + .31 * Z) + .5 * math.sin(TAU * t + 1.) * np.sin(T); fine = (.5 + .5 * np.cos(b)) ** 1.4 * ss(-Z, -2.5, 4.5)
    c = 13 * T + 1.3 * np.sin(2 * T + 1.2) + .5 * np.sin(5 * T); gather = (.5 + .5 * np.cos(c)) ** 1.5 * np.exp(-((Z - 7.15) / 1.35) ** 2)
    # a few slack curves between the folds, where the cloth hangs from one shoulder to the other
    sag = (.5 + .5 * np.cos(2.0 * Z + 2.2 * np.cos(T) + .8 * np.sin(2 * T))) ** 2.2 * ss(np.cos(T), -.2, .5) * np.exp(-((Z + 1.6) / 1.9) ** 2)
    return (.50 * long * grow * each + .13 * fine) * (1 - .80 * FACE) + .20 * gather * (1 - .4 * FACE) + .13 * sag * (1 - .75 * FACE)
def drape(x, turn, t, amount=1.):
    """The same folds, as deep as there is cloth for them: where the sheet is already pushed together they would only cut into each other."""
    n = outward(x, turn); loose = np.linalg.norm(np.roll(x, -2, 1) - np.roll(x, 2, 1), axis=2) / (ACROSS + np.roll(ACROSS, 1, 1) + np.roll(ACROSS, -1, 1) + np.roll(ACROSS, 2, 1)); k = ss(loose, .38, .80); k = (np.roll(k, 1, 1) + 2 * k + np.roll(k, -1, 1)) / 4
    return x + n * (heights(t) * k * (1 - .75 * MIT) * (1 - .6 * SEWN) * amount)[..., None]


def smooth_face(x, k=2):
    """The sheet without its small folds, for what is drawn on it: eyes and mouth stay whole when the cloth crumples."""
    for _ in range(k):
        x = (x + np.roll(x, 1, 1) + np.roll(x, -1, 1) + np.roll(x, 2, 1) + np.roll(x, -2, 1)) / 5; y = x.copy(); y[2:-2] = (x[:-4] + x[1:-3] + x[2:-2] + x[3:-1] + x[4:]) / 5; x = y
    return x


def hollows(x, nn): d = ((smooth_face(x, 3) - x) * nn).sum(2); return ss(d, .015, .30)      # how deep a point lies between its neighbours: less light gets there


def lip(hands, turn, at, k=1.):
    """The edge of the hood in her own coordinates: k = 1 all the way down over the eyes, lowest in the middle;
    k = 0 she peeks out, and the edge rises towards the middle as brows do when somebody is worried. Gives z for x."""
    (xl, _, zl), (xr, _, zr) = ((np.asarray(hands[s]) - at) @ turn for s in (-1, 1)); half = (abs(xl) + abs(xr)) / 2
    def edge(q): u = np.clip(q / half, -1.7, 1.7); mid = lerp(zl, zr, (np.clip(u, -1, 1) + 1) / 2) - lerp(1.70, 1.10, k); return mid - lerp(-.95, .95, k) * (1 - np.minimum(1, u ** 2)) + 1.6 * np.maximum(0, np.abs(u) - 1) + .10 * np.cos(5.2 * q)
    return edge, (xl, zl), (xr, zr)
def lerp(a, b, k): return a + (b - a) * k


def hood(x, turn, at, hands, k=1.):
    """She pulls the sheet over her eyes: from the crown down to the edge it lies before the face as a second layer, held by both
    hands, with folds that run to the hands; behind the edge it goes back to the face."""
    q = (x - at) @ turn; out = q.copy(); edge, hl, hr = lip(hands, turn, at, k); r = np.arange(M); TOP, LIP = 8.0, .80
    for i in range(N):
        c = math.cos(TH[i]); side = float(ss(c, .22, .60))
        if side <= 0: continue
        z, y, h = q[:, i, 2], q[:, i, 1], q[:, i, 0]; mono = np.minimum.accumulate(z); r0 = np.interp(-TOP, -mono, r); x0 = float(np.interp(-3., -mono, h)); e = float(edge(x0)); r1 = np.interp(-(e - 1.0), -mono, r); j = np.where((r > r0) & (r < r1))[0]
        if len(j) < 4: continue
        s = (r[j] - r0) / (r1 - r0); u = np.clip(s / LIP, 0, 1); v = np.clip((s - LIP) / (1 - LIP), 0, 1); zz = np.where(s < LIP, lerp(TOP, e, u), lerp(e, e - 1.0, v) + .42 * np.sin(math.pi * v)); xx = np.interp(-zz, -mono, h)
        pull = 0.
        for (hx, hz), sg in ((hl, -1), (hr, 1)): a = np.arctan2(zz - hz, (xx - hx) * -sg); d = np.hypot(zz - hz, xx - hx); pull = pull + .20 * np.cos(6.5 * a + .6) * np.exp(-((d - 1.6) / 2.4) ** 2)
        off = np.where(s < LIP, .10 + .95 * ss(u, 0, .75) + pull * ss(u, .1, .6), (.10 + .95 + pull) * (1 - v) ** 1.5 - .25 * np.sin(math.pi * v)); yy = np.interp(-zz, -mono, y) - off
        new = np.stack([xx, yy, zz], 1); out[j, i] = lerp(q[j, i], new, side)
    return out @ turn.T + at, edge


def clear(x, turn, at, big, mouth, dx=0., dz=0.):
    """An open mouth stays free: when raised arms throw the front of the sheet up over it, that fold slides down to the lower lip."""
    w, smile, op = mouth
    if op < .35: return x
    q = (x - at) @ turn / big; lim = .05 + dz - .30 - .5 * abs(smile) - .74 * op; side = np.exp(-((q[..., 0] - dx) / (1.9 * w + 1.4)) ** 4) * (q[..., 1] < -2.) * ss(REST[..., 2], -1.2, -2.4) * ss(op, .35, .8); over = q[..., 2] - lim; q[..., 2] -= side * np.where(over > -1., (over + 1.) - np.log1p(np.maximum(0., over + 1.)) * .5, 0.); return at + (q * big) @ turn.T
