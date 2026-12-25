"""What Pinch does. Each move is a function of t (0 to 1) that says what he wants; pinch.py lets the body follow.
at, roll, yaw, pitch: the shell. claws: ('body', wrist, way, side of the moving finger, elbow) in the shell's own axes, ('world', ...)
or ('hold', ...) for the rope. eyes: (how far out, lean to the right, lean to you) for each stalk. look: degrees right and up."""
from crab import *
FOOD = V(0, -6.5, -5.2)
C = lambda p, d, n, e, how='body': (how, V(*p), V(*d), V(*n), V(*e))
def mirror(c): m = V(-1, 1, 1); return (c[0], *[q * m for q in c[1:]])
def blend(a, b, k): return ('body' if a[0] == 'body' else a[0], *[u + (v - u) * k for u, v in zip(a[1:], b[1:])])
def keys(poses, t):
    """A claw going through (time, pose) one after the other, round and round."""
    return ('body', *[curve([(a, p[i]) for a, p in poses], t) for i in range(1, 5)])
DANGLE = C((6.9, -4.3, -3.2), (.10, -.16, -1), (-.98, -.15, -.12), (11, -2, 1))      # it hangs in front of the legs, not in line with them, or the whole side is one lump
GUARD = C((7.7, -3.6, -.6), (.04, -.22, 1), (-1, -.15, .05), (8.5, -1, -7))
UPHIGH = C((7.3, -3.4, 3.6), (.10, -.12, 1), (-1, -.15, .05), (11, -2, -2))
TUCK = C((5.0, -5.0, -1.9), (-.86, -.25, .32), (.30, -.1, .95), (9.5, -4.5, -4))
SNAP = lambda t, *at_, w=.05: min(1., .10 + .95 * max([math.exp(-(((t - a + .5) % 1 - .5) / w) ** 2) for a in at_] or [0]))
pulse = lambda t, a, w: math.exp(-(((t - a + .5) % 1 - .5) / w) ** 2)
TOP, PULL, DUTY = .9, 5.6, .58       # how he climbs: pack.json must have cycle = PULL / DUTY
G_ = V(-4.3, -2.1, 8.9)               # the rope, as in pinch.py
DX, DY, DZ = (1.2, 3.0, 4.9, 6.4), (-2.4, -.9, .9, 2.2), (-6.2, -5.8, -4.7, -3.0)


def loose(t, kick=1., curl=0., spread=0., speed=1, extra=None, fan=0.):
    """Eight legs that hang and are never quite still: a slow paddling that runs from the front pair to the back."""
    def legs(s, k):
        h = HIP[s, k]; a = .17 * k + (.42 if s > 0 else 0); x = lerp(DX[k], 1.0 + .3 * k, curl) + 1.9 * spread; z = lerp(DZ[k], -3.0, curl) + 3.3 * spread; y = lerp(DY[k], -.9 + .3 * k, curl); u = kick * sin(t, a, speed); v = kick * sin(t, a + .22, speed); dx, dz = (extra or (lambda s, k: (0, 0)))(s, k)
        if s > 0 and fan: dx += fan * (3.9 - .45 * k); dz += fan * (2.6 - .55 * k)      # he hangs aslant: without this the legs of the lower side lie behind the claw
        return V(h[0] + s * (x + .55 * u + dx), h[1] + y + .35 * v, h[2] + z + .60 * v + dz), V(-s * (.35 - .9 * spread) + s * .22 * u, 0, -1 + .3 * spread), V(h[0] + s * 8.5, h[1] + y * .8, lerp(5.5, 2.0, curl) - 4 * spread)
    return legs
FX, FY = (9.3, 11.8, 12.6, 10.6), (-4.2, -1.4, 1.8, 4.6)
def planted(lift=None, dx=0., wide=0.):
    """Eight feet on the floor, that stay where they are while the shell moves over them."""
    def legs(s, k):
        up = lift(s, k) if lift else 0.; f = V(s * (FX[k] + wide) + dx, FY[k], -5.2 + .13 + up); return f, V(s * .22, 0, -1), V(s * (7.4 + .5 * k) + dx, FY[k] * .8, 9.), 'world'
    return legs
def hind(t, fore):
    """He hangs by his two hind legs, so both claws are free. fore: what the six others do."""
    def legs(s, k):
        if k < 3: return fore(s, k)
        return V(-4.3 + .10 * s, -1.5, 8.9 + (.35 if s > 0 else -.75)), V(-s * .35, -.15, .9), V(-3.4 + s * 9, 5, 5), 'world'
    return legs


