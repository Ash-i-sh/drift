"""What Sundae is made of: ice cream, waffle, cream, sauce, a cherry, sprinkles. Shapes are worked out with numpy in the frame
of the cone (x right, y away from the viewer, z up, the tip of the cone at z = -9), materials are Blender nodes."""
from body import *
PINK, LIGHT, INK, BLUSH, WAFFLE, TOAST, CHERRY, CREAM = '#ffa3bb', '#ffd0dc', '#4a2233', '#ff7396', '#eab870', '#c98f4a', '#e8364f', '#fff6ea'
TIP, RIMZ, RIMR = -9., .15, 5.5
ALPHA = math.atan2(RIMR - .1, RIMZ - TIP); SA, CA = math.sin(ALPHA), math.cos(ALPHA)
TOP = 9.35      # top of the scoop
BALLZ, BALLR, BALLUP, BALLDOWN = 4.35, 6.3, TOP - 4.35, 5.6
KNOT = 6.02     # where a string is tied to the rim


# ---------------------------------------------------------------- noise
def noise(p, seed=0):
    """Soft random hills, about -1 to 1, one hill a unit. p: (..., 3)."""
    p = np.asarray(p, float); tab = np.random.default_rng(seed + 11).random(8192) * 2 - 1; i = np.floor(p).astype(np.int64); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); out = 0.
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2]); out = out + w * tab[((i[..., 0] + dx) * 73856093 ^ (i[..., 1] + dy) * 19349663 ^ (i[..., 2] + dz) * 83492791) & 8191]
    return out * 1.35
def fbm(p, n=3, seed=0): return sum(noise(np.asarray(p) * 2. ** k + 7.3 * k, seed + k) * .5 ** k for k in range(n)) / 1.6
def smax(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)


def grid(rows, cols, close=True):
    """Faces of a net of rows and columns, the columns going round."""
    r, c = np.meshgrid(np.arange(rows - 1), np.arange(cols if close else cols - 1), indexing='ij'); d = (c + 1) % cols; return np.stack([r * cols + c, (r + 1) * cols + c, (r + 1) * cols + d, r * cols + d], -1).reshape(-1, 4)


# ---------------------------------------------------------------- anything thick that runs down: skirt of the scoop, sauce
def curtain(theta, base, thick, runs, radius, q, web_=1., at=.9):
    """A thick edge that hangs `base` units low everywhere and lower where it runs. runs: (angle, bulb radius, length, neck).
    Gives how far down (s), at which angle, and how thick, for every row of q (0 top, 1 edge) and every column."""
    n = len(theta); L = base.copy(); u = np.full(n, 9.); who = np.full(n, -1); R0 = float(radius(np.array(at)))
    for k, (a, w, l, neck) in enumerate(runs):
        d = (theta - a + math.pi) % TAU - math.pi; v = d * R0 / w; hit = (np.abs(v) < np.abs(u)) & (l > .05); u[hit] = v[hit]; who[hit] = k
    row = lambda i: np.array([r[i] for r in runs] + [0.])[who]
    w, l, neck = row(1), row(2), row(3); w = np.where(who < 0, .5, w); au = np.abs(u); cap = np.sqrt(np.maximum(0, 1 - np.minimum(1, au) ** 2)); extra = np.maximum(0, l - base)
    web = base + web_ * np.minimum(1.1, .55 * extra) * np.exp(-np.maximum(0, au - .75) / .55); Lb = np.where(who < 0, base, web); full = np.where(au < 1, l - w + w * cap, 0.); Lc = np.maximum(Lb, full)
    s = Lc[None] * (1 - (1 - q[:, None]) ** 1.8); T = thick * .8 + (neck - thick * .8) * ss(s, 0, .5 * np.maximum(1., l)[None]); T = T + (w - T) * ss(s, (l - 3.2 * w)[None], (l - .9 * w)[None])
    dd = np.sqrt(np.maximum(0, T ** 2 * (1 - np.minimum(1, au) ** 2)[None] - np.maximum(0, s - (l - w)[None]) ** 2)) * ((au < 1) & (extra > 0))[None]; db = thick * np.sqrt(np.maximum(0, 1 - (s / Lb[None]) ** 2)); D = (db ** 3 + dd ** 3) ** (1 / 3)
    half = np.where(extra > 0, T * 1.08, w); inner = np.clip(u, -1, 1)[None] * (half - w[None]) * np.where(au < 1, 1., np.exp(-(au - 1) * 1.3))[None]; th = theta[None] + np.where(who < 0, 0, inner / np.maximum(.5, radius(s))) + np.where(who >= 0, np.clip(u, -1, 1) * w * np.where(au < 1, 1., np.exp(-(au - 1) * 1.3)), 0)[None] * (1 / np.maximum(.45, radius(s)) - 1 / R0)
    return s, th, D, np.clip(dd / .4, 0, 1)


