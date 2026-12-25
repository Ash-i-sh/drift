"""Wisp's sheet as real cloth: one grid of threads, 76 rows from the tip to the hem and 144 columns round her, worked out
in small steps (position based dynamics). Inside it are only a soft head and two arms, which push the sheet from within.
Gravity is low and the air is thick, so she floats: the hem lags behind, overshoots and settles. Only needs numpy.

Units: body units and seconds. x right, y away from the camera, z up. Column 0 is the middle of the front."""
import json, math, os, subprocess
import numpy as np
M, N = 76, 144
F = np.float32
TAU = 2 * math.pi
MIDDLE, WIDE, DEEP, HIGH, LOW = -.6, 7.15, 4.5, 7.75, 9.     # the soft head inside: an egg round (0, 0, MIDDLE)
FLOOR = -8.5
# Half width and height of the sheet from the tip to the hem.
PROFILE = [(.26, 10.4), (.34, 9.75), (.50, 9.1), (.86, 8.45), (1.55, 7.85), (2.7, 7.25), (4.1, 6.4), (5.35, 5.2), (6.35, 3.6), (6.95, 1.8), (7.22, 0.), (7.32, -2.), (7.45, -4.), (7.6, -6.), (7.75, -7.7)]


def ss(v, a, b): q = np.clip((v - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)


def build():
    """The sheet at rest: where every thread crossing is, how long the cloth is between them, and its own flat coordinates."""
    P = np.array(PROFILE, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; fine = np.linspace(0, s[-1], 900)
    # a smooth line through the points
    c = np.stack([np.interp(fine, s, P[:, k]) for k in (0, 1)], 1); w = np.exp(-.5 * (np.arange(-60, 61) / 20.) ** 2); w /= w.sum(); pad = np.r_[2 * c[0] - c[60:0:-1], c, 2 * c[-1] - c[-2:-62:-1]]; c = np.stack([np.convolve(pad[:, k], w, 'valid') for k in (0, 1)], 1)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; at = np.linspace(0, d[-1], M); wide, z = (np.interp(at, d, c[:, k]) for k in (0, 1)); th = np.arange(N) / N * TAU
    flat = 1 - (1 - DEEP / WIDE) * ss(wide, .6, 5.5); X = np.stack([np.outer(wide, np.sin(th)), -np.outer(wide * flat, np.cos(th)), np.repeat(z[:, None], N, 1)], 2)
    # The hem is cut in uneven tongues.
    tongue = .62 * np.cos(5 * th + .5) + .30 * np.cos(8 * th + 2.1) + .22 * np.cos(3 * th - .8); X[:, :, 2] -= np.outer(ss(z, -3.5, -7.7) ** 1.3, tongue)
    across = np.linalg.norm(np.roll(X, -1, 1) - X, axis=2); down = np.linalg.norm(np.diff(X, axis=0), axis=2)
    full = 1.04 + .30 * ss(z, 7.3, 9.4) + .52 * ss(z, .2, -6.0); across = across * full[:, None]; across *= 1 + np.outer(ss(z, -.8, -4.5), .55 * ss(np.cos(th + TAU / N / 2), .2, .7))      # more cloth in front, so that folds stand there too
    # Flat coordinates: how far round from the middle of the front, and how far down.
    arc = np.zeros((M, N)); half = N // 2; right = np.cumsum(across[:, :half], 1); arc[:, 1:half + 1] = right; left = np.cumsum(across[:, ::-1][:, :half - 1], 1); arc[:, :half:-1] = -left
    long = np.vstack([np.zeros(N), np.cumsum(down, 0)]); return X, across, down, arc, long, z


REST, ACROSS, DOWN, U, L, ZROW = build()
V = -(L - L[np.abs(ZROW).argmin()][None])       # 0 about the middle, positive up
TH = np.arange(N) / N * TAU
START = REST.copy()
_k = ss(ZROW, .5, -6.)[:, None]; START[:, :, :2] *= (1 + _k * (.10 * np.cos(11 * TH + .4) + .07 * np.cos(15 * TH + 1.7) + .05 * np.cos(7 * TH + 2.6)))[..., None]     # a first idea of folds, the cloth finds its own


def spot(x, z):
    """The thread crossing (row, column, not whole numbers) that lies at (x, z) on the front of the resting sheet."""
    r = np.interp(-z, -ZROW, np.arange(M)); w = np.interp(r, np.arange(M), np.abs(REST[:, N // 4, 0])); return r, math.asin(max(-1, min(1, x / w))) / TAU * N


def grid(x, r, c):
    """Where the places (r, c) of the sheet are now. r and c may be arrays."""
    r = np.clip(np.asarray(r, float), 0, M - 1.001); c = np.asarray(c, float) % N; i = r.astype(int); j = c.astype(int); a = (r - i)[..., None]; b = (c - j)[..., None]; j2 = (j + 1) % N; j = j % N
    return (x[i, j] * (1 - b) + x[i, j2] * b) * (1 - a) + (x[i + 1, j] * (1 - b) + x[i + 1, j2] * b) * a


# Raised arms need more cloth between the hand and the face, or it would be pulled across the face as a band. It is let out there, only then.
def _round(s, a, w): return np.exp(-(((TH + TAU / N / 2 - s * math.radians(a) + math.pi) % TAU - math.pi) / math.radians(w)) ** 4)
SLEEVE = {s: np.outer(ss(ZROW, 2.6, -1.0) * (1 - .85 * ss(ZROW, -3.2, -6.0)), 2.1 * _round(s, 38, 27) + 1.3 * _round(s, 108, 26)) for s in (-1, 1)}
HOLD = (ss(ZROW, -4.2, -.6)[:, None] * (.30 + .70 * ss(np.cos(TH), .15, .75)[None])) * ss(ZROW, 9.2, 6.8)[:, None]      # where the sheet sticks to the head: most on the face, not at all below it


class Hand:
    """An arm under the sheet. A round piece of the cloth lies on the hand like a mitten; the arm behind it lifts the rest."""
    def __init__(self, side, x=6.25, z=-1.9, size=1.42):
        self.side = side; self.size = size; r, c = spot(x * side, z); u = grid(U[..., None], r, c)[..., 0]; v = grid(V[..., None], r, c)[..., 0]; du, dv = U - u, V - v; d = np.hypot(du, dv); self.far = d; self.i, self.j = np.where(d < 2.05 * size); d = d[self.i, self.j]; f = np.arctan2(dv, du)[self.i, self.j]
        a = np.minimum(d / size, 2.0); self.ring = np.stack([np.sin(a) * np.cos(f), np.sin(a) * np.sin(f), np.cos(a)], 1).astype(F); self.w = (ss(d, 2.05 * size, 1.15 * size)).astype(F); self.at = (r, c)
    def turn(self, way, up=(0, 0, 1)):
        """Axes of the hand: across, up, and out along the way it points."""
        a = np.asarray(way, float); a = a / np.linalg.norm(a); u = np.asarray(up, float); u = u - a * (u @ a)
        if np.linalg.norm(u) < .05: u = np.array((0, 1., 0)) - a * a[1]
        u /= np.linalg.norm(u); return np.stack([np.cross(u, a), u, a], 0)      # across is to the right when it points at you


HANDS = {s: Hand(s) for s in (-1, 1)}
for _s, _h in HANDS.items(): SLEEVE[_s] = SLEEVE[_s] * (1 - np.exp(-(_h.far / 3.0) ** 4))      # but not near the hand itself, it stays a smooth mitten


def record(o):
    """One wish as a row of numbers for cloth.mjs."""
    r = np.zeros(WISH, F); r[0] = o.get('grow', 1.); r[1] = o.get('stretch', 1.); r[2:5] = o.get('at', (0, 0, 0)); r[5:14] = np.asarray(o.get('turn', np.eye(3))).ravel(); r[14:17] = o.get('wind', (0, 0, 0)); r[17] = o.get('air', 1.); r[18] = o.get('heavy', 1.); r[19] = o.get('press', 2.); r[20] = o.get('whirl', 0.); r[21] = o.get('head', 1.); r[22] = o.get('hold', 1.)
    if o.get('pin') is not None: r[23] = 1; r[24:27] = o['pin']; r[27] = o.get('twist', 0.)
    for n, side in enumerate((-1, 1)):
        h = o.get('hands', {}).get(side)
        if h: k = AT['hands'] + 19 * n; r[k] = 1; r[k + 1:k + 4] = h['at']; r[k + 4:k + 7] = h['root']; r[k + 7] = h.get('arm', 1.); r[k + 8:k + 17] = np.asarray(h['axes']).ravel(); r[k + 17] = h.get('size', 1.); r[k + 18] = h.get('hold', 1.)
    if o.get('knot'): amount, K, rows, r1 = o['knot']; k = AT['knot']; r[k] = amount; r[k + 1:k + 4] = K; r[k + 4] = rows; r[k + 5] = r1
    r[AT['sleeve']:AT['sleeve'] + 2] = o.get('sleeve', (0, 0))
    r[AT['floor']] = 1. if o.get('floor') else 0.
    for n, (amp, k3, way, f) in enumerate(o.get('waves', ())): k = AT['waves'] + 8 * n; r[k] = amp; r[k + 1:k + 4] = k3; r[k + 4:k + 7] = way; r[k + 7] = f % TAU
    if o.get('tip') is not None: line, w = o['tip']; k = AT['tip']; r[k] = w; r[k + 1:k + 1 + 3 * TIPS] = np.asarray(line, F).ravel()
    return r


TIPS = 14; AT = dict(hands=28, knot=66, floor=72, waves=73, tip=105, sleeve=106 + 3 * TIPS); WISH = 108 + 3 * TIPS; RATE = 420
SETTINGS = dict(shear=.07, bend=.09, thick=.30)


def solve(name, wishes, shots, start, folder):
    """Runs cloth.mjs over the wishes (one row a step) and gives back the sheet at the steps named in shots."""
    os.makedirs(folder, exist_ok=True); w = lambda f, a: np.ascontiguousarray(a, F).tofile(os.path.join(folder, f))
    if not os.path.exists(os.path.join(folder, 'low.f32')) or True:
        w('rest.f32', REST); w('across.f32', ACROSS); w('down.f32', DOWN); w('hold.f32', HOLD); w('sleeve.f32', np.stack([SLEEVE[-1], SLEEVE[1]])); w('low.f32', ss(ZROW, 0., -7.5))
        for n, s in enumerate((-1, 1)): H = HANDS[s]; w(f'hand{n}.f32', np.c_[H.i * N + H.j, H.ring, H.w])
    w(name + '.in', wishes); w(name + '.start', start); job = dict(M=M, N=N, dt=1 / RATE, wish=WISH, tips=TIPS, floor=FLOOR + .02, dir=folder, name=name, head=[MIDDLE, WIDE, DEEP, HIGH, LOW], shots=[int(q) for q in shots], at=AT, mitten=HANDS[1].size, **SETTINGS); f = os.path.join(folder, name + '.json'); json.dump(job, open(f, 'w'))
    r = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cloth.mjs'), f], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{name}: {r.stdout[-300:]} {r.stderr[-600:]}')
    out = np.fromfile(os.path.join(folder, name + '.out'), F).reshape(-1, M, N, 3); [os.remove(os.path.join(folder, name + q)) for q in ('.in', '.out', '.start')]; return out


def play(name, move, seconds, n, folder, runin=2.5, still=False, first=None, last=None, seam=.3):
    """n pictures of a move; move(t, clock) says what she does. A loop goes round first until it repeats itself, and its end
    is led into its beginning. still: no loop, the pictures are the way from one end to the other, taken slowly.
    first, last: the sheets a move begins and ends with."""
    if still:
        settle, long = 2.0, 3.6; a = int(settle * RATE); b = int(long * RATE); w = [record(move(0., i / RATE)) for i in range(a)] + [record(move((i + 1) / b, (a + i) / RATE)) for i in range(b)]
        return solve(name, np.array(w), [a + round(k * b / (n - 1)) for k in range(n)], START, folder), 0.
    per = seconds * RATE
    if first is None:
        turns = max(1, math.ceil(runin / seconds)); more = max(1, int(round(seam * n))); lead = round(turns * per); w = [record(move(((i - lead) / per) % 1, i / RATE)) for i in range(lead + int(math.ceil((n + more) * per / n)) + 1)]
        x = solve(name, np.array(w), [lead + round(k * per / n) for k in range(n + more)], START, folder); out, tail = x[:n].copy(), x[n:]; gap = float(np.abs(tail[0] - out[0]).mean())
        for q in range(more): k = F(ss(q / more, 0, 1)); out[q] = tail[q] * (1 - k) + out[q] * k
        return out, gap
    w = [record(move(min(1., i / per), i / RATE)) for i in range(int(math.ceil(per)) + 1)]; out = solve(name, np.array(w), [round(k * per / n) for k in range(n)], first, folder).copy(); gap = float(np.abs(out[-1] - last).mean()); m = max(2, int(.16 * n))
    for q in range(m): k = F(ss((q + 1) / (m + .5), 0, 1)); out[n - m + q] += (last - out[n - m + q]) * k
    return out, gap


if __name__ == '__main__':
    import time
    print('rows', M, 'columns', N, 'length', L[-1].mean().round(2), 'hem round', ACROSS[-1].sum().round(1)); I = np.eye(3); t0 = time.time(); o = dict(turn=I, at=(0, 0, 0), pin=(0, 0, 10.4), hands={q: dict(at=(6.6 * q, -2.4, -3.), root=(4.2 * q, -.6, -.4), axes=HANDS[q].turn((.6 * q, -.8, -.1))) for q in (-1, 1)})
    import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rig')); from keep import folder
    x = solve('test', np.array([record(o)] * 600), [600], START, folder('wisp')); print('%.2f ms a step' % ((time.time() - t0) / 600 * 1000), 'reach', x[0].min((0, 1)), x[0].max((0, 1)))