def table(me):
    def claws(r, l=('hold',)): return {1: r, -1: l}
    looks = lambda t: ({-1: curve([(.03, -27), (.36, -25), (.46, 24), (.90, 22)], t), 1: curve([(.02, -22), (.22, -22), (.31, 27), (.62, 25), (.67, -4), (.76, -4), (.84, 25), (.93, 24)], t)})
    def hanging(t, **o):
        """The everyday of the rope: slow swing, breath, eyes that go their own ways."""
        lk = looks(t); return {**dict(at=(.35 + .50 * sin(t, .1), 0, -.45 + .24 * sin(t, .05, 2)), roll=20 + 5.0 * sin(t, .1), yaw=4 + 9 * sin(t, .2), pitch=-2 + 4.0 * sin(t, .1, 2), claws=claws(DANGLE), legs=loose(t, 1.6, fan=1.), look={s: (lk[s], 2 + 5 * sin(t, .3 + .3 * s)) for s in SIDES}, eyes={s: (1 + .05 * sin(t, .2 * s, 2), 0, 4 * sin(t, .2 + .2 * s)) for s in SIDES},
                    lid={1: blink(t, .43, .93, long=.028), -1: blink(t, .45, .94, long=.028)}, feel={s: (.9 * sin(t, .1 * s, 3) + 1.6 * pulse(t, .34 + .22 * s, .03), .8 * sin(t, .2 + .1 * s, 4)) for s in SIDES}), **o}

    def hang(t):
        # he waits: the four legs on the left drum twice like the fingers of somebody bored, his eyes on them; later he lifts the free claw and clacks it twice
        drum = lambda k: sum(pulse(t, a + .030 * k, .022) for a in (.07, .22)); beat = pulse(t, .12, .05) + pulse(t, .27, .05)
        def extra(s, k):
            q = pulse(t, .66 + .025 * k, .03); d = drum(k) if s < 0 else .35 * drum(k); return .9 * q + 1.3 * d, .9 * q + 3.2 * d
        up = curve([(.0, 0), (.54, 0), (.61, 1), (.76, 1), (.87, 0)], t); r = blend(DANGLE, C((8.6, -4.2, -.6), (.42, -.35, .85), (-.9, -.2, .4), (10.5, -2, -5)), up); o = hanging(t, open={1: SNAP(t, .645, .705, w=.020), -1: .12}); o['claws'] = claws(r); o['roll'] += 3.2 * up + 2.2 * beat; o['at'] = (o['at'][0], 0, o['at'][2] + .30 * beat); o['legs'] = loose(t, 1.3, extra=extra, fan=1.); o['soft'] = dict(leg=(4.2, .40)); return o
    def sway(t):
        s = 2 * t - 1; k = abs(s); r = blend(DANGLE, C((8.4, -3.2, -1.9), (.75, -.12, -.66), (-.6, -.15, -.7), (11, -1, 3)), max(0, s)) if s > 0 else blend(DANGLE, C((5.6, -4.0, -3.9), (-.55, -.2, -.85), (-.8, -.1, .5), (10, -1, 0)), k)
        return dict(at=(.30 + 1.6 * s, 0, -.40 + .1 * k), roll=20 - 17 * s, yaw=5 - 12 * s, pitch=-2, claws=claws(r), legs=loose(.1, 0., extra=lambda a, q: ((a * 3.1 * s, .5 * k + (.9 * k if a * s > 0 else 0))), fan=1. - .35 * max(0, s)), look=(-24 * s, 3), eyes={a: (1.02, 25 * s, 0) for a in SIDES}, feel={a: (a * 3.6 * s, -.9 * k) for a in SIDES}, mouth=(1.4 - .25 * k, .5 - .3 * k, .75 * max(0, k - .25)), open={1: .12 + .45 * k, -1: .12}, chew=0)
    def climb(t):
        # one long pull after the other: the left claw drags the rope down past his eye, and while it flies up again his two
        # front legs on that side walk up the rope and carry him. The free claw and the other legs swing against the jerk
        RUN = PULL / DUTY; u = t % 1
        if u <= DUTY: dz, off, op = TOP - RUN * u, 0., .08
        else: q = (u - DUTY) / (1 - DUTY); dz = TOP - PULL + PULL * ease(q); off = 1.7 * math.sin(math.pi * q) ** .8; op = .08 + .90 * math.sin(math.pi * min(1, q * 1.05)) ** .6
        up = .5 - .5 * math.cos(TAU * (t - .06)); sag = sin(t, .30)      # up: the shell comes along with the pull
        def legs(s, k):
            if s > 0 or k > 1: return loose(t, 1.5, .05, .10, extra=lambda s, k: (.5 * s * sag, 1.5 * max(0, sin(t, .1 + .12 * k + .3 * (s > 0)))), fan=1.)(s, k)
            v = (t - (.50 if k == 0 else .0)) % 1; D = .56; low = 5.3 - RUN * D
            if v < D: z, o = 5.3 - RUN * v, 0.
            else: q = (v - D) / (1 - D); z, o = low + (5.3 - low) * ease(q), math.sin(math.pi * q)
            return V(G_[0] + .35 - 2.6 * o, G_[1] - 1.5 - .5 * k - .8 * o, z), V(.80, -.1, .55), V(-14, -3, 6. + .3 * z), 'world'
        free = blend(DANGLE, C((9.0, -3.8, -1.2), (.80, -.25, .35), (-.5, -.15, .8), (11, -2, -5)), up)
        return dict(at=(.45 + .30 * sag, 0, -.95 + .95 * up), roll=21 - 10 * up, yaw=6 + 5 * sag, pitch=-9 + 5 * sag, claws={1: free, -1: ('hold', dz, off)}, open={1: .15 + .6 * up, -1: op}, legs=legs, tight=((-1, 0), (-1, 1)), look={s: (-15, 26) for s in SIDES}, eyes={1: (1.12, 4 - 7 * sag, 5), -1: (1.10, 13 - 6 * sag, 5)}, feel={s: (.9 * sag - .4, -.7 * sag) for s in SIDES}, brow=-9, mouth=(1.30, .30, .16 + .50 * up), lid=.05, chew=3, soft=dict(body=(7., .6), claw=(4.6, .4), leg=(5., .4), open=(12., .8), eye=(6., .35)))
    def aim(t):
        a = lerp(10, 110, t); d = V(math.sin(R(a)), -.22, -math.cos(R(a))); d = unit(d); sh = V(4.4, -1.9, -2.6) + V(.3, 0, -.4); w = sh + d * 5.6; return dict(at=(.3, 0, -.4), roll=lerp(23, 13, t), yaw=14, pitch=lerp(6, -8, t), claws=claws(('world', w, d, unit(V(-math.cos(R(a)), -.1, -math.sin(R(a)))), sh + V(5, 0, 4) if a < 60 else sh + V(5, 0, -5))), open={1: .42, -1: .12}, legs=loose(.1, 0., .1, fan=.8), look=(24, lerp(-28, 24, t)), eyes={1: (1.12, 20, 6), -1: (1.0, 14, 4)}, mouth=(1.25, .5, .12), chew=0)
    def greeting(t):
        # the wave of a crab: the big claw goes out and up in an arc and beckons
        w = sin(t, 0, 2); up = C((8.6 + .5 * w, -3.8, 3.2 + .5 * sin(t, .2, 2)), (.12 + .62 * w, -.12, 1), (-1, -.1, .12 + .62 * w), (11, -2, -3)); return hanging(t, at=(.3 + .25 * w, 0, -.3 + .25 * sin(t, .1, 4)), roll=15 + 5 * w, yaw=8, pitch=-6 + 2 * sin(t, .1, 4), claws=claws(up), open={1: SNAP(t, .25, .75, w=.09), -1: .12}, legs=loose(t, .9, extra=lambda s, k: ((.8, 1.3 * max(0, sin(t, .06 * k, 2))) if s > 0 else (0, 0)), fan=.6), look=(8, 4), eyes={s: (1.12, 9 * w, 6) for s in SIDES}, low=.4, lid={1: blink(t, .55, long=.04), -1: blink(t, .57, long=.04)}, mouth=(1.75, .75, .85 + .2 * sin(t, .1, 2)), soft=dict(claw=(6., .55), body=(6., .6), eye=(5., .4)))
    def cheer(t):
        up = .5 - .5 * math.cos(TAU * 2 * t); a = lambda s: C((8.1, -3.6, 2.2 + 1.9 * up), (.25 + .35 * s * sin(t, .1), -.12, 1), (-1, -.1, .25), (11, -2, -4)); return dict(at=(-3.4, -1.4, 1.1 + 1.3 * up), roll=7 * sin(t, .05), yaw=5 * sin(t, .1), pitch=-9 + 5 * up, claws={1: a(1), -1: mirror(a(-1))}, open={1: SNAP(t, .0, .5, w=.09), -1: SNAP(t, .25, .75, w=.09)}, legs=hind(t, loose(t, 1.3, 0., .35 + .2 * up, 2)), look=(0, 8), eyes={s: (1.18, s * 7, 4) for s in SIDES}, low=.45, mouth=(1.8, .8, .9 + .4 * up), feel={s: (.5, 1.2 * up) for s in SIDES}, soft=dict(body=(7., .6), claw=(6., .5), leg=(4.5, .4), eye=(5., .35), open=(12, .8)))
    def worried(t):
        # everything goes in under the shell; one eye comes out to see whether it is over
        j = math.sin(TAU * 15 * t); peek = curve([(.0, 0), (.36, 0), (.44, 1), (.72, 1), (.77, 0)], t); d = curve([(.40, 0), (.48, -1), (.56, -1), (.62, 1), (.71, 1), (.80, 0)], t); fl = pulse(t, .800, .030) - .45 * pulse(t, .885, .035); out = curve([(.30, 0), (.46, 1), (.70, 1), (.775, 0)], t)      # out: he leans after his eye. fl: something is there, back in with a jerk
        return dict(at=(-.4 + .16 * j + .35 * out - .25 * fl, 0, .55 - .30 * out + .85 * fl), roll=13 + 1.6 * j + 4.5 * out - 6 * fl, yaw=2 + 5 * out, pitch=8 - 4 * out + 5 * fl, claws=claws(C((5.2 + .12 * j + .5 * out - .3 * fl, -5.4, -1.7 - .4 * out), (-.90, -.18, .16), (.12, -.1, 1), (9, -5, -4))), open={1: .05, -1: .1}, legs=loose(t, .0, 1., extra=lambda s, k: ((.13 * j + .5 * out - .5 * fl) * s, .18 * math.sin(TAU * 15 * t + 2 * k) - .35 * out + .5 * fl)), look={1: (30 * d, 6), -1: (0, -8)}, lid={1: lerp(.45, .0, peek), -1: .55}, eyes={1: (lerp(.22, .86, peek), 9 * d, 0), -1: (.20, 0, 0)}, low=0, brow=16, mouth=(1.15, -.55, .06 + .05 * j), palp={s: .5 + .5 * math.sin(TAU * 10 * t + s) for s in SIDES}, feel={s: (-1.0 + .3 * j, -2.6) for s in SIDES}, soft=dict(body=None, claw=None, leg=None, eye=(6., .5), look=(9., .8), face=None))
    def music(t):
        # claws as castanets, legs drumming, hips to the beat
        b = abs(math.sin(TAU * t)); side_ = sin(t, .04); hi = lambda s: .5 - .5 * sin(t, .04) * s
        a = lambda s: blend(C((8.9, -4.2, -1.9), (.72, -.35, .38), (-.45, -.1, .85), (10, -3, -6)), C((6.6, -3.8, 4.6), (-.30, -.14, 1), (-1, -.1, -.28), (11, -2, -1)), hi(s)); clack = lambda s: max(pulse(t, q, .035) for q in ((.10, .24, .60) if s > 0 else (.35, .74, .90)))
        return dict(at=(-3.0 + .85 * side_, -1.4, .9 + .9 * b), roll=11 * side_, yaw=9 * side_, pitch=-6 + 6 * b, claws={1: a(1), -1: mirror(a(-1))}, open={s: .04 + .9 * (1 - clack(s)) for s in SIDES}, legs=hind(t, loose(t, .3, extra=lambda s, k: (.3, 1.9 * abs(math.sin(TAU * (2 * t + .12 * k + (.25 if s > 0 else 0))))))), look=(12 * side_, 0), lid=.24 + .22 * sin(t, .3), eyes={s: (1.05 + .12 * b, 15 * side_, 0) for s in SIDES}, low=.5, mouth=(1.7, .75, .35 + .45 * b), feel={s: (.8 * side_ * s, 1.4 * b) for s in SIDES}, chew=4, soft=dict(body=(9., .7), claw=(8., .6), leg=(9., .6), eye=(6., .4), open=(16., .8), feel=(4., .25), face=(10., .8)))
    def eat(t):
        # claw over claw: down to the strawberry, a pinch, out to the side with the piece where everybody can see it, and into the mouth. Each eye goes with its own claw
        def phase(s): return (t + (0 if s > 0 else .5)) % 1
        def one_(s):
            down = C((7.0, -6.3, -3.3), (-.95, -.04, -.16), (.16, -.1, 1), (10, -5, -7)); out = C((9.7, -4.6, .9), (.20, -.32, .93), (-.93, -.1, .25), (11.5, -2, -6)); mouth = C((6.3, -6.1, -4.1), (-.83, .13, .52), (.50, -.1, .83), (10.5, -4, -8)); wait = C((9.0, -4.8, -.9), (.10, -.35, .90), (-.95, -.1, .1), (11.5, -2, -7))
            c = keys([(.02, wait), (.13, down), (.21, down), (.33, out), (.39, out), (.49, mouth), (.60, mouth), (.73, wait), (.94, wait)], phase(s)); return c if s > 0 else mirror(c)
        op = lambda s: curve([(.0, .55), (.10, .95), (.17, .16), (.50, .16), (.58, .55), (.70, .30)], phase(s)); bite = lambda s: curve([(.38, 0), (.47, 1), (.55, 1), (.61, 0)], phase(s)); m = max(bite(1), bite(-1)); chew = (1 - m) * math.sin(TAU * 8 * t); l = lambda s: curve([(.04, 0), (.12, 1), (.22, 1), (.32, -.25), (.40, -.25), (.50, .75), (.58, .75), (.70, 0)], phase(s)); w = sum(s * curve([(.02, 0), (.13, -1), (.21, -1), (.34, 1), (.40, 1), (.52, 0)], phase(s)) for s in SIDES)
        def fore(s, k):
            if k == 0: return FOOD + V(s * 1.55, .2, -.55 + .1 * sin(t, 0, 2)), V(-s * .80, -.35, .42), V(s * 9, -5, -1)
            return loose(t, 1., .1, .12)(s, k)
        return dict(at=(-3.4 + .45 * w, -1.4, 1.5 + .12 * chew + .28 * m), roll=4.5 * w, yaw=3 * w, pitch=1 + 7 * m, claws={s: one_(s) for s in SIDES}, open={s: op(s) for s in SIDES}, legs=hind(t, fore), look={s: (-s * 16 * l(s) + 6 * s, -30 * max(0, l(s)) + 2) for s in SIDES}, eyes={s: (1.04, -s * 14 * l(s), 24 * l(s)) for s in SIDES}, lid={1: blink(t, .72, long=.03), -1: blink(t, .22, long=.03)}, mouth=(1.40 - .28 * abs(chew), .62, .14 + .85 * m + .20 * chew), low=.3 + .25 * (1 - m), palp={s: .5 + .5 * math.sin(TAU * 10 * t + 1.6 * s) for s in SIDES}, soft=dict(claw=(5.5, .62), body=(5., .6), eye=(5., .5), leg=(5., .6), face=(12., .9)))
    def nap(t):
        # deep slow breaths; and he dreams: a claw snaps at something and the legs run
        b = curve([(.0, -1), (.42, 1), (.52, 1), (.92, -1)], t); tw = lambda a: pulse(t, a, .030); return dict(at=(.45 + .15 * b, 0, -.75 + .55 * b), roll=27 - 4.0 * b, yaw=8, pitch=9 + 5 * b, claws=claws(C((7.2 + .25 * b, -3.4, -4.0 + .3 * b), (.12 + .10 * b, -.05, -1), (-1, -.1, -.1), (11, -1, 1))), open={1: .30 + .10 * b - .30 * tw(.70) - .30 * tw(.80), -1: .1}, legs=loose(t, .35, .15, extra=lambda s, k: (0, (1.5 if s < 0 else .8) * (tw(.66 + .035 * k) + .8 * tw(.78 + .035 * k)) + .25 * b), fan=.9), look=(0, -20), lid=1., eyes={1: (.62, 40, 26), -1: (.62, 8, 34)}, mouth=(.9, .35, .16 + .1 * b), palp={s: .2 + .1 * b for s in SIDES}, feel={s: (.4, -2.6 + .3 * b) for s in SIDES}, low=.3)
    def work(t):
        # four feet type, the claw hits the last key; one eye reads, the other keeps watch
        line = curve([(.0, -1), (.40, 1), (.50, -1), (.88, 1), (.97, -1)], t); busy = curve([(.0, 1), (.38, 1), (.42, .0), (.52, 1), (.86, 1), (.90, 0), (.97, 1)], t); ding = max(pulse(t, .445, .022), pulse(t, .925, .022))
        def legs(s, k):
            if k > 1: return loose(t, .5, .1)(s, k)
            tap = max(0, math.sin(TAU * (9 * t + .27 * k + (.5 if s > 0 else 0)))) * busy; return V(s * (.75 + 1.05 * k) + .55 * line, -8.1, -4.3 + 1.0 * tap), V(-s * .12, -.25, -1), V(s * (9 + 2 * k), -4, 3)
        r = blend(C((6.2, -5.4, .4), (.30, -.4, .85), (-1, -.1, .3), (10, -4, -5)), C((6.6, -8.2, -2.0), (-.78, -.12, -.52), (-.3, -.1, 1), (10, -6, 2)), ding); wat = curve([(.0, 0), (.16, 0), (.22, 1), (.36, 1), (.42, 0), (.62, 0), (.67, -1), (.80, -1), (.86, 0)], t)
        return hanging(t, at=(.1 + .06 * line, 0, -.3 + .07 * sin(t, .1, 2)), roll=13 + 1.5 * line + 2 * ding, yaw=2 + 2 * line, pitch=8 + 3 * ding, claws=claws(r), open={1: .5 - .45 * ding, -1: .12}, legs=legs, look={-1: (12 * line, -32), 1: (lerp(12 * line, 26 * wat, abs(wat)), lerp(-32, 6, abs(wat)))}, eyes={-1: (1., 8 + 5 * line, 27), 1: (1., lerp(5 * line, 20 * wat, abs(wat)), lerp(27, 0, abs(wat)))}, lid={1: blink(t, .44, long=.03), -1: blink(t, .90, long=.03)}, mouth=(1.2, .45, .10 * ding), low=.2, soft=dict(claw=(7., .6), leg=(11., .8), body=(5., .6)))

    # ------------------------------------------------ in the air
    def flying(t, wild):
        a = C((8.6, -3.6, lerp(-.8, 3.0, wild)), (lerp(.45, .35, wild), -.2, lerp(.55, 1, wild)), (-1, -.1, .4), (11, -2, lerp(-6, -3, wild))); sw = lambda s: (a[0], a[1] + V(.5 * sin(t, .1 + .25 * s), 0, .9 * sin(t, .25 * s)), a[2] + V(.35 * sin(t, .2 + .25 * s), 0, 0), a[3], a[4])
        n = 2; return dict(at=(0, 0, .15 * sin(t, .1, 2)), roll=(4 + 3 * wild) * sin(t), yaw=6 * sin(t, .1), pitch=lerp(-3, -12, wild), claws={1: sw(1), -1: mirror(sw(-1))}, open={s: .35 + .6 * max(0, sin(t, .25 * s, 2)) for s in SIDES}, legs=loose(t, lerp(2.2, 1.6, wild), 0., lerp(.25, 1.15, wild), n), look=(14 * sin(t, .05), lerp(2, -18, wild)), eyes={s: (lerp(1.08, 1.28, wild), s * lerp(4, 12, wild) + 5 * sin(t, .2), 0) for s in SIDES}, low=0, brow=10 * wild, mouth=(lerp(1.3, 1.05, wild), lerp(.35, -.1, wild), lerp(.35, 1.1, wild)), feel={s: (0, lerp(0, 1.6, wild)) for s in SIDES}, soft=dict(leg=(6., .5), claw=(5., .5), body=(6., .6)))

    # ------------------------------------------------ on the floor
    def standing(t, **o):
        g = o.pop('r', GUARD), o.pop('l', None); l = g[1] or mirror(GUARD); return {**dict(at=(0, 0, .75), roll=0, yaw=0, pitch=-3, claws={1: g[0], -1: l}, legs=planted(), look=(0, 0), open={1: .22, -1: .22}, feel={s: (.9 * sin(t, .1 * s, 2), .8 * sin(t, .2 + .1 * s, 3)) for s in SIDES}, soft=dict(leg=(7., .9), claw=(3.6, .5))), **o}
    def idle(t):
        lk = looks(t); w = sin(t, .05); br = sin(t, .1, 2); box = lambda s: C((7.7 + .25 * sin(t, .3 * s, 2), -3.6, -.6 + .45 * sin(t, .1 + .25 * s, 2)), (.04 + .14 * sin(t, .3 * s, 2), -.22, 1), (-1, -.15, .05), (8.5, -1, -7))
        tap = lambda s, k: (1.0 * pulse(t, .20 + .035 * k, .018) + 1.0 * pulse(t, .29 + .035 * k, .018)) * (s > 0) + (1.0 * pulse(t, .68 + .035 * k, .018)) * (s < 0)
        return standing(t, at=(.55 * w, 0, .72 + .22 * br), roll=2.6 * w, yaw=4 * sin(t, .2), pitch=-3 + 2 * br, r=box(1), l=mirror(box(-1)), open={1: SNAP(t, .56, .62, w=.022), -1: SNAP(t, .10, w=.024)}, legs=planted(tap), look={s: (lk[s], 2) for s in SIDES}, eyes={s: (1 + .05 * br, 0, 4 * sin(t, .2 * s)) for s in SIDES}, lid={1: blink(t, .43, .93, long=.028), -1: blink(t, .45, .94, long=.028)})
    def walk(t):
        # sideways, facing you, eight legs in waves: the ones in front pull, the ones behind push
        GO, RND, D = 23.92, 2, .56; stroke = GO / RND * D
        def legs(s, k):
            u = (t * RND + .25 * k + (.5 if s > 0 else 0) + .04 * k) % 1; x = s * (FX[k] - .7)
            if u < D: q = stroke * (.5 - u / D); z = 0.
            else: p = (u - D) / (1 - D); q = stroke * (ease(p) - .5); z = 2.3 * math.sin(math.pi * p) ** .9
            return V(x + .5 + q * .985, FY[k], -5.2 + .13 + z), V(.10 * s + .28 * (z > 0) * math.sin(TAU * u), 0, -1), V(x * .72 + .4 * q + s * 1.5, FY[k] * .8, 9.), 'world'
        b = sin(t, .05, 4); g = lambda s: C((7.5, -4.0, -.2 + .55 * sin(t, .1 + .25 * s, 4)), (.10 - .10 * s + .10 * sin(t, .25 * s, 2), -.22, 1), (-1, -.15, .05), (8.5, -1, -7)); return dict(at=(.5, 0, 1.0 + .34 * b), roll=5 + 2.2 * sin(t, .1, 2), yaw=7, pitch=-3 + 1.5 * sin(t, .2, 4), claws={1: g(1), -1: mirror(g(-1))}, open={1: .35 + .25 * sin(t, 0, 2), -1: .35 + .25 * sin(t, .5, 2)}, legs=legs, exact=True, look={1: (30, 0), -1: (26, 2)}, eyes={1: (1.06 + .05 * b, 18, 0), -1: (1.0 + .05 * b, 9, 0)}, low=.25, mouth=(1.55, .6, .30 + .15 * sin(t, .1, 4)), feel={s: (-1.6 * s, -.4 + .5 * sin(t, .1 * s, 4)) for s in SIDES}, chew=6, soft=dict(body=(12., .7), claw=(7., .4), eye=(6., .35), feel=(5., .3)))
    def jump(t):
        up = .5 - .5 * math.cos(TAU * 2 * t); a = lambda s: C((7.9, -3.6, 2.4 + 1.6 * up), (.22 + .30 * s * sin(t, .1), -.12, 1), (-1, -.1, .2), (11, -2, -4)); lift = lambda s, k: 1.6 * max(0, math.sin(TAU * (2 * t + .11 * k + (.5 if s > 0 else 0)))) ** 1.3
        return standing(t, at=(.5 * sin(t), 0, .2 + 1.7 * up), roll=6 * sin(t, .05), pitch=-10 + 5 * up, r=a(1), l=mirror(a(-1)), open={1: SNAP(t, 0, .5, w=.09), -1: SNAP(t, .25, .75, w=.09)}, legs=planted(lift), look=(0, 6), eyes={s: (1.18, s * 7, 4) for s in SIDES}, low=.45, mouth=(1.8, .8, .9 + .35 * up), soft=dict(body=(8., .6), claw=(6., .5), leg=(12., .8), eye=(5., .35), open=(12., .8)))
    def land(u):
        """The feet touch the floor, the shell comes down between the legs, the claws last; then up again a little too far. It is
        one second and a half of falling and standing (pinch.py, LAND); only the half second after the first touch is shown."""
        q = (u - .45) * 2.; i = idle(0.); g = i['claws'][1]; up = C((8.4, -3.4, 3.6), (.42, -.2, 1), (-1, -.1, .3), (11, -2, -3)); low_ = C((8.8, -4.6, -.9), (.55, -.4, .62), (-.7, -.1, .7), (11.5, -4, -1.5))
        def arm(s): return up if q < .02 or u > .97 else blend(up, low_, ease(clamp((q - .02) / .10))) if q < .15 else blend(low_, g, ease(clamp((q - .15) / .16)))
        z = path([(-.05, 2.1), (.0, 1.9), (.09, -1.15), (.15, -1.2), (.30, 1.25), (.42, i['at'][2])], q); st = path([(0., 1.28), (.07, 1.2), (.12, .55), (.18, .6), (.29, 1.16), (.42, 1.)], q)
        if u > .97: z, st = 2.1, 1.28
        return standing(0., at=(0, 0, z), roll=path([(0, 4), (.12, -4), (.30, 2), (.44, i['roll'])], q), yaw=i['yaw'], pitch=path([(0, -12), (.1, 4), (.3, -6), (.42, -3)], q), r=arm(1), l=mirror(arm(-1)), open={s: path([(0, .9), (.12, .1), (.3, .4), (.45, .2)], q) for s in SIDES}, legs=planted(wide=path([(0, -.35), (.12, .15), (.45, 0)], q)), exact=True, look=(0, path([(0, -18), (.2, -4), (.4, 2)], q)), eyes={s: (st, s * path([(0, 12), (.12, 20), (.3, -4), (.45, 0)], q), 0) for s in SIDES}, lid=path([(.03, 0.), (.09, .85), (.17, .8), (.26, 0.)], q), low=.1, brow=path([(0, 10), (.2, 0)], q), mouth=(path([(0, 1.05), (.25, 1.45)], q), path([(.05, -.1), (.35, .62)], q), path([(0, 1.1), (.12, .25), (.4, 0.)], q)), soft=dict(body=(14., .8), claw=(6., .5), eye=(6., .35), feel=(5., .25), open=(12., .8), face=(14., .9), look=(12., .8)))
    def quiet(t, **o): br = sin(t, .1); return standing(t, **{**dict(at=(0, 0, .75 + .15 * br), pitch=-3 + br), **o})
    WANT = lambda p: V(*p)
    def fixed(p, d, n, e): return C(p, d, n, e, 'world')
    def offer(t): return quiet(t, yaw=12, roll=3, r=fixed((8.6, -6.2, -.6 + .08 * sin(t, .1)), (.92, -.28, .22), (-.2, -.1, 1), (7, -5, -7)), open={1: .32, -1: .2}, look=(18, -2 + 4 * sin(t, .1)), eyes={1: (1.05, 16, 10), -1: (1., 10, 6)}, lid=blink(t, .6, long=.05), low=.35, mouth=(1.65, .7, .30 + .1 * sin(t, .1)))
    def reach(t): w = sin(t); return quiet(t, at=(.5, 0, 1.5 + .15 * w), yaw=8, roll=-9, pitch=-14, r=fixed((8.4 + .2 * w, -3.6, 5.6 + .2 * w), (.24, -.05, 1), (-1, -.1, .24), (11, -2, -2)), open={1: .6 + .2 * sin(t, .1, 2), -1: .2}, look=(16, 26), eyes={1: (1.2, 14, -6), -1: (1.12, 8, -6)}, low=.05, mouth=(1.3, .5, .5 + .1 * w))
    def punch(t): w = sin(t); return quiet(t, at=(1.4 + .25 * w, 0, .5), yaw=22, roll=10 + w, r=fixed((9.6 + .25 * w, -5.6, .6), (1, -.12, .12), (-.1, -.1, 1), (6, -6, -7)), l=C((-6.2, -5.4, -1.6), (.62, -.45, .55), (.6, 0, -.6), (-9, -3, -7)), open={1: .06, -1: .1}, look=(16, 2), eyes={s: (.9, 14, 8) for s in SIDES}, lid=.30, low=.5, brow=-16, mouth=(1.35, .05, .35 + .12 * abs(w)))
    def wind(t):
        w = sin(t); j = sin(t, .1, 3); a = lambda s: C((7.9, -3.4, 3.2 + .3 * w), (.35 + .1 * j * s, -.1, 1), (-1, -.1, .3), (11, -2, -3)); return quiet(t, at=(-.9, 0, 1.3 + .15 * w), roll=-7, pitch=-22 + w, r=a(1), l=mirror(a(-1)), open={1: .9, -1: .9}, look=(14, -6), eyes={s: (1.3, 6, -8) for s in SIDES}, low=0, brow=14, mouth=(1.0, -.2, .85 + .1 * j), legs=planted(lambda s, k: 1.4 + .3 * j if k == 0 else 0))
    def crouch(t): br = sin(t, .1); return quiet(t, at=(0, 0, -.75 + .12 * br), pitch=2, r=C((7.3, -4.4, -1.4), (-.12, -.3, .95), (-1, -.1, -.1), (10, -3, -5)), look={1: (16 * sin(t, .05), 10), -1: (16 * sin(t, .25), 10)}, eyes={s: (1.08, 0, 0) for s in SIDES}, lid=blink(t, .5, long=.05), low=.3, mouth=(1.35, .5, .1))
    def sneak(t):
        up = lambda s, k: 1.8 * max(0, sin(t, .13 * k + (.5 if s > 0 else 0))); return quiet(t, at=(.3 * sin(t, .1), 0, -.2 + .12 * sin(t, .1, 2)), yaw=10, roll=3, pitch=4, r=C((6.0, -5.2, -1.2), (-.6, -.3, .7), (-.7, -.1, -.6), (10, -4, -5)), l=mirror(C((6.0, -5.2, -1.2), (-.6, -.3, .7), (-.7, -.1, -.6), (10, -4, -5))), open={1: .05, -1: .05}, legs=planted(up), look={1: (30, -2), -1: (-24 + 40 * (t > .5), 0)}, eyes={1: (1.2, 22, 0), -1: (.7, 4, 0)}, lid={1: .1, -1: .35}, low=.4, mouth=(1.0, .5, 0.), soft=dict(leg=(9., .8), claw=(3.6, .5)))

    # ------------------------------------------------ what only he does
    def bubbles(t):
        # puff, puff, puff: foam, then one that gets too big and bursts on his nose
        puff = sum(pulse(t, a, .022) for a in (.13, .20, .27)); blow = curve([(.0, 0), (.09, 0), (.13, 1), (.50, 1), (.60, .3), (.68, .3), (.72, 0), (.98, 0)], t); see = curve([(.0, 0), (.30, 0), (.40, 1), (.68, 1), (.71, 0), (.98, 0)], t); shock = curve([(.0, 0), (.685, 0), (.705, 1), (.77, .55), (.86, 0)], t); back = curve([(.0, 0), (.69, 0), (.715, 1), (.80, .15), (.88, 0)], t); o = hanging(t); lk = o['look']; k = max(blow, see, shock); poke = curve([(.0, 0), (.46, 0), (.62, 1), (.685, 1), (.72, .0), (.95, 0)], t)
        r = blend(DANGLE, C((8.2, -6.2, .8), (-.35, -.35, .85), (-.85, -.1, -.4), (10.5, -4, -4)), poke); r = blend(r, C((9.2, -3.0, 1.4), (.6, -.1, .8), (-.8, -.1, .6), (11, -1, -3)), back)
        o.update(at=(o['at'][0] - .5 * back, 0, o['at'][2] + .25 * puff + .7 * back), roll=o['roll'] - 5 * blow - 8 * back, yaw=lerp(o['yaw'], 0, blow), pitch=o['pitch'] + 6 * puff - 5 * blow - 17 * back, claws=claws(r), open={1: .12 + .55 * poke + .8 * back, -1: .12},
                 look={s: (lerp(lerp(lk[s][0], 0, k), -s * 24, see), lerp(lerp(lk[s][1], -26 * blow, blow), 3 * ss(t, .5, .6) - 14, see)) for s in SIDES}, eyes={s: (1 + .10 * see - .55 * shock * (t < .80), -s * 17 * see + s * 12 * shock, 26 * see + 8 * blow - 10 * shock) for s in SIDES},
                 lid={1: max(shock * (t < .79), blink(t, .84, .93, long=.02), .14 * blow), -1: max(shock * (t < .76), blink(t, .86, .94, long=.02), .14 * blow)}, legs=loose(t, 1. - .6 * see, .25 * see, .55 * back, fan=1. - .5 * back), mouth=(lerp(1.45, .55, blow) + .4 * shock, lerp(.62, .1, max(blow, shock)), .30 * blow + .25 * puff + .7 * shock), palp={s: .5 + .5 * math.sin(TAU * 16 * t + 1.6 * s) for s in SIDES}, brow=12 * shock, low=.1 + .25 * see, soft=dict(body=(4.5, .45), claw=(3.6, .45), eye=(5., .33), face=(9., .8)))
        return o
    def polish(t):
        # a cloth from behind the shell, a rub, and then a long look at the handsome crab in there
        a = TAU * 4 * (t - .22) / .28; rub = curve([(.0, 0), (.17, 0), (.22, 1), (.49, 1), (.55, 0), (.97, 0)], t); adm = curve([(.0, 0), (.52, 0), (.58, 1), (.79, 1), (.86, 0)], t); spy = curve([(.0, 0), (.05, 0), (.12, .7), (.50, .7), (.56, 0), (.98, 0)], t)
        behind = C((7.9, 2.0, -1.2), (-.80, .55, .15), (.1, 0, 1), (11, 2, -4)); at_ = C((7.8 + 1.0 * math.sin(a), -5.6, -.9 - .80 * math.cos(a)), (-.87, .26, .22), (.2, -.1, 1), (10.5, -5, -6)); proud = C((6.9, -4.8, -.6), (.72, -.50, .48), (-.45, -.1, .88), (10.5, -2, -6)); r = keys([(.01, DANGLE), (.045, DANGLE), (.105, behind), (.145, behind), (.215, at_), (.495, at_), (.57, proud), (.80, proud), (.865, behind), (.90, behind), (.985, DANGLE)], t)
        o = hanging(t); lk = o['look']; k = max(spy, adm); tilt_ = curve([(.0, 0), (.58, 0), (.63, -1), (.68, -1), (.73, 1), (.79, 1), (.86, 0)], t); c = rub * math.cos(a)
        o.update(at=(o['at'][0] + .28 * rub * math.sin(a), 0, o['at'][2] + .10 * c), roll=o['roll'] - 4 * k + 2.4 * rub * math.sin(a) + 5 * tilt_ * adm, yaw=lerp(o['yaw'], -9, k), pitch=o['pitch'] + 1.6 * c + 3 * adm, claws=claws(r), open={1: curve([(.0, .12), (.06, .5), (.115, .5), (.135, .0), (.865, .0), (.89, .5), (.95, .12)], t), -1: .12},
                 look={1: (lerp(lk[1][0], -4 + 8 * tilt_, k), lerp(lk[1][1], -46, k)), -1: (lerp(lk[-1][0], 30, k), lerp(lk[-1][1], lerp(-20, -34, adm), k))}, eyes={1: (1 + .15 * adm, 6 * adm + 9 * tilt_ * adm, 30 * spy + 62 * adm), -1: (1 + .28 * adm, 18 * spy + 46 * adm + 7 * tilt_ * adm, 10 * spy + 36 * adm)},
                 lid={1: max(blink(t, .93, long=.02), .22 * rub, .15 * adm), -1: max(blink(t, .94, long=.02), 1. * pulse(t, .735, .022))}, mouth=(lerp(1.45, 1.85, adm) - .35 * rub, .62 + .25 * adm, .10 * rub + .35 * pulse(t, .60, .04)), low=.1 + .35 * adm, shine=curve([(.0, 0), (.24, 0), (.48, 1), (.88, 1), (.98, 0)], t), legs=loose(t, 1., .1 * k, extra=lambda s, q: (.30 * rub * math.sin(a + q), .25 * rub * math.cos(a + q)), fan=1.), soft=dict(claw=(6.5, .65), body=(4.6, .6), eye=(4.6, .42)))
        return o
    def threat(t):
        # who goes there! claws up, belly out. Oh, it is you
        see = curve([(.0, 0), (.02, 0), (.06, 1), (.52, 1), (.60, 0), (.98, 0)], t); duck = curve([(.0, 0), (.07, 0), (.12, 1), (.155, 0), (.98, 0)], t); rear = curve([(.0, 0), (.13, 0), (.185, 1), (.47, 1), (.53, .82), (.575, .0), (.98, 0)], t); who = curve([(.0, 0), (.42, 0), (.48, 1), (.54, 1), (.58, 0), (.98, 0)], t); shy = curve([(.0, 0), (.555, 0), (.63, 1), (.76, 1), (.84, 0)], t); wav = curve([(.0, 0), (.74, 0), (.80, 1), (.92, 1), (.985, 0)], t); j = math.sin(TAU * 13 * t) * rear * (1 - who)
        hi = lambda s: C((8.4 + .25 * j, -3.2, 3.9), (.38 + .10 * j * s, -.05, 1), (-1, -.1, .38), (11.5, -1, -2)); lo = C((7.4, -4.4, -2.2), (-.2, -.3, .95), (-1, -.1, -.1), (10, -3, -6)); hide = C((5.0, -5.6, -1.6), (-.80, -.15, .50), (-.45, -.1, -.85), (9.5, -4.5, -5)); w = sin(t, 0, 14); hi5 = C((7.0 + .35 * w, -5.0, .4), (.10 + .55 * w, -.15, 1), (-1, -.1, .1 + .55 * w), (9.5, -3, -5))
        g = lambda s: blend(blend(blend(GUARD, lo, duck), hi(s), rear), hide, shy)
        r = blend(g(1), hi5, wav); lk = looks(t); lk = {s: lerp(lk[s] * 0 + (-24 if t < .5 else 20), 0, 1) for s in SIDES}
        return standing(t, at=(-.7 * rear + .3 * who, 0, .72 + .15 * sin(t, .1, 2) * (1 - rear) - 1.5 * duck + 1.7 * rear - 1.45 * shy), roll=-3 * rear + 3 * j * .4 + 5 * who - 5 * shy, yaw=5 * rear + 4 * see, pitch=-3 + 5 * duck - 32 * rear + 12 * who * rear + 8 * shy, r=r, l=mirror(g(-1)), open={1: .22 + .75 * rear * (1 - .5 * who) - 1.0 * pulse(t, .27, .016) - 1.0 * pulse(t, .345, .016) + .35 * wav, -1: .22 + .75 * rear * (1 - .5 * who) - 1.0 * pulse(t, .285, .016) - 1.0 * pulse(t, .36, .016)},
                        legs=planted(lambda s, k: (3.2 + .5 * j * s) * rear if k == 0 else 1.0 * rear * (.5 + .5 * j * s) if k == 1 else 0.), look={s: (18 * see * (1 - shy) - 24 * shy * (t < .71) + (10 * ss(t, .71, .74)) * shy, 2 - 6 * rear - 18 * shy * (t < .71)) for s in SIDES},
                        eyes={1: (1 + .30 * see + .06 * rear - .62 * shy * (t < .71) + .2 * who, 13 * see + 14 * who - 8 * shy, -8 * rear + 40 * who), -1: (1 + .30 * see + .06 * rear - .62 * shy, 9 * see - 8 * shy, -8 * rear + 14 * who)}, lid={1: max(.30 * rear * (1 - who), .42 * shy * (t < .71), blink(t, .565, .93, long=.018)), -1: max(.30 * rear * (1 - who), .42 * shy, .35 * who, blink(t, .567, .94, long=.018))}, brow=-20 * rear * (1 - who) + 10 * shy, blush=shy + .6 * wav * (1 - shy),
                        mouth=(1.45 + .15 * rear - .5 * who - .35 * shy + .25 * wav, .62 - .65 * rear + .05 * shy, .85 * rear * (1 - .75 * who) + .35 * wav), low=.1 + .3 * wav, palp={s: .5 + .5 * math.sin(TAU * 9 * t + s) for s in SIDES}, soft=dict(leg=(8., .7), claw=(5.6, .42), body=(5.5, .42), eye=(5., .34), open=(14., .8)))
    def dig(t):
        # shuffle, shuffle, gone: only two eyes in the sand, and up again
        down = path([(0, 0), (.05, 0), (.085, -.10), (.34, 1.), (.725, 1.), (.752, 1.06), (.80, -.12), (.85, .03), (.90, 0)], t); sh = curve([(.0, 0), (.07, 0), (.11, 1), (.30, 1), (.36, 0), (.98, 0)], t); a = TAU * 7 * (t - .08) / .27; s1 = sh * math.sin(a); shake = curve([(.0, 0), (.79, 0), (.82, 1), (.86, .8), (.91, 0)], t) * math.sin(TAU * 24 * t); out = ss(t, .755, .79) * (1 - ss(t, .93, .99)); lk = looks(t)
        l1 = path([(0, lk[1]), (.05, 0), (.34, 0), (.41, 0), (.445, -30), (.535, -30), (.575, 30), (.67, 30), (.70, 0), (.93, 0), (1., looks(1.)[1])], t); l2 = path([(0, lk[-1]), (.05, 0), (.34, 0), (.42, 0), (.47, -30), (.555, -30), (.60, 30), (.68, 30), (.705, 0), (.93, 0), (1., looks(1.)[-1])], t); hid = ss(t, .10, .26) * (1 - ss(t, .752, .785)); peep = path([(0, 0), (.36, 0), (.395, 1), (.70, 1), (.74, 0)], t); eyeshut = path([(0, 0), (.28, 0), (.32, 1), (.375, 1), (.40, 0), (.735, 0), (.75, .9), (.775, 0)], t)
        fold = C((4.6, -4.6, -2.6), (-.55, -.2, .78), (-.8, -.1, -.55), (8.5, -3, -5)); joy = C((7.9, -3.6, 1.9), (.25, -.1, 1), (-1, -.1, .25), (11, -2, -4)); g = blend(blend(GUARD, fold, hid), joy, out * (1 - ss(t, .86, .93)))
        def legs(s, k):
            f = V(s * (FX[k] - 3.2 * hid) + .9 * s1 * (1 if k % 2 else -1), FY[k], -5.2 + .13 - 6.2 * hid + 1.2 * sh * max(0, math.sin(a + 1.6 * k + (math.pi if s > 0 else 0))) * (1 - .4 * hid)); return f, V(s * .22, 0, -1), V(s * (7.4 + .5 * k), FY[k] * .8, 9. - 8 * hid), 'world'
        return standing(t, at=(.55 * s1 + .35 * shake, 0, .72 + .1 * sin(t, .1, 2) * (1 - hid) - 8.55 * down), roll=9 * s1 + 8 * shake, yaw=7 * sh * math.cos(a) + 5 * shake, pitch=-3 - 5 * hid + 6 * shake * 0, r=g, l=mirror(g), open={1: .2 + .5 * out, -1: .2 + .5 * out}, legs=legs, look={1: (l1, lerp(2, -24, sh)), -1: (l2, lerp(2, -24, sh))}, eyes={1: (1.05 - .30 * eyeshut + .20 * peep * hid, .45 * l1 * peep, 14 * sh), -1: (1.05 - .30 * eyeshut + .20 * peep * hid, .45 * l2 * peep, 14 * sh)}, lid={1: max(eyeshut, pulse(t, .555, .012)), -1: max(eyeshut, pulse(t, .62, .012))}, low=.1 + .4 * out, mouth=(1.45 + .35 * out, .62 + .15 * out, .15 * sh + .75 * out), feel={s: (-.8 * hid, -.6 * hid + 1.2 * out) for s in SIDES}, soft=dict(leg=(10., .7), claw=(6., .5), body=(7., .6), eye=(5.5, .4), look=(10., .8)))
    return {'hang': hang, 'sway': sway, 'climb': climb, 'aim': aim, 'greeting': greeting, 'cheer': cheer, 'worried': worried, 'music': music, 'work': work, 'eat': eat, 'nap': nap, 'drag': lambda t: flying(t, .2), 'air': lambda t: flying(t, 1.), 'idle': idle, 'walk': walk, 'land': land, 'pose-cheer': jump, 'pose-offer': offer, 'pose-reach': reach, 'pose-punch': punch, 'pose-wind': wind, 'pose-crouch': crouch, 'pose-sneak': sneak,
            'act-bubbles': bubbles, 'act-polish': polish, 'act-threat': threat, 'act-dig': dig}