# ---------------------------------------------------------------- the scoop
class Scoop:
    NT, NB, ND = 560, 150, 74
    RUNS = [(-37, .80, 2.9, .52), (13, .62, 2.0, .44), (50, .74, 2.7, .48), (-70, .55, 1.9, .4), (103, .5, 1.7, .4), (124, .5, 2., .4), (-128, .55, 2.2, .4), (176, .5, 1.8, .4)]     # angle from the front, bulb, length, neck
    def __init__(self):
        n = self.NT; self.theta = th = np.linspace(-math.pi, math.pi, n, False); a = np.linspace(0, 1, 500); ang = a * 2.62; r = BALLR * np.sin(ang) ** .94; z = BALLZ + np.where(np.cos(ang) > 0, BALLUP, BALLDOWN) * np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** .97
        keep = z > .95; r, z = r[keep], z[keep]; self.z0 = z0 = RIMZ + .12; start = V(RIMR + SA * .12 + CA * .82, z0 - SA * .82)
        pr = np.r_[r, 5.62, 6.05, 6.36, 6.42, start[0]]; pz = np.r_[z, .74, .72, .48, .12, start[1]]; d = np.r_[0, np.cumsum(np.hypot(np.diff(pr), np.diff(pz)))]; f = np.linspace(0, d[-1], 1600); pr, pz = np.interp(f, d, pr), np.interp(f, d, pz); k = np.exp(-.5 * (np.arange(-60, 61) / 14.) ** 2); k /= k.sum()
        sm = lambda y, odd: np.convolve(np.r_[(-y[60:0:-1] if odd else y[60:0:-1]), y, 2 * y[-1] - y[-2:-62:-1]], k, 'valid'); pr, pz = sm(pr, True), sm(pz, False); pr[0] = 0; pr[-1], pz[-1] = start
        at = np.linspace(0, 1, self.NB); at = d[-1] * (at * .97 + .03 * at ** 3); self.br, self.bz = np.interp(at, f, pr), np.interp(at, f, pz); tr, tz = np.gradient(self.br), np.gradient(self.bz); q = np.hypot(tr, tz); self.bnr, self.bnz = -tz / q, tr / q
        self.dir = np.stack([np.sin(th), -np.cos(th)], 1); self.q = np.linspace(0, 1, self.ND + 1)[1:]
        self.base = .92 + .26 * noise(np.stack([np.cos(th) * 2.6, np.sin(th) * 2.6, th * 0], 1), 3) + .12 * noise(np.stack([np.cos(th) * 7, np.sin(th) * 7, th * 0], 1), 4)
        # how the spoon tore it: long scrapes that run round, deep cracks, soft lumps
        P = self.ball(np.zeros((self.NB, n))); x, y, z = P[..., 0], P[..., 1], P[..., 2]; tilt = z + .16 * x + .10 * y; ang = np.stack([np.cos(th) * 2.0, np.sin(th) * 2.0], 1)[None].repeat(self.NB, 0); band = lambda f, k, seed: noise(np.stack([ang[..., 0] * f, ang[..., 1] * f, tilt * k], -1), seed)
        wob = .35 * noise(P * .5, 21); line = lambda f, k, seed: noise(np.stack([ang[..., 0] * f, ang[..., 1] * f, (tilt + wob) * k], -1), seed)
        self.face = face = np.exp(-(((x / 4.9) ** 2 + ((z - 3.0) / 2.5) ** 2) ** 2)) * (y < 0); calm = 1 - .72 * face
        scrape = .15 * line(1.1, 1.25, 5) + .085 * line(2.2, 2.9, 6) + .035 * line(5., 6.5, 7); rip = 1 - np.abs(line(.9, 1.0, 8)); crack = ss(rip, .80, .99) * ss(noise(P * .33, 9), -.25, .45); pits = ss(noise(P * 1.9, 10), .5, .95)
        edge = ss(z, 2.0, .7) * ss(z, -.4, .3); ragged = edge * (.30 * noise(P * 1.25, 12) + .16 * noise(P * 2.9, 13)); self.disp = calm * (scrape - .30 * crack - .12 * pits) + .16 * noise(P * .3, 14) + ragged; self.disp *= ss(np.arange(self.NB), 0, 10)[:, None]
        low = calm * (.15 * line(1.1, 1.25, 5) * .3) + .16 * noise(P * .3, 14); c = (low - self.disp) / .34; self.cav = np.r_[np.clip(c, 0, 1), np.zeros((self.ND + 3, n))].ravel(); self.high = np.r_[np.clip(-c * 1.6, 0, 1), np.zeros((self.ND + 3, n))].ravel()
        self.wet = np.r_[ss(z, 2.1, .3) * .8 + .2 * ss(noise(P * .45, 15), .1, .6) * (1 - ss(z, 5, 7.5)), np.ones((self.ND + 3, n))].ravel(); self.runs = [(R(a), w, l, k) for a, w, l, k in self.RUNS]; self.rest = self.shape(); self.faces = np.r_[grid(self.NB + self.ND + 3, n)]
        self.fixed = np.zeros(len(self.rest)); self.fixed[:] = np.r_[np.repeat(ss(self.bz, .25, 2.2) * (np.arange(self.NB) < self.NB - 1), n), np.zeros((self.ND + 3) * n)]
    def ball(self, disp): r = self.br[:, None] + self.bnr[:, None] * disp; z = self.bz[:, None] + self.bnz[:, None] * disp; return np.stack([r * self.dir[None, :, 0], r * self.dir[None, :, 1], z], -1)
    def shape(self, lengths=None, loose=0., base=1.):
        """All points at rest, with the drips as long as they are now. loose: off the cone, the edge hangs straight and flat."""
        runs = self.runs if lengths is None else [(a, w, l, k) for (a, w, _, k), l in zip(self.runs, lengths)]; al = ALPHA * (1 - loose) - .5 * loose; sa, ca = math.sin(al), math.cos(al); r0 = RIMR + SA * .12
        s, th, D, run = curtain(self.theta, self.base * base, .82, runs, lambda s: r0 - s * SA, self.q); self.run = np.r_[np.zeros((self.NB, self.NT)), run, np.zeros((3, self.NT))].ravel(); rag = np.exp(-s / .8) * (1 - run); D = D + rag * .16 * self.disp[-1][None] * (1 - self.q[:, None] ** 2)
        r = r0 - s * sa + ca * D; z = self.z0 - s * ca - sa * D; low = np.stack([r * np.sin(th), -r * np.cos(th), z], -1); e = low[-1]; rr = np.hypot(e[:, 0], e[:, 1])[:, None]; tuck = e.copy(); tuck[:, :2] *= (rr - .12) / rr; inn = np.stack([5.0 * np.sin(self.theta), -5.0 * np.cos(self.theta), np.full(self.NT, .1)], -1)
        return np.concatenate([self.ball(self.disp).reshape(-1, 3), low.reshape(-1, 3), tuck, inn, inn * (.0, .0, 1.)])
    def column(self, angle): j = int(round((angle + math.pi) / TAU * self.NT)) % self.NT; return np.arange(12, self.NB + 8) * self.NT + j


