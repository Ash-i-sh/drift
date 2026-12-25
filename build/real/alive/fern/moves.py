"""What Fern does. Every move is a function of t (0 to 1) that says what she wants; the springs in fern.py make her late."""
import random
from motion import *
SIDES = (-1, 1); GRIP = V(-4.4, .9, 11.0)


def pulse(t, a, w): return math.exp(-(((t - a + .5) % 1 - .5) / w) ** 2)
def ring(t, a, n, d): q = t - a; return math.sin(TAU * n * q) * math.exp(-d * q) if q > 0 else 0.
def pop(q): return 0. if q <= 0 else 1. if q > 1.6 else 1 - math.exp(-4.6 * q) * math.cos(6.6 * q)
def mix(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def blend(a, b, k): return tuple(np.asarray(x, float) * (1 - k) + np.asarray(y, float) * k if np.ndim(x) else x + (y - x) * k for x, y in zip(a, b))
def keyed(t, *keys): return curve([(a, V(*v) if isinstance(v, tuple) else v) for a, v in keys], t)
def held(t, *keys): return path([(a, V(*v) if isinstance(v, tuple) else v) for a, v in keys], t)


def vine(z=0., s=-1, off=0.):
    """A leaf closed round the vine z units above the grip. off: 0 closed, 1 open and on its way."""
    q = ease(off); w = GRIP + V(.15 * s + s * 1.5 * q, -.78 - .7 * q, z - 1.25 + .4 * q); return (w, V(-s * (1 - q) + .15 * s * q, -.15 * q, .05 + 1.1 * q), V(s * .3 * q, -1, 0), lerp(425, 35, q), .17 * s * (1 - q), V(-s * .25 + .2 * s * q, -.1, 1))


def moves(me):
    SW = lambda t: 3.4 * sin(t, .02) + 1.4 * sin(t, .2, 2)
    RO = lambda t: 6 + 2.4 * sin(t, .15)
    HOLD = vine(); LOOSE = (48, 14, 3.9, 12, 8, 30, 30, 20); EAR = (36, 10, 16, 26, 24, 0); STAND = (106, 66, 3.7, 12, 18, 44, 46, 22)

    # ------------------------------------------------ on the vine
    def rope(t, **o):
        br = sin(t, .1, 2); base = dict(at=(0, 0, -.1 + .20 * br), swing=SW(t), roll=RO(t), stretch=1.02 + .022 * br, belly=.018 * br, flare=.30 + .05 * sin(t, .25, 2), Lx=HOLD, kL=1., gL=1., szL=.86, root=(5 * sin(t, .2), 6 + 4 * sin(t, .4), 26 + 10 * sin(t, .3), 1.12), dew=-.12)
        return {**base, **o}

    def hang(t):
        """Her leaves turn to the light at the upper left, then she looks who is there, flicks the dew off an ear, smiles."""
        light = keyed(t, (.01, .0), (.17, 1.), (.33, 1.), (.50, .12), (.80, 0.)); fl = pulse(t, .715, .017) - .6 * pulse(t, .755, .017); st = pulse(t, .50, .065); hi = keyed(t, (.60, 0), (.70, 1), (.92, 1), (.98, 0)); kick = pulse(t, .86, .042); br = sin(t, .1, 2)
        look = keyed(t, (.02, (-25, 17)), (.29, (-23, 16)), (.36, (22, -10)), (.57, (23, -8)), (.64, (2, 0)), (.93, (0, 1)))
        return rope(t, at=(-.75 * light + .55 * st, 0, -.1 + .40 * br + .35 * light - .45 * pulse(t, .345, .03) + .40 * kick), swing=4.9 * sin(t, .02) + 1.2 * sin(t, .2, 2) - 1.6 * light + 2.4 * st, roll=RO(t) - 7 * light + 5 * st + 3.5 * fl - 5 * kick, pitch=5 * light, stretch=1.02 + .034 * br + .03 * light - .035 * pulse(t, .345, .03) + .02 * kick, belly=.042 * br, crown=.012 * br, look=look, lid=blink(t, .325, .605, .73, long=.022), r=(40 - 2 * light - 46 * fl + 8 * sin(t, .3, 2) * (1 - light) + 5 * br, 10 + 14 * fl, 16 + 10 * light, 30 - 24 * light + 30 * fl, 24, 1.35 * light), l=(40 + 4 * light + 9 * fl - 8 * sin(t, .3, 2) * (1 - light) + 5 * br, 10, 16 + 10 * light, 30 - 24 * light, 24, 1.35 * light),
            R=(48 + 20 * light + 40 * st + 7 * sin(t, .25, 2), 16 + 30 * light + 62 * st + 13 * sin(t, .32, 2), 3.9 + .5 * st, 12, 8, 30, 30 - 26 * st, 20), root=(14 * sin(t, .2, 2) - 34 * kick, 6 + 4 * sin(t, .4), 26 + 105 * kick, 1.12), mouth=(1.25 + .15 * hi, .78 + .14 * hi, .0 + .30 * hi * pulse(t, .80, .07)), low=.10 + .10 * hi, flare=.30 + .09 * sin(t, .25, 2) + .12 * kick, dew=-.12 + .30 * light)

    def sway(t):
        s = 2 * t - 1; k = abs(s); return rope(0, at=(0, 0, -.1), swing=-30 * s, roll=6 - 8 * s, yaw=-10 * s, stretch=1.02 + .05 * k, flare=.3 + .45 * k, look=(-24 * s, -2), turnto=0, l=(38 - 36 * s, 10 - 12 * k, 20, 26 + 14 * k, 24, 0), r=(38 + 36 * s, 10 - 12 * k, 20, 26 + 14 * k, 24, 0),
            R=(48 + 46 * s, 14 + 66 * s, 3.9 + .5 * k, 12, 8, 30, 30, 20), root=(-50 * s, 4, 26 * k + 14, 1.15), mouth=(1.25 - .1 * k, .7, .75 * max(0, k - .3)), eyes=1 + .06 * k, dew=.5 * s)

    DUTY, PULL = .60, 5.2
    def climb(t):
        """Leaf over leaf. Each one uncurls, reaches, closes; the bud is heaved up after it and the root kicks."""
        def grab(at0):
            u = (t - at0) % 1
            if u <= DUTY: return 3.4 - PULL * u / DUTY, 0.
            q = (u - DUTY) / (1 - DUTY); return 3.4 - PULL + PULL * ease(clamp((q - .08) / .84)), math.sin(math.pi * q) ** .8
        zl, ol = grab(0.); zr, or_ = grab(.5); w = sin(t, -.16)
        return rope(t, at=(-.5 + .5 * w, 0, -.4 + .55 * sin(t, .10, 2)), swing=0, roll=3 + 8 * w, yaw=-6 + 9 * w, pitch=8, stretch=1.03 + .06 * sin(t, .12, 2), look=(-8 + 4 * w, 26), turnto=.2, Lx=vine(zl, -1, ol), Rx=vine(zr, 1, or_), kR=1., gL=1 - .5 * ol, gR=1 - .5 * or_, szL=.86, szR=.86, l=(44 + 12 * sin(t, .2, 2), 0, 20, 30, 24, 0), r=(44 + 12 * sin(t, .2, 2), 0, 20, 30, 24, 0),
            root=(26 * sin(t, .1), 14, 40 + 26 * sin(t, .3, 2), .95), flare=.34 + .14 * sin(t, .3, 2), mouth=(1.0, .5, .25 + .15 * sin(t, .1, 2)), low=.22, slack=9.)

    def aim(t):
        a = lerp(10, 110, t); return rope(0, at=(.2, 0, -.1), swing=0, roll=lerp(9, -1, t), yaw=17, pitch=lerp(-6, 8, t), look=(16, lerp(-24, 22, t)), turnto=0, R=(a, a + 2, 4.7, 14, 10, 24, 5, 16), r=(lerp(48, 26, t), 8, 18, 20, 24, 0), l=(lerp(44, 30, t), 8, 18, 24, 24, 0), root=(lerp(-8, 14, t), 6, 30, 1), mouth=(1.05, .6, .22), low=.14, dew=-.1)

    def greeting(t):
        w = sin(t, 0, 2); b = sin(t, .12, 2); return rope(t, at=(0, 0, .15 + .30 * sin(t, .1, 2)), swing=1.5 * b, roll=3 + 4 * b, yaw=8, pitch=5, stretch=1.03 + .03 * b, look=(8, 6), R=(136 + 9 * w, 158 + 44 * w, 5.0, 16, 10, 12, 8, 14), r=(26 + 9 * b, 8, 14, 18, 22, 0), l=(28 - 9 * b, 8, 14, 18, 22, 0), root=(10 * b, 8, 34, 1), low=.32, lid=blink(t, .86), mouth=(1.45, .92, .85 + .2 * sin(t, .1, 2)))

    def cheer(t):
        up = .5 - .5 * math.cos(TAU * 2 * t); late = .5 - .5 * math.cos(TAU * 2 * (t - .06)); return rope(t, at=(0, 0, -.9 + 2.5 * up), swing=5 * sin(t), roll=4 + 7 * sin(t, .05), pitch=-2 + 11 * up, stretch=.93 + .15 * up, belly=.05 * (1 - up), look=(0, 10), R=(118 + 34 * late, 130 + 46 * late, 4.4 + .9 * up, 12, 8, 22, 26 - 30 * up, 14), r=(58 - 42 * late, 6, 16, 34 - 30 * late, 24, 0), l=(58 - 42 * late, 6, 16, 34 - 30 * late, 24, 0), root=(24 * sin(t, .1), 8, 60 - 44 * late, 1), flare=.2 + .55 * late, low=.55, lid=.12, mouth=(1.5, .95, .75 + .55 * up))

    def worried(t):
        """Every leaf hangs, one is pressed to her mouth, the root is pulled up, and the dew has run to the tip of the ear."""
        j = math.sin(TAU * 7 * t) * (.7 + .3 * sin(t, .1)); d = keyed(t, (.03, -1), (.36, -1), (.45, 1), (.90, 1)); duck = pulse(t, .41, .045) + pulse(t, .96, .045); return rope(t, at=(.16 * j - .35 * d, 0, .40 - .75 * duck), swing=.4 * j - 1.6 * d, roll=5 + 1.4 * j + 4.5 * d, yaw=5 * d, pitch=-5 - 7 * duck, stretch=.96 + .012 * j - .07 * duck, belly=.05 * duck, look=(34 * d, -4), turnto=.34, eyes=1.07, low=0, lid=blink(t, .41, .965), brow=17, flare=.05,
            Rx=((5.4 + .1 * j, -5.2, -5.6), (-.72, -.22, .66), (-.05, -1, -.1), 26, 0, (-.7, -.7, -.2)), kR=1., r=(102 + 3 * j + 12 * duck, 16, 52, 42, 30, 0), l=(102 - 3 * j + 12 * duck, 16, 52, 42, 30, 0), root=(-8 + 2 * j, 22, 150, .92), mouth=(.72, -.46, .10 + .05 * j), dew=1.)

    def music(t):
        """The dancing plant: hips one way, ears the other, and the seed leaves clap on every beat."""
        side = sin(t); beat = .5 + .5 * math.cos(TAU * 2 * t); clap = .5 + .5 * math.cos(TAU * 2 * (t - .03)); return rope(t, at=(1.0 * side, 0, -.7 + .95 * beat), swing=-6 * side, roll=5 + 12 * sin(t, .06), yaw=12 * side, pitch=-3 + 8 * beat, stretch=.95 + .09 * beat, look=(8 * side, 0), turnto=0, l=(60 - 50 * clap, 4, 14, 30 - 26 * clap, 22, 0), r=(60 - 50 * clap, 4, 14, 30 - 26 * clap, 22, 0),
            R=(92 + 34 * sin(t, .10), 104 + 58 * sin(t, .16), 4.5, 16, 10, 24, 22, 16), root=(30 * sin(t, .12), 8, 40 + 22 * side, 1), flare=.25 + .5 * beat, low=.5, lid=keyed(t, (.28, 0), (.36, 1), (.64, 1), (.72, 0)), mouth=(1.35, .8, keyed(t, (0, .95), (.13, .2), (.25, .8), (.38, .12), (.5, 1.), (.66, .35), (.78, .7), (.9, .1))), dew=-.3)

    def work(t):
        """The root foot holds the pad, the leaf writes on it."""
        line = keyed(t, (.0, -1), (.38, 1), (.47, -1), (.86, 1), (.96, -1)); on = keyed(t, (.0, 1), (.38, 1), (.43, 0), (.48, 1), (.88, 1), (.93, 0)); tap = abs(math.sin(TAU * 4 * t)) * on; hop = pulse(t, .435, .028) + pulse(t, .930, .028); up = keyed(t, (.40, 0), (.44, .5), (.49, 0), (.87, 0), (.91, 1), (.95, 1), (.995, 0)); return rope(t, at=(.45 * line, 0, .05 + .10 * sin(t, .1, 2) - .22 * tap + .75 * hop), swing=1.4 * line, roll=5 + 3.6 * line + 1.2 * tap, yaw=8 + 6 * line, pitch=-12 + 9 * up, stretch=1.0 - .012 * tap + .05 * hop, look=(9 + 13 * line * (1 - up), -26 + 34 * up), turnto=.12, nod=.1, low=.18 + .2 * up, lid=max(.18 * (1 - up), blink(t, .435)), mouth=(.85 + .4 * up, .46 + .4 * up, .25 * up), r=(44 + 9 * tap - 22 * hop, 18, 18, 30 - 14 * hop, 24, 0), l=(46 + 9 * tap - 22 * hop, 18, 18, 30 - 14 * hop, 24, 0),
            Rx=((8.9 + 1.3 * line, -4.8, -3.1 + .9 * tap + 1.5 * (1 - on)), (-.80, .06, -.60 + .34 * tap + .3 * (1 - on)), (-.1, -1, .25), 12, 0, (-.4, -.5, -.3)), kR=1., gR=.55, tip=((1.9, -4.5, -8.9), (.2, -.9, .2)), kt=1., dew=.15)

    def eat(t):
        """A drop falls on her leaf, she holds it to her root and drinks: three gulps run up through her and she swells from the bottom, until every leaf stands stiff."""
        gulps = (.30, .39, .48); take = keyed(t, (.10, 0), (.20, 1), (.60, 1), (.70, 0)); r = 1.5 * (1 - .28 * sum(ease((t - g) / .06) for g in gulps)) * (1 - ease((t - .55) / .05)); full = keyed(t, (.30, 0), (.38, .30), (.47, .62), (.57, 1), (.80, 1), (.94, 0)); high = keyed(t, (.40, 0), (.50, .45), (.60, 1), (.82, 1), (.95, 0)); out = keyed(t, (.0, .35), (.07, 1), (.60, 1), (.74, 0), (.92, 0))
        bulge, wave = (0., 0.), (-9., 0.); shiver = math.sin(TAU * 11 * t) * keyed(t, (.58, 0), (.64, 1), (.72, 0)); gulp = sum(pulse(t, g + .035, .022) for g in gulps); dip = sum(pulse(t, g - .012, .016) for g in gulps); br = sin(t, .1, 2)
        for g in gulps:
            q = (t - g) / .055
            if 0 <= q < 1: bulge = (lerp(4., .6, q), .55 * math.sin(math.pi * q) ** .5)
            q = (t - g - .045) / .09
            if 0 <= q < 1: wave = (lerp(-4.8, 3.6, q), .19 * math.sin(math.pi * q) ** .7)
        hit = ring(t, .095, 9, 16); tray = blend(((10.4, -3.6, -4.0 - .7 * hit), (-.97, -.12, .06 + .12 * hit), (0, -.55, .85), -22, 0, (-.5, -.4, .1)), ((9.0, -3.0, -8.4), (-.98, -.05, .02), (0, -.55, .85), -26, 0, (-.6, -.3, .3)), take)
        o = rope(t, at=(0, 0, -.1 + .20 * br * (1 - take) + .16 * hit + .10 * high + .55 * gulp - .40 * dip), swing=1.8 * sin(t), roll=6 - 3 * full + 3 * dip, yaw=6 * take, pitch=-4 * take + 12 * high + 5 * gulp, stretch=1.02 + .045 * full + .085 * high + .022 * shiver + .045 * gulp - .05 * dip, belly=.34 * full + .02 * br, crown=.30 * high, thick=1 + .55 * full, wave=wave, bulge=bulge, look=keyed(t, (.0, (18, 30)), (.05, (22, 20)), (.10, (20, -14)), (.22, (18, -26)), (.52, (14, -24)), (.64, (0, 8)), (.90, (4, 6))), lid=max(blink(t, .13, .88), .55 * gulp * take, keyed(t, (.46, .1), (.55, 1), (.66, 1), (.71, 0), (.98, 0))), low=.1 + .4 * high,
            Rx=tray, kR=out, tip=((5.2, -2.5, -6.9 + .6 * r), (.9, -.1, -.5)), kt=take * keyed(t, (.12, 0), (.24, 1), (.60, 1), (.70, 0)), r=(66 - 54 * high + 8 * shiver - 22 * gulp + 10 * dip, 14 - 8 * high, 22, 48 - 46 * high, 26, 0), l=(68 - 56 * high - 8 * shiver - 22 * gulp + 10 * dip, 14 - 8 * high, 22, 48 - 46 * high, 26, 0), szr=1 + .22 * high, szl=1 + .22 * high, R=mix(LOOSE, (82, 92, 4.4, 12, 8, 28, 2, 12), high), flare=.24 + .5 * high,
            mouth=(keyed(t, (.05, 1.2), (.20, .6), (.55, .6), (.64, 1.5), (.85, 1.4)), keyed(t, (.05, .8), (.20, .35), (.55, .4), (.64, .95), (.9, .8)), keyed(t, (.02, .1), (.07, .55), (.14, .1), (.24, .28), (.52, .2), (.63, 1.0), (.76, .55), (.88, 0))), dew=-.2 + .5 * (1 - high) * .5)
        if .012 < t < .095: q = (t - .012) / .083; o['drop'] = ('at', (7.5, -3.8, lerp(17, -2.6, q * q * .6 + q * .4)), 1.35, (0, 0, 1), 1.35)
        elif .095 <= t < .60 and r > .04: o['drop'] = ('on', 1, .47, r, .80 + .22 * ring(t, .095, 11, 14) + .08 * sum(ring(t, g, 12, 20) for g in gulps))
        return o

    def nap(t):
        """She closes like a bud at night: the seed leaves fold over her brow, the sepals close, the hand is the blanket."""
        b = sin(t, .1); tw = pulse(t, .74, .03); return rope(t, at=(0, 0, -.55 + .34 * b), swing=2.6 * sin(t), roll=13 + 2.6 * b, yaw=4, pitch=-11 + 4.5 * b, stretch=.985 + .048 * b, belly=.03 + .065 * b, shut=.92 - .08 * b, look=(0, -10), turnto=0, nod=0, lid=1., low=.34, flare=.01 + .02 * b, r=(13 + 5 * b + 16 * tw, 78 - 11 * b - 14 * tw, 60, 66 - 12 * b, 34, 0), l=(16 + 5 * b, 82 - 11 * b, 60, 66 - 12 * b, 34, 0),
            Rx=((6.5, -3.5 - .25 * b, -4.3 + .15 * b), (-.80, -.56, .22), (-.50, -.86, .12), 60, 0, (-.3, -.8, -.1)), kR=1., root=(3 * b, 14, 110 + 10 * b, .94), mouth=(.5, .3, .10 + .12 * max(0, b)), dew=-.3)

    # ------------------------------------------------ held by the pointer, falling
    def drag(t):
        k = sin(t, 0, 2); return dict(at=(.35 * sin(t), 0, .15 * k), roll=7 * sin(t), yaw=6 * sin(t, .1), stretch=1.05 + .03 * k, look=(12 * sin(t, .05), 22), nod=.1, eyes=1.06, r=(74 + 10 * sin(t, .1), 4, 34, 46, 24, 0), l=(74 - 10 * sin(t, .1), 4, 34, 46, 24, 0), R=(58 + 18 * k, 34 + 30 * sin(t, .1, 2), 3.8, 12, 8, 30, 30, 20), L=(58 - 18 * k, 34 - 30 * sin(t, .1, 2), 3.8, 12, 8, 30, 30, 20), root=(26 * sin(t, 0, 2), 4, 30 + 30 * sin(t, .2, 2), 1.05), flare=.35, mouth=(.95, .25, .42 + .12 * k), brow=6, dew=.4)
    def air(t):
        f = sin(t, 0, 2); g = sin(t, .12, 2); return dict(at=(.3 * sin(t), 0, .1 * f), roll=5 * sin(t), pitch=-3, stretch=1.09 + .02 * f, look=(0, -20), nod=.1, eyes=1.12, r=(14 + 7 * f, -6, 14, 8, 20, 0), l=(14 - 7 * f, -6, 14, 8, 20, 0), R=(138 + 12 * f, 158 + 20 * g, 4.6, 8, 4, 16, 6, 16), L=(138 - 12 * f, 158 - 20 * g, 4.6, 8, 4, 16, 6, 16), root=(14 * sin(t, .1), -4, 26 + 20 * g, 1.0), flare=.95 + .1 * f, mouth=(.72, -.1, 1.15 + .15 * g), brow=8, dew=-.4)

    # ------------------------------------------------ on her root foot
    FOOT = (0., 0., -6.36)
    def stand(t, **o):
        br = sin(t, .1, 2); return {**dict(at=(.25 * sin(t), 0, .06 * br), roll=2.4 * sin(t, .05), stretch=1.0 + .018 * br, belly=.012 * br, flare=.28 + .05 * sin(t, .2, 2), R=STAND, L=STAND, plant=1., foot=FOOT, dew=-.12), **o}
    def idle(t):
        """She stands like a plant in a window: leans to the light, stretches, shakes herself, looks at you."""
        light = keyed(t, (.02, 0), (.16, 1), (.30, 1), (.42, 0)); up = keyed(t, (.40, 0), (.50, 1), (.57, 1), (.64, 0)); sh = ring(t, .66, 9, 13); look = keyed(t, (.03, (-25, 18)), (.29, (-24, 17)), (.38, (4, 24)), (.55, (0, 26)), (.64, (0, 0)), (.76, (22, -4)), (.92, (20, -4)))
        A = lambda s: (106 + 8 * light * -s + 40 * up + 7 * sin(t, .1) * s + 14 * sh * s, 66 + 12 * light * -s + 92 * up + 9 * sin(t, .2) * s + 26 * sh * s, 3.7 + .8 * up, 12, 18, 44 - 24 * up, 46 - 40 * up, 22)
        e = lambda s: (40 + 4 * light - 24 * up + 16 * sh * s, 10, 16 + 14 * light, 26 - 12 * light - 14 * up, 24, light); return stand(t, at=(.35 * sin(t) - .4 * light + .3 * sh, 0, .06 * sin(t, .1, 2) + .55 * up), roll=2.2 * sin(t, .05) - 4 * light + 7 * sh, stretch=1 + .018 * sin(t, .1, 2) + .07 * up, look=look, lid=max(blink(t, .335, .71, .95, long=.024), .9 * up), low=.1 + .3 * up, R=A(1), L=A(-1), r=e(1), l=e(-1), mouth=(1.25, .8, .5 * pulse(t, .53, .05)), flare=.28 + .4 * up + .2 * abs(sh), dew=-.1 + .25 * light)

    def land(t):
        """The root takes the fall, the bud drops on into it and squeezes its eyes shut, the leaves come down last and swing. t runs
        on to 2: the second half is only the way back up into the fall, so that the springs know how fast she came down."""
        if t >= 1: q = t - 1; k = ease(q / .55); y = 0.; up = 9 * math.sin(math.pi * q) ** 1.; plant = max(1 - ease(q / .12), ease((q - .90) / .10))
        else: k = 0.; y = -math.exp(-4.4 * t) * math.sin(TAU * 1.45 * t); up = 0.; plant = 1.
        fresh = max(k, math.exp(-7 * t) if t < 1 else 0.); squash = max(0., -y); up_ = max(0., y); A = blend(STAND, (138, 158, 4.6, 8, 4, 16, 6, 16), fresh); A = (A[0] - 26 * squash, A[1] - 34 * squash, *A[2:])
        return stand(t, at=(0, 0, .15 + 2.7 * y + up), roll=4.5 * y, pitch=-8 * squash, stretch=1 + .30 * y + .06 * fresh, belly=.17 * squash, look=(0, -14 * fresh), nod=.1, eyes=1 + .12 * fresh, lid=0. if t >= 1 else held(t, (.0, 0), (.09, 1), (.30, 1), (.46, 0)), low=.1 + .35 * squash, loose=2.3, R=A, L=A, r=(40 - 26 * fresh + 46 * squash - 18 * up_, 10 - 16 * fresh, 16, 26 - 18 * fresh + 16 * squash, 24, 0), l=(40 - 26 * fresh + 46 * squash - 18 * up_, 10 - 16 * fresh, 16, 26 - 18 * fresh + 16 * squash, 24, 0), root=(0, 0, 26, 1.), plant=plant, foot=(0, 0, -6.36 + up * .8), flare=.28 + .6 * fresh + .25 * squash, brow=8 * fresh, mouth=(lerp(1.25, .72, fresh), lerp(.78, -.1, fresh) - .5 * squash, 1.1 * fresh + .30 * squash), dew=-.12 - .5 * squash)

    G, D = 23.92, .36
    def walk(t):
        """One hop a loop on the root foot, leaves for wings: down when she jumps, up while she falls."""
        S = G * D
        if t < D: q = t / D; foot = (S * (.5 - q), 0., -5.65); z = -1.3 * math.sin(math.pi * q) ** .9; plant = 1.; st = 1 - .16 * math.sin(math.pi * q) + .10 * ease((q - .75) / .25)
        else: q = (t - D) / (1 - D); foot = (S * (-.5 + ease(q)), 0., -5.65 + 4.5 * math.sin(math.pi * q) ** .9); z = 4.6 * 4 * q * (1 - q); plant = max(1 - ease(q / .16), ease((q - .84) / .16)); st = 1.10 - .07 * ease(q / .5) + .03 * ease((q - .6) / .4)
        fly = keyed(t, (D - .02, 0), (D + .12, 1), (.80, .3), (.98, 0)); fall = keyed(t, (.55, 0), (.86, 1), (.98, 1), (.14, 0)); A = lambda s: (92 + 58 * fall - 16 * fly, 78 + 92 * fall - 20 * fly, 4.2, 12, 12, 34, 30 - 20 * fall, 18)
        return dict(at=(lerp(-1.6, 2.2, ease(t / D)) if t < D else lerp(2.2, -1.6, ease(q)), 0, z), roll=9 + 5 * math.sin(TAU * (t - .1)), yaw=36, pitch=4 * fly - 3 * fall, stretch=st, belly=.08 * (1 - fly) * plant, look=(9, 2), turnto=0, R=A(1), L=A(-1), r=(42 + 18 * fall - 6 * fly, 4 - 22 * fly, 18, 24, 24, 0), l=(42 + 18 * fall - 6 * fly, 4 - 22 * fly, 18, 24, 24, 0), root=(28 * fly - 8, 6, 46, .9), plant=plant, foot=foot, flare=.2 + .42 * fall, low=.26, mouth=(1.3, .8, .40 + .4 * fly), dew=-.3)
    def pose_cheer(t):
        u = (2 * t) % 1; d = .30
        if u < d: z = -1.2 * math.sin(math.pi * u / d); foot = -6.36; st = 1 - .13 * math.sin(math.pi * u / d)
        else: q = (u - d) / (1 - d); z = 3.6 * 4 * q * (1 - q); foot = -6.36 + 3.4 * math.sin(math.pi * q) ** .8; st = 1.08 - .04 * q
        up = .5 - .5 * math.cos(TAU * (u - .12)); A = (108 + 40 * up, 116 + 60 * up, 4.2 + .8 * up, 12, 8, 24, 26 - 24 * up, 14); return dict(at=(0, 0, z), roll=5 * sin(t), pitch=9 * up, stretch=st, look=(0, 8), R=A, L=A, r=(56 - 38 * up, 6, 16, 30 - 26 * up, 24, 0), l=(56 - 38 * up, 6, 16, 30 - 26 * up, 24, 0), plant=1., foot=(0, 0, foot), flare=.2 + .6 * up, low=.55, lid=.1, mouth=(1.5, .95, .7 + .5 * up))
    def offer(t):
        w = sin(t, .1); return stand(t, at=(.4 + .3 * sin(t, .3), 0, .22 * w), stretch=1 + .035 * w, belly=.035 * w, yaw=14, roll=4 + 1.6 * w, look=(18, -3), turnto=.1, R=(94, 92, 5.2, 20, 14, 62, -14, 34), L=(100, 58, 3.6, 12, 18, 44, 46 + 14 * w, 22), r=(30 + 9 * w, 10, 16, 20, 24, 0), l=(34 + 9 * sin(t, .2), 10, 16, 24, 24, 0), low=.35, lid=blink(t, .6), mouth=(1.4, .9, .35 + .1 * w))
    def reach(t):
        w = sin(t, 0, 2); return stand(t, at=(.7, 0, .75 + .25 * w), roll=9 + 1.5 * w, stretch=1.10 + .02 * w, look=(14, 28), nod=.4, R=(144 + 3 * w, 158 + 9 * sin(t, .1, 2), 5.6 + .2 * w, 14, 8, 14, -4, 12), L=(84, 44, 3.9, 12, 18, 44, 40, 22), r=(24, 4, 14, 14, 22, 0), l=(46, 4, 18, 26, 24, 0), low=.1, mouth=(1., .5, .6 + .12 * w))
    def punch(t):
        w = sin(t, 0, 2); return stand(t, at=(1.2 + .3 * w, 0, -.3), yaw=24, roll=12 + 1.4 * w, stretch=.96, look=(16, 0), turnto=0, R=(90, 90, 5.2 + .5 * w, 16, 12, 8, -16, 14), szR=1.12, L=(62, 30, 3.8, -20, -24, 30, 34, 20), r=(20, -18, 20, 26, 24, 0), l=(50, -18, 20, 26, 24, 0), low=.5, lid=.24, brow=-15, mouth=(1., .1, .45 + .12 * w))
    def wind(t):
        w = sin(t, 0, 2); j = sin(t, .1, 3); return stand(t, at=(-1.0, 0, .35 + .12 * w), roll=-9 + w, pitch=6, stretch=1.08, look=(12, -8), turnto=0, eyes=1.16, R=(122 + 4 * j, 148 + 9 * j, 4.4, 12, 8, 14, -8, 12), L=(118 - 4 * j, 140 - 9 * j, 4.4, 12, 8, 14, -8, 12), r=(9 + 3 * j, -6, 12, 4, 18, 0), l=(17 - 3 * j, -6, 12, 4, 18, 0), low=0, lid=0, brow=13, flare=.85, mouth=(.62, -.1, .95 + .12 * j))
    def crouch(t): br = sin(t, .1); return stand(t, at=(.45 * sin(t, .05), 0, -1.0 + .24 * br), roll=3.5 * sin(t, .05), pitch=5, stretch=.86 + .035 * br, belly=.05 + .04 * br, look=(12 * sin(t, .05), 16), R=(94 + 7 * br, 52 + 10 * sin(t, .2), 3.4, 14, 18, 40, 50, 24), L=(94 + 7 * br, 52 + 10 * sin(t, .2), 3.4, 14, 18, 40, 50, 24), r=(54 - 9 * br, 0, 22, 30, 24, 0), l=(54 - 9 * br, 0, 22, 30, 24, 0), low=.28, lid=blink(t, .5), mouth=(1.1, .7, .1))
    def sneak(t):
        """Nobody here, only a plant: two leaves in front of the face, and the eyes over them."""
        w = sin(t); pk = keyed(t, (.05, 0), (.25, 1), (.60, 1), (.80, 0)); L = lambda s: ((s * 2.7 + .3 * w, -6.9, -6.1 - .2 * pk), (-s * .05, .0, 1), (s * .16, -1, .05), 14, 0, (-s * .4, -.5, -.2)); return stand(t, at=(.5 * w, 0, -.7 + .9 * pk), stretch=.94 + .05 * pk, roll=3 * w, look=(27 * w, 3), turnto=.1, Rx=L(1), Lx=L(-1), kR=1., kL=1., gR=.6, gL=.6, szR=1.12, szL=1.12, r=(28 + 5 * w, 12, 14, 16, 22, 0), l=(28 - 5 * w, 12, 14, 16, 22, 0), low=.22, lid=.08, eyes=1.05, mouth=(.7, .4, 0))

    # ------------------------------------------------ what only she does
    def bloom(t):
        """It itches on her head, a bud comes up between the ears and opens petal by petal. She cannot believe it, then she is proud, then it closes."""
        shut = .80; grow = pop((t - .10) / .16) * (1 - ease((t - shut - .05) / .09)); at_ = [.235 + .036 * i for i in range(6)] + [.45 + .022 * i for i in range(4)]; opened = [clamp(pop((t - a) / .10), 0, 1.18) * (1 - ease((t - shut + .006 * (9 - i)) / .07)) for i, a in enumerate(at_)]; pops = sum(pulse(t, a + .012, .011) for a in at_[:6])
        itch = ring(t, .02, 14, 18) + .6 * pulse(t, .08, .03); wow = held(t, (.12, 0), (.18, 1), (.50, 1), (.56, 0)); proud = held(t, (.50, 0), (.58, 1), (.77, 1), (.83, 0)); part = held(t, (.10, 0), (.20, 1), (.82, 1), (.92, 0)); gone = held(t, (.80, 0), (.86, 1), (.92, 1), (.98, 0)); sw = proud * math.sin(TAU * 4.5 * (t - .54))
        look = held(t, (0, (0, 0)), (.03, (0, 0)), (.08, (6, 26)), (.50, (5, 31)), (.56, (0, 2)), (.80, (0, 2)), (.85, (4, 28)), (.92, (4, 26)), (.97, (0, 0)))
        return rope(t, at=(0, 0, -.1 + .20 * sin(t, .1, 2) - .30 * pulse(t, .10, .03) + .35 * proud - .16 * pops), roll=RO(t) + 3 * itch - 2.5 * part + 5 * sw, pitch=6 * wow + 5 * proud, stretch=1.02 + .022 * sin(t, .1, 2) - .06 * pulse(t, .10, .025) + .05 * pulse(t, .16, .03) + .035 * proud - .022 * pops, crown=.07 * pulse(t, .11, .035), look=look, nod=.2, eyes=1 + .13 * wow, lid=max(blink(t, .055, .535, .87, long=.018), .30 * proud), low=.08 + .46 * proud, brow=8 * wow + 5 * gone,
            r=(36 + 36 * part + 8 * itch + 3 * pops, 10 - 4 * part, 18, 26, 24, 0), l=(36 + 34 * part - 8 * itch + 3 * pops, 10 - 4 * part, 18, 26, 24, 0), R=mix(mix(LOOSE, (104, 158, 4.0, 26, 16, 18, 24, 16), wow), (106 + 6 * sw, 112 + 16 * sw, 4.9, 16, 10, 42, -8, 18), proud) if wow + proud > .001 else LOOSE, mouth=tuple(V(1.25, .78, 0) * (1 - wow) * (1 - proud) + V(.58, .06, .62 + .14 * pops) * wow * (1 - proud) + V(1.62, 1.02, .42) * proud), flower=(grow, opened), flare=.30 + .3 * proud, dew=-.12)

    def drop(t):
        """A drop falls. She catches it on a leaf, lets it roll over to the other one, and flicks it away."""
        CATCH = .165; hit = ring(t, CATCH, 9, 13); wait = held(t, (.02, 0), (.10, 1), (.72, 1), (.80, 0)); meet = held(t, (.27, 0), (.38, 1), (.64, 1), (.74, 0)); u = held(t, (.40, 0), (.60, 1)); tilt = held(t, (.36, 0), (.45, 1), (.62, 1), (.68, .2)); lw = held(t, (.26, 0), (.38, 1), (.70, 1), (.745, 0)); wind = held(t, (.61, 0), (.70, 1), (.745, 1), (.76, 0)); fl = held(t, (.715, 0), (.750, 1), (.82, 1), (.95, 0)); after = ring(t, .75, 5, 11); joy = held(t, (.76, 0), (.80, 1), (.92, 1), (.99, 0))
        R_ = blend(((11.2, -4.4, -2.6 - 1.1 * hit), (-.96, -.16, .04 + .20 * hit), (0, -.55, .85), -24, 0, (-.5, -.5, .1)), ((6.5, -6.9, -3.7 + .9 * tilt), (-1, -.02, -.10 - .14 * tilt), (0, -.62, .8), -14, 0, (-.5, -.5, .1)), meet); L_ = blend(((-6.5, -6.9, -4.3 - .5 * tilt), (1, -.02, -.02 + .16 * tilt), (0, -.62, .8), -14, 0, (.5, -.5, .1)), ((-8.6, -5.8, -3.9), (.72, -.35, -.22), (.1, -.62, .8), -34, 0, (.3, -.6, .1)), wind)
        look = held(t, (0, (0, 0)), (.03, (0, 0)), (.07, (14, 32)), (.12, (18, 26)), (CATCH + .02, (20, -14)), (.36, (16, -20)), (.44, (12, -22)), (.60, (-14, -22)), (.71, (-17, -22)), (.77, (-24, 18)), (.88, (-22, 24)), (.96, (0, 0)))
        o = stand(t, at=(.25 * sin(t) + .8 * tilt * (.5 - u) - .8 * wind + .9 * pulse(t, .765, .02) - .3 * after, 0, .06 * sin(t, .1, 2) - .55 * pulse(t, CATCH + .015, .022) - .45 * wind + .7 * pulse(t, .77, .025)), roll=2.4 * sin(t, .05) + 5 * tilt * (.5 - u) - 8 * wind + 7 * pulse(t, .77, .03) + 4 * after, stretch=1 + .018 * sin(t, .1, 2) - .05 * pulse(t, CATCH + .015, .02) - .05 * wind + .07 * pulse(t, .77, .025), look=look, turnto=.3, eyes=1 + .08 * (wait - joy) * (t < .72), lid=max(blink(t, .305, .655, long=.02), .5 * joy * pulse(t, .86, .05)), low=.1 + .4 * joy, Rx=R_, kR=wait * (1 - held(t, (.66, 0), (.76, 1))), Lx=L_, kL=lw, gR=.5, gL=.4,
            L=mix(STAND, (146, 160, 5.0, 12, 8, 16, -20, 14), fl), R=STAND, r=(40 - 14 * wait + 14 * hit, 10, 16, 22, 24, 0), l=(40 - 14 * wait - 14 * hit - 10 * after, 10, 16, 22, 24, 0), mouth=tuple(V(1.25, .78, 0) * (1 - wait) * (1 - joy) + V(.8, .35, .30 + .25 * pulse(t, CATCH + .03, .04)) * wait * (1 - joy) + V(1.6, 1., .95) * joy), flare=.28 + .25 * abs(hit) + .4 * joy)
        flat = .80 + .24 * hit + .06 * ring(t, .60, 10, 14); r = 1.42
        if .075 < t < CATCH: q = (t - .075) / (CATCH - .075); o['drop'] = ('at', (8.4, -4.8, lerp(17.5, -1.2, q * q * .55 + q * .45)), r * .95, (0, 0, 1), 1.35)
        elif CATCH <= t < .392: o['drop'] = ('on', 1, .46, r, flat)
        elif .392 <= t < .61: o['drop'] = ('over', u, r, flat)
        elif .61 <= t < .748: o['drop'] = ('on', -1, 1 - .5 * 1.15, r, flat - .10 * wind)
        elif .748 <= t < .90:
            q = (t - .748) * 3.6; p = V(-6.6 - 24 * q, -4.6, -1.6 + 44 * q - 46 * q * q); v = V(-24, 0, 44 - 92 * q); o['drop'] = ('at', p, r * lerp(1., .55, q / .55), unit(v), 1.3); o['spray'] = [(p + V(1.6 + 5 * q * k, 0, -1.4 - 7 * q * (3 - k) * .6), (.36 - .06 * k) * (1 - q / .56), unit(v), 1.2) for k in (0, 1, 2)]
        return o

    rnd = np.random.default_rng(11); N = me.pollen.n; ang = np.clip(rnd.normal(12, 25, N), -45, 66); far = np.minimum(1.75, rnd.gamma(3.2, 1., N) / 3.2); dirs = np.stack([np.cos(np.radians(ang)), rnd.normal(0, .28, N), .85 * np.sin(np.radians(ang))], 1) * (3.0 + 7.0 * far)[:, None]; big = rnd.uniform(.09, .24, N) * (1 + .5 * (rnd.random(N) > .9)); ph = rnd.random((N, 3)); early = np.arange(N) < 16; home = np.stack([rnd.uniform(2, 9, N), rnd.uniform(-8, -6, N), rnd.uniform(-4, 6, N)], 1); PA = [(rnd.uniform(-30, 24), rnd.uniform(.35, 1.), rnd.uniform(1.4, 2.6), rnd.uniform(0, 360)) for _ in range(15)]
    CHOO = .565
    def sneeze(t):
        """Pollen tickles. Ah, ah, a very long AH, and out it comes in a golden cloud."""
        a1, a2, a3 = held(t, (.14, 0), (.19, 1), (.235, .25), (.44, .25), (.48, 0)), held(t, (.24, 0), (.31, 1), (.355, .4), (.44, .4), (.48, 0)), held(t, (.36, 0), (.485, 1), (CHOO - .012, 1.06), (CHOO + .012, 0)); ah = max(.42 * a1, .68 * a2, a3); hit = held(t, (CHOO - .012, 0), (CHOO + .012, 1), (CHOO + .05, .85), (.70, 0)); after = ring(t, CHOO + .02, 5.2, 7.5); quiver = math.sin(TAU * 19 * t) * held(t, (.44, 0), (.48, 1), (CHOO - .02, 1), (CHOO, 0)); itch = held(t, (.03, 0), (.08, 1), (.14, 1), (.18, .3), (.50, 0)); daze = held(t, (.70, 0), (.75, 1), (.84, 1), (.90, 0)); turn = held(t, (.04, 0), (.14, .5), (.40, 1), (.72, 1), (.90, 0))
        o = rope(t, at=(-.4 * ah, 0, -.1 + .20 * sin(t, .1, 2) + .75 * ah - .9 * hit), swing=SW(t) + 3 * ah + 7 * hit * (t < .60) + 10 * after, roll=RO(t) - 9 * ah + 2 * hit + 1.2 * quiver, yaw=22 * turn + 24 * hit, pitch=21 * ah - 17 * hit + 5 * after, stretch=1.02 + .022 * sin(t, .1, 2) + .13 * ah - .19 * hit + .05 * after + .008 * quiver, crown=.07 * ah - .02 * hit, belly=.03 * hit, look=held(t, (0, (0, 0)), (.05, (14, 8)), (.12, (8, -10)), (.40, (6, 10)), (.56, (4, 0)), (.72, (16, 0)), (.86, (18, 2)), (.96, (0, 0))), turnto=.1,
            lid=max(.55 * itch, .62 * ah + .30 * max(0, a3 - .5), hit, blink(t, .775, .83, long=.018) * (t > .7)), low=.1 + .35 * ah + .3 * hit, brow=14 * ah + 10 * daze, r=(36 - 22 * ah + 34 * hit + 4 * quiver, 10 - 46 * ah + 74 * hit, 18, 26 + 26 * ah - 20 * hit, 24, 0), l=(38 - 22 * ah + 34 * hit - 4 * quiver, 10 - 46 * ah + 74 * hit, 18, 26 + 26 * ah - 20 * hit, 24, 0), R=mix(mix(LOOSE, (112, 150, 4.6, 0, -16, 22, 34, 14), ah), (66, 58, 4.4, 40, 30, 22, 4, 16), hit), root=(5 * sin(t, .2) + 16 * ah - 40 * hit - 20 * after, 6, 26 + 90 * ah - 20 * hit, 1.), flare=.30 + .45 * ah + .5 * hit,
            mouth=tuple(V(1.25 - .3 * itch, .78 - .9 * itch, 0) * (1 - max(ah, hit)) * (1 - daze) + V(.75 + .35 * ah, .1, 1.25 * ah) * ah * (1 - hit) + V(1.05, -.25, 1.05) * hit + V(.75, -.18, .22) * daze), eyes=1 + .08 * daze, dew=-.12 + .8 * hit)
        q = max(0., (t - CHOO) * 3.5); run = (1 - math.exp(-3.4 * q)) / 1.; src = V(3.4, -6.6, -4.3); swirl = np.stack([np.sin(TAU * (ph[:, 0] + .55 * q)), np.cos(TAU * (ph[:, 1] + .4 * q)) * .3, np.sin(TAU * (ph[:, 2] + .5 * q))], 1) * (.9 * min(1, q * 1.6)); burst = src + dirs * run + swirl + V(.3, 0, -.6) * q * q * .8
        drift = home + np.stack([np.sin(TAU * (t * 1.3 + ph[:, 0])) * 1.3 - 5 * ease(t / .30), 0 * ph[:, 0], np.cos(TAU * (t * 1.1 + ph[:, 1])) * 1.1 - 2.5 * ease(t / .3)], 1); seen = ease((t - .01) / .05) * ease((.36 - t) / .10); fade = ease((.975 - t) / .20 + .0) if t > CHOO else 0.
        spot = np.where((t < CHOO) & early[:, None], drift, burst); size = big * fade * min(1, q * 9) if t > CHOO else np.where(early, .17 * seen, 0.); o['dust'] = (spot, size, [(src + V(math.cos(R(a)), 0, math.sin(R(a))) * (2. + 7.0 * f) * run + V(.8, .6, -.5) * q, .5 + (z * (.55 + .5 * f) + .55 * q) * run, .62 * ease(q / .10) * (1 - ease((q - .22) / .80)), tn + 40 * q) for a, f, z, tn in PA] if t > CHOO else ()); return o

    def bask(t):
        """She finds the sun, turns her face up to it, spreads every leaf and stays there."""
        s = held(t, (.05, 0), (.22, 1), (.74, 1), (.90, 0)); light = held(t, (.02, 0), (.20, 1), (.76, 1), (.92, 0)); br = sin(t, .0, 3) * s; loll = s * math.sin(TAU * 1.9 * (t - .22)); sh = ring(t, .775, 11, 15); late = held(t, (.12, 0), (.30, 1), (.76, 1), (.90, 0)); return rope(t, at=(0, 0, -.1 + .20 * sin(t, .1, 2) + .45 * s + .42 * br), swing=SW(t) + 3.4 * loll, roll=RO(t) - 9 * s + 7 * loll + 5 * sh, yaw=-16 * s + 7 * loll, pitch=19 * s + 3 * br, stretch=1.02 + .022 * sin(t, .1, 2) + .045 * s + .038 * br, belly=.04 * s + .055 * br, crown=.035 * br, look=held(t, (0, (0, 0)), (.03, (0, 0)), (.08, (-24, 26)), (.74, (-16, 22)), (.80, (-10, 10)), (.90, (0, 0))), turnto=.25, nod=.2, lid=max(held(t, (.14, 0), (.27, 1), (.76, 1), (.82, 0)), blink(t, .88, long=.02)), low=.1 + .42 * s,
            r=(36 + 38 * late + 9 * br + 9 * sh, 10 - 14 * late, 16 + 8 * late, 26 - 26 * late, 24 - 14 * late, .8 * light), l=(38 + 36 * late + 9 * br - 9 * sh, 10 - 14 * late, 16 + 8 * late, 26 - 26 * late, 24 - 14 * late, .3 * light), R=mix(LOOSE, (100 + 13 * br + 8 * sh, 102 + 20 * br + 14 * sh, 5.1, 10, 8, 18, -4, 8), late), root=(5 * sin(t, .2) - 10 * late, 6, 26 - 16 * late, 1 + .08 * late), flare=.30 + .50 * late + .16 * br, mouth=tuple(V(1.25, .78, 0) * (1 - s) + V(1.6, 1.05, .22 + .16 * max(0, br)) * s), sun=light, dew=-.12 + .24 * light)

    return {'hang': hang, 'sway': sway, 'climb': climb, 'aim': aim, 'greeting': greeting, 'cheer': cheer, 'worried': worried, 'music': music, 'work': work, 'eat': eat, 'nap': nap, 'drag': drag, 'air': air, 'idle': idle, 'land': land, 'walk': walk, 'pose-cheer': pose_cheer, 'pose-offer': offer, 'pose-reach': reach, 'pose-punch': punch, 'pose-wind': wind, 'pose-crouch': crouch, 'pose-sneak': sneak, 'act-bloom': bloom, 'act-drop': drop, 'act-sneeze': sneeze, 'act-sun': bask}
