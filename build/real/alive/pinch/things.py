"""What Pinch uses: a berry he eats, a pad he types on, foam he blows, a cloth he polishes with, sand he digs in."""
from crab import *
from props import Phones, Berry, Pad, paintwork


def wave(x, y=0., seed=0): return sum(math.sin(x * f + y * f * .7 + p + seed) * a for f, p, a in ((1.3, .4, .5), (2.9, 1.7, .28), (6.1, 4.2, .16), (13.7, 2.2, .09)))


class Swarm:
    """Many small balls in one mesh, each with its own place and size: foam, drops, crumbs, grains of sand."""
    def __init__(self, name, count, material, seg=12, seed=1, rough=0.):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=seg, radius=1); bm.verts.index_update(); self.v = np.array([v.co[:] for v in bm.verts]); f = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); n = len(self.v); r = np.random.default_rng(seed); self.count = count
        self.shape = np.tile(self.v, (count, 1, 1)) * (1 + rough * r.normal(size=(count, n, 1))); self.o = mesh(name, np.zeros((count * n, 3)), np.concatenate([f + i * n for i in range(count)]), material); paint(self.o, 'tone', np.repeat(r.random(count), n)); self.o.hide_render = True
    def pose(self, items):
        """items: (x, y, z, size) or (x, y, z, size across, size up)."""
        c = np.zeros((self.count, 3)); s = np.zeros((self.count, 3))
        for i, q in enumerate(items[:self.count]): c[i] = q[:3]; s[i] = (q[3], q[3], q[4] if len(q) > 4 else q[3])
        self.o.hide_render = not len(items); move(self.o, (self.shape * s[:, None] + c[:, None]).reshape(-1, 3))
    def hide(self): self.o.hide_render = True


def soap():
    """A bubble: nearly nothing in the middle, all the colours at its rim, two windows of light."""
    T = Tree('soap'); lw = T.n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; f = lw.outputs['Facing']; geo = T.n.new('ShaderNodeNewGeometry'); swirl = T.tex('ShaderNodeTexNoise', .9).outputs['Fac']; q = T.add(f, T.mul(T.sub(swirl, .5), .35))
    c = T.ramp(q, (.0, '#ffffff'), (.35, '#ffe9f4'), (.55, '#bfe9ff'), (.72, '#b9a8ff'), (.86, '#ff9fcf'), (1., '#7fd6ff')); a = T.add(.20, T.mul(T.step(f, .34, .80), .78)); a = T.mul(a, T.sub(1., T.mul(geo.outputs['Backfacing'], .75)))
    def pane(way, near, far):      # a window of light on the skin of the bubble, where the light comes from
        d = T.n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; T.t.links.new(geo.outputs['Normal'], d.inputs[0]); d.inputs[1].default_value = tuple(unit(V(*way))); return T.step(d.outputs['Value'], far, near)
    w = T.add(pane((-.55, -.62, .56), .955, .935), T.mul(pane((.50, -.70, -.50), .985, .970), .8)); a = T.math('MINIMUM', T.add(a, w), 1.); c = T.mix(w, c, lin('#ffffff'))
    T.set(Base_Color=c, Roughness=.30, Coat_Weight=.4, Coat_Roughness=.20, Specular_IOR_Level=.5, Alpha=a); T.emit(c, .45); return T.mat


def foam():
    T = Tree('foam'); lw = T.n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; f = lw.outputs['Facing']; c = T.ramp(f, (.0, '#e4f1fb'), (.42, '#d3e7f8'), (.72, '#86b4e4'), (1., '#4f86cb')); T.set(Base_Color=c, Roughness=.12, Coat_Weight=1., Coat_Roughness=.03, Alpha=T.add(.55, T.mul(T.step(f, .4, .95), .45))); T.emit(c, .03); return T.mat