# ---------------------------------------------------------------- sauce over the top
class Sauce:
    NT, NQ = 420, 90
    RUNS = [(-60, .86, 6.9, .60), (-25, .70, 5.3, .52), (4, .84, 6.5, .58), (35, .68, 5.4, .50), (66, .88, 7.4, .60), (104, .74, 6.0, .52), (150, .5, 5.2, .33), (-150, .5, 4.6, .33), (-100, .62, 6.2, .42)]      # length: along the ball from its top
    def __init__(self, scoop):
        self.s = scoop; self.theta = np.linspace(-math.pi, math.pi, self.NT, False); self.q = np.linspace(0, 1, self.NQ); d = np.r_[0, np.cumsum(np.hypot(np.diff(scoop.br), np.diff(scoop.bz)))]; self.arc = d; self.runs = [(R(a), w, l, k) for a, w, l, k in self.RUNS]
        th = self.theta; self.base = 3.15 + .35 * noise(np.stack([np.cos(th) * 2, np.sin(th) * 2, th * 0], 1), 31); from_ = scoop.disp; k = np.exp(-.5 * (np.arange(-14, 15) / 6.) ** 2); k /= k.sum(); pad = np.r_[from_[14:0:-1], from_, from_[-2:-16:-1]]; self.low = np.maximum(from_, sum(w * pad[i:i + len(from_)] for i, w in enumerate(k))); self.rest = self.shape(); self.faces = grid(self.NQ + 1, self.NT)
    def shape(self, longer=None):
        o = self.s; runs = self.runs if longer is None else [(a, w, l + e, k) for (a, w, l, k), e in zip(self.runs, longer)]; rad = lambda s: np.interp(s, self.arc, o.br); s, th, D, _ = curtain(self.theta, self.base, .42, runs, rad, self.q, .55, 3.0); col = (th + math.pi) / TAU * o.NT; i = np.floor(col).astype(int) % o.NT; f = col - np.floor(col); row = np.interp(s, self.arc, np.arange(o.NB)); j = np.minimum(o.NB - 2, row.astype(int)); g = row - j
        d = ((self.low[j, i] * (1 - g) + self.low[j + 1, i] * g) * (1 - f) + (self.low[j, (i + 1) % o.NT] * (1 - g) + self.low[j + 1, (i + 1) % o.NT] * g) * f); D = D + .06 - .3 * self.q[:, None] ** 14; r0, z0, nr, nz = (np.interp(row, np.arange(o.NB), a) for a in (o.br, o.bz, o.bnr, o.bnz)); r = r0 + nr * (d + D); z = z0 + nz * (d + D); p = np.stack([r * np.sin(th), -r * np.cos(th), z], -1); return np.concatenate([p.reshape(-1, 3), p[-1] * (.97, .97, 1) - (0, 0, .1)])


