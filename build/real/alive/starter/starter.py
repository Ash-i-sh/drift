"""The starter: a small round furry friend with floppy ears, two arms and two legs. Copy it with

    python build/real/alive/make.py new my-friend

and change it step by step: first the shape and the colours, then the moves. The guide is characters/LIVING_CHARACTERS.md.

One unit is one pixel of the pixel drawing. In here x points right, y away from you and z up, so the FRONT is at NEGATIVE y.
0, 0, 0 is the middle of the character. The floor is at z = -FOOT."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rig'))
from body import *          # Lump, Limb, Skin, Fur, Eye, Mouth and all of studio.py and motion.py
from props import Phones, Berry, Pad
import director

# ------------------------------------------------ 1. colours
FUR, PALE, DARK, CHEEK, INK, IRIS = '#e79a5b', '#fbe6c8', '#a85f34', '#ff8f8a', '#2a1a16', '#6fb7a0'

# ------------------------------------------------ 2. measurements
SIDES = (-1, 1)                                        # -1 is his arm on the left of the picture: it holds the rope. 1 is the free one
SHOULDER = {s: V(4.1 * s, -.4, 1.2) for s in SIDES}    # a little inside the body, so the arm grows out of it
HIP = {s: V(2.5 * s, -.3, -3.6) for s in SIDES}
EAR = {s: V(3.1 * s, .5, 3.9) for s in SIDES}
ARM, LEG, EARS = 9.0, 4.7, 5.0                         # lengths
GRIP = V(-3.2, -1.6, 9.0)                              # where the fist holds the rope. It is the same in every rope picture
EYE = {s: V(2.2 * s, -3.55, 1.5) for s in SIDES}


def shape(limbs=True):
    """Soft balls, melted into ONE skin: (middle, radii). In rest the arms point sideways and the legs down."""
    balls = [((0, 0, 0), (5.5, 4.6, 5.4)), ((0, -.2, -1.6), (5.8, 4.8, 4.4))]
    def tube(root, way, length, radii):
        for i in range(61):
            k = i / 60; r = float(np.interp(k, *zip(*radii))); balls.append((tuple(root + V(*way) * length * k), (r, r, r)))
    for s in SIDES:
        tube(EAR[s], (.28 * s, 0, .96), EARS, [(0, 1.3), (.3, 1.05), (.7, 1.15), (1, .7)])
        if limbs:
            tube(SHOULDER[s], (s, 0, 0), ARM, [(0, 1.35), (.3, 1.1), (.8, .95), (.92, 1.2), (1, 1.1)])
            tube(HIP[s], (0, 0, -1), LEG, [(0, 1.6), (.5, 1.3), (.85, 1.35), (1, 1.1)])
    return melt('friend', balls, voxel=.12, smooth=6, rings=24)


def coat(T):
    """The colour of the fur, painted on the resting body. T.spot(x, z, radius, softness) is an oval on the front."""
    front = T.step(T.y, -.5, -2.2)
    c = T.mix(T.step(T.tex('ShaderNodeTexNoise', 1.6).outputs['Fac'], .3, .7), lin(FUR, .86), lin(FUR, 1.08))      # never one flat colour
    c = T.mix(T.mul(T.spot(0, -2.6, 3.0, .7), front), c, lin(PALE))                                                 # belly
    c = T.mix(T.step(T.z, 7.4, 8.8), c, lin(DARK))                                                                  # tips of the ears
    T.mirror()                                                                                                      # from here on one mark makes a pair
    c = T.mix(T.mul(T.mul(T.spot(3.7, -.5, .8, .5), front), .75), c, lin(CHEEK))
    c = T.mix(T.step(T.x, 10.9, 11.8), c, lin(PALE))                                                                # hands: not like the ears, or the arm on the rope reads as a third one
    return T.mix(T.mul(T.step(T.z, -7.2, -7.9), T.step(T.x, 5., 4.4)), c, lin(DARK))                                # feet


def bald(p):
    """Where no hair grows: round the eyes. Round the mouth it is only shorter, see `long`."""
    d = np.hypot(np.abs(p[:, 0]) - 2.2, p[:, 2] - 1.5); return np.where(p[:, 1] > -1.5, 1., np.clip((d - 1.0) / .3, 0, 1))


def long(p):
    mouth = ss(np.hypot(p[:, 0], (p[:, 2] + 1.2) * 1.2), 1.9, .9) * (p[:, 1] < -1.5)
    return (1 - .7 * mouth) * np.where((np.abs(p[:, 0]) > 5.5) | (p[:, 2] < -6), .7, 1.)


class Friend:
    FOOT = 9.4                 # FOOT of the body in app/kinds.py. "climber" has 9.4
    PPU = 9                    # pixels per unit of the finished pictures: about three times what you see on the desktop
    SAMPLES = 48               # more costs time and shows no difference at that size
    LOOK = float(os.environ.get('LOOK', 10))
    WINDOW = {'rope': (0, 0, 32, 32), 'free': (0, 0, 32, 32), 'floor': (0, 0, 32, 28)}      # middle x, middle z, width, height
    TABLE = {'walk': ('floor', 24, 0)}      # rows with another number of pictures than usual, see ROWS in rig/director.py

    # ------------------------------------------------ 3. the body
    def __init__(self):
        soft_rim(.5); S.cycles_curves.shape = 'RIBBONS'
        body, faces = shape(); self.lump = Lump((0, 0, 0), size=5.5); movers = {'body': self.lump}; pulls = {}
        self.arm, self.leg, self.ear = {}, {}, {}
        for s in SIDES:
            for name, store, root, way, length, soft in (('arm', self.arm, SHOULDER[s], (s, 0, 0), ARM, .8), ('leg', self.leg, HIP[s], (0, 0, -1), LEG, .6), ('ear', self.ear, EAR[s], (.28 * s, 0, .96), EARS, 1.)):
                store[s] = movers[f'{name}{s}'] = Limb(root, way, length, soft)
                pulls[f'{name}{s}'] = self.pull(root, unit(way), .8 if name == 'ear' else 1.4)
        under = Tree('skin', rest=True); under.set(Base_Color=under.mix(.5, coat(under), lin(INK)), Roughness=.9)
        self.skin = Skin('friend', (body, faces), under.mat, movers, pulls, soften=16)
        self.fur = self.hairs(self.skin); print('points in the skin:', len(body))
        lid = plain('lid', lambda T: T.mix(T.step(T.z, .40, .28), lin(FUR, .48), lin(INK)), .9, sheen=.25); wet = glossy_eye(INK, iris=IRIS, pupil_r=.56, ring=INK, size=1.2)
        self.eyes = {s: Eye(f'eye{s}', 1.2, wet, lid) for s in SIDES}
        self.mouth = Mouth(self.skin, 0, -1.1, INK, lift=.22, line=.17)
        self.phones = Phones(5.5, .8, 5.6); self.berry = Berry(1.); self.pad = Pad(.8)

    @staticmethod
    def pull(root, way, clear):
        """How strongly a limb pulls at every point of the skin: not at all in the body, fully outside, soft in between."""
        def weight(p): d = p - root; along = d @ way; off = np.linalg.norm(d - along[:, None] * way, axis=1); return ss(along, .3, .3 + clear) * ss(off, 2.3, 1.5)
        return weight

    @staticmethod
    def hairs(skin): return Fur(skin, coat, .55, 90000, .033, comb=(0, .15, -.4), density=bald, longer=long)

    # ------------------------------------------------ 4. one picture: from a few wishes to a whole body
    def rows(self):
        self.moves = {n: getattr(self, n.replace('-', '_')) for n in director.ROWS}; return self.moves

    def pose(self, row, t):
        kind, count, fps = {**director.ROWS, **self.TABLE}[row]; self.kind = kind; wish = lambda u: {**dict(at=(0, 0, 0), roll=0, yaw=0, pitch=0, stretch=1.), **self.moves[row](u)}
        o = wish(t); at, turn = V(*o['at']), ry(o['roll']) @ rz(o['yaw']) @ rx(o['pitch'])
        # Everything loose comes later than the body: a weight on a spring chases it. This is what makes him one body and not parts.
        if row in director.ENDS or row in director.ONCE: late = V(2.2 * o['roll'], 0) if row == 'sway' else V(o['roll'], o['at'][2])
        else: late = follow(lambda u: V(wish(u)['roll'], wish(u)['at'][2]), director.seconds(row), hz=2.2, damping=.28)(t)
        tilt, sink = (late[0] - o['roll']) * 1.0, late[1] - o['at'][2]
        self.lump.pose(at, turn, o['stretch']); out = lambda p: at + turn @ V(*p)      # a place on the body, turned with it

        def limb(part, root, end, a, b, pole): start = self.lump(root); joint, end = knee(start, end, a, b, pole); part.pose([start, joint, end], turn); return end
        # The free hand: where the move wants it, or hanging down and a little late.
        hang = {s: self.lump(SHOULDER[s]) + V(1.9 * s + .10 * tilt, -.8, -7.6 + .8 * sink) for s in SIDES}
        want = {1: out(o['hand']) if 'hand' in o else hang[1], -1: out(o['other']) if 'other' in o else hang[-1]}
        if kind == 'rope': want[-1] = GRIP
        if 'climb' in o: want = {s: GRIP + V(0, 0, dz) + V(1.6 * off * s, -1.2 * off, 0) for s, (dz, off) in o['climb'].items()}
        hands = {s: limb(self.arm[s], SHOULDER[s], want[s], ARM / 2, ARM / 2, at + V(*o.get('elbow', {}).get(s, (12 * s, 3, -4)))) for s in SIDES}
        for s in SIDES:
            if kind == 'floor': dx, dy, up = o.get('steps', {}).get(s, (0, 0, 0)); foot = V(2.9 * s + dx, -.5 + dy, -self.FOOT + 1.45 + up)      # 1.45: half a foot and its fur, so the soles and not the ankles stand on the floor
            else: tuck = o.get('tuck', 0.); foot = self.lump(HIP[s]) + V(.5 * s + .06 * tilt + .5 * sin(t, .2 + .5 * (s > 0)), -.9 - 1.6 * tuck, -4.5 + 1.6 * tuck + .5 * sink)
            limb(self.leg[s], HIP[s], foot, LEG / 2, LEG / 2, foot + V(.4 * s, -9, 3))
            lean_ = 46 * s + 1.5 * tilt + o.get('ears', 0) * s; root = self.lump(EAR[s]); mid = root + turn @ ry(lean_) @ V(0, 0, EARS * .5); self.ear[s].pose([root, mid, mid + turn @ ry(lean_ * 1.5 + 1.6 * tilt + 26 * s) @ rx(8 * sink) @ V(0, 0, EARS * .5)], turn)
        self.skin.pose(); self.fur.wind = V(-.02 * tilt, 0, -.12 - .1 * sink)
        for s in SIDES: self.eyes[s].pose(self.lump(EYE[s]), turn, o.get('look', (0, 0)), max(.08, o.get('lid', 0.)), o.get('low', .1), o.get('brow', 0.) * s)
        self.mouth.shape(*o.get('mouth', (1.2, .6, 0.)))
        for thing in (self.phones, self.berry, self.pad): thing.hide()
        if row == 'music': self.phones.pose(self.lump)
        if row == 'eat' and (size := o['food']) > .05: self.berry.pose(hands[1] + turn @ V(-.5, -1.1, .5), turn, size)
        if row == 'work': self.pad.pose(hands[1] + turn @ V(-1.6, -1.2, .8), turn @ rx(24))
        points = dict(head=(*at[[0, 2]], lean(turn)), carry=hands[1], shoulder=self.lump(SHOULDER[1]))
        if kind == 'rope': points.update(grip=GRIP, slack=5.)
        return points

    def push(self): self.skin.push()

    # ------------------------------------------------ 5. the moves. t runs from 0 to 1. sin(t, late, times) comes back to where it began
    # at: where the body is; roll: + leans right; yaw: + looks right; pitch: + looks up; stretch: breath and squash; hand: the free hand, on the body
    def hang(self, t):
        look = curve([(.05, -24), (.34, -22), (.54, 24), (.86, 22)], t); breath = sin(t, .1, 2)
        return dict(at=(-.3, 0, .12 * sin(t, .05, 2)), roll=-7 + 3 * sin(t), yaw=6 + .3 * look, pitch=1.5 * breath, stretch=1.02 + .018 * breath, look=(look, 2), lid=blink(t, .44, .94))
    def sway(self, t):
        s = 2 * t - 1; return dict(at=(1.2 * s, 0, .3 * abs(s)), roll=-15 * s, yaw=4 - 12 * s, stretch=1.02 + .03 * abs(s), look=(-20 * s, 2), mouth=(1.1, .4, .5 * max(0, abs(s) - .4)))
    def climb(self, t):
        # Hand over hand. While a hand holds, it goes down exactly as far as the rope comes in: PULL units in the share HOLD of the loop, so cycle = PULL / HOLD.
        PULL, HOLD = 4.8, .6
        def hold(u): u %= 1; k = (u - HOLD) / (1 - HOLD); return (1.2 - PULL * u / HOLD, 0.) if u <= HOLD else (1.2 - PULL + PULL * ease(k), math.sin(math.pi * k))
        w = sin(t, .1); return dict(at=(-2.6 + .3 * w, 0, -.6 + .35 * sin(t, .1, 2)), roll=6 * w, yaw=30 + 8 * w, pitch=8, stretch=1.03 + .04 * sin(t, .12, 2), look=(-8, 24), mouth=(.9, .2, .25), tuck=.4 + .4 * sin(t, .3, 2), climb={-1: hold(t), 1: hold(t + .5)})
    def aim(self, t):
        a = R(lerp(10, 110, t)); reach = SHOULDER[1] + V(math.sin(a), -.35, -math.cos(a)) * 8.2
        return dict(roll=lerp(-4, -9, t), yaw=20, pitch=lerp(-6, 8, t), look=(20, lerp(-22, 20, t)), hand=reach, mouth=(.9, .3, .1), low=.25)
    def greeting(self, t):
        w = sin(t, 0, 3); return dict(at=(-.2, 0, .2 * sin(t, .1, 3)), roll=-9 + 2 * w, yaw=8, look=(8, 5), lid=blink(t, .8), low=.4, mouth=(1.3, .6, .8), hand=(9.4 + 1.5 * w, -2.6, 7.4 - .5 * abs(w)))
    def cheer(self, t):
        up = .5 - .5 * math.cos(TAU * 2 * t); return dict(at=(-.2, 0, -1 + 1.6 * up), roll=-7 + 5 * sin(t), pitch=8 * up, stretch=.95 + .1 * up, look=(0, 10), low=.5, mouth=(1.4, .6, .7 + .5 * up), hand=(6.5, -2.4, 6 + 3 * up), tuck=.8 * (1 - up))
    def worried(self, t):
        shake = math.sin(TAU * 7 * t); side = curve([(.05, -1), (.4, -1), (.5, 1), (.92, 1)], t)
        return dict(at=(-.2 + .10 * shake, 0, 0), roll=-7 + 1.2 * shake, yaw=8 * side, pitch=-5, stretch=.96, look=(30 * side, 0), brow=16, low=0, lid=blink(t, .45), mouth=(.8, -.35, .12), hand=(2.4, -5.8, -1.8 + .12 * shake), tuck=.8, ears=26)
    def music(self, t):
        beat = abs(math.sin(TAU * t)); side = sin(t, .02); return dict(at=(-.2 + .7 * side, 0, -.8 + .8 * beat), roll=-6 + 9 * side, yaw=7 * side, pitch=-4 + 6 * beat, stretch=.95 + .08 * beat, look=(8 * side, 0), low=.5, lid=curve([(.3, 0), (.38, 1), (.62, 1), (.7, 0)], t), mouth=(1.3, .5, .2 + .5 * beat), hand=(8 + side, -3.4, -.4 + 4 * beat))
    def work(self, t):
        line = curve([(0, -1), (.4, 1), (.48, -1), (.9, 1), (.97, -1)], t); return dict(roll=-6, yaw=4 + 3 * line, pitch=-9, look=(9 + 10 * line, -24), lid=max(.15, blink(t, .44)), mouth=(.8, .25, 0), hand=(3.4, -6.2, -1.6 + .15 * sin(t, 0, 4)))
    def eat(self, t):
        up = curve([(0, 0), (.2, 1), (.34, 1), (.5, 0), (.95, 0)], t); chew = max(0, curve([(.36, 0), (.42, 1), (.88, 1), (.97, 0)], t)) * abs(math.sin(TAU * 3 * t))
        return dict(roll=-7, yaw=5, pitch=-4 + 6 * up, stretch=1.02 - .035 * chew, look=(4, lerp(-20, -6, up)), lid=blink(t, .62), low=.2, mouth=(1.1 - .3 * chew, .4, curve([(.08, .1), (.2, 1.2), (.3, 1.2), (.36, 0), (.92, 0)], t) + .2 * chew), hand=(lerp(5.6, 1.6, up), lerp(-4.4, -5.6, up), lerp(-3.4, -1.6, up)), food=1. if t < .33 else 0. if t < .86 else (t - .86) / .14)
    def nap(self, t):
        b = sin(t, .1); return dict(at=(-.2, 0, -.5 + .15 * b), roll=-11 + b, yaw=6, pitch=-14 + 2 * b, stretch=1.02 + .025 * b, lid=1, low=.3, mouth=(.6, .2, .15 + .12 * max(0, b)), ears=22)
    def drag(self, t): return dict(at=(0, 0, .15 * sin(t, 0, 2)), roll=4 * sin(t), yaw=5 * sin(t, .1), stretch=1.04, look=(12 * sin(t), 8), brow=6, mouth=(1., .2, .4), hand=(8.6, -2, -1.5 + 1.4 * sin(t, .1)), other=(-8.6, -2, -1.5 + 1.4 * sin(t, .5)))
    def air(self, t): return dict(at=(0, 0, .2 * sin(t, 0, 2)), roll=4 * sin(t), pitch=6, stretch=1.07, look=(0, -16), brow=10, mouth=(.9, .1, 1.1), hand=(9.4, -1.8, 4.6 + 1.5 * sin(t, .1, 2)), other=(-9.4, -1.8, 4.6 + 1.5 * sin(t, .6, 2)), tuck=.5, ears=-30)
    def idle(self, t):
        look = curve([(.05, -24), (.35, -22), (.55, 24), (.88, 22)], t); w = sin(t, .05); breath = sin(t, .1, 2)
        return dict(at=(.35 * w, 0, -.15 + .1 * breath), roll=2 * w, yaw=.35 * look, stretch=1 + .02 * breath, look=(.7 * look, 2), lid=blink(t, .45, .95))
    def walk(self, t):
        # One loop is 23.92 units of ground, whatever the number of pictures. A foot that is down goes back at exactly that pace, or he slides.
        GROUND, STEPS, DOWN = 23.92, 3, .56; stride = GROUND / STEPS * DOWN
        def foot(u): u %= 1; k = (u - DOWN) / (1 - DOWN); return (stride * (.5 - u / DOWN), 0, 0) if u < DOWN else (stride * (ease(k) - .5), 0, 1.5 * math.sin(math.pi * k))
        u = t * STEPS; arm = 3.4 * sin(u); return dict(at=(.5, 0, -.45 + .3 * sin(u, .05, 2)), roll=6 + 2 * sin(u, .1), yaw=38 + 5 * sin(u), stretch=1 + .03 * sin(u, .1, 2), look=(8, 2), mouth=(1.2, .5, .3), steps={1: foot(u), -1: foot(u + .5)}, hand=(6.4, -1.5 + arm, -4.6), other=(-6.4, -1.5 - arm, -4.6))
    def land(self, t):
        # Down first, then a little too high, then still: a spring that dies away. Picture 0 is the moment the soles touch the floor.
        y = -math.exp(-5 * t) * math.sin(TAU * 1.5 * t); return dict(at=(0, 0, .1 + 2.6 * y), pitch=5 * y, stretch=1 + .12 * y, look=(0, -10 * (1 - t)), lid=path([(0, 0), (.1, .7), (.3, .7), (.45, 0)], t), mouth=(1., .4, .7 * (1 - t)), hand=(8.4, -2, lerp(3.4, -4.6, ease(t * 1.6))), other=(-8.4, -2, lerp(3.4, -4.6, ease(t * 1.6))))
    def still(self, t, **more): b = sin(t, .1); return {**dict(at=(0, 0, .08 * b), stretch=1 + .02 * b, lid=blink(t, .6)), **more}
    def pose_cheer(self, t): up = .5 - .5 * math.cos(TAU * 2 * t); h = 1.2 * up; return dict(at=(0, 0, -.6 + 1.6 * up), roll=4 * sin(t), stretch=.95 + .1 * up, look=(0, 10), low=.5, mouth=(1.4, .6, .7 + .5 * up), hand=(6.8, -2.4, 5.6 + 3 * up), other=(-6.8, -2.4, 5.6 + 3 * up), steps={1: (0, 0, h), -1: (0, 0, h)})
    def pose_offer(self, t): return self.still(t, yaw=14, look=(16, -2), low=.35, mouth=(1.3, .6, .3), hand=(9.2, -4.6, .4))
    def pose_reach(self, t): return self.still(t, roll=5, yaw=12, pitch=9, look=(14, 22), mouth=(1., .4, .4), hand=(7.4, -3, 7.6))
    def pose_punch(self, t): return self.still(t, at=(1, 0, -.2), roll=8, yaw=34, lid=.2, brow=-14, mouth=(1., .1, .4), hand=(8.6, -7, 1), other=(-5, -5.4, -1))
    def pose_wind(self, t): j = sin(t, 0, 3); return self.still(t, at=(-.8, 0, .1), roll=-9, pitch=8, brow=14, low=0, look=(10, -8), mouth=(.7, -.1, .9 + .1 * j), hand=(7.6, -3, 5.4 + .2 * j), other=(-7.6, -3, 5.4 - .2 * j), ears=-20)
    def pose_crouch(self, t): return self.still(t, at=(0, 0, -1.5), stretch=.93, look=(10 * sin(t), 10), mouth=(1., .4, .1), hand=(5.6, -4.4, -4.4), other=(-5.6, -4.4, -4.4))
    def pose_sneak(self, t): a, b = max(0, sin(t)), max(0, sin(t, .5)); return self.still(t, at=(.3, 0, -.1), yaw=30, roll=4, lid=.2, low=.4, look=(16, -3), mouth=(.7, .4, 0), hand=(4.4, -5, 1 + .3 * a), other=(-4.4, -5, 1 + .3 * b), steps={1: (0, 0, 1.1 * a), -1: (0, 0, 1.1 * b)})

    # ------------------------------------------------ 6. the face in the notch: the same skin once more, without arms and legs
    def head(self, folder):
        self.skin.o.hide_render = self.fur.o.hide_render = self.mouth.o.hide_render = True
        self.skin = Skin('face', shape(False), self.skin.o.data.materials[0], {'body': Lump((0, 0, 0), size=5.5)}); self.fur = self.hairs(self.skin)
        self.mouth = Mouth(self.skin, 0, -1.1, INK, lift=.22, line=.17); self.mouth.shape(1.2, .6, 0.); self.skin.pose(); self.skin.push()
        for thing in (self.phones, self.berry, self.pad): thing.hide()
        ppu = 24; left, top = frame(0, 1.8, 14, 17, ppu)
        for name, lid in (('head', .08), ('head-shut', 1.)):
            for s in SIDES: self.eyes[s].pose(EYE[s], one, (0, 2), lid, .1)
            shoot(os.path.join(folder, name + '.png'), 128)
        for o in bpy.data.objects:
            if not o.hide_render: o.is_holdout = True          # only the headphones stay visible, cut out where the head is in front
        self.phones.pose(Lump((0, 0, 0), size=5.5)); shoot(os.path.join(folder, 'headphones.png'), 96)
        json.dump(dict(left=left, top=top, ppu=ppu), open(os.path.join(folder, 'heads.json'), 'w'))


if __name__ == '__main__': director.run(Friend())