class Cloth:
    """A soft blue cloth, pinched in the middle by the claw. It is let fall and dragged over the shell point by point, worked out
    once for the whole act: so it hangs, trails behind the claw, folds and swings after, as cloth does. It is held near one edge, so most of it hangs."""
    SIZE, VERSION = 2.95, 7
    def __init__(self, n=25):
        self.n = n; u = np.linspace(-1, 1, n); self.u, self.v = (q.ravel() for q in np.meshgrid(u, u)); f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
        T = Tree('cloth', rest=True); a, b = attr(T, 'u'), attr(T, 'v'); line = lambda q, at_, w: T.step(T.abs(T.sub(T.abs(q), at_)), w + .035, w); stripe = T.math('MAXIMUM', line(a, .74, .07), line(b, .74, .07)); hem = T.math('MAXIMUM', T.step(T.abs(a), .93, .95), T.step(T.abs(b), .93, .95)); c = T.mix(T.mul(stripe, .92), lin('#2f86c9'), lin('#fff4dd')); c = T.mix(T.mul(hem, .5), c, lin('#1d5c98')); w = T.math('SINE', T.mul(a, 120.)); w2 = T.math('SINE', T.mul(b, 120.)); weave = T.mul(w, w2); c = T.mix(T.mul(T.step(weave, -.2, .9), .22), c, lin('#ffffff'))
        T.bump(weave, .5, .03); T.set(Base_Color=c, Roughness=.92, Sheen_Weight=.6, Sheen_Roughness=.4, Subsurface_Weight=.12, Subsurface_Scale=.2)
        self.o = mesh('cloth', np.zeros((n * n, 3)), f, T.mat); m = self.o.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .10; m = self.o.modifiers.new('smooth', 'SUBSURF'); m.levels = m.render_levels = 2; paint(self.o, 'u', self.u); paint(self.o, 'v', self.v); self.o.hide_render = True; self.done = {}
    def fall(self, where, seconds, key, frames=192, sub=14):
        """where(t): place of the pinch, two axes in which the cloth is spread there, how flat it is pressed (0 to 1), and a function that pushes points out of the shell."""
        if key in self.done: return self.done[key]
        import hashlib, inspect; name = hashlib.md5((repr((key, self.VERSION, self.SIZE, frames, sub)) + repr([[np.round(np.asarray(q, float), 3).tolist() for q in where(i / 48)[:4]] for i in range(48)])).encode()).hexdigest()[:12]; path_ = os.path.join(folder('pinch'), 'cloth-' + name + '.npz')
        if os.path.exists(path_): self.done[key] = np.load(path_)['q']; return self.done[key]
        n, S_ = self.n, self.SIZE; g = np.arange(n * n).reshape(n, n); rest = np.stack([self.u, self.v - .5], 1) * S_; pairs = [(g[:, :-1], g[:, 1:], 1.), (g[:-1], g[1:], 1.), (g[:-1, :-1], g[1:, 1:], .7), (g[:-1, 1:], g[1:, :-1], .7), (g[:, :-2], g[:, 2:], .10), (g[:-2], g[2:], .10)]
        a = np.concatenate([p[0].ravel() for p in pairs]); b = np.concatenate([p[1].ravel() for p in pairs]); stiff = np.concatenate([np.full(p[0].size, p[2]) for p in pairs]); L = np.linalg.norm(rest[a] - rest[b], axis=1); r = np.hypot(self.u, self.v - .5); hold = np.clip((.24 - r) / .10, 0, 1); count = np.bincount(np.r_[a, b], np.r_[stiff, stiff] * 0 + 1, n * n); dt = seconds / frames / sub; out = np.zeros((frames, n * n, 3)); rnd = np.random.default_rng(2).normal(size=(n * n, 3)) * .02
        def goal(t): p, A, B, flat, push = where(t); fold = lerp(.30, 1., flat); return np.asarray(p) + (rest[:, :1] * A + rest[:, 1:] * B) * fold + np.array((0, -1., 0)) * (np.sin(np.arctan2(self.v - .5, self.u) * 3)[:, None] * r[:, None] * (1 - flat) * .5), push
        x, push = goal(0.); x = x + rnd; was = x.copy(); old = np.asarray(where(0.)[0])
        for turn in range(2):      # once round to run in, once to keep
            for i in range(frames):
                for k in range(sub):
                    t = (i + (k + 1) / sub) / frames; goal_, push = goal(t); v = (x - was) * .982; far = np.linalg.norm(v, axis=1); v *= np.minimum(1., .22 / np.maximum(far, 1e-9))[:, None]; was = x.copy(); x = x + v + V(0, 0, -46.) * dt * dt
                    for _ in range(7):
                        d = x[b] - x[a]; l = np.linalg.norm(d, axis=1); q = d * ((l - L) / np.maximum(l, 1e-6) * .5 * stiff)[:, None]; mv = np.stack([np.bincount(a, q[:, c], n * n) - np.bincount(b, q[:, c], n * n) for c in range(3)], 1); x = x + mv / count[:, None] * 2.4; x = x + (goal_ - x) * hold[:, None]
                    y = push(x); hit = np.linalg.norm(y - x, axis=1) > 1e-6; was[hit] += (y - x)[hit] + (y - was)[hit] * .25; x = y
                out[i] = x
        os.makedirs(os.path.dirname(path_), exist_ok=True); np.savez_compressed(path_, q=out); self.done[key] = out; return out
    def pose(self, co, about, size): move(self.o, np.asarray(about) + (co - about) * size); self.o.hide_render = bool(size < .05)
    def hide(self): self.o.hide_render = True