# ---------------------------------------------------------------- whipped cream, cherry, stem, sprinkles, crumbs
def sweep(line, radius, turn=0., star=0, deep=0., m=48):
    """A tube along a line. star: how many ribs a star nozzle leaves in it."""
    line = np.asarray(line, float); n = len(line); t = np.gradient(line, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = [unit(np.cross(t[0], (0, 0, 1) if abs(t[0][2]) < .9 else (1, 0, 0)))]
    for b in t[1:]: q = u[-1] - b * (u[-1] @ b); u.append(unit(q))
    u = np.array(u); v = np.cross(t, u); a = np.linspace(0, TAU, m, False)[None] + np.linspace(0, turn, n)[:, None]; k = 1 + deep * (np.abs(np.cos(star * .5 * np.linspace(0, TAU, m, False)))[None] ** .7 - .6) if star else 1.; r = np.broadcast_to(radius, n)[:, None] * k * np.ones((n, m)); p = line[:, None] + (r * np.cos(a))[..., None] * u[:, None] + (r * np.sin(a))[..., None] * v[:, None]; return p.reshape(-1, 3), grid(n, m)[:, ::-1]
def cream():
    """A swirl squeezed out of a star nozzle, two and a half turns, ending in a soft peak."""
    t = np.linspace(0, 1, 420); a = -1.2 + t * TAU * 2.7; out = 1.62 * (1 - t) ** .8; z = TOP - .28 + 2.35 * t ** .92; line = np.stack([.25 + out * np.sin(a), .1 - out * np.cos(a), z], 1); r = (.98 * (1 - t) ** .62 + .10) * (1 + .05 * noise(np.stack([t * 14, t * 0, t * 0], 1), 41)); r *= ss(t, -.01, .02) * .8 + .2; p, f = sweep(line, r, turn=5., star=8, deep=.40, m=64); return p + .05 * noise(p * 1.3, 42)[:, None], f
CHERRY_AT = V(-.10, -.55, TOP + 2.35); CHERRY_R = 1.28
def cherry(n=72, m=48):
    a = np.linspace(0, math.pi, m); b = np.linspace(0, TAU, n, False); A, B = np.meshgrid(a, b, indexing='ij'); r = CHERRY_R * (1 - .30 * np.exp(-(A / .42) ** 2) - .05 * np.exp(-((math.pi - A) / .5) ** 2) + .025 * np.cos(B) * np.sin(A)); return np.stack([r * np.sin(A) * np.sin(B), -r * np.sin(A) * np.cos(B), r * np.cos(A) * .97], -1).reshape(-1, 3), grid(m, n)
STEM = np.array([(0, 0, .72), (.05, 0, 1.2), (.25, 0, 1.9), (.62, 0, 2.6), (1.2, .0, 3.15)])
def stem_line(bend, n=26):
    """The stem as a curve that bends over by `bend` units at its end."""
    t = np.linspace(0, 1, n); k = np.linspace(0, 1, len(STEM)); p = np.stack([np.interp(t, k, STEM[:, i]) for i in range(3)], 1); p = np.stack([np.convolve(np.r_[2 * c[0] - c[4:0:-1], c, 2 * c[-1] - c[-2:-6:-1]], np.ones(9) / 9, 'valid') for c in p.T], 1); w = t ** 1.7; p[:, 0] += w * bend; p[:, 2] -= w * bend * bend * .10; return p
STEM_R = np.interp(np.linspace(0, 1, 26), [0, .08, .3, .86, .94, 1], [.24, .17, .125, .13, .24, .17])
def rod(l=.52, r=.185, m=14, k=7):
    a = np.linspace(0, math.pi / 2, k); z = np.r_[-l - r * np.cos(a), l + r * np.cos(a[::-1])] ; w = np.r_[r * np.sin(a), r * np.sin(a[::-1])]; b = np.linspace(0, TAU, m, False); return np.stack([np.outer(w, np.cos(b)), np.outer(w, np.sin(b)), np.repeat(z[:, None], m, 1)], -1).reshape(-1, 3), grid(len(z), m)[:, ::-1]
SPRINKLE = ('#ffd84a', '#5ecbf5', '#7be08d', '#ffffff', '#ff5d8f', '#b48bff')


# ---------------------------------------------------------------- the cone
def waffle(nu=460, nv=230):
    """A waffle rolled up while it was warm: a square pattern on a flat sheet, wound round, with the edge where it overlaps."""
    th = np.linspace(-math.pi, math.pi, nu, False); long = (RIMR) / SA; rho = np.r_[np.linspace(.0, 1, nv)] ** .9 * long; seam = R(58) - .35 * (1 - rho / long); T_ = np.broadcast_to(th[None], (nv, nu)); lay = np.where(T_ > seam[:, None], T_ - TAU, T_); phi = lay * SA; X, Y = rho[:, None] * np.cos(phi), rho[:, None] * np.sin(phi); P = 2.05
    def ribs(a): d = np.abs((a / P + .5) % 1 - .5) * P; return ss(d, .50, .20)
    wav = .07 * noise(np.stack([X * .6, Y * .6, X * 0], -1), 51); a, b = (X + Y) / math.sqrt(2) + wav, (X - Y) / math.sqrt(2) + wav; rib = np.maximum(ribs(a), ribs(b)); near = ss(rho, .5, 1.8)[:, None]
    over = np.exp(-np.clip((seam[:, None] - T_) % TAU, 0, 9) * 2.2); step = .30 * over * near; q = np.stack([X, Y, lay * .0], -1); rough = .05 * fbm(q * 1.3, 3, 52) + .022 * noise(q * 6., 53); hole = ss(noise(q * 3.1, 54), .72, .95); d = (.27 * rib - .10) * near + step + rough - .07 * hole
    blunt = np.sqrt(np.maximum(0, 1 - np.clip(1 - rho / .75, 0, 1) ** 2)) * .42 * (rho < .75); r = np.where(rho < .75, np.maximum(rho * SA, blunt * .8), np.maximum(rho * SA, .33 * np.exp(-(rho - .75)))) [:, None] + CA * d; top = .20 * noise(np.stack([np.cos(th) * 2.4, np.sin(th) * 2.4, th * 0], 1), 55) + .08 * noise(np.stack([np.cos(th) * 9, np.sin(th) * 9, th * 0], 1), 56); z = TIP + (rho * CA)[:, None] - SA * d * near * .6 + top[None] * ss(rho, long - 2.2, long)[:, None]
    p = np.stack([r * np.sin(th)[None], -r * np.cos(th)[None], z], -1); lip = p[-1]; rr = np.hypot(lip[:, 0], lip[:, 1])[:, None]; inside = []
    for off, dz in ((.10, .05), (.26, .02), (.36, -.14)): e = lip.copy(); e[:, :2] *= (rr - off) / rr; e[:, 2] += dz; inside.append(e)
    for deep in (1.2, 3.0, 5.5): e = lip.copy(); k = (rr - .36 - deep * SA / CA) / rr; e[:, :2] *= k; e[:, 2] -= deep; inside.append(e)
    co = np.concatenate([p.reshape(-1, 3), *inside]); m = len(inside); pad = lambda a, v=0.: np.r_[a.ravel(), np.full(m * nu, v)]
    toast = .34 + .34 * fbm(q * .42, 3, 57) + .55 * ss(rho, long - .9, long)[:, None] + .45 * ss(rho, 2.4, .3)[:, None] + .35 * (over > .93); return co, grid(nv + m, nu)[:, ::-1], dict(rib=pad(rib * near), toast=pad(np.clip(toast, 0, 1), .75), hole=pad(np.maximum(hole, .8 * (over > .97) * 0)))
def crumbs(count=150, seed=5):
    """Bits that broke off and stick: on the waffle, and along the edge of the ice."""
    r = np.random.default_rng(seed); base = np.array([(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)], float); tri = np.array([(0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2), (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5)]); co, f = [], []
    for i in range(count):
        a = r.uniform(-1.3, 1.3); s = r.random() ** 2.2 * 9.2 + .3; rr = RIMR - s * SA + .07; p = V(rr * math.sin(a), -rr * math.cos(a), RIMZ - s * CA); k = r.uniform(.07, .16) * (1.2 if s < 2 else .8); q = base * k * r.uniform(.6, 1.35, (6, 3)); m = np.linalg.qr(r.normal(size=(3, 3)))[0]; f.append(tri + 6 * i); co.append(q @ m + p)
    return np.concatenate(co), np.concatenate(f)
def strawberry(n=48, m=40):
    a = np.linspace(0, math.pi, m); b = np.linspace(0, TAU, n, False); A, B = np.meshgrid(a, b, indexing='ij'); r = np.sin(A) ** .85 * (1.12 - .42 * ss(A, 1.0, 3.0)); z = np.cos(A) * 1.25 + .1 * np.sin(A); return np.stack([r * np.sin(B), -r * np.cos(B), z - .12 * np.exp(-(A / .4) ** 2)], -1).reshape(-1, 3), grid(m, n)


# ---------------------------------------------------------------- materials
def ice_material():
    """Strawberry ice cream: matt and grainy where it is cold, wet where it melts; light sinks in and comes out warmer."""
    T = Tree('ice', rest=True); cav, high, wet, frost, blush, run = (attr(T, k) for k in ('cav', 'high', 'wet', 'frost', 'blush', 'run'))
    n1 = T.tex('ShaderNodeTexNoise', .55, noise_dimensions='3D').outputs['Fac']; c = T.mix(T.step(n1, .32, .68), lin('#f98fac'), lin('#ffa9c0')); c = T.mix(T.mul(high, .55), c, lin('#ffcfdb')); c = T.mix(T.mul(cav, .85), c, lin('#d9567c')); c = T.mix(T.mul(wet, .30), c, lin('#f57c9d'))
    dry = T.sub(1., T.mul(run, .97))
    for size, pick, r, tone, k in ((.62, .70, .33, '#c4203f', .92), (1.25, .80, .30, '#d8324f', .85), (2.4, .86, .30, '#ffe9ee', .7)):      # bits of berry, big and small, and crystals
        v = T.tex('ShaderNodeTexVoronoi', size, feature='F1'); spot = T.mul(T.step(T.red(v.outputs['Color']), pick - .01, pick + .01), T.step(v.outputs['Distance'], r, r * .55)); c = T.mix(T.mul(T.mul(spot, k), T.mul(dry, T.step(run, .30, .10)) if size < 1 else dry), c, lin(tone))      # the big pieces of berry stay in the scoop: on an arm they look like spots on a skin
    c = T.mix(T.mul(blush, .75), c, lin('#ff4f7e')); cold = T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.2).outputs['Fac'], .35, .65), lin('#cfe6fb'), lin('#f6fbff')); c = T.mix(T.mul(frost, .84), c, cold)
    grain = T.tex('ShaderNodeTexNoise', 5.5, noise_dimensions='3D').outputs['Fac']; fine = T.tex('ShaderNodeTexVoronoi', 7.).outputs['Distance']; dryness = T.sub(1., T.mul(wet, .85)); T.bump(T.add(T.mul(grain, 1.), T.mul(fine, .6)), .55, .09); T.n[-1].inputs['Strength'].default_value = .55; T.put(T.n[-1].inputs['Strength'], T.mul(dryness, .6))
    # ice crystals that catch the window one after the other while she moves
    v = T.tex('ShaderNodeTexVoronoi', 3.3, feature='F1'); s = T.n.new('ShaderNodeSeparateColor'); T.put(s.inputs[0], v.outputs['Color']); turn = T.n.new('ShaderNodeValue'); turn.name = 'turn'; g = T.math('POWER', T.math('MAXIMUM', T.math('SINE', T.add(T.mul(s.outputs[0], 6.283), turn.outputs[0])), 0.), 6.); g = T.mul(T.mul(g, T.step(v.outputs['Distance'], .20, .09)), T.math('MAXIMUM', T.mul(dryness, .8), frost)); T.emit(lin('#ffffff'), T.mul(g, .75))
    T.set(Base_Color=c, Roughness=T.sub(T.add(.56, T.mul(frost, .2)), T.mul(wet, .36)), Coat_Weight=T.mul(T.mul(wet, .75), T.sub(1., frost)), Coat_Roughness=.10, Subsurface_Weight=.55, Subsurface_Radius=(1., .42, .46), Subsurface_Scale=.75, Specular_IOR_Level=.42, Sheen_Weight=T.mul(frost, .5)); return T.mat, turn.outputs[0]
