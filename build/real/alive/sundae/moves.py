"""What Sundae does. Every move is a function of t (0 to 1) that says what she wants: how the cone swings or hops, where she
leans, what the face, the drips and the arms do. How the ice, the cream, the cherry and the strings answer is physics (sundae.py)."""
from stuff import *
from motion import ease
TABLE = {'hang': ('rope', 56, 14.), 'climb': ('rope', 20, 0), 'greeting': ('rope', 28, 15.), 'cheer': ('rope', 18, 17.), 'worried': ('rope', 32, 14.), 'music': ('rope', 26, 22.), 'work': ('rope', 28, 14.), 'eat': ('rope', 38, 14.), 'nap': ('rope', 28, 8.), 'drag': ('free', 14, 15.), 'air': ('free', 12, 18.),
         'idle': ('floor', 42, 14.), 'walk': ('floor', 20, 0), 'pose-cheer': ('floor', 16, 16.), 'pose-offer': ('floor', 10, 8.), 'pose-reach': ('floor', 10, 8.), 'pose-punch': ('floor', 10, 10.), 'pose-wind': ('floor', 12, 14.), 'pose-crouch': ('floor', 12, 8.), 'pose-sneak': ('floor', 12, 14.),
         'act-sprinkles': ('rope', 48, 16.), 'act-drip': ('rope', 56, 14.), 'act-freeze': ('rope', 52, 14.), 'act-cherry': ('rope', 44, 17.), 'land': ('floor', 8, 16.), 'empty': ('rope', 4, 6.), 'scoop': ('free', 8, 15.), 'scoop-air': ('free', 4, 15.), 'still': ('free', 1, 1.)}
ACTS = {'act-sprinkles': 'Shake the sprinkles', 'act-drip': 'Catch a runaway drip', 'act-freeze': 'Brain freeze', 'act-cherry': 'Toss the cherry'}
pulse = lambda t, at_, w: math.exp(-(((t - at_ + .5) % 1 - .5) / w) ** 2)
def up(t, a, b): return ease((t - a) / (b - a))
def hump(t, a, b, c, d): return up(t, a, b) * (1 - up(t, c, d))
def arm(me, s, *pts, thick=.86, out=1., **k): r = me.root(s); return {s: ([r + V(p[0] * s, *p[1:]) for p in pts], thick, out, k)}
def reach(me, s, to, bow=(1.6, -1.0, 0.), thick=.86, out=1., **k):
    """An arm to a place in the picture, bowed outwards a little."""
    r = me.root(s); to = np.asarray(to, float); mid = (r + to) / 2 + V(bow[0] * s, bow[1], bow[2]); return {s: ([r + V(.7 * s, -.35, .05), mid, to], thick, out, k)}
def string_at(z, s): return V(5.0 * s * (17.2 - z) / 18.4 * 1.03, -.9, z)