class Star:
    """A glint where the shell is polished: a bright core, a soft glow round it and thin rays that die away, as in a wet shell in the sun."""
    def __init__(self):
        T = Tree('glint star'); x, z = T.x, T.z; r2 = T.add(T.sq(x), T.sq(z)); bell = lambda v, w: T.math('POWER', 2.718, T.mul(v, -1. / w ** 2)); ray = lambda p, q, w, l: T.mul(bell(T.sq(p), w), T.math('POWER', 2.718, T.mul(T.abs(q), -1. / l)))
        a = T.add(T.add(T.mul(bell(r2, .15), 1.), T.mul(bell(r2, .42), .42)), T.add(T.mul(ray(x, z, .040, .24), 1.), T.mul(ray(z, x, .040, .30), 1.))); a = T.mul(T.math('MINIMUM', a, 1.), T.step(r2, .98, .55)); T.set(Base_Color=(0, 0, 0, 1), Roughness=1., Specular_IOR_Level=0., Alpha=a); T.emit(lin('#fff6e0'), 1.25)
        self.o = mesh('star', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], T.mat); self.o.hide_render = True
        for k in ('visible_shadow', 'visible_diffuse', 'visible_glossy'): setattr(self.o, k, False)
    def pose(self, at_, size, turn=0.): self.o.hide_render = bool(size < .05); self.o.matrix_world = matrix(at_, ry(turn), max(.01, size))
    def hide(self): self.o.hide_render = True