def waffle_material():
    T = Tree('waffle', rest=True); rib, toast, hole, frost = (attr(T, k) for k in ('rib', 'toast', 'hole', 'frost')); c = T.ramp(toast, (.15, '#f8d08a'), (.55, '#ecb266'), (1., '#b46a2c')); c = T.mix(T.mul(rib, .80), c, lin('#a8601f')); c = T.mix(T.mul(hole, .7), c, lin('#8a4b1e')); fine = T.tex('ShaderNodeTexNoise', 9., noise_dimensions='3D').outputs['Fac']; c = T.mix(T.mul(T.step(fine, .55, .75), .35), c, lin('#ffe0a6')); c = T.mix(T.mul(frost, .75), c, lin('#e8f3fd'))
    T.bump(T.add(fine, T.mul(T.tex('ShaderNodeTexVoronoi', 8.).outputs['Distance'], .7)), .6, .08); T.set(Base_Color=c, Roughness=.62, Subsurface_Weight=.12, Subsurface_Radius=(1., .5, .2), Subsurface_Scale=.3, Coat_Weight=.10, Coat_Roughness=.35, Sheen_Weight=.15); return T.mat
def cream_material():
    T = Tree('cream', rest=True); frost = attr(T, 'frost'); fine = T.tex('ShaderNodeTexNoise', 4.5).outputs['Fac']; T.bump(fine, .25, .06); T.set(Base_Color=T.mix(T.mul(frost, .6), lin('#fff1e0'), lin('#e9f4ff')), Roughness=.42, Subsurface_Weight=.5, Subsurface_Radius=(1., .8, .6), Subsurface_Scale=.45, Coat_Weight=.15, Coat_Roughness=.3); return T.mat