def make(me):
    M = {}
    def add(row, fn, **k): M[row] = dict(fn=fn, **k)
    base = [r[2] for r in me.scoop.runs]

    # ------------------------------------------------ hanging about: a drip creeps down, she sees it and pulls it back in
    def hang(t):
        drip = curve([(.0, 2.1), (.30, 4.3), (.555, 6.7), (.62, 6.9), (.685, 1.0), (.76, 1.3)], t); turn = curve([(.0, 0), (.025, 1), (.10, 17), (.21, 17), (.30, -13), (.38, -16), (.46, -13), (.64, -10), (.72, 0), (.80, -7), (.88, -5), (.965, 0)], t); see = hump(t, .38, .44, .62, .66); suck = hump(t, .595, .62, .68, .71); glad = hump(t, .71, .75, .87, .91)
        gather = hump(t, .50, .575, .595, .63); wob = math.sin(TAU * 7 * (t - .69)) * math.exp(-max(0, t - .69) * 13) * (t > .69); lookl = pulse(t, .285, .03) + pulse(t, .085, .03)
        return dict(swing=3.4 * sin(t, .05) + 1.6 * sin(t, .2, 2), stretch=1 + .030 * sin(t, .1, 3) - .13 * gather + .13 * suck + .075 * wob - .035 * lookl, twist=turn * 1.15, lean=-1.0 * see + .7 * hump(t, .74, .8, .88, .95) + .45 * (hump(t, .05, .10, .20, .26)), nod=.6 * see, look=(turn * 1.2 - 8 * see, -30 * see + 5 * glad), lid=max(blink(t, .045, .255, long=.018), .45 * suck), low=max(.92 * glad, .3 * suck), wide=1 + .16 * see * (1 - suck), tilt=9 * see,
            mouth=(lerp(lerp(1.25, .50, max(see * .8, suck)), 1.55, glad), lerp(.62, .75, glad) * (1 - max(see, suck)), .50 * see * (1 - suck) + .85 * suck + .45 * hump(t, .73, .76, .80, .85)), drip={0: drip, 2: 2.6 + 1.0 * sin(t, .3), 1: 2.0 + .6 * sin(t, .55)}, blush=1 + .5 * glad)
    add('hang', hang)

    # pulled along: everything soft stays behind
    def sway(t):
        q = 2 * t - 1; return dict(swing=17 * -q * -1 if False else -17 * -q * -1, push=.30 * q, lean=.9 * q, look=(-24 * q, 4), twist=-20 * q, mouth=(1.35, .6, .55 * abs(q)), wide=1 + .08 * abs(q), drip={0: 2.4 - .8 * q, 2: 2.4 + .8 * q}, arms=lambda me: {**arm(me, 1, (1.4, -.4, .6), (2.6, -.6, 1.6 + 1.3 * q), out=min(1, abs(q) * 1.4)), **arm(me, -1, (1.4, -.4, .6), (2.6, -.6, 1.6 - 1.3 * q), out=min(1, abs(q) * 1.4))} if abs(q) > .1 else {})
    add('sway', sway, still=True)

    # up the strings, hand over hand: one hand hangs on just under the knot and hauls, the other lets go and reaches up; every haul heaves the cone, the scoop comes after it
    def climb(t):
        def hold(s): u = (t + (0 if s > 0 else .5)) % 1; pull = u < .56; return (lerp(14.6, 9.9, ease(u / .56) * .7 + .3 * u / .56) if pull else lerp(9.9, 14.6, ease((u - .56) / .44))), 0. if pull else math.sin(math.pi * (u - .56) / .44)
        def arms(me):
            a = {}
            for s in SIDES_:
                z, off = hold(s); r = me.root(s); p = me.on_string(s, z) + V(1.5 * s * off, -.75 - .9 * off, .55 * off); q = (z - 9.9) / 4.7; a[s] = ([r + V(1.7 * s, -.7, .9), V((7.5 + .9 * off - .5 * q) * s, -1.5, lerp(6.6, 8.6, q)), p + V(1.5 * s, -.2, -1.5), p + V(-.25 * s, 0, .25)], .84, 1., dict(hand=1.55, thumb=.8))
            return a
        return dict(swing=3.4 * sin(t, .1), roll=3.5 * sin(t, .1), at=(0, .45 * sin(t, .12, 2)), slack=.14 + .14 * sin(t, .3, 2), stretch=1 + .03 * sin(t, .2, 2), twist=16 * sin(t, .1), look=(8 * sin(t, .1), 30), mouth=(1.0, .3, .35 + .25 * sin(t, .3, 2)), low=.25, tilt=-6, arms=arms)
    add('climb', climb, seconds=.62)

    def aim(t):
        a = R(lerp(10, 110, t)); d = V(math.sin(a), -.15, -math.cos(a)); return dict(twist=16, lean=lerp(.5, .1, t), look=(24, lerp(-26, 20, t)), mouth=(1.05, .5, .25), lid=0, arms=lambda me: arm(me, 1, (.9, -.4, -.05 + .3 * t), tuple(V(.9, -.4, 0) + d * 5.4)))
    add('aim', aim, still=True)

    # she lifts the cherry like a hat
    def greeting(t):
        lift = hump(t, .26, .40, .66, .82); grab = hump(t, .02, .20, .84, .98); bow = hump(t, .36, .46, .60, .72); wag = math.sin(TAU * 3 * t) * hump(t, .38, .44, .60, .66)
        def cherry(me, c, a): return c + V(4.0 * lift + .5 * wag, -1.2 * math.sin(math.pi * min(1, lift)), 2.3 * lift), a + 24 * lift + 14 * wag
        def arms(me): c, _ = me.cherry_now(); return {**reach(me, 1, lerp(me.root(1) + V(2.2, -1, .5), c + V(.75, -.75, -1.15), grab), (2.9 * grab, -1.6, .2), out=clamp(grab * 1.6)), **arm(me, -1, (1.3, -.5, -.1), (2.5, -1.0, .9 + .4 * wag), out=grab)}
        return dict(swing=-1.2 * bow + .6 * sin(t), lean=1.1 * bow - .5 * hump(t, .1, .2, .3, .4), nod=1.2 * bow, stretch=1 + .06 * hump(t, .1, .24, .34, .44) - .05 * bow, twist=10 * grab, look=(12 * grab, 10 * grab - 16 * bow), low=.95 * hump(t, .375, .43, .645, .70), mouth=(1.25 + .25 * grab, .66, .75 * hump(t, .1, .24, .8, .95), 0, .45 * bow), blush=1.2, cherry=cherry, arms=arms)
    add('greeting', greeting)

    # so glad that the sprinkles hop
    def cheer(t):
        u = .5 - .5 * math.cos(TAU * t)
        def fly(me, a): s = me.rod_seed; h = np.maximum(0, np.sin(TAU * (t - .25 - .12 * s[:, 0]))) ** 1.2 * (.7 + 1.9 * s[:, 1]); d = a - me.place(V(0, 0, 4.5)); return np.stack([d[:, 0] * .10 * h, -.15 * h, h], 1), h * 1.1 * (s[:, 2] - .5) * 4
        def arms(me): a = {}; [a.update(arm(me, s, (1.6, -.6, 1.1), (2.6 + .5 * u, -.9, 3.4 + 2.0 * u), out=1)) for s in SIDES_]; return a
        return dict(at=(0, 1.7 * abs(math.sin(math.pi * (t - .0)))), slack=.75 * abs(math.sin(math.pi * t)), stretch=1 + .12 * sin(t, .05), swirl=8 * sin(t), look=(0, 14), low=1., lid=.0, mouth=(1.5, .7, .95 + .3 * sin(t, .1)), blush=1.4, fly=fly, arms=arms, drip={0: 2.6 + .9 * sin(t, .3), 2: 2.4 + .9 * sin(t, .4)})
    add('cheer', cheer)

    # she melts faster than she can pull it back, and sweats
    def worried(t):
        turn = curve([(.04, -1), (.30, -1), (.42, 1), (.78, 1), (.92, -1)], t); shake = math.sin(TAU * 11 * t)
        run = lambda k, off: lerp(1.6, 6.6, ((t + off) % 1) ** .8) * (1 - up((t + off) % 1, .90, 1.)) + 1.6 * up((t + off) % 1, .90, 1.)
        def drops(me):
            out = []
            for i, (x, z0, z1, off, r) in enumerate(((4.7, 6.2, 2.3, .0, .62), (-4.9, 6.0, 2.2, .37, .60), (1.5, 6.6, 3.6, .62, .50), (-1.4, 6.4, 3.6, .2, .46), (5.4, 5.2, 1.8, .5, .50))): u = (t * 1 + off) % 1; p, ax = me.on_skin(x + me.fz * 0, lerp(z0, z1, u ** 1.5), .16); out.append(('sweat', p, r * math.sin(math.pi * min(1, u * 5) / 2) * (1 - up(u, .88, 1.)), 1.15, ax))
            for off, a in ((.15, -38), (.65, 49)): u = (t + off) % 1; q = me.on_cone(a, 7.3, .25); out.append(('melt', q - V(0, 0, 34 * max(0, u - .02) ** 2 * 1.0), .40 * (1 if u < .5 else 0) * up(u, .0, .03), 1.25, one))
            return out
        def arms(me): a = {}; [a.update(arm(me, s, (1.0, -1.0, -.7), (.5 + .3 * shake * s * .4, -2.6, -2.2 + .9 * max(0, turn * s)), out=.95, thumb=.6)) for s in SIDES_]; return a
        return dict(swing=.35 * shake, stretch=.90 + .025 * shake + .02 * sin(t, 0, 2), sink=.75, fat=1.03, twist=20 * turn, lean=.5 * turn, look=(27 * turn, -14 - 8 * sin(t, .1, 2)), wide=1.2, tilt=17, lid=blink(t, .36, long=.02), mouth=(1.0, -.62, .30 + .16 * abs(shake)), melt=1.35, drip={0: run(0, .85), 2: run(2, .35), 1: 2.9 + .5 * sin(t), 3: 3.0 + .5 * sin(t, .5)}, syrup=.55, drops=drops, arms=arms, blush=.7)
    add('worried', worried)

    # the swirl dance: the scoop turns on the cone like soft ice out of the machine
    def music(t):
        b = 2 * t; hop = abs(math.sin(TAU * t))
        def arms(me): return {s: arm(me, s, (1.7, -.7, .3 + .5 * s * sin(t, .05)), (3.0, -1.0, 1.2 + 2.2 * s * sin(t, .1)))[s] for s in SIDES_}
        return dict(swing=4.2 * sin(t, .02), roll=5 * sin(t, .02), at=(.6 * sin(t, .02), .3 * hop), slack=.10 + .1 * hop, lean=1.5 * sin(t, .06), stretch=1 - .10 * math.cos(TAU * b), twist=30 * sin(t, .12), swirl=16 * sin(t, .2), look=(16 * sin(t, .1), 4), lid=curve([(.30, 0), (.38, 1), (.62, 1), (.70, 0)], t), low=.35, mouth=(1.35, .66, .45 + .4 * abs(sin(t, .1))), blush=1.25, phones=1., arms=arms, drip={0: 2.4 + .8 * sin(t, .3, 2), 2: 2.2 + .8 * sin(t, .55, 2)})
    add('music', music)

    # typing with the tip of the tongue out; at the end of a line she wipes a drip off the edge
    def work(t):
        line = curve([(.0, -1), (.40, 1), (.50, -1), (.90, 1), (.98, -1)], t); on_ = curve([(.0, 1), (.38, 1), (.43, 0), (.52, 1), (.88, 1), (.93, 0)], t); tap = lambda s: max(0, math.sin(TAU * (8 * t + (.5 if s > 0 else 0)))) * on_
        def arms(me): p = me.place(V(0, 0, 3)); a = {}; [a.update(reach(me, s, me.hard(V(s * 1.9 + .8 * line, -8.7, -1.3 + 1.7 * tap(s))), (1.5, -1.4, -.4), hand=1.2, thumb=.5)) for s in SIDES_]; return a
        return dict(swing=1.2 * sin(t), nod=1.5, lean=1.2 * line, twist=15 * line, stretch=1 + .022 * math.sin(TAU * 8 * t) * on_ + .03 * sin(t, 0, 2) + .075 * (pulse(t, .445, .03) + pulse(t, .945, .03)), look=(21 * line, -24 + 16 * (pulse(t, .445, .03) + pulse(t, .945, .03))), lid=max(.22, blink(t, .45, .955, long=.018)), low=.25, tilt=-8, mouth=(.8, .4, .0), tongue=(1.0, .75, .15), pad=lambda me: (me.hard(V(0, -9.6, -2.6)), 22), arms=arms)
    add('work', work)

    # a strawberry goes in, cheeks full, a gulp, and she is a bit pinker and rounder for it
    def eat(t):
        g = lambda a, b: ease((t - a) / (b - a)); chew = hump(t, .36, .40, .66, .70); mun = math.sin(TAU * 11 * t) * chew; gulp = hump(t, .70, .74, .76, .82); glad = hump(t, .78, .84, .93, .985)
        def berry(me):
            low_ = me.root(1) + V(2.6, -2.2, -1.6); lips, _ = me.on_skin(.2, 2.0, 1.4); inn, _ = me.on_skin(.1, 2.1, -.5); back = t > .9
            if back: return low_ + V(0, 0, -.2), ease((t - .92) / .08) * .95, 18
            p = lerp(low_, lips, g(.08, .24)) if t < .28 else lerp(lips, inn, g(.28, .36)); return p, .95 * (1 - g(.31, .365)), 18 - 14 * g(.08, .24)
        def arms(me):
            b = berry(me); hold = t < .33 or t > .9; o_ = 1. if hold else 1 - g(.33, .42) if t < .5 else g(.86, .93); p = b[0] + V(1.35, .60, -1.0) if hold else me.root(1) + V(2.2, -1.6, -.8); return {**reach(me, 1, p, (1.3, -1.0, -.6), out=clamp(o_)), **(arm(me, -1, (1.1, -1.0, -.2), (1.0, -2.3, 1.0 + .4 * mun), out=clamp(chew)) if chew > .03 else {})}
        openm = curve([(.10, 0), (.24, 1.25), (.30, 1.35), (.355, 0), (.95, 0)], t); return dict(swing=.8 * sin(t), nod=.7 * hump(t, .1, .22, .3, .4), twist=6 * hump(t, .02, .2, .3, .4), stretch=1 + .07 * hump(t, .1, .24, .30, .36) - .05 * hump(t, .34, .37, .4, .46) + .035 * mun - .12 * gulp + .10 * hump(t, .79, .82, .85, .93), fat=1 + .035 * chew + .03 * glad, lean=.35 * mun, look=(8 * hump(t, .0, .1, .2, .3), curve([(.02, -20), (.2, -10), (.34, -4), (.5, 6), (.95, -20)], t)), lid=max(blink(t, .74, long=.02), .0), low=max(.9 * hump(t, .37, .42, .60, .66), .95 * glad), wide=1 + .12 * hump(t, .1, .2, .3, .36),
            mouth=(lerp(1.1, .85, chew) + .3 * glad, .5 - .12 * chew + .2 * glad, openm + .16 * abs(mun)), blush=1 + .9 * chew + .5 * glad, berry=berry, arms=arms)
    add('eat', eat)

    # sunk into the cone, asleep, blowing a bubble of melted ice
    def nap(t):
        b = .5 - .5 * math.cos(TAU * t)
        def drops(me): p, ax = me.on_skin(.75, 2.35 + me.fz * .8, .1); r = .30 + 1.15 * b ** 1.5; return [('bubble', p - ax[:, 1] * r * .9 + ax[:, 0] * r * .35, r, 1.0, one)]
        return dict(swing=1.6 * sin(t, .1), sink=2.55 - 1.05 * b, stretch=.885 + .085 * b, fat=1.05, lean=.9, twist=8, swirl=6, look=(4, -8), lid=1., mouth=(.42, .1, .28), melt=1.45, drip={0: 4.6 + .8 * sin(t, .2), 2: 3.9 + .7 * sin(t, .35), 1: 3.0}, syrup=.5, drops=drops, blush=1.15)
    add('nap', nap)

    # held by the pointer; falling, with one hand on the cherry
    add('drag', lambda t: dict(at=(0, 0), roll=9 * sin(t), stretch=1.05 + .03 * sin(t, .1, 2), lean=.6 * sin(t, .2), look=(16 * sin(t, .05), -16), wide=1.12, mouth=(1.0, .1, .5 + .2 * sin(t, .1, 2)), wind=(0, -1.), melt=1.2, arms=lambda me: {s: arm(me, s, (1.6, -.6, .4), (2.9, -.8, 1.5 + 1.6 * s * sin(t, .15, 2)))[s] for s in SIDES_}))
    def air(t):
        def arms(me): c, _ = me.cherry_now(); return {**reach(me, 1, c + V(.8, -.9, .9), (2.6, -1.4, .4), thumb=.4), **arm(me, -1, (1.7, -.6, 1.0), (2.9 + .3 * sin(t), -.8, 3.3 + .8 * sin(t, .1, 2)))}
        return dict(roll=6 * sin(t), stretch=1.13 + .035 * sin(t, 0, 2), twist=6 * sin(t), look=(0, -26), wide=1.22, tilt=12, mouth=(.62, -.2, .85 + .2 * sin(t, .1, 2)), wind=(.35 * sin(t, 0, 2), 1.5), arms=arms, drip={0: .7, 1: .6, 2: .7, 3: .6, 4: .6})
    add('air', air, hang=-2.6, long=37.)

    # ------------------------------------------------ on the floor: she balances on the tip
    def idle(t):
        slip = pulse(t, .47, .045); save = pulse(t, .57, .06); roll = 3.6 * sin(t, .02) + 2.6 * sin(t, .2, 3) * (1 - slip) + 11.5 * slip - 5. * save; oh = hump(t, .40, .45, .60, .66); glad = hump(t, .68, .73, .84, .90)
        def arms(me): f = math.sin(TAU * 7 * t); return {s: arm(me, s, (1.7, -.4, .6), (3.1, -.7, 1.3 - 1.7 * s * slip + .9 * f * s), out=clamp(oh * 1.2))[s] for s in SIDES_} if oh > .03 else {}
        turn = curve([(.02, -17), (.26, -16), (.36, 8), (.62, 8), (.72, 0), (.86, 16), (.95, 4)], t); return dict(roll=roll, stretch=1 + .032 * sin(t, .1, 3) - .06 * glad + .05 * hump(t, .60, .64, .66, .70), twist=turn, lean=-.9 * slip, look=(turn * 1.2, lerp(3, -24, oh)), lid=blink(t, .30, .65, .97, long=.022), low=.95 * glad, wide=1 + .2 * oh, tilt=14 * oh, mouth=(lerp(1.25, .7, oh) + .2 * glad, lerp(.62, -.15, oh), .75 * oh), drip={0: curve([(.0, 1.5), (.40, 3.6), (.50, 3.7), (.62, 1.4)], t)}, arms=arms)
    add('idle', idle)

    # hop, hop, hop, on the tip
    def walk(t):
        u = (t + .15) % 1; C = .30; reach_ = 23.92 * C / 2
        if u < C: q = u / C; tip = lerp(reach_, -reach_, q); z = 0.
        else: q = (u - C) / (1 - C); tip = lerp(-reach_, reach_, q + .16 * math.sin(TAU * q) * -.5); z = 4 * 4.4 * q * (1 - q)
        roll = -math.degrees(math.asin(clamp(tip / 11.5, -.6, .6))) + 3
        fl = math.sin(TAU * (t - .25)); return dict(at=(tip, z), roll=roll, lean=.3, stretch=1 + .04 * fl, look=(17, 2), twist=8, mouth=(1.35, .66, .45 + .35 * max(0, fl)), low=.25, arms=lambda me: {s: arm(me, s, (1.5, -.4, .5), (2.8, -.7, 1.3 + 1.7 * fl))[s] for s in SIDES_}, drip={0: 2.2 + .9 * fl, 2: 2.0 + .9 * fl})
    add('walk', walk, seconds=.62, soft=.42)

    def pcheer(t):
        u = (t + .14) % 1; z = 0. if u < .28 else 4 * 3.2 * ((u - .28) / .72) * (1 - (u - .28) / .72); return dict(at=(0, z), roll=5 * sin(t, .1), stretch=1 + .10 * sin(t, .2), look=(0, 14), low=1., mouth=(1.5, .7, 1.0), blush=1.4, arms=lambda me: {s: arm(me, s, (1.6, -.6, 1.2), (2.7 + .4 * z / 3.2, -.9, 3.6 + 1.8 * z / 3.2))[s] for s in SIDES_})
    add('pose-cheer', pcheer, soft=.8)
    calm = lambda t, **o: dict(dict(roll=1.9 * sin(t), stretch=1 + .038 * sin(t, .1)), **o)
    add('pose-offer', lambda t: calm(t, lean=.6, twist=14, look=(22, -8), mouth=(1.4, .66, .4), low=.3, arms=lambda me: {**arm(me, 1, (1.8, -.9, .1), (5.2, -2.0, .0 + .12 * sin(t)), thumb=.8), **arm(me, -1, (1.2, -.5, -.3), (1.9, -1.1, .2), out=.8)}))
    add('pose-reach', lambda t: calm(t, lean=.8, stretch=1.09 + .038 * sin(t, .1), twist=12, look=(18, 28), mouth=(1.0, .4, .6), wide=1.08, arms=lambda me: arm(me, 1, (1.9, -.6, 1.6), (3.0, -.9, 5.6), (3.4, -1.0, 8.0 + .2 * sin(t, .1)))))
    add('pose-punch', lambda t: calm(t, lean=1.3, twist=20, look=(24, 0), mouth=(1.1, -.1, .5), tilt=-14, low=.35, arms=lambda me: {**arm(me, 1, (2.4, -.9, .2), (7.6 + .3 * sin(t), -1.6, .5), thick=1.0, hand=1.7, thumb=.45), **arm(me, -1, (1.2, -.7, -.2), (1.1, -2.0, .9))}))
    add('pose-wind', lambda t: calm(t, roll=-6 + 1.5 * math.sin(TAU * 3 * t), lean=-1.2, twist=-14, look=(22, 4), stretch=.94 + .02 * math.sin(TAU * 3 * t), mouth=(.7, -.3, .25), tilt=-14, low=.4, lid=.12, arms=lambda me: {**arm(me, 1, (1.9, .3, .5), (2.6 + .5 * sin(t, 0, 3), .5, 3.2 + .5 * sin(t, .25, 3)), hand=1.6), **arm(me, -1, (1.4, -.8, .1), (1.6, -2.0, 1.2))}))
    # down in the cone, only the eyes look over the edge
    add('pose-crouch', lambda t: calm(t, roll=1.5 * sin(t), sink=4.1 + .25 * sin(t, .1), fat=1.0, twist=14 * sin(t, .05), look=(20 * sin(t, .05), 12), lid=blink(t, .55, long=.05), wide=1.1, mouth=(.6, .3, 0.), nomouth=True))
    def sneak(t):
        u = (t + .1) % 1; z = 0. if u < .5 else 1.3 * math.sin(math.pi * (u - .5) / .5); return dict(at=(lerp(1.6, -1.6, u / .5) if u < .5 else lerp(-1.6, 1.6, (u - .5) / .5), z), roll=-7 * math.cos(TAU * u), sink=2.6, lean=.6, look=(27, 2), twist=14, lid=.28, low=.25, mouth=(.6, .35, 0.), arms=lambda me: {s: arm(me, s, (1.0, -1.0, .6), (.9, -2.0, 2.0 + .4 * sin(t, .2)), out=.9)[s] for s in SIDES_})
    add('pose-sneak', sneak, soft=.6)

    # ------------------------------------------------ only she does this
    def sprinkles(t):
        """Wind up, shake like a wet dog, everything flies; she looks up and it rains back into the ice."""
        wind = hump(t, .06, .16, .19, .25); shake = hump(t, .19, .24, .40, .48); w = math.sin(TAU * 17 * t); watch = hump(t, .44, .50, .74, .80); hit = hump(t, .60, .64, .78, .84); glad = hump(t, .80, .85, .94, .99)
        def fly(me, a):
            s = me.rod_seed; go = .22 + .15 * s[:, 0]; land = go + .36 + .13 * s[:, 1]; u = np.clip((t - go) / (land - go), 0, 1); h = 4 * u * (1 - u) * (6.5 + 5.5 * s[:, 2]); c = me.place(V(0, 0, 4.5)); d = a - c; side = np.sin(math.pi * u) * (d[:, 0] * (.30 + .5 * s[:, 3]) + (s[:, 3] - .5) * 3); return np.stack([side, -np.sin(math.pi * u) * 2.2, h], 1), u * TAU * np.round(2 + 3 * s[:, 0])
        patter = sum(pulse(t, a, .012) for a in (.61, .645, .68, .71, .745, .775))
        return dict(swing=2.2 * w * shake + .8 * sin(t), roll=3.5 * w * shake, stretch=1 - .13 * wind + .07 * shake + .05 * hump(t, .46, .52, .58, .62) - .06 * patter, twist=-26 * wind + 40 * w * shake, swirl=22 * w * shake, look=(-14 * wind + 9 * math.sin(TAU * 3 * t) * watch, 30 * watch + 4 * wind), tight=shake > .1, lid=max(.95 * shake * (1 - up(t, .41, .44)), blink(t, .625, .69, .755, long=.012)), low=max(.3 * wind, .5 * shake, .85 * glad), tilt=-8 * shake + 6 * watch, wide=1 + .14 * watch, mouth=(lerp(1.25, 1.55, max(shake, glad)), .62 + .1 * glad, .30 * wind + .9 * shake + .8 * watch * (1 - .6 * hit)), blush=1 + .5 * glad, fly=fly,
            arms=lambda me: {s: arm(me, s, (1.7, -.6, .4), (3.0, -1.2, 1.3 + 1.2 * w * s * shake + 1.5 * watch))[s][:2] + (clamp(1.3 * max(shake, watch, hump(t, .28, .34, .60, .70))), {}) for s in SIDES_} if max(shake, watch, hump(t, .28, .34, .60, .70)) > .03 else {}, drip={0: 2.1 - .7 * shake, 2: 2.4 - .8 * shake})
    add('act-sprinkles', sprinkles)

    def drip(t):
        """A drip runs away down the cone. The tongue is too short; a hand shoots down and gets it below the tip."""
        L = 7.6; run = path([(.0, 2.1), (.08, 2.3), (.20, 4.0), (.27, 4.3), (.36, 6.0), (.44, 7.2)], t) if t < .47 else lerp(7.2, 1.6, ease((t - .47) / .08)) if t < .60 else 1.6 + .5 * up(t, .7, .95); see = up(t, .14, .18) * (1 - up(t, .66, .72)); lick = hump(t, .24, .29, .38, .43); oh = hump(t, .42, .46, .58, .62); dash = hump(t, .50, .575, .72, .84); caught = t >= .60; glad = hump(t, .78, .84, .95, .995); eat_ = hump(t, .74, .77, .80, .84)
        tipz = lambda me: me.hard(V(0, -.2, TIP - .05))
        def where(me):      # the loose drop: along the last bit of the cone, hangs from the tip, lets go, is caught
            if t < .455: return None
            if t < .52: return lerp(me.on_cone(-38, L - .7, .4), tipz(me) + V(-.25, -.5, .1), up(t, .455, .52)), .50, 1.1
            if t < .565: return tipz(me) + V(0, -.4, -.45 * up(t, .52, .565)), .54, 1.1 + .45 * up(t, .53, .565)
            if t < .60: q = (t - .565) / .035; return tipz(me) + V(0, -.4, -.45 - 1.9 * q * q), .54, 1.3
            if t < .775: h = palm(me); return h + V(-.15, -.75, .75), .56 * (1 - .15 * hump(t, .60, .61, .62, .64)), .82
            return None
        def palm(me):
            low_ = tipz(me) + V(.35, -.6, -3.15); lips, _ = me.on_skin(.5, 1.5, 1.9); q = up(t, .505, .598); r = me.root(1); a = lerp(r + V(2.4, -1.2, -1.0), low_, q); a = a + V(4.6 * math.sin(math.pi * q), 0, 0); p = lerp(a, lips + V(.5, 0, -.6), up(t, .64, .755)); return p + V(3.4 * math.sin(math.pi * up(t, .64, .755)), 0, 0) if t > .64 else p
        def arms(me):
            a = {}
            if t > .485 and t < .86: h = palm(me) if t < .80 else lerp(palm(me), me.root(1) + V(2.2, -1.2, -.4), up(t, .80, .86)); r = me.root(1); q = up(t, .505, .598) * (1 - up(t, .64, .755)); a[1] = ([r + V(1.4, -.6, -.3), r + V(1.7 + 1.8 * q, -1., -2.2 * q - .5), lerp(r, h, .72) + V(2.4 * q, -.3, -.4), h], .84, clamp(min((t - .485) / .06, (.86 - t) / .06)), dict(thumb=.7))
            if oh > .03: a.update(arm(me, -1, (1.4, -.8, .5), (.6, -2.2, 1.3), out=clamp(oh * 1.2)))
            return a
        def drops(me): w = where(me); return [('melt', w[0], w[1], w[2], one)] if w else []
        deep = up(t, .16, .40) * (1 - up(t, .60, .72)); return dict(swing=-1.5 * deep + 2.5 * hump(t, .50, .56, .60, .70) + .7 * sin(t), roll=-1.5 * dash, lean=-.9 * see * (1 - dash) + 1.0 * dash * (1 - up(t, .66, .74)), nod=2.0 * deep, stretch=1 + .02 * sin(t, .1, 2) + .05 * lick - .10 * hump(t, .455, .49, .505, .54) + .12 * hump(t, .52, .57, .60, .66) - .08 * pulse(t, .625, .018) + .06 * glad, sink=.9 * deep, twist=-20 * see * (1 - dash) + 9 * dash + 6 * glad, look=((-26 + 22 * up(t, .40, .52)) * see * (1 - .0), -32 * see + 4 * glad), wide=1 + .10 * see + .2 * oh, tilt=6 * see + 10 * oh, lid=blink(t, .06, long=.016), low=max(.95 * glad, .4 * lick, .95 * eat_),
            mouth=(lerp(1.25, .8, max(see * (1 - lick), 0)) + .35 * glad, lerp(.62, -.05, see * (1 - glad)), .25 * see + .55 * lick + .55 * oh + .7 * eat_, 0, 0), tongue=(4.3 * lick, -2.7 * lick, .6) if lick > .05 else None, drip={0: run}, arms=arms, drops=drops, blush=1 + .5 * glad)
    add('act-drip', drip)

    def freeze(t):
        """Too cold, too fast: it hits her between the eyes, frost runs over her, she shivers, and it thaws in drops."""
        gulp = hump(t, .03, .10, .12, .16); hit = hump(t, .14, .175, .58, .66); f = up(t, .17, .42) * (1 - up(t, .60, .82)); shiver = hump(t, .20, .28, .58, .68); w = math.sin(TAU * 21.0 * t); thaw = hump(t, .62, .68, .86, .97); sigh = hump(t, .72, .78, .90, .98)
        def arms(me):
            a = {}
            for s in SIDES_: p, ax = me.on_skin(4.3 * s, 5.35, .55); a.update(reach(me, s, p + V(.35 * s, 0, 0), (1.9, -1.2, .2), out=clamp(1.15 * hit), thumb=.5, hand=1.3))
            return a if hit > .03 else {}
        def drops(me):
            out = []
            for i, (x, z0, z1, off, r) in enumerate(((4.6, 6.4, 2.4, .0, .58), (-4.7, 6.0, 2.2, .05, .58), (1.3, 6.8, 3.8, .02, .48), (-1.6, 6.6, 3.8, .09, .48), (5.4, 5.2, 1.6, .10, .48))): u = (t - .66 - off) / .22; p, ax = me.on_skin(x, lerp(z0, z1, clamp(u) ** 1.4), .15); out.append(('sweat', p, r * hump(u, 0, .15, .85, 1.), 1.15, ax))
            return out
        return dict(swing=1.5 * w * shiver + .5 * sin(t), at=(.30 * w * shiver, 0), lean=.55 * w * shiver, stretch=1 + .07 * gulp - .12 * hump(t, .15, .18, .24, .34) - .055 * shiver - .10 * thaw * .6, sink=.5 * thaw, nod=.8 * hit, twist=8 * w * shiver, look=(0, 8 * gulp - 6 * hit), wide=1 + .32 * hump(t, .125, .15, .165, .20), lid=1. * hump(t, .165, .19, .60, .67), low=max(.75 * hump(t, .165, .19, .60, .67), .95 * sigh), tight=t < .66, tilt=-20 * hit,
            mouth=(lerp(1.25, 1.45, hit) - .75 * gulp + .15 * sigh, lerp(.62, -.42, hit), .55 * gulp + hit * (.42 + .20 * w * shiver) + .55 * sigh), frost=f, blush=(1 - .9 * f) * (1 + .4 * sigh), melt=1 - .25 * f + .45 * thaw, drip={0: lerp(2.1, 1.8, f) + 2.5 * thaw, 2: lerp(2.4, 1.8, f) + 1.7 * thaw}, arms=arms, drops=drops)
    add('act-freeze', freeze, damping=.13)

    def toss(t):
        """Up goes the cherry, out of sight almost; she runs under it, catches it on the head, it bounces twice."""
        wind = hump(t, .04, .14, .155, .19); fire = hump(t, .155, .19, .21, .28); air_ = t > .175 and t < .84; T0, T1, T2, T3 = .175, .575, .73, .83
        def flight():
            if t <= T0 or t >= T3: return 0., 0., 0.
            if t < T1: u = (t - T0) / (T1 - T0); return 11.6 * 4 * u * (1 - u), 2.9 * math.sin(math.pi * u ** .9) * (1 if True else 0), 720 * u
            if t < T2: u = (t - T1) / (T2 - T1); return 3.3 * 4 * u * (1 - u), -.75 * math.sin(math.pi * u), 720 - 150 * math.sin(math.pi * u)
            u = (t - T2) / (T3 - T2); return 1.15 * 4 * u * (1 - u), .35 * math.sin(math.pi * u), 720 + 50 * math.sin(math.pi * u)
        h, x, a = flight(); chase = hump(t, .24, .40, .54, .66)
        def cherry(me, c, l): return lerp(c, me.hard(CHERRY_AT), min(1., h / 1.5)) + V(x, -3.2 * min(1., h / 4.), h), l + a
        hits = pulse(t, T1 + .012, .016) + .6 * pulse(t, T2 + .012, .014) + .25 * pulse(t, T3 + .01, .012); watch = hump(t, .19, .23, .56, .60); bob_ = hump(t, .58, .60, .82, .86); glad = hump(t, .85, .89, .935, .97)
        return dict(swing=-(2.2 * math.sin(TAU * 1.0 * (t - .24)) * chase) + .5 * sin(t), at=(0, .7 * fire), slack=.3 * fire, stretch=1 - .17 * wind + .13 * fire + .05 * watch * up(t, .45, .55) - .11 * hits, lean=1.0 * chase * math.sin(math.pi * clamp((t - .2) / .37)), swirl=-10 * wind, twist=8 * math.sin(TAU * 1.5 * (t - .2)) * watch, look=(clamp(x * 9, -24, 24) * watch + 5 * math.sin(TAU * 6 * t) * bob_, lerp(0, 34, max(watch, .8 * bob_)) - 10 * wind), lid=max(.35 * wind, .9 * pulse(t, T1 + .015, .014), blink(t, .015, long=.012)), low=max(.35 * wind, .95 * glad), tilt=-7 * wind + 6 * watch, wide=1 + .14 * watch, mouth=(lerp(1.25, .85, wind) + .4 * glad - .3 * watch, .62 - .3 * watch, .75 * watch * (.6 + .4 * math.sin(math.pi * clamp((t - .19) / .38))) + .35 * bob_ + .55 * glad), blush=1 + .5 * glad, cherry=cherry, drip={0: 2.1 + .5 * watch, 2: 2.4 + .4 * bob_},
            arms=lambda me: {s: arm(me, s, (1.8, -.6, .6), (3.2, -1.0, 1.6 + 1.0 * s * math.sin(TAU * 2 * t)))[s][:2] + (clamp(1.2 * max(watch, bob_, hump(t, .30, .36, .72, .80))), {}) for s in SIDES_} if max(watch, bob_, hump(t, .30, .36, .72, .80)) > .03 else {})
    add('act-cherry', toss, damping=.13)

    # down on the tip: the ice goes splat over the rim, springs up again and wobbles out
    def land(t):
        a = math.exp(-3.4 * t); w = math.cos(TAU * 1.45 * t - .55); splat = hump(t, -.12, .06, .16, .42); return dict(stretch=1 - .30 * a * w, sink=1.3 * splat, fat=1 + .10 * splat, roll=5 * a * math.sin(TAU * 1.2 * t), look=(4 * sin(t), -8 * splat), tight=t < .4, lid=hump(t, -.2, -.05, .20, .40), mouth=(lerp(1.25, 1.45, splat), lerp(.62, -.2, splat), .5 * splat), melt=1 + .5 * splat, drip={0: 2.2 + 2.0 * splat, 2: 2.4 + 1.6 * splat}, blush=1.1, arms=lambda me: {s: arm(me, s, (1.7, -.5, .7), (3.1, -.8, 1.0 + 1.9 * splat), out=clamp(1.3 * (1 - up(t, .35, .85))))[s] for s in SIDES_} if t < .84 else {})
    add('land', land, soft=.4, arch=15.5)

    # ------------------------------------------------ for the trick in which the scoop leaves its cone, and for the notch
    add('empty', lambda t: dict(swing=1.5 * sin(t), empty=True))
    alone = dict(alone=True, loose=1., edge=.72, melt=.45)
    add('scoop', lambda t: dict(alone, at=(0, -5.2 + .62), stretch=1 - .10 * math.cos(TAU * t), swirl=8 * sin(t), look=(16 * sin(t), 6), twist=10 * sin(t), low=.2, mouth=(1.4, .68, .6 + .2 * sin(t))))
    add('scoop-air', lambda t: dict(alone, at=(0, -5.2 + .62), stretch=1.13 + .03 * sin(t), look=(12, 8), wide=1.12, mouth=(1.1, .3, .9), arms=lambda me: {s: arm(me, s, (1.6, -.5, .8), (2.8, -.7, 2.6 + .6 * sin(t)))[s] for s in SIDES_}))
    add('still', lambda t: dict(alone=True, at=(0, -4.6), lid=getattr(me, 'lid', 0.), mouth=(1.3, .64, 0.)))
    return M
SIDES_ = (-1, 1)