class Strawberry:
    """What he eats: a real one, with seeds in their pits, a wet skin, leaves that curl, and two bites out of it down to the pale flesh."""
    def __init__(self, k=1.):
        nu, nv = 120, 80; a, b = np.meshgrid(np.linspace(0, TAU, nu, False), np.linspace(.0, 1., nv)); a, b = a.ravel(), b.ravel(); r = np.interp(b, *np.array([(0, .02), (.03, .34), (.08, .60), (.16, .92), (.26, 1.13), (.36, 1.20), (.48, 1.13), (.62, .93), (.76, .67), (.88, .42), (.96, .20), (1., .02)]).T); z = 1.35 - 2.95 * b; r = r * (1 + .035 * np.sin(2 * a + 1.) + .02 * np.sin(5 * a + 3 * b)); co = np.stack([r * np.cos(a), r * np.sin(a) * .92, z + .10 * np.cos(3 * a) * (b < .2)], 1); f = np.array([(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv - 1) for i in range(nu)])
        seeds = []; n = 118
        for i in range(n): q = (i + .5) / n; h = 1.02 - 2.45 * q; w = i * 2.39996; seeds.append((w, h))
        rr = lambda h: np.interp((1.35 - h) / 2.95, *np.array([(0, .02), (.03, .34), (.08, .60), (.16, .92), (.26, 1.13), (.36, 1.20), (.48, 1.13), (.62, .93), (.76, .67), (.88, .42), (.96, .20), (1., .02)]).T); P = np.array([(rr(h) * math.cos(w), rr(h) * math.sin(w) * .92, h) for w, h in seeds]); d = np.sqrt(((co[:, None] - P[None]) ** 2).sum(2)).min(1); out = co / np.maximum(1e-6, np.linalg.norm(co * (1, 1, .5), axis=1))[:, None] * (1, 1, .5); co = co + out * (.055 * np.clip(d / .17, 0, 1) ** 1.5 - .055)[:, None]
        flesh = np.zeros(len(co)); wob = .05 * np.sin(co[:, 0] * 11 + co[:, 2] * 7)
        for c, size in ((V(1.12, -.95, .32), .62), (V(1.25, -.55, -.42), .52), (V(-1.0, -.98, -.18), .60)): e = co - c; l = np.linalg.norm(e, axis=1); q = l < size + wob; co[q] = c + e[q] * ((size + wob[q]) / l[q])[:, None]; co[q, 1] = np.maximum(co[q, 1], -9); flesh[q] = 1.; P = P[np.linalg.norm(P - c, axis=1) > size + .05]
        T = Tree('berry', rest=True); fl = attr(T, 'flesh'); pit = attr(T, 'pit'); fine = T.tex('ShaderNodeTexNoise', 5.).outputs['Fac']; c = T.mix(T.step(T.z, .55, 1.3), T.mix(T.step(fine, .3, .7), lin('#c50f2b'), lin('#e8203c')), lin('#ff8f7a')); c = T.mix(T.mul(pit, .55), c, lin('#7d0717')); pale = T.mix(T.step(fine, .35, .65), lin('#ffd9cf'), lin('#ff9d98')); c = T.mix(fl, c, pale); T.bump(fine, .25, .05); T.set(Base_Color=c, Roughness=T.add(.30, T.mul(fl, .25)), Coat_Weight=T.sub(1., T.mul(fl, .5)), Coat_Roughness=.08, Subsurface_Weight=.25, Subsurface_Radius=(1., .25, .2), Subsurface_Scale=.3)
        self.parts = []; o = mesh('berry', co * k, f, T.mat); paint(o, 'rest', co, 'FLOAT_VECTOR'); paint(o, 'flesh', flesh); paint(o, 'pit', np.clip(1 - d / .13, 0, 1)); self.parts.append(o)
        bv, bf = [], []; th = np.linspace(0, TAU, 8, False); ring = [(0., 1.)] + [(math.sin(q), math.cos(q)) for q in (.6, 1.1, 1.571, 2.1, 2.6)]
        for p in P:
            n_ = unit(p * V(1, 1, .5)); up = unit(V(0, 0, 1) - n_ * n_[2]); side_ = np.cross(up, n_); s0 = len(bv)
            for s_, c_ in ring: bv += [p * k + k * (side_ * .036 * s_ * math.cos(q) + n_ * (.030 * s_ * math.sin(q) + .012) + up * .066 * c_) for q in th]
            bf += [(s0 + j * 8 + i, s0 + (j + 1) * 8 + i, s0 + (j + 1) * 8 + (i + 1) % 8, s0 + j * 8 + (i + 1) % 8) for j in range(5) for i in range(8)]
        self.parts.append(mesh('berry seeds', np.array(bv), bf, plain('berry seed', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.).outputs['Fac'], .4, .6), lin('#f6cf6a'), lin('#d99a3c')), .35, coat=.5)))
        lv, lf = [], []; m_, w_ = 12, 7
        for j in range(9):
            t0 = TAU * j / 9 + .2 * math.sin(j * 5.); long = .98 + .26 * math.sin(j * 3.7); s0 = len(lv); lift = .16 + .20 * math.sin(j * 2.1 + 1)
            for i in range(m_ + 1):
                q = i / m_; wide = .30 * math.sin(math.pi * min(1, q * .80 + .16)) ** .9 * (1 - q ** 5); rad = .06 + long * q; h = 1.30 + lift * math.sin(q * 2.6) - .42 * q ** 2.2 * (1 - lift)
                for u in range(w_): e = lerp(-1, 1, u / (w_ - 1)); lv.append((rad * math.cos(t0) - e * wide * math.sin(t0), (rad * math.sin(t0) + e * wide * math.cos(t0)) * .92, h + .09 * abs(e) + .03 * math.sin(7 * q + j)))
            lf += [(s0 + i * w_ + u, s0 + (i + 1) * w_ + u, s0 + (i + 1) * w_ + u + 1, s0 + i * w_ + u + 1) for i in range(m_) for u in range(w_ - 1)]
        s0 = len(lv); lv += [(.09 * math.cos(q) + .22 * i / 5 * i / 5, .09 * math.sin(q), 1.25 + .16 * i) for i in range(6) for q in th]; lf += [(s0 + i * 8 + j, s0 + i * 8 + (j + 1) % 8, s0 + (i + 1) * 8 + (j + 1) % 8, s0 + (i + 1) * 8 + j) for i in range(5) for j in range(8)]
        leaf = mesh('leaf', np.array(lv) * k, lf, plain('strawberry leaf', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.).outputs['Fac'], .35, .65), lin('#4f9a2c'), lin('#8cc84a')), .5, coat=.2)); m = leaf.modifiers.new('thick', 'SOLIDIFY'); m.thickness = .05 * k; self.parts.append(leaf); self.hide()
    def pose(self, at_, turn=one, size=1.):
        for o in self.parts: o.hide_render = False; o.matrix_world = matrix(at_, turn, size)
    def hide(self):
        for o in self.parts: o.hide_render = True