def sauce_material(dark='#a01230', light='#e23a55'):
    T = Tree('sauce', rest=True); thin = attr(T, 'thin'); T.set(Base_Color=T.mix(thin, lin(dark), lin(light)), Roughness=.34, Coat_Weight=.7, Coat_Roughness=.10, Subsurface_Weight=.35, Subsurface_Radius=(1., .15, .12), Subsurface_Scale=.5, Specular_IOR_Level=.4); return T.mat
def cherry_material():
    T = Tree('cherry'); n = T.tex('ShaderNodeTexNoise', .9).outputs['Fac']; c = T.mix(T.step(n, .35, .7), lin('#c3122c'), lin('#ec3a48')); c = T.mix(T.step(T.dist(0, 1.15, 0.), .75, .25), c, lin('#8a0f1e')); T.set(Base_Color=c, Roughness=.14, Coat_Weight=1., Coat_Roughness=.03, Subsurface_Weight=.45, Subsurface_Radius=(1., .12, .10), Subsurface_Scale=.7, Specular_IOR_Level=.6); return T.mat
def twine_material():
    T = Tree('twine', rest=True); u = attr(T, 'way'); v = attr(T, 'round'); s = T.math('SINE', T.add(T.mul(u, 9.), T.mul(v, 6.2832 * 1))); c = T.mix(T.step(s, -.7, .5), lin('#a9743c'), lin('#fbe0b4')); T.bump(s, .7, .08); T.set(Base_Color=c, Roughness=.8, Sheen_Weight=.4); return T.mat
