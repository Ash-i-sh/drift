"""Echo the Bat as one body: a round velvety head on a small furry body, thin glowing ears, and wings of real skin that she
wears as a coat. She hangs head down by her toes; the pictures are drawn the right way up and Drift turns them.
Everything starts in the body: head, ears and fingers are springs that come after it."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from body import *
from parts3d import *
import director
from props import Phones, Berry, Pad, paintwork
soft_rim(.62)
FURC, LIGHT, PINK, INK, DARK, WINGC = '#775fac', '#a78fdc', '#ffb0c8', '#241c3a', '#46366e', '#9c7fc4'
H = V(0, -.2, 9.0); NECK = V(0, .3, 4.3); MID = V(0, .5, .2); SIDES = (1, -1); HIP = V(1.6, .4, -3.3); GRIP = V(0, -.1, -8.6)
LAMPS = {o: V(*w) for o, w in ((bpy.data.objects['key'], (.45, 1, -.55)), (bpy.data.objects['fill'], (-.6, 1, .1)), (bpy.data.objects['rim'], (-.15, -1, -.6)))}


def daylight(down):
    """The light comes from above on the desktop. A picture that will be shown head down is lit from below."""
    for o, w in LAMPS.items(): o.rotation_euler = Vector(w * (-1, 1, -1) if down else w).to_track_quat('-Z', 'Y').to_euler()


def shape(whole=True):
    out = [((0, .2, 7.8), (5.2, 4.3, 3.75)), ((0, .2, 9.6), (4.1, 3.5, 2.7)), ((0, -2.8, 6.35), (1.95, 1.7, 1.35)), ((2.7, -1.7, 6.4), (1.9, 1.7, 1.5)), ((-2.7, -1.7, 6.4), (1.9, 1.7, 1.5))]
    if not whole: return melt('face', out, voxel=.12, smooth=5, rings=28)
    out += [((0, .5, .2), (3.9, 3.3, 4.6)), ((0, .3, 3.6), (3.6, 3.0, 2.5)), ((0, -.4, 1.9), (3.0, 2.7, 2.6))]
    for s in SIDES:
        out += [((2.0 * s, .7, 2.7), (2.1, 1.8, 1.8)), ((1.7 * s, .4, -3.0), (1.8, 1.8, 1.7))]
        for i in range(24): q = i / 23; r = lerp(1.15, .40, q ** .7); out.append(((1.6 * s, .4, -3.3 - 2.3 * q), (r, r, r)))
    return melt('echo', out, voxel=.12, smooth=5, rings=28)


def velvet(T, a, k0=.84, k1=1.14): return T.mix(T.step(T.tex('ShaderNodeTexNoise', 1.9).outputs['Fac'], .3, .72), lin(a, k0), lin(a, k1))
def coat(T):
    tone = attr(T, 'tone'); front = T.step(T.y, 1.0, -1.6); c = velvet(T, FURC)
    c = T.mix(T.mul(T.spot(-.9, 10.4, 1.7, 1.1, y=None), T.mul(front, .85)), c, lin(LIGHT)); c = T.mix(T.mul(T.mul(T.spot(0, 1.6, 2.2, 1.5, 1.05, 1.25), front), .85), c, lin('#b7a5e0'))     # the tuft on the brow, the ruff on the chest
    c = T.mix(T.mul(T.mul(T.spot(0, 6.2, 1.5, .8, 1.35, .8), front), .45), c, lin(LIGHT)); x = T.x; T.mirror(); c = T.mix(T.mul(T.mul(T.spot(3.7, 6.15, .75, .6), front), .42), c, lin('#e58fb8')); c = T.mix(T.mul(T.mul(T.spot(2.5, 8.05, 1.55, .5), front), .38), c, lin(DARK)); T.x = x
    c = T.mix(T.mul(T.step(tone, .45, 0.), .26), c, lin(DARK, .8)); c = T.mix(T.mul(T.step(tone, .6, 1.), .24), c, lin('#c9b8ef')); return c


def lit(material, k):
    """A little light of its own, in its own colours: skin this thin is never quite dark."""
    t = material.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None: return material      # the previewer has no materials
    c = b.inputs['Base Color'].links[0].from_socket; t.links.new(c, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = k; return material


def under():
    T = Tree('echo skin', rest=True); T.set(Base_Color=T.mix(.45, coat(T), lin('#1c1430')), Roughness=.9, Sheen_Weight=.3); return T.mat


JAW = V(0, -1.6, 5.4); EYE = V(2.5, -3.35, 8.0); NOSE = V(0, -4.90, 6.66)
def bare(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; d = np.minimum(np.hypot(x - EYE[0], z - EYE[2]) / 1.22, np.hypot(x, (z - NOSE[2]) / .72) / .86); return np.where(y > -1.2, 1., np.clip((d - .88) / .25, 0, 1))
def lips(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; return ss(np.hypot(np.maximum(0, x - 1.1), (z - 5.5) / 1.0), 1.0, .5) * (y < -1.2)


# ---------------------------------------------------------------- her wings
COAT = wing(hum=-100, fore=36, d3=-76, d4=-88, d5=-106, c3=-.6, c4=-.4, c5=.2, l3=.63, l4=.66, l5=.68, phi=78, kap=13.2, thumb=78, scallop=.12)
OPEN = wing(hum=36, fore=9, d3=-8, d4=-50, d5=-92, c3=-2.3, c4=-1.3, c5=-.3, phi=9, kap=.9, bil=.5, thumb=75, scallop=.17)
HALF = wing(hum=2, fore=38, d3=-48, d4=-68, d5=-92, c3=-1.4, c4=-.8, c5=0, l3=.86, l4=.88, l5=.9, phi=28, kap=3.6, bil=.3, thumb=80, scallop=.16)
NAP = wing(hum=57, fore=36, d3=-91, d4=-93, d5=-96, c3=-.2, c4=0, c5=.2, l3=1.16, l4=1.22, l5=1.30, phi=70, kap=10.2, thumb=120, scallop=.05, out=.12)
SHY = wing(hum=-42, fore=49, d3=-90, d4=-97, d5=-108, c3=-.2, c4=0, c5=.3, l3=.82, l4=.86, l5=.9, phi=76, kap=11.6, thumb=235, scallop=.08, out=.1)
HUG = wing(hum=-58, fore=26, d3=-108, d4=-104, d5=-100, c3=-.5, c4=0, c5=.3, l3=.62, l4=.66, l5=.7, phi=62, kap=13.2, thumb=55, out=.35, scallop=.12)
EAR = V(20, -4, 20, 0, 0)
D = dict(x=0., y=0., z=0., roll=0., yaw=0., pitch=0., stretch=1., fat=1., hx=0., hz=0., hroll=0., hyaw=0., hpitch=0., lookx=0., looky=0., lid=0., low=.12, brow=0., mw=1.25, ms=.42, mo=0., mx=0., er=EAR, el=EAR, wr=COAT, wl=COAT, nose=0., nosex=0.,
         feet=0., fr=V(0, 0, 0), fl=V(0, 0, 0), hr=1., hl=1., curl=.3, windx=0., windz=0., puff=0., esize=1.)
ears = lambda **k: {'er': EAR + V(*[k.get(n, 0) for n in ('lean', 'nod', 'turn', 'tip', 'tip2')]), 'el': EAR + V(*[k.get(n, 0) for n in ('lean', 'nod', 'turn', 'tip', 'tip2')])}
both = lambda v: dict(wr=v, wl=v)
def window(t, a, b, soft=.04): return ease((t - a) / soft) * (1 - ease((t - b) / soft))
def sniff(t, *spans, n=3): return sum(window(t, a, b, .02) * abs(math.sin(math.pi * n * clamp((t - a) / (b - a)))) for a, b in spans)


class BatEye(Eye):
    down = False
    def pose(self, at, turn=one, **k):
        was = self.lit
        if BatEye.down: self.lit = [(o, p * (-1, 1, -1), s) for o, p, s in was]      # the window shines from above, also when she hangs
        super().pose(at, turn, **k); self.lit = was


class Echo:
    FOOT = 6.0; PPU = 8; SAMPLES = 44; LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (0, 4.6, 32, 31), 'free': (0, 4., 62, 34), 'floor': (0, 6.2, 34, 27), 'wide': (0, 6.5, 62, 34), 'act-stretch': (0, 5.6, 62, 34), 'act-chirp': (4., 5.2, 50, 34), 'act-shake': (0, 5.5, 46, 35), 'cheer': (0, 6., 60, 34), 'greeting': (3, 7., 46, 36), 'pose-cheer': (0, 8.8, 58, 34), 'land': (0, 6.5, 62, 34), 'walk': (0, 6.5, 46, 28), 'pose-reach': (2, 7., 46, 32), 'pose-offer': (2, 6.5, 44, 28), 'pose-punch': (2, 6.5, 50, 28), 'pose-wind': (0, 7, 58, 34), 'aim': (3, 5.5, 46, 34), 'climb': (0, 3.6, 32, 33), 'sway': (0, 5., 42, 34)}
    SHINE = 420.
    TABLE = {'hang': ('rope', 60, 12), 'sway': ('rope', 15, 0), 'climb': ('rope', 20, 0), 'aim': ('rope', 12, 0), 'greeting': ('rope', 26, 14), 'cheer': ('rope', 20, 16), 'worried': ('rope', 24, 16), 'music': ('rope', 28, 25), 'work': ('rope', 28, 12), 'eat': ('rope', 28, 12), 'nap': ('rope', 32, 8),
             'drag': ('free', 14, 18), 'air': ('free', 14, 20), 'flight': ('free', 14, 22), 'land': ('floor', 12, 18), 'idle': ('floor', 40, 9), 'walk': ('floor', 20, 0), 'pose-cheer': ('floor', 14, 14), 'pose-offer': ('floor', 12, 8), 'pose-reach': ('floor', 12, 8), 'pose-punch': ('floor', 12, 10), 'pose-wind': ('floor', 12, 10), 'pose-crouch': ('floor', 12, 8), 'pose-sneak': ('floor', 8, 8),
             'act-chirp': ('rope', 54, 14), 'act-stretch': ('rope', 54, 14), 'act-shake': ('rope', 46, 17), 'act-peek': ('rope', 50, 13)}
    ENDS = {'land'}         # played once: the last picture is the end, not a neighbour of the first
    STIFF = {'air', 'flight', 'drag', 'climb', 'walk'}

    def __init__(self):
        S.cycles_curves.shape = 'RIBBONS'; S.cycles_curves.subdivisions = 2
        self.build(True); self.wings = {}; dark = lambda T, k=1.: T.mix(T.step(T.tex('ShaderNodeTexNoise', .9).outputs['Fac'], .3, .7), lin('#3d2d68', k), lin('#58418f', k))
        def out(T): c = T.mix(T.mul(attr(T, 'vein'), .45), dark(T), lin('#251a42')); c = T.mix(T.mul(attr(T, 'near'), .4), c, lin('#2c2050')); return T.mix(attr(T, 'root'), c, lin(FURC, .8))
        def inn(T): c = T.mix(T.mul(attr(T, 'vein'), .5), dark(T, 1.15), lin('#4a2352')); c = T.mix(T.mul(attr(T, 'near'), .35), c, lin(DARK)); return T.mix(attr(T, 'root'), c, lin(FURC, .8))
        def glow(T): c = T.mix(T.step(T.tex('ShaderNodeTexNoise', .6).outputs['Fac'], .3, .7), lin('#b98be0'), lin('#e79bd0')); c = T.mix(T.mul(attr(T, 'vein'), .8), c, lin('#8a2f58')); return T.mix(T.mul(attr(T, 'near'), .5), c, lin('#5d4690'))
        skin = sheet('wing skin', out, inn, glow, .42, .42, .3, .18, 5.); bone = plain('bone', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 2.).outputs['Fac'], .3, .7), lin('#33264f'), lin('#4d3c74')), .42, coat=.25, sheen=.25, sss=.15, bump=.2, bump_scale=7.); claw = plain('claw', lambda T: lin('#3a2f4a'), .2, coat=.9, sss=.1)
        for s in SIDES: self.wings[s] = Wing(s, skin, bone, claw, OPEN)
        near = lambda s: lambda p: ss(p[:, 0] * s, 3.2 + 4.6, 3.2 + .2) * ss(p[:, 2], -6.5, -3.5)
        for s, w in self.wings.items():
            for k, side in enumerate((w.sheet, w.sheet.other())): Fur(side, lambda T: T.mix(T.mul(T.step(attr(T, 'tone'), .5, 0.), .3), velvet(T, FURC), lin(DARK)), .42, 2400, .038, (s * .35, 0, -.3), .5, .5, .16, near(s), lambda p, s=s: .45 + .55 * ss(p[:, 0] * s, 6.5, 3.4), seed=20 + k)
        def inside(T): c = T.mix(attr(T, 'high'), lin('#f08cb2'), lin('#ffb9cf')); c = T.mix(T.mul(attr(T, 'vein'), .8), c, lin('#b8386c')); return T.mix(T.step(attr(T, 'edge'), .84, 1.), c, lin(FURC, .95))
        def back(T): return T.mix(T.step(attr(T, 'high'), 0., .8), lin(FURC, .9), lin(DARK))
        def through(T): c = T.mix(T.mul(attr(T, 'vein'), .9), lin('#ff9db4'), lin('#b8204e')); return T.mix(T.step(attr(T, 'edge'), .8, 1.), c, lin('#a04c80'))
        lobe = sheet('ear skin', back, inside, through, .42, .5, .2, .1, 6.); lit(lobe, .32); rim = plain('rim', FURC, .8, sheen=.5); self.ears = {s: Ear(s, lobe, rim, H + V(2.95 * s, .35, 1.25)) for s in SIDES}
        for s, e in self.ears.items():
            Fur(e.sheet, lambda T: velvet(T, '#6a5896'), .30, 1500, .036, (0, .1, .5), .4, .4, .12, lambda p, e=e: np.maximum(ss(self.edge_of(e, p), .74, .93), ss(p[:, 2], 2.2, .8)) * ss(p[:, 2], 7.6, 5.8), lambda p: 1 - .6 * ss(p[:, 2], 3.5, 6.5), seed=30)
            Fur(e.sheet.other(), lambda T: T.mix(attr(T, 'tone'), lin('#d9b7dd'), lin('#f4dcf0')), .60, 420, .032, (0, 0, .7), .4, .5, .2, lambda p, e=e: .45 * ss(self.edge_of(e, p), .8, 1.) * ss(p[:, 2], 4.6, 2.6) + ss(p[:, 2], 2.0, .8), None, seed=31)
        toe = plain('toe', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.).outputs['Fac'], .3, .7), lin('#4a3a70'), lin('#66528f')), .5, coat=.15, sss=.2, bump=.25, bump_scale=9.); self.feet = {s: Foot(s, toe, claw) for s in SIDES}
        self.tail = Tubes('tail', plain('tail', lambda T: T.mix(T.step(T.tex('ShaderNodeTexNoise', 3.5).outputs['Fac'], .3, .7), lin('#3a2c60'), lin('#544382')), .9, sheen=.4, bump=.35, bump_scale=14.), 1, 18, 14, (1, .1, .1))
        l = bpy.data.lights.new('glow', 'POINT'); l.color = (.42, .86, 1.); l.shadow_soft_size = 1.; self.glow = bpy.data.objects.new('glow', l); self.glow.visible_camera = False; S.collection.objects.link(self.glow)
        self.phones = Phones(5.45, -1.0, 3.7, H + V(0, .2, 0), 1.75, -1.5); self.berry = Berry(1.12); self.pad = Pad(.92); self.rings = Tubes('rings', self.ringwork(), 6, 48, 8, (0, 1, 0)); self.drops = Drops('drops', self.water(), 40); self.loose_things(); print('MADE', len(self.skin.rest))
    def edge_of(self, e, p): d = np.linalg.norm(p[:, None, ::1] - e.sheet.rest[None, ::7], axis=2).argmin(1); return np.abs(e.u).ravel()[::7][d]
    def ringwork(self): return paintwork('ring', '#4a68f2', .4, 0, .9)
    def water(self): T = Tree('water'); T.set(Base_Color=lin('#7fb6f2'), Roughness=.05, Coat_Weight=1., Specular_IOR_Level=.9); T.emit(lin('#8ec4ff'), .35); return T.mat
    def loose_things(self):
        for p in (self.phones, self.berry, self.pad, self.rings, self.drops): p.hide()
        if hasattr(self, 'glow'): self.glow.hide_render = True
    def shine(self, at, k=1.):
        """The light of a screen on her face."""
        self.glow.location = Vector([float(x) for x in at]); self.glow.data.energy = self.SHINE * k; self.glow.hide_render = False

    def build(self, whole):
        co, faces = shape(whole); self.body = b = Lump(MID, size=5.); self.headl = h = Lump(H, size=5.); self.jaw = j = Lump(JAW, size=2.); movers = {'body': b, 'head': h, 'jaw': j}; chin = lambda p: ss(p[:, 2], 5.62, 5.05) * ss(p[:, 1], -.9, -2.2) * ss(p[:, 2], 3.6, 4.3) * ss(np.abs(p[:, 0]), 2.9, 1.5); pulls = {'head': lambda p: ss(p[:, 2], 3.7, 5.4) * (1 - chin(p)), 'jaw': chin}
        if whole:
            for s in SIDES:
                movers[f'leg{s}'] = Limb(HIP * (s, 1, 1), (0, 0, -1), 2.3, .5); pulls[f'leg{s}'] = lambda p, s=s: ss(p[:, 2], -3.5, -4.5) * (p[:, 0] * s > 0)
        self.skin = k = Skin('echo' if whole else 'face', (co, faces), under(), movers, pulls, 12); self.m = k.movers
        longer = lambda p: (1 + .75 * np.exp(-((p[:, 0] / 2.4) ** 2 + ((p[:, 2] - 2.6) / 1.9) ** 2)) * (p[:, 1] < 0) - .22 * (p[:, 1] < -1.5) * (p[:, 2] > 4.6) + .7 * np.exp(-(((p[:, 0] + .4) / 1.1) ** 2 + ((p[:, 2] - 12.1) / .8) ** 2)) - .45 * ss(p[:, 2], -4.2, -5.4)) * (1 - .7 * lips(p))
        def comb(p): out = np.tile(V(0, .18, -.34), (len(p), 1)); f = p[:, 2] > 4.6; out[f] = np.stack([.16 * p[f, 0], .30 + 0 * p[f, 0], .05 + .10 * (p[f, 2] - 7.4)], 1); return out
        self.fur = Fur(k, coat, .48, 56000 if whole else 80000, .043 if whole else .027, comb, .42, .40, .13, bare, longer)
        lid = plain('lid', lambda T: T.mix(T.step(T.z, .40, .28), T.mix(T.step(T.tex('ShaderNodeTexNoise', 7.).outputs['Fac'], .3, .7), lin('#5d4a92'), lin('#7560aa')), lin('#1b1230')), .9, sheen=.25); under_ = plain('low lid', lambda T: lin('#5a4889'), .8, sheen=.3); self.size = 1.42
        self.eyes = {s: BatEye(f'eye{s}', self.size, self.iris(), lid, ((-.36, .40, .23), (.32, -.34, .10))) for s in SIDES}; self.mouth = Mouth(k, 0, 5.42, INK, lift=.20, line=.155)
        for e in self.eyes.values():
            if hasattr(e, 'low'): e.low.data.materials.clear(); e.low.data.materials.append(under_)
        wet = Tree('nose'); wet.mirror(); hole = wet.mul(wet.spot(.33, -.06, .17, .08, 1.25, .8), wet.step(wet.y, -.2, -.45)); wet.bump(wet.tex('ShaderNodeTexVoronoi', 9.).outputs['Distance'], .22, .03); wet.set(Base_Color=wet.mix(hole, wet.mix(wet.step(wet.z, -.4, .5), lin('#2c1c3a'), lin('#513a66')), lin('#08050e')), Roughness=.22, Coat_Weight=1., Coat_Roughness=.03, Subsurface_Weight=.05)
        self.nose = bake(ellipsoids('nose', [((0, 0, .05), (.62, .50, .50)), ((.42, .02, -.10), (.46, .42, .40)), ((-.42, .02, -.10), (.46, .42, .40)), ((0, -.1, -.28), (.24, .34, .30))], wet.mat, .05, 6)); ivory = plain('fang', '#fffdf6', .18, coat=.9, sss=.1)
        self.fangs = {s: bake(ellipsoids(f'fang{s}', cone((0, 0, .2), (0, -.06, -.78), .23, .035, .8, .03), ivory, .035, 3)) for s in SIDES}; self.spots = {s: k.spot(1.12 * s, 5.30) for s in SIDES}
    def iris(self):
        """Deep and wet: a wide pupil in a pale lilac ring with fine rays, darker towards its rim."""
        if 'echo eye' in bpy.data.materials: return bpy.data.materials['echo eye']
        z = self.size; T = Tree('echo eye'); T.x, T.z = T.mul(T.x, 1 / z), T.mul(T.z, 1 / z); r = T.math('SQRT', T.add(T.sq(T.x), T.sq(T.z))); a = T.math('ARCTAN2', T.z, T.x); w = T.n.new('ShaderNodeTexNoise'); w.noise_dimensions = '1D'; T.t.links.new(T.mul(a, 9.), w.inputs['W']); w.inputs['Scale'].default_value = 1.
        ray = T.step(w.outputs['Fac'], .3, .7); deep = T.mix(ray, lin('#4b2f92'), lin('#7a55c8')); lit = T.mix(ray, lin('#8f69dc'), lin('#c9a6ff')); c = T.mix(T.step(T.z, .35, -.55), deep, lit)      # light gathers at the bottom of an iris, away from the window
        c = T.mix(T.step(r, .70, .79), c, lin('#2c1b55')); c = T.mix(T.step(r, .785, .83), c, lin('#f3eefc')); c = T.mix(T.mul(T.step(T.z, .05, .85), .55), c, lin('#7a69a8')); c = T.mix(T.step(r, .575, .53), c, lin('#0c0716'))      # the rim of the iris, the white, the shade of the lid, the pupil
        T.set(Base_Color=c, Roughness=.24, Coat_Weight=.35, Coat_Roughness=.012, Specular_IOR_Level=.3); return T.mat

    # ------------------------------------------------ one moment: numbers in, body out
    def settle(self, row, fn, rest):
        """The numbers of a whole loop, with everything that hangs on something else coming after it."""
        n = 192; loops = row not in director.ENDS | self.ENDS; sec = director.seconds(row, self.table_) if self.table_[row][2] else .8; raw = [{**D, **rest, **fn(i / n if loops else i / (n - 1))} for i in range(n)]; A = {k: np.array([r[k] for r in raw], float) for k in D}
        if not loops: return lambda t: {k: v[min(n - 1, round(t * (n - 1)))] for k, v in A.items()}
        f = lambda x, hz, d: follow(x, sec, hz, d).rows
        for a, b, hz in (('roll', 'hroll', 4.5), ('pitch', 'hpitch', 4.8), ('yaw', 'hyaw', 4.8)): A[b] = f(A[a] + A[b], hz, .5) - A[a]
        tot, nod, Z, X = A['roll'] + A['hroll'], A['pitch'] + A['hpitch'], A['z'] + A['hz'] + 9 * (A['stretch'] - 1), A['x'] + A['hx'] + .15 * (A['roll'] + A['hroll'] * .5); lr, lp, lz, lx = (np.clip(f(q, 3.1, .22) - q, -m, m) for q, m in ((tot, 45), (nod, 40), (Z, 2.5), (X, 2.5)))
        for s, k in ((1, 'er'), (-1, 'el')):
            e = f(A[k], 6.5, .42); A[k] = e + np.stack([np.clip(s * .8 * lr + s * 4 * lx - 11 * lz, -30, 30), np.clip(.8 * lp, -30, 30), 0 * lr, np.clip(1.6 * lr + 9 * lx - s * 14 * lz, -48, 48), np.clip(1.5 * lp - 8 * lz, -45, 45)], 1)
        if row not in self.STIFF:
            hz = np.array([5.5, 5.0, 3.3, 3.7, 4.2, 3.0, 3.2, 3.4, 5., 5., 5., 4.6, 4.6, 3.6, 6., 5., 6., 6.]); dm = np.array([.6, .5, .36, .38, .4, .4, .4, .4, .8, .8, .8, .6, .6, .28, .7, .4, .8, .8])
            for s, k in ((1, 'wr'), (-1, 'wl')):
                A[k] = np.stack([f(A[k][:, i], hz[i], dm[i]) for i in range(len(NAMES))], 1); w = np.clip(-s * .35 * lr - s * 2.2 * lx, -9, 9); A[k][:, 2] += w; A[k][:, 3] += .8 * w; A[k][:, 4] += .6 * w
        q = {k: at(v) for k, v in A.items()}; return lambda t: {k: v(t) for k, v in q.items()}

    def show(self, o, kind):
        """Moves everything to where these numbers say, and gives back the points for the app."""
        BatEye.down = down = kind == 'rope'; daylight(down); b, h = self.body, self.headl; turn = ry(o['roll']) @ rz(o['yaw']) @ rx(o['pitch']); b.pose(MID + V(o['x'], o['y'], o['z']), turn, o['stretch'], (0, 0, 0), o['fat']); neck = b(NECK); ht = turn @ ry(o['hroll']) @ rz(o['hyaw']) @ rx(o['hpitch']); h.pose(neck + ht @ (H - NECK) + V(o['hx'], 0, o['hz']), ht); self.turn, self.ht = turn, ht; m_ = o['mo']; self.jaw.pose(h(JAW) + ht @ V(0, .10 * m_, -.72 * m_), ht @ rx(9 * m_))
        ank = {}; kne = {}; fturn = rz(o['yaw'] * .8 if kind == 'floor' else o['yaw'] * .3)
        for s, off, hold in ((1, o['fr'], o['hr']), (-1, o['fl'], o['hl'])):
            hip = b(HIP * (s, 1, 1))
            if down: a = GRIP + V(s * .62 + s * .5 * (1 - hold), .45 - .5 * (1 - hold), (-.35 if s > 0 else .95)) + off
            elif kind == 'floor': a = V(0, 0, 0) + fturn @ V(s * 1.65, .1, 0) + V(o['feet'], 0, -self.FOOT + .82) + off; hold = 0
            else: a = hip + turn @ (V(s * .35, .3, -3.0) + off); hold = 0
            ank[s] = a; pole = (hip + a) / 2 + turn @ V(s * .5, -1.6, 0); kn, _ = knee(hip, a, max(1.6, np.linalg.norm(a - hip) * .52), max(1.6, np.linalg.norm(a - hip) * .52), pole); kne[s] = kn; self.m[f'leg{s}'].pose([hip, kn, a], turn); self.feet[s].pose(a, hold, 1. if kind == 'floor' else 0., fturn if kind == 'floor' else turn, o['curl'])
        self.ank = ank; self.skin.pose(); k = 1 / math.sqrt(o['stretch']); sq = np.array((k * o['fat'], k * o['fat'], o['stretch'])); solids = [(b(V(0, .5, .2)), turn, np.array((3.95, 3.4, 4.7)) * sq + .32), (b(V(0, -.2, 2.4)), turn, np.array((3.2, 2.9, 2.8)) * sq + .3), (h(V(0, .2, 7.8)), ht, V(5.2, 4.3, 3.8) + .4), (h(V(0, .2, 9.6)), ht, V(4.1, 3.5, 2.7) + .4), (h(V(0, -2.9, 6.3)), ht, V(2.0, 1.9, 1.5) + .4), *((h(V(2.75 * s, -1.7, 6.4)), ht, V(1.95, 1.75, 1.55) + .5) for s in SIDES), (h(V(0, -.45, 7.95)), ht, V(5.75, 5.38, 3.7))]
        for s, w in self.wings.items(): self.wings[s].pose(o['wr'] if s > 0 else o['wl'], b, ank[s], solids, kne[s])
        for s, e in self.ears.items(): e.pose(o['er'] if s > 0 else o['el'], h, o['esize'])
        root = b(V(0, .9, -3.3)); end = GRIP + V(.05, .8, 1.30); self.tail.pose([bow(root, (root + end) / 2 + turn @ V(0, .35, 0), end, 18)], [np.linspace(1.35, .50, 18)]) if down else self.tail.hide()      # hanging, her tail closes the gap between the legs
        self.fur.wind = V(o['windx'], 0, o['windz'] + (.12 if down else -.10)); self.fur.puff = o['puff']; self.face(o); r = self.wings[1]; return dict(head=(*(h(H)[[0, 2]]), lean(ht)), carry=r.tip, shoulder=b(Wing.S))
    def face(self, o):
        h, ht = self.headl, self.ht
        for s, e in self.eyes.items(): e.pose(h(EYE * (s, 1, 1)), ht @ rz(10 * s), look=(o['lookx'] - 6 * s, o['looky']), lid=max(.07, o['lid']), low=o['low'], tilt=o['brow'] * s)
        self.mouth.shape(o['mw'], o['ms'], o['mo'], o['mx'], 0.); n = o['nose']; self.nose.matrix_world = matrix(h(NOSE + V(o['nosex'], -.05 * n, .16 * n)), ht @ rx(-8 * n), (1 + .10 * n, 1., 1 - .06 * n))
        for s, f in self.fangs.items(): p, _ = self.skin.place(self.spots[s], .22); f.matrix_world = matrix(p[0] + ht @ V(0, 0, .02), ht @ ry(-4 * s))
    def push(self):
        self.skin.push()
        for x in (*self.wings.values(), *self.ears.values(), *self.feet.values(), self.tail, self.rings, self.drops): x.push()
    def out(self, p): return self.body.at + self.turn @ (np.asarray(p, float) - MID)
    def onhead(self, p): return self.headl(H + V(*p))

    def pose(self, row, t):
        if not hasattr(self, 'made'): self.rows()
        fn, rest, extra = self.made[row]; key = row
        if key not in self.done: self.done[key] = self.settle(row, fn, rest)
        kind = self.table_[row][0]; o = self.done[key](t % 1 if row not in director.ENDS | self.ENDS else t); self.loose_things(); a = self.show(o, kind)
        if extra: extra(t, o)
        if kind == 'rope': a.update(grip=GRIP, slack=1.6)
        return a

    def rows(self):
        from moves import moves
        self.table_ = {**director.ROWS, **self.TABLE}; self.done = {}; self.made = moves(self); return self.made

    # ------------------------------------------------ her face for the notch
    def head(self, OUT):
        was = dict(self.__dict__); hid = {o.name: o.hide_render for o in bpy.data.objects}
        try: self.notch(OUT)
        finally:
            for x in bpy.data.objects: x.is_holdout = False; x.hide_render = hid.get(x.name, True)     # and she is whole again
            self.__dict__.clear(); self.__dict__.update(was)
    def notch(self, OUT):
        import json
        for o in list(bpy.data.objects):
            if o.type != 'LIGHT' and o != CAM: o.hide_render = True
        mine = {**self.ears}; self.build(False); self.ht = one; self.headl.pose(); self.jaw.pose(); self.skin.pose(); self.skin.push(); daylight(False); BatEye.down = False
        for s, e in mine.items():
            e.pose(V(30, -4, 16, 0, 0), self.headl, .74); e.push(); e.sheet.o.hide_render = e.rim.o.hide_render = False
            for r in e.sheet.riders: r.o.hide_render = False
        c = H; PPU = 26; W, Hh = 15, 14.4; left, top = frame(0, c[2] + .4, W, Hh, PPU); top += c[2]
        for lid, n in ((0., 'head'), (1., 'head-shut')): self.face({**D, 'lid': lid, 'looky': 1}); self.skin.dirty = True; self.skin.push(); shoot(os.path.join(OUT, n + '.png'), 160)
        for x in bpy.data.objects:
            if not x.hide_render: x.is_holdout = True
        self.phones.pose(self.headl); shoot(os.path.join(OUT, 'headphones.png'), 96); json.dump(dict(left=left, top=top, ppu=PPU), open(os.path.join(OUT, 'heads.json'), 'w'))


if __name__ == '__main__': director.run(Echo())
