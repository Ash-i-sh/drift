"""Softness that is worked out, not drawn: the body is filled with a coarse net of springy tetrahedra (a stable neo-Hookean
solid, the same mathematics films use for flesh), and gravity, the floor, a held spot and its own muscles act on it.
Wobble, sag, a belly that drags and the ring-down after a landing come out by themselves. Only needs numpy.

Units: body units and seconds. Gravity in the app is 1900 px/s2, which is about 610 units/s2 at scale 3.1.
`wobble` (units a second, how fast a shake runs through the body) sets the softness: 60 pudding, 90 jelly, 140 rubber."""
import numpy as np
G = 610.
TETS = (((0, 1, 2, 4), (3, 2, 1, 7), (5, 4, 7, 1), (6, 7, 4, 2), (1, 2, 4, 7)), ((1, 0, 5, 3), (2, 3, 6, 0), (4, 5, 0, 6), (7, 6, 5, 3), (0, 3, 5, 6)))   # corner i sits at bits x=1, y=2, z=4


def cross(a, b): return np.stack([a[:, 1] * b[:, 2] - a[:, 2] * b[:, 1], a[:, 2] * b[:, 0] - a[:, 0] * b[:, 2], a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]], 1)


def inside(co, tri, p):
    """Which points are inside a closed shape: counts how often a line straight up leaves it."""
    out = np.zeros(len(p), int); a, b, c = (co[tri[:, i]] for i in range(3)); d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-12; a, b, c, d = a[ok], b[ok], c[ok], d[ok]
    xy, back = np.unique(np.round(p[:, :2], 6), axis=0, return_inverse=True); back = back.ravel()
    for i, (x, y) in enumerate(xy):
        x += 1.3e-5; y += 2.7e-5; u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d; hit = (u >= 0) & (v >= 0) & (u + v <= 1)
        z = (u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[hit]; mine = np.where(back == i)[0]; out[mine] = (z[None] > p[mine, 2][:, None]).sum(1) % 2
    return out > 0


class Jelly:
    def __init__(self, co, tri, cell=1.3, wobble=90., firm=14., damping=.12):
        """firm: how much harder it is to press together than to bend (more = keeps its volume better, slower to work out).
        damping: share of the wobble that is gone after each swing."""
        lo, hi = co.min(0) - 1e-3, co.max(0) + 1e-3; n = np.maximum(1, np.ceil((hi - lo) / cell).astype(int)); lo = (lo + hi) / 2 - n * cell / 2; self.cell = cell; k = 3; fine = [lo[a] + (np.arange(n[a] * k) + .5) * cell / k for a in range(3)]
        g = np.stack(np.meshgrid(*fine, indexing='ij'), -1); full = inside(co, tri, g.reshape(-1, 3)).reshape(n[0], k, n[1], k, n[2], k).mean((1, 3, 5)); cells = np.argwhere(full > .02); fill = np.maximum(.18, full[tuple(cells.T)])
        corner = np.array([(i & 1, i >> 1 & 1, i >> 2 & 1) for i in range(8)]); idx = cells[:, None] + corner; key = idx @ (1, n[0] + 1, (n[0] + 1) * (n[1] + 1)); use, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1, 8); X = np.zeros((len(use), 3)); X[inv.ravel()] = (lo + idx * cell).reshape(-1, 3); self.rest = X
        odd = cells.sum(1) % 2; T = np.concatenate([inv[i][np.array(TETS[odd[i]])] for i in range(len(cells))]); vol = np.repeat(fill, 5)
        D = np.stack([X[T[:, j]] - X[T[:, 0]] for j in (1, 2, 3)], 2); v = np.linalg.det(D) / 6; flip = v < 0; T[flip] = T[flip][:, (0, 2, 1, 3)]; D = np.stack([X[T[:, j]] - X[T[:, 0]] for j in (1, 2, 3)], 2); v = np.linalg.det(D) / 6; self.T = T; self.B = np.linalg.inv(D); self.Bt = self.B.transpose(0, 2, 1); self.vol = v * vol
        self.mass = np.bincount(T.ravel(), np.repeat(self.vol / 4, 4), len(X)); self.mu = wobble ** 2; self.lam = self.mu * firm; high = co[:, 2].max() - co[:, 2].min(); self.eta = damping * self.mu / (np.pi * wobble / (2 * high)); self.dt = .34 * cell / np.sqrt(self.lam + 2 * self.mu); self.dt = min(self.dt, .16 * cell ** 2 / max(1e-6, self.eta)); self.reset()
        self.who = np.concatenate([T[:, 0], T[:, 1], T[:, 2], T[:, 3]]); print('JELLY %d cells, %d points, %.0f steps a second' % (len(cells), len(X), 1 / self.dt))
    def reset(self): self.x = self.rest.copy(); self.v = np.zeros_like(self.x)
    def reach(self, p, wide=2.1):
        """How the points p hang on the net: numbers for `carry`. Smooth, so a shiny skin shows no net."""
        r = wide * self.cell; who, w = [], []; most = 0
        for q in np.asarray(p, float):
            d = np.linalg.norm(self.rest - q, axis=1); i = np.where(d < r)[0]
            if len(i) < 8: i = np.argsort(d)[:12]
            k = np.maximum(1e-4, 1 - d[i] / max(r, d[i].max() * 1.01)) ** 3 * (1 + 3 * d[i] / r); A = np.c_[np.ones(len(i)), self.rest[i] - q]; M = (A * k[:, None]).T @ A + 1e-6 * np.eye(4); who.append(i); w.append((np.linalg.solve(M, (A * k[:, None]).T))[0]); most = max(most, len(i))
        I = np.zeros((len(who), most), int); K = np.zeros((len(who), most)); [(I.__setitem__((n, slice(len(i))), i), K.__setitem__((n, slice(len(i))), k)) for n, (i, k) in enumerate(zip(who, w))]; return I, K
    @staticmethod
    def carry(x, reach): I, K = reach; return np.einsum('ij,ijk->ik', K, x[I])
    def step(self, pull=(0, 0, -G), pins=None, floor=None, muscle=None, guide=None, slide=0., grip=0., thick=1.):
        """One small step. pull: gravity and any shove, units/s2. pins: (which, where) points that are held fast.
        guide: (strength, damping, where) for every point: a soft hand that leads the body without fixing it (strength k swings at sqrt(k)/6.28 Hz).
        floor: its height; slide: its speed to the right; grip: how strongly it holds the belly (per second).
        muscle: how long the body wants to be along x, y and z (1 = as at rest); keep the product at 1 to keep the volume."""
        x, v, T, dt = self.x, self.v, self.T, self.dt; m = np.ones(3) if muscle is None else 1 / np.asarray(muscle, float)
        e = np.stack([x[T[:, j]] - x[T[:, 0]] for j in (1, 2, 3)], 2); F = (e @ self.B) * m; a, b, c = F[:, :, 0], F[:, :, 1], F[:, :, 2]; cof = np.stack([cross(b, c), cross(c, a), cross(a, b)], 2); J = np.einsum('ij,ij->i', a, cof[:, :, 0])
        P = (self.mu * F + (self.lam * np.clip(J - 1, -.6, .6) - self.mu)[:, None, None] * cof) * m; d = np.stack([v[T[:, j]] - v[T[:, 0]] for j in (1, 2, 3)], 2); P += (self.eta * thick) * (d @ self.B)
        H = -(P @ self.Bt) * self.vol[:, None, None]; f = np.concatenate([-H.sum(2), H[:, :, 0], H[:, :, 1], H[:, :, 2]]); acc = np.stack([np.bincount(self.who, f[:, k], len(x)) for k in range(3)], 1) / self.mass[:, None] + np.asarray(pull, float)
        if guide is not None: k, q, w = guide; acc += k[:, None] * (w - x) - q[:, None] * v
        v += acc * dt
        if floor is not None:
            low = x[:, 2] < floor; press = np.clip((floor - x[:, 2]) / dt * .35, 0, 60.); v[low, 2] = np.maximum(v[low, 2], press[low]); q = np.exp(-grip * dt); v[low, 0] = slide + (v[low, 0] - slide) * q; v[low, 1] *= q
        x += v * dt
        if pins is not None: i, w = pins; v[i] = 0; x[i] = w
    @staticmethod
    def sound(out):
        if not np.isfinite(np.asarray(out)).all(): raise SystemExit('The jelly burst: something pulls or tenses too hard. Lower push, muscle or guide, or raise firm.')
    def play(self, drive, seconds, frames=48, runin=2., most=12, close=.03, still=False, start=None):
        """Runs a loop until it repeats itself and gives back the net at `frames` moments of it. drive(t) says what step() gets, t from 0 to 1.
        still=True: not a loop but a slow move from one end to the other, always at rest."""
        if start is None: self.reset()
        else: self.x, self.v = start[0].copy(), start[1].copy()
        if still:
            own = self.dt; self.dt = min(own, .075 * self.cell ** 2 / (2 * self.eta))
            for _ in range(int(1.2 / self.dt)): self.step(thick=2., **drive(0.))
            out = []; n = int(.28 / self.dt)
            for i in range(frames):
                for _ in range(n): self.step(thick=2., **drive(i / (frames - 1)))
                out.append(self.x.copy())
            self.dt = own; self.sound(out); return np.array(out), 0.
        steps = max(frames, int(round(seconds / self.dt / frames)) * frames); own = self.dt; self.dt = seconds / steps
        if self.dt > own * 1.001: steps += frames; self.dt = seconds / steps
        every = steps // frames; last = None; k = 0
        for turn in range(most):
            out = []
            for i in range(steps):
                if i % every == 0: out.append(self.x.copy())
                self.step(**drive(i / steps))
            out = np.array(out); self.sound(out); k += 1; gap = 9. if last is None else float(np.abs(out - last).max()); last = out
            if gap < close and k * seconds >= runin: break
        off = self.x - out[0]; out = out + (np.arange(frames) / frames)[:, None, None] * -off; self.end = (self.x.copy(), self.v.copy()); self.dt = own; print('  settled after %d rounds, %.3f units left' % (k, gap), flush=True); return out, gap