def eye_material_():
    """A wet dark eye: deep brown-red with light in its lower half, a black pupil, a thin white edge that shows when she looks aside."""
    T = Tree('sundae eye'); z = T.z; x = T.x; r = T.math('SQRT', T.add(T.sq(x), T.sq(z))); streak = T.tex('ShaderNodeTexNoise', 5.).outputs['Fac']; iris = T.mix(T.step(z, .25, -.75), lin('#2a0f18'), lin('#a8455c')); iris = T.mix(T.mul(T.step(streak, .4, .7), .35), iris, lin('#d9788a')); c = T.mix(T.step(r, .56, .44), iris, lin('#12060a')); c = T.mix(T.step(r, .76, .86), c, lin('#1d0a11')); c = T.mix(T.step(T.y, -.42, -.36), c, lin('#f2dedd'))
    T.set(Base_Color=c, Roughness=.22, Coat_Weight=1., Coat_Roughness=.02, Specular_IOR_Level=.6); return T.mat
def lid_material():
    T = Tree('lid'); cold = T.n.new('ShaderNodeValue'); cold.outputs[0].default_value = 0.; c = T.mix(T.step(T.z, .24, .17), T.mix(T.mul(cold.outputs[0], .9), lin('#fb9cb7'), lin('#e9f1fb')), lin('#5b1f33')); T.set(Base_Color=c, Roughness=.7, Specular_IOR_Level=.25, Subsurface_Weight=.3, Subsurface_Radius=(1., .4, .4), Subsurface_Scale=.2, Coat_Weight=0.); return T.mat, cold.outputs[0]
def drop_material(name, colour, alpha=1.):
    T = Tree(name); T.set(Base_Color=lin(colour), Roughness=.08, Coat_Weight=1., Coat_Roughness=.03, Subsurface_Weight=.3 if alpha == 1 else 0., Subsurface_Radius=(1., .4, .4), Subsurface_Scale=.3, Alpha=alpha); return T.mat
def bubble_material():
    # a thin skin of melted ice: almost nothing in the middle, a clear edge, and the lights on it
    T = Tree('bubble'); w = T.n.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .5; edge = T.step(w.outputs['Facing'], .35, 1.)
    T.set(Base_Color=T.mix(edge, lin('#e3f4ff'), lin('#a6dcff')), Roughness=.05, Coat_Weight=1., Coat_Roughness=.02, Alpha=T.math('ADD', .42, T.math('MULTIPLY', edge, .56))); return T.mat
def frost_material():
    T = Tree('crystals'); T.set(Base_Color=lin('#eef7ff'), Roughness=.25, Coat_Weight=.6, Coat_Roughness=.1, Subsurface_Weight=.3, Subsurface_Radius=(.6, .8, 1.), Subsurface_Scale=.2); T.emit(lin('#cfe6ff'), .18); return T.mat