class Sand:
    """The sand he digs in: a lip in front of him that rises and sinks, grains that fly, and nothing to be seen below the floor."""
    X, Y = 150, 34
    def __init__(self, floor):
        self.floor = floor; T = Tree('sand', rest=True); fine = T.tex('ShaderNodeTexNoise', 9.).outputs['Fac']; cell = T.tex('ShaderNodeTexVoronoi', 11., feature='F1'); pick = T.red(cell.outputs['Color']); c = T.mix(T.step(fine, .3, .7), lin('#d9b27a'), lin('#f3dcae')); c = T.mix(T.mul(T.step(pick, .80, .84), .8), c, lin('#9a6a3e')); c = T.mix(T.mul(T.step(pick, .16, .12), .9), c, lin('#fffaf0')); T.bump(T.add(cell.outputs['Distance'], fine), -.8, .10); T.set(Base_Color=c, Roughness=T.mix(T.step(pick, .16, .12), (.85,) * 3 + (1,), (.15,) * 3 + (1,)), Specular_IOR_Level=.5)
        self.x, self.y = (q.ravel() for q in np.meshgrid(np.linspace(-1, 1, self.X), np.linspace(-1, 1, self.Y))); f = [(j * self.X + i, j * self.X + i + 1, (j + 1) * self.X + i + 1, (j + 1) * self.X + i) for j in range(self.Y - 1) for i in range(self.X - 1)]; r = np.random.default_rng(4)
        self.bumps = np.array([wave(a * 9, b * 5) for a, b in zip(self.x, self.y)]) * .30 + r.normal(size=len(self.x)) * .045; self.o = mesh('sand', np.stack([self.x * 9, self.y * 3, 0 * self.x], 1), f, T.mat); paint(self.o, 'rest', np.stack([self.x * 9, self.y * 3, self.bumps * 2], 1), 'FLOAT_VECTOR'); self.o.hide_render = True
        G_ = Tree('grain'); t = attr(G_, 'tone'); G_.set(Base_Color=G_.ramp(t, (0., '#b98a52'), (.5, '#ecd09a'), (1., '#fff3d6')), Roughness=.6); self.grains = Swarm('grains', 150, G_.mat, 1, 7, .12)
        H = bpy.data.materials.new('nothing'); H.use_nodes = True; H.node_tree.nodes.clear(); a = H.node_tree.nodes.new('ShaderNodeOutputMaterial'); b = H.node_tree.nodes.new('ShaderNodeHoldout'); H.node_tree.links.new(b.outputs[0], a.inputs['Surface']); self.cut = mesh('below', [(-40, -14, -40), (40, -14, -40), (40, -14, floor), (-40, -14, floor)], [(0, 1, 2, 3)], H); self.cut.visible_shadow = self.cut.visible_diffuse = self.cut.visible_glossy = False; self.cut.hide_render = True
        self.fly = [(r.uniform(.05, .92), r.choice((-1, 1)), r.uniform(.3, 1.), r.uniform(.45, 1.), r.uniform(.07, .16), r.uniform(-1.5, 1.5)) for _ in range(150)]
    def height(self, x, k, wide, dent): e = np.clip(1 - np.abs(x) ** 2.6, 0, 1); return k * e * (1.35 + .55 * np.exp(-((np.abs(x) - .52) / .24) ** 2) - dent * np.exp(-(x / .36) ** 2))
    def pose(self, k, wide=9.4, dent=.35, bursts=(), t=0., seconds=4.15):
        """k: how high the lip stands. bursts: (when, how long, how hard) sand is thrown."""
        self.cut.hide_render = False; self.o.hide_render = bool(k < .02); x, y = self.x, self.y; h = self.height(x, k, wide, dent); lip = np.exp(-((y + .1) / .62) ** 2) * np.clip((1 - y ** 2) * 3, 0, 1); z = self.floor + h * lip * (1 + .0 * y) + self.bumps * np.clip(h * 1.2, 0, 1) * np.clip((1 - y ** 2) * 2, 0, 1); z = np.maximum(self.floor - .02, z); move(self.o, np.stack([x * wide, -9.2 + y * 2.6, z], 1))
        out = []
        for a, s, side_, hard, size, jit in self.fly:
            for when, long, force in bursts:
                born = when + a * long; age = (t - born) * seconds
                if 0 < age < .9:
                    vx, vz = s * (3 + 9 * side_) * force, (9 + 10 * hard) * force; px = s * (2.5 + 4.5 * side_) + jit + vx * age; pz = self.floor + .8 + vz * age - 27 * age * age
                    if pz > self.floor + .05: out.append((px, -9.9 + jit * .8, pz, size * min(1., (.9 - age) / .15)))
        self.grains.pose(out)
    def hide(self): self.o.hide_render = self.cut.hide_render = True; self.grains.hide()