class Nub:
    """An arm that grows out of the jelly itself: the skin round one place is drawn out into a soft round finger and goes back in.
    It is the same skin, so there is no seam and nothing is stuck on."""
    def __init__(self, skin, spot, wide=2.6):
        t, b = spot; self.skin = skin; co = skin.rest; self.c = np.einsum('ijk,ij->ik', co[t], b)[0]; n = np.einsum('ijk,ij->ik', skin.restn[t], b)[0]; self.spot = spot
        from body import Limb; self.limb = Limb(self.c, n, 6., 1.25); q = co - self.c; a, b_ = q @ self.limb.u, q @ self.limb.v; r = np.hypot(a, b_); self.i = i = np.where((r < wide) & (q @ n > -2.2) & (skin.restn @ n > .05))[0]; self.h = 1 - r[i] / wide; self.a, self.b = a[i] / np.maximum(1e-6, r[i]), b_[i] / np.maximum(1e-6, r[i]); self.wide = wide
    def tip(self): return self.limb.c[-1]
    def pose(self, co, line, thick=1.1, out=1., turn=np.eye(3)):
        """line: the places the arm runs through after its root on the skin. out: 0 gone, 1 fully grown."""
        if out < .02: return co
        from body import ss
        t, b = self.spot; root = np.einsum('ijk,ij->ik', co[t], b)[0]; line = np.array([root] + [root + (np.asarray(p, float) - root) * out for p in line]); l = self.limb.pose(line, turn); L = l.now; r = min(thick * (.55 + .45 * out), L * .7); h1 = 1 - .42 * r / self.wide * 1.3
        h = self.h; cap = np.clip((1 - h) / (1 - h1), 0, 1) * np.pi / 2; side = np.clip(h / h1, 0, 1); far = np.where(h > h1, L - r + r * np.cos(cap), (L - r) * side ** 1.25); wide = np.where(h > h1, r * np.sin(cap), r + (self.wide * 1.02 - r) * (1 - side) ** 2.6)
        c, _, u, v = l.along(far / L * l.length); p = c + u * (self.a * wide)[:, None] + v * (self.b * wide)[:, None]; out_n = np.minimum(0, (co[self.i] - root) @ l.t[0]); p += l.t[0] * (out_n * (1 - side))[:, None]; w = ss(h, 0, .2) * ss(np.array(out), 0, .3); out_ = co.copy(); out_[self.i] += (p - co[self.i]) * w[:, None]; return out_