class Things:
    def __init__(self, who):
        self.who = who; self.phones = Phones(6.35, .35, 4.6, (0, .4, 0), 1.95, .6); self.berry = Strawberry(1.62); self.pad = Pad(.92); self.cloth = Cloth(); self.star = Star(); self.star2 = Star(); self.sand = Sand(-who.FOOT)
        self.foam = Swarm('foam', 34, foam(), 3, 2); s = soap(); self.big = Swarm('bubble', 1, s, 5); self.drops = Swarm('drops', 26, foam(), 2, 5); self.crumbs = Swarm('crumbs', 12, paintwork('crumb', '#ef3850', .35, .7), 2, 3, .16); S.cycles.transparent_max_bounces = 24
        r = np.random.default_rng(8); self.spots = sorted([(r.normal() * 1.35, -abs(r.normal()) * .5, r.uniform(-1.25, .55), r.uniform(.26, .62)) for _ in range(34)], key=lambda q: q[0] ** 2 + (q[2] + .2) ** 2 * 1.4)
    def hide(self):
        for x in (self.phones, self.berry, self.pad, self.cloth, self.star, self.star2, self.sand, self.foam, self.big, self.drops, self.crumbs): x.hide()
    def show(self, row, t, w):
        """Called for every picture, when the body stands where it should."""
        self.hide(); f = getattr(self, 'do_' + row.replace('-', '_'), None)
        if f: f(t, w)
    # ---- each move that has things in it
    def do_eat(self, t, w):
        import moves; q = w.b(moves.FOOD); tug = sum(s * curve([(.12, 0), (.17, 1), (.22, 1), (.27, -.5), (.34, 0)], (t + (0 if s > 0 else .5)) % 1) for s in SIDES); self.berry.pose(q + V(.18 * tug, 0, 0), w.turn @ ry(7 * tug + 5 * sin(t, 0, 2)) @ rx(-20), 1.); out = []
        for s in SIDES:      # the piece in the claw, big enough to be seen on a desktop; it is gone when the mouth has it
            u = (t + (0 if s > 0 else .5)) % 1
            if .175 < u < .60: a = w.grip[s] + (w.tips[s] - w.grip[s]) * .92; r = .66 * ss(u, .175, .20) * (1 - ss(u, .53, .59)); out += [(*a, r), (*(a + V(.30 * s, -.25, .28)), r * .62)]
            if .52 < u < .74:      # crumbs fall
                m = w.b((.0, -4.9, -2.0)); age = (u - .52) * 2.46; out += [(m[0] + s * (.7 * i - .4) * (.4 + age * 2.), m[1] - .6, m[2] - 15 * age * age + (1.2 + .8 * i) * age, .24 * (1 - ss(u, .68, .74))) for i in range(2)]
        self.crumbs.pose(out)
    def do_work(self, t, w): self.pad.pose(w.b((.2, -7.4, -4.6)), w.turn @ rx(24))
    def do_nap(self, t, w):
        # a bubble at his mouth grows and shrinks with his breath
        k = .5 + .5 * sin(t, .28); r = lerp(.35, 1.35, k ** 1.3); m = w.b((.9, -4.3, -1.75)); d = w.turn @ V(.45, -.6, -.35); self.big.pose([(*(m + d * r), r)])
    def do_act_bubbles(self, t, w):
        m = w.b((0, -4.5, -1.9)); foamy = []
        for i, (x, y, z, r) in enumerate(self.spots):
            born = .10 + .30 * i / len(self.spots); q = ss(t, born, born + .035) * (1 + .25 * math.sin(40 * (t - born)) * math.exp(-28 * max(0, t - born))); gone = ss(t, .76 + .16 * ((i * 7) % 34) / 34, .79 + .16 * ((i * 7) % 34) / 34); r = r * q * (1 - gone)
            if r > .03: p = m + w.turn @ V(x * (.75 + .4 * q) + .05 * sin(t, i * .3, 6), y - .3, z * .95 - .9 * ss(t, .5, .95) * (.3 + .5 * abs(x))); foamy.append((*p, r))
        self.foam.pose(foamy); grow = ss(t, .30, .56); pop = .690
        if .30 < t < pop: r = 3.7 * grow ** .8 * (1 + .03 * sin(t, 0, 9)); wob = .07 * sin(t, 0, 11) * (1 + 1.6 * ss(t, .6, .69)); c = w.b((.15, -5.6, lerp(-1.9, 1.5, ss(t, .34, .62)))) + V(0, -r * .7, r * .12); self.big.pose([(c[0], c[1], c[2], r * (1 - wob), r * (1 + wob))])
        age = (t - pop) * 4.15
        if 0 <= age < .55:
            c = w.b((.15, -7.2, 1.6)); out = []
            for i in range(26): a = TAU * i / 26 + .1 * math.sin(i * 5.); v = 8.5 + 4 * math.sin(i * 2.3); d = 3.5 + v * age * (1 - .7 * age); out.append((c[0] + math.cos(a) * d, c[1] - 1, c[2] + math.sin(a) * d - 13 * age * age, (.40 + .20 * math.sin(i * 3.1)) * (1 - age / .55)))
            self.drops.pose(out)
    def do_act_polish(self, t, w):
        have = ss(t, .115, .145) * (1 - ss(t, .872, .895))
        if have > 0:
            tr = w.track('act-polish'); press = lambda t: ss(t, .20, .25) * (1 - ss(t, .50, .55))
            def where(t):
                q, d, n, _ = np.split(tr['claw', 1](t), 4); d = unit(d); n = unit(n - d * (n @ d)); H = np.stack([d, n, np.cross(d, n)], 1); turn, at_, b = w.frame(tr['body'](t)); on = press(t); p = q + d * 6.05 + V(0, -.30, 0)
                def push(x):      # out of the shell: two balls that are as wide, deep and high as he is
                    l = (x - at_) @ turn
                    for m, r in (((0, .3, -.45), (6.45, 3.98, 3.4)), ((0, .5, .6), (5.95, 3.75, 3.1))):
                        e = (l - m) / r; k = np.linalg.norm(e, axis=1); i = k < 1.; l[i] = np.asarray(m) + e[i] / np.maximum(k[i], 1e-3)[:, None] * r
                    x = at_ + l @ turn.T; c = q + d * 2.9; l = (x - c) @ H; e = l / (3.6, 2.0, 1.55); k = np.linalg.norm(e, axis=1); i = k < 1.      # and out of the claw that holds it
                    l[i] = e[i] / np.maximum(k[i], 1e-3)[:, None] * (3.6, 2.0, 1.55); return c + l @ H.T
                A = unit(turn @ V(1, .25, 0)); B = unit(turn @ V(0, .25, 1)); return p, A, B, on, push
            import director; T_ = {**director.ROWS, **w.TABLE}; f = self.cloth.fall(where, director.seconds('act-polish', T_), 'act-polish'); x = t * len(f); i = int(x); q = f[i % len(f)] * (1 - x + i) + f[(i + 1) % len(f)] * (x - i); self.cloth.pose(q, where(t)[0], have)
        for star, when, at_, big, long in ((self.star, .580, (3.2, -3.8, 1.1), 3.6, .026), (self.star2, .665, (1.6, -4.1, .55), 2.5, .020), (self.star2, .800, (3.8, -3.6, .9), 2.9, .022)):
            q = math.exp(-((t - when) / long) ** 2)
            if q > .06: star.pose(w.b(at_) + V(0, -6, 0), big * q ** .7, 25 * (t - when) / .06)
    def do_act_dig(self, t, w):
        k = path([(0., 0.), (.07, 0.), (.17, .55), (.34, 1.35), (.42, 1.42), (.74, 1.42), (.80, 1.0), (.90, .28), (.97, 0.)], t); self.sand.pose(k, lerp(7.5, 10.4, ss(t, .08, .32)), .30, ((.08, .24, .85), (.745, .05, 1.12), (.80, .10, .6)), t)
