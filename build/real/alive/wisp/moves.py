"""What Wisp does. Every move gives two things: `drive`, what her head, her hands and the air do (the sheet follows by itself,
see cloth.py), and `face`, what the eyes, the mouth and the light inside her do. t runs from 0 to 1."""
import hashlib, inspect, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'rig')]; sys.dont_write_bytecode = True
from motion import *
from keep import folder
import cloth
from cloth import HANDS, REST, ZROW, M, N
GRIP = V(0, 0, 10.4)
# row: (where, pictures, pictures a second). 0 = the app picks the picture from the rope, the angle or the ground.
TABLE = {'hang': ('rope', 64, 13), 'sway': ('rope', 13, 0), 'climb': ('rope', 20, 0), 'aim': ('rope', 10, 0), 'greeting': ('rope', 20, 13), 'cheer': ('rope', 20, 14), 'worried': ('rope', 28, 13), 'music': ('rope', 21, 18), 'work': ('rope', 30, 10), 'eat': ('rope', 36, 12), 'nap': ('rope', 30, 7),
         'drag': ('free', 14, 12), 'air': ('free', 14, 17), 'idle': ('floor', 44, 11), 'walk': ('floor', 16, 0), 'pose-cheer': ('floor', 16, 14), 'pose-offer': ('floor', 12, 8), 'pose-reach': ('floor', 12, 8), 'pose-punch': ('floor', 12, 9), 'pose-wind': ('floor', 12, 10), 'pose-crouch': ('floor', 12, 8), 'land': ('floor', 10, 20), 'pose-sneak': ('floor', 12, 9),
         'act-boo': ('rope', 54, 14), 'act-fade': ('rope', 46, 11), 'act-knot': ('rope', 60, 13), 'act-lantern': ('rope', 56, 11)}
ACTS = {'act-boo': dict(title='Say boo', place='rope', times=1, big=False), 'act-fade': dict(title='Fade to a smile', place='rope', times=1, big=False), 'act-knot': dict(title='Knot in the hem', place='rope', times=1, big=False), 'act-lantern': dict(title='Let the light out', place='rope', times=1, big=False)}
SECONDS = {'climb': .9, 'walk': .85}
def secs(row): _, n, f = TABLE[row]; return SECONDS.get(row) or (n / f if f else 1.)


# ---------------------------------------------------------------- small words
HAND = V(6.7, -2.2, -2.7); WAY = V(.80, -.55, -.30); ROOT = V(4.1, -.7, -.3)
flip = V(-1, 1, 1)
def bump(t, a, b, c, d): return ease((t - a) / max(1e-6, b - a)) * (1 - ease((t - c) / max(1e-6, d - c)))      # up between a and b, down between c and d
def pulse(t, at_, w): return math.exp(-(((t - at_ + .5) % 1 - .5) / w) ** 2)
def air(t, k=1., n=(3, 4, 5, 2)):
    """The soft draught that never lets the hem rest: four slow waves that run down the sheet."""
    return ((5.5 * k, (.10, .42, -.42), (0, -1., .25), TAU * n[0] * t), (4.6 * k, (.40, .10, -.36), (1., 0, .25), TAU * n[1] * t + 1.3), (3.6 * k, (-.62, .2, -.5), (.4, .9, 0), TAU * n[2] * t + 2.2), (3.2 * k, (.2, -.3, .2), (0, 0, 1.), TAU * n[3] * t + .7))
def rest(side, t, k=1.):
    """Her hands scull a little, like somebody treading water."""
    a = TAU * (2 * t + (.0 if side > 0 else .5)); return (HAND + V(.55 * math.sin(a), -.5 * math.sin(a), .85 * math.sin(a)) * k) * (flip if side < 0 else 1), (WAY + V(0, 0, .55 * math.cos(a) * k)) * (flip if side < 0 else 1)
def both(f): return {1: f, -1: tuple(np.asarray(v) * flip if np.ndim(v) else v for v in f)}
def mix_hands(a, b, k): return {s: (lerp(V(*a[s][0]), V(*b[s][0]), k), lerp(V(*a[s][1]), V(*b[s][1]), k)) for s in (-1, 1)}
def keys(points, t):
    """Hands along (time, hands) points."""
    if t <= points[0][0]: return points[0][1]
    for (a, u), (b, v) in zip(points, points[1:]):
        if t <= b: return mix_hands(u, v, ease((t - a) / max(1e-6, b - a)))
    return points[-1][1]


def cap(back=0., side=-1., stiff=1.):
    """The tip of the sheet when nobody holds it: it lies over like the end of a sleeping cap."""
    n = cloth.TIPS; step = float(cloth.DOWN[:n].mean()); p = V(0, 0, 0); a = 0.; out = [p]
    for i in range(1, n): a = 150 * stiff * (i / (n - 1)) ** 1.25; p = p + V(side * math.sin(R(a)) * .9, .42 * math.sin(R(a)) + back, math.cos(R(a))) * step; out.append(p)
    return np.array(out[::-1])      # row 0 is the tip


# ---------------------------------------------------------------- the moves
MOVES = {}
def add(row, drive, face, **k): MOVES[row] = dict(drive=drive, face=face, **k)
def lagged(row, fn, hz=1.1, damping=.6): return follow(fn, secs(row), hz, damping)


gaze = lambda t: curve([(.02, 0), (.08, -28), (.32, -26), (.40, 0), (.62, 0), (.68, 27), (.87, 25), (.95, 0)], t); hang_yaw = lagged('hang', gaze)
sigh = lambda t: bump(t, .36, .49, .54, .66)      # once a loop: a deep breath of light fills the sheet, then it sinks together again
sunk = lambda t: bump(t, .56, .66, .68, .84)
def scull(s, t): p, w = rest(s, t, 1.55); k = sigh(t); return p + V(1.5 * s, 0, 2.3) * k - V(.5 * s, 0, .5) * sunk(t), w + V(.35 * s, 0, .75) * k
add('hang', lambda t: dict(at=(1.55 * sin(t), 0, .45 * sin(t, 0, 2) + 1.15 * sigh(t) - 1.05 * sunk(t)), roll=-6. * sin(t, .06), yaw=.62 * hang_yaw(t), pitch=-5 * sigh(t) + 5 * sunk(t), stretch=1 + .015 * sin(t, .1, 2) + .055 * sigh(t) - .055 * sunk(t), hands={s: scull(s, t) for s in (1, -1)}, waves=air(t, 1.2), press=3 + 2 * sin(t, .1, 2) + 13 * sigh(t) - 3 * sunk(t)),
    lambda t: dict(look=(gaze(t), 3 * sin(t, .2) + 12 * sigh(t) - 8 * sunk(t)), lid=max(blink(t, .30, .925, long=.026), .97 * bump(t, .555, .585, .61, .645)), mouth=(1.12 - .15 * sigh(t), .50, .42 * bump(t, .42, .50, .55, .62)), glow=1 + .25 * sin(t, .1, 2) + 1.05 * sigh(t) - .35 * sunk(t), warm=.35 * sigh(t), blush=1 + .5 * sunk(t)))
add('sway', lambda t: dict(at=(1.5 * (2 * t - 1), 0, -.25 * abs(2 * t - 1)), roll=-15 * (2 * t - 1), yaw=-7 * (2 * t - 1), wind=(17 * (2 * t - 1), 0, 6 * abs(2 * t - 1)), waves=(), hands={s: (HAND * (flip if s < 0 else 1) + V(2.6 * (2 * t - 1), .6 * abs(2 * t - 1), (1.9 if s * (2 * t - 1) > 0 else .4) * abs(2 * t - 1)), WAY * (flip if s < 0 else 1) + V(1.2 * (2 * t - 1), 0, .3 * abs(2 * t - 1))) for s in (1, -1)}, press=2.),
    lambda t: dict(look=(-25 * (2 * t - 1), 4), mouth=(1.1, .45, .62 * max(0, abs(2 * t - 1) - .25)), wide=1 + .10 * abs(2 * t - 1), glow=1.05), still=True)
# Up the strand she swims like a jellyfish: the sheet opens, closes and pushes the air down.
def stroke(t): a = curve([(.0, 0), (.30, 1), (.52, .9), (.86, 0)], t); return keys([(0, both((V(9.2, -2.2, 2.6), V(1., -.3, .35)))), (1, both((V(5.6, -3.4, -5.4), V(.35, -.4, -.85))))], a)
add('climb', lambda t: dict(at=(.35 * sin(t), 0, .15 + .85 * sin(t, .18)), stretch=1 + .085 * sin(t, .10), roll=2.2 * sin(t), hands=stroke(t), press=6 + 34 * sin(t, .62), wind=(0, 0, -9 + 11 * sin(t, .55)), waves=air(t, .5, (1, 1, 2, 1))),
    lambda t: dict(look=(4, 26), mouth=(1.0, .5, .30 + .18 * sin(t, .1)), glow=1.05 + .35 * sin(t, .15)))
def point(t): a = R(lerp(10, 110, t)); d = V(math.sin(a), -.16, -math.cos(a)); return ROOT + V(.2, -.6, .2) + d * 6.3, d
add('aim', lambda t: dict(yaw=13, roll=lerp(3, -5, t), at=(.2, 0, lerp(-.2, .3, t)), hands={1: point(t), -1: (V(-6.3, -2.6, -2.9), V(-.7, -.6, -.3))}, waves=(), press=2.), lambda t: dict(look=(25, lerp(-26, 24, t)), mouth=(1.0, .42, .18), glow=1.1), still=True)
def wave(t): w = sin(t, 0, 2); return {1: (V(9.1 + 1.9 * w, -2.6, 5.6 - .5 * abs(w)), V(.45 + .75 * sin(t, .06, 2), -.35, 1.)), -1: rest(-1, t, .6)}
add('greeting', lambda t: dict(at=(-.5 + .3 * sin(t, .1, 2), 0, .3 * sin(t, .05, 2)), roll=-5 + 3 * sin(t, .08, 2), yaw=5, hands=wave(t), waves=air(t, .8, (1, 2, 2, 1)), press=3), lambda t: dict(look=(9, 5), lid=blink(t, .85, long=.05), mouth=(1.3, .60, .70 + .22 * sin(t, .1, 2)), glow=1.2, warm=.3, blush=1.2))
def hooray(t): u = .5 - .5 * math.cos(TAU * 2 * (t - .06)); return keys([(0, both((V(8.4, -2.2, 2.4), V(.9, -.3, .4)))), (1, both((V(9.2, -2.3, 6.5), V(.50, -.3, 1.))))], u)
add('cheer', lambda t: dict(at=(.8 * sin(t), 0, .95 * sin(t, .12, 2)), roll=7 * sin(t), stretch=1 + .06 * sin(t, .06, 2), hands=hooray(t), press=5 + 12 * sin(t, .5, 2), waves=air(t, .7, (1, 2, 2, 1))), lambda t: dict(look=(0, 8), joy=1., mouth=(1.4, .62, .85 + .35 * sin(t, .3, 2)), glow=1.45 + .25 * sin(t, .1, 2), warm=1., blush=1.6))
peek = lambda t: bump(t, .50, .58, .84, .92); shiver = lambda t, n=8: math.sin(TAU * n * t)
def hide(t): h = -1.1 - 2.9 * (1 - peek(t)); z = 5.3 + h * .55 + .12 * shiver(t); return both((V(4.95 + .35 * peek(t), -5.0, z), V(-.45, -.80, .40)))
add('worried', lambda t: dict(at=(.30 * shiver(t), 0, -.5 + .15 * peek(t)), stretch=.93 + .02 * peek(t), roll=1.2 * shiver(t, 4), yaw=10 * peek(t) * curve([(.0, 0), (.60, -1), (.68, -1), (.74, 1), (.84, 1)], t), pitch=3, hands=hide(t), waves=air(t, 1.1, (2, 3, 7, 2)), press=-2.),
    lambda t: dict(look=(30 * curve([(.0, 0), (.60, -1), (.68, -1), (.73, 1), (.84, 1), (.92, 0)], t), 2), hood=max(.02, 1 - peek(t)), wide=1.14, mouth=(.80, -.42, .08 + .07 * shiver(t)), glow=.62 + .10 * shiver(t, 5) + .15 * peek(t), blush=.5))
def groove(t): return {1: (V(8.0 + .9 * sin(t, .05), -2.8, -.6 + 2.1 * sin(t, .0)), V(.8, -.5, .1 + .7 * sin(t, .05))), -1: (V(-8.0 + .9 * sin(t, .05), -2.8, -.6 - 2.1 * sin(t, .0)), V(-.8, -.5, .1 - .7 * sin(t, .05)))}
add('music', lambda t: dict(at=(1.7 * sin(t), 0, .75 * sin(t, .10, 2)), roll=-9 * sin(t, .03), stretch=1 + .035 * sin(t, .08, 2), hands=groove(t), press=4, waves=air(t, .6, (1, 1, 2, 2))), lambda t: dict(look=(8 * sin(t), 0), joy=curve([(.0, 1), (.62, 1), (.70, 0), (.90, 0), (.97, 1)], t), mouth=(1.2, .58, .25 + .25 * sin(t, .1, 2)), glow=1.2 + .45 * sin(t, .15, 2), warm=.45, blush=1.3))
typing = lambda t: 1 - bump(t, .40, .46, .62, .67); idea = lambda t: bump(t, .575, .61, .65, .74)
tap = lambda s, t: max(0, math.sin(TAU * (9 * t + (.5 if s > 0 else 0)))) ** .8 * typing(t); line = lambda t: curve([(.0, -.6), (.19, 1), (.24, -1), (.42, .9), (.52, 1.), (.62, .6), (.69, -1), (.95, .9), (.985, -.6)], t)
def desk(t):
    """Both hands over the upper edge of the pad. While she thinks, one hand is at her chin."""
    on = {s: (V(s * 2.75 + .5 * line(t), -7.0, -3.2 + 2.3 * tap(s, t)), V(-.15 * s, -.8, -.45)) for s in (1, -1)}; think = {1: (V(2.7, -6.4, -1.9 + .25 * sin(t, 0, 6)), V(-.45, -.6, .65)), -1: (V(-3.2, -6.2, -4.2), V(.2, -.85, -.3))}; have = {1: (V(6.9, -4.6, 3.4), V(.35, -.6, .9)), -1: (V(-3.6, -6., -3.8), V(.1, -.9, -.1))}
    return mix_hands(mix_hands(on, think, 1 - typing(t)), have, idea(t))
add('work', lambda t: dict(at=(.75 * line(t), 0, -.35 * typing(t) - .22 * (tap(1, t) + tap(-1, t)) + .75 * (1 - typing(t)) + .5 * idea(t)), roll=3.2 * line(t) - 6 * bump(t, .42, .48, .56, .60), pitch=lerp(-4, 10, typing(t)), yaw=8 * line(t) * typing(t) + 9 * (1 - typing(t)), stretch=1 + .05 * idea(t) - .02 * typing(t), hands=desk(t), waves=air(t, 1.15, (2, 3, 4, 2)), press=3 + 9 * idea(t)), lambda t: dict(look=(lerp(18, 13 * line(t), typing(t)), lerp(26, -28, typing(t))), lid=max(.24 * typing(t), blink(t, .4333, .7, long=.02)), wide=1 + .12 * idea(t), mouth=path([(.0, V(.8, .35, 0)), (.40, V(.8, .35, 0)), (.46, V(.62, -.12, .06)), (.57, V(.62, -.12, .06)), (.61, V(1.25, .6, .9)), (.67, V(1.2, .6, .4)), (.74, V(.95, .5, 0)), (1, V(.8, .35, 0))], t), glow=1 + .15 * sin(t, .1, 2) - .25 * (1 - typing(t)) + 1.3 * idea(t), warm=.5 * idea(t), screen=(.75 + .25 * math.sin(TAU * 7 * t) * typing(t)), blush=1 + .5 * idea(t)))
def snack(t):
    """The berry comes up in both hands, waits under the wide open mouth, goes in and melts in the light: (z, y, how much of it is seen, how far it has melted into the light)."""
    back = t > .93; z = -4.3 if back else path([(.0, -4.3), (.06, -4.2), (.16, -3.1), (.235, -3.2), (.30, -.42)], t); y = -7.2 if back else path([(.0, -7.2), (.16, -7.5), (.235, -7.6), (.30, -5.4), (.33, -4.2)], t); size = ease((t - .93) / .06) if back else 1 - ease((t - .295) / .035); return z, y, size, bump(t, .38, .46, .66, .92)
chew = lambda t: bump(t, .345, .375, .60, .66) * math.sin(TAU * 9 * t)
def feed(t): z, y, _, m = snack(t); up = both((V(1.75, -7.0, min(-2.5, z - 1.2)), V(-.35, -.65, .55))); yum = both((V(5.0, -4.9, -.15 + .4 * chew(t)), V(-.35, -.75, .65))); return mix_hands(up, yum, bump(t, .325, .40, .76, .92))
add('eat', lambda t: dict(at=(0, 0, .55 * pulse(t, .22, .04) - .75 * pulse(t, .325, .03) + .28 * chew(t) + .5 * bump(t, .46, .52, .60, .72)), stretch=1 + .07 * pulse(t, .24, .04) - .07 * pulse(t, .34, .035) + .025 * chew(t), pitch=curve([(.0, 8), (.17, 2), (.25, -8), (.32, 4), (.5, -2), (.9, 6)], t), roll=5 * sin(t, .42, 3) * bump(t, .40, .48, .70, .84), hands=feed(t), waves=air(t, 1., (2, 3, 4, 2)), press=3 + 10 * pulse(t, .5, .08)),
    lambda t: dict(look=(0, curve([(.0, -26), (.17, -24), (.28, -14), (.34, 0), (.76, 0), (.9, -22)], t)), lid=blink(t, .955, long=.02), wide=1 + .10 * bump(t, .15, .21, .28, .33), joy=bump(t, .335, .365, .72, .78), mouth=path([(.0, V(1.1, .55, .05)), (.10, V(1.1, .55, .15)), (.185, V(1.42, .85, 2.0)), (.285, V(1.50, .85, 2.3)), (.325, V(.75, .30, .0)), (.60, V(.85, .55, .0)), (.70, V(1.35, .66, .35)), (.86, V(1.15, .55, .05)), (1, V(1.1, .55, .05))], t) + V(.10, 0, .42) * max(0., chew(t)), glow=1 + 1.1 * snack(t)[3], round=1.9, pink=snack(t)[3], blush=1 + .9 * bump(t, .34, .42, .74, .92)))
doze = lambda t: .5 - .5 * math.cos(TAU * t); nod = lagged('nap', lambda t: 1. if .30 < t < .72 else 0., .55, .5)
def pillow(t): return {1: (V(4.4, -5.6, -1.75 + .3 * doze(t)), V(-.55, -.6, .6)), -1: (V(1.5, -6.6, -2.7 + .3 * doze(t)), V(.6, -.75, .35))}
add('nap', lambda t: dict(at=(.9 + .5 * doze(t), 0, -2.7 + 1.9 * doze(t)), stretch=.90 + .105 * doze(t), roll=13 - 5 * nod(t), pitch=9 - 5 * doze(t), hands=pillow(t), press=-1. + 13 * doze(t), waves=air(t, .7, (1, 2, 2, 1)), heavy=1.2),
    lambda t: dict(look=(0, -16), lid=1., mouth=(.55 + .15 * doze(t), .30, .10 + .55 * doze(t)), glow=.12 + 1.35 * doze(t) ** 1.4, warm=.15 + .55 * doze(t), blush=.7 + .7 * doze(t)))

add('drag', lambda t: dict(at=(1.1 * sin(t), 0, .3 * sin(t, 0, 2)), roll=-9 * sin(t, .08), hands={s: (V(7.4 * s + 1.1 * sin(t, .15), -2.4, 1.4 + 1.6 * math.sin(TAU * (2 * t + (.25 if s > 0 else .75)))), V(.9 * s, -.4, .3 + .6 * math.sin(TAU * (2 * t + (.3 if s > 0 else .8))))) for s in (1, -1)}, tip=(cap(stiff=.12), .10), waves=air(t, 1., (1, 2, 2, 1)), press=2, heavy=1.2), lambda t: dict(look=(12 * sin(t, .05), 20), mouth=(1., .1, .42 + .16 * sin(t, .1, 2)), wide=1.12, glow=1.1))
add('air', lambda t: dict(at=(.35 * sin(t), 0, .2 * sin(t, .2)), roll=4 * sin(t, .1), hands={s: (V(8.6 * s, -2.0, 5.8 + .9 * math.sin(TAU * (t + (.2 if s > 0 else .7)))), V(.6 * s, -.2, 1.)) for s in (1, -1)}, tip=(cap(stiff=.10) + V(0, 0, 0), .10), wind=(0, 0, 17), waves=air(t, 1.5, (1, 1, 2, 1)), press=10, heavy=1.0), lambda t: dict(look=(3, -24), mouth=(.72, -.2, .85 + .16 * sin(t, .1, 2)), wide=1.17, glow=1.25 + .15 * sin(t, 0, 2)))

look2 = lambda t: curve([(.03, 0), (.10, -25), (.32, -24), (.44, 6), (.58, 26), (.84, 24), (.94, 0)], t); idle_yaw = lagged('idle', look2)
def ground(t, k=1.): return dict(waves=air(t, .85 * k, (2, 3, 3, 1)), press=3.)
add('idle', lambda t: dict(at=(.8 * sin(t, .1), 0, .25 + .55 * sin(t, 0, 2)), roll=2.5 * sin(t, .2), yaw=.6 * idle_yaw(t), stretch=1 + .025 * sin(t, .1, 2), hands={s: rest(s, t) for s in (1, -1)}, tip=(cap(side=-1), .045), **ground(t)), lambda t: dict(look=(look2(t), 2), lid=blink(t, .42, .93), mouth=(1.12, .50, 0.), glow=1 + .42 * sin(t, .1, 2)))
add('walk', lambda t: dict(at=(1.2 + .4 * sin(t, .1), 0, 1.05 + .95 * sin(t)), roll=12 + 4 * sin(t, .2), yaw=17, stretch=1 + .05 * sin(t, .1), hands={1: (V(6.4, -3.4, -1.0 + 1.3 * sin(t, .1)), V(.45, -.6, -.2)), -1: (V(-9.6, -1.0, .1 + 1.5 * sin(t, .45)), V(-1., -.1, .15))}, wind=(-34, 0, 5 + 5 * sin(t, .3)), tip=(cap(side=-1.7, stiff=.62), .05), waves=((14, (.62, .1, -.25), (.1, 0, 1.), TAU * t), (6, (.35, .3, -.4), (0, 1., .3), TAU * t + 2.)), press=2.), lambda t: dict(look=(24, 2), mouth=(1.15, .55, .30 + .16 * sin(t, .1)), glow=1.15 + .3 * sin(t)))
add('pose-cheer', lambda t: dict(at=(.5 * sin(t), 0, .75 + .85 * sin(t, .12, 2)), roll=6 * sin(t), stretch=1 + .05 * sin(t, .06, 2), hands=hooray(t), tip=(cap(), .05), waves=air(t, .7, (1, 2, 2, 1)), press=6 + 9 * sin(t, .5, 2)), lambda t: dict(look=(0, 8), joy=1., mouth=(1.4, .62, .85 + .35 * sin(t, .3, 2)), glow=1.45 + .2 * sin(t, .1, 2), warm=1., blush=1.6))
# She comes down with the sheet still full of air, sinks into her own cloth, comes up once more and is at rest.
def touch(t):
    a, z = MOVES['air']['drive'](0.), MOVES['idle']['drive'](0.); k = ease(t / .85); down = bump(t, .0, .30, .34, .62); up = bump(t, .42, .66, .70, 1.); mid = lambda u: tuple(lerp(np.asarray(a[u], float), np.asarray(z[u], float), k)); soft = both((V(8.8, -2.9, -.4), V(.95, -.35, -.1)))
    hands = mix_hands(a['hands'], soft, ease(t / .30)) if t < .34 else mix_hands(soft, z['hands'], ease((t - .34) / .6))
    return dict(at=tuple(V(*mid('at')) + V(0, 0, -2.5 * down + .55 * up)), roll=lerp(a['roll'], z['roll'], k), yaw=k * z['yaw'], pitch=5 * down, stretch=lerp(1., z['stretch'], k) - .19 * down + .05 * up, hands=hands, tip=(lerp(a['tip'][0], z['tip'][0], ease(t / .7)), .08), wind=(0, 0, 17 * (1 - ease(t / .3)) - 5 * down), waves=ground(0.)['waves'], press=lerp(10., 3., ease(t / .4)) + 9 * down)
add('land', touch, lambda t: dict(look=(0, lerp(-24, 2, ease(t / .8))), lid=.75 * bump(t, .06, .26, .36, .60), joy=.0, mouth=path([(0, V(.8, -.1, .85)), (.26, V(1.25, .35, .25)), (.6, V(1.3, .62, .4)), (1, V(1.12, .5, 0))], t), wide=lerp(1.17, 1., ease(t / .4)), glow=1.25 - .45 * bump(t, 0, .28, .36, .6) + .25 * bump(t, .4, .62, .72, 1.)), first=lambda: sheet('air')[0], last=lambda: sheet('idle')[0])
left = lambda t: rest(-1, t, .5)
def world(p, way): return p, way, True
add('pose-offer', lambda t: dict(at=(.7, 0, .15 + .22 * sin(t)), roll=3, yaw=14, hands={1: world(V(11.0, -3.2, -.6 + .10 * sin(t)), V(.9, -.5, .25)), -1: left(t)}, tip=(cap(), .05), **ground(t, .9)), lambda t: dict(look=(25, -4), lid=blink(t, .583, long=.05), mouth=(1.22, .56, .24), glow=1.15, warm=.4, blush=1.2))
add('pose-reach', lambda t: dict(at=(.6, 0, .75 + .15 * sin(t)), stretch=1.07 + .015 * sin(t), roll=2, yaw=10, hands={1: world(V(8.9 + .10 * sin(t), -2.2, 8.3 + .14 * sin(t, .1)), V(.35, -.2, 1.)), -1: left(t)}, tip=(cap(), .05), **ground(t, .9)), lambda t: dict(look=(20, 27), mouth=(1., .45, .48), wide=1.05, glow=1.15))
add('pose-punch', lambda t: dict(at=(1.5, 0, .2 + .15 * sin(t)), roll=11, yaw=20, hands={1: world(V(12.6 + .16 * sin(t), -3.0, .9), V(1., -.25, .05)), -1: (V(-6.8, -1.5, -.4), V(-.9, -.2, .1))}, wind=(-7, 0, 0), tip=(cap(side=-1.2, stiff=.8), .05), **ground(t)), lambda t: dict(look=(26, 0), lid=.30, mouth=(1.05, .1, .45), glow=1.35, warm=.2))
add('pose-wind', lambda t: dict(at=(-1.4 + .12 * sin(t, 0, 3), 0, .1 + .12 * sin(t)), roll=-12, yaw=6, stretch=1.03, hands={1: world(V(3.6, -5.2, 4.6 + .10 * sin(t, 0, 3)), V(.3, -.8, .5)), -1: (V(-8.4, -2., .8), V(-.9, -.3, .4))}, tip=(cap(side=1.0, stiff=.9), .05), **ground(t)), lambda t: dict(look=(17, 3), mouth=(.62, -.25, .45 + .07 * sin(t, 0, 3)), wide=1.13, glow=1. + .12 * sin(t, 0, 3)))
add('pose-crouch', lambda t: dict(at=(.25 * sin(t), 0, -2.4 + .15 * sin(t, .1)), stretch=.83 + .012 * sin(t), pitch=4, hands={s: (V(5.4 * s, -4.4, -2.2), V(.6 * s, -.8, -.2)) for s in (1, -1)}, tip=(cap(stiff=1.05), .05), **ground(t, .8)), lambda t: dict(look=(13 * sin(t, .05), 13), lid=blink(t, .5, long=.05), mouth=(1., .45, .08), glow=.9 + .1 * sin(t)))
add('pose-sneak', lambda t: dict(at=(1.0 + .5 * sin(t, .25), 0, -1.7 + .35 * sin(t)), stretch=.90 + .03 * sin(t), roll=12, yaw=20, hands={1: (V(6.4, -4.9, .8 + .9 * sin(t)), V(.55, -.75, .3)), -1: (V(-4.3, -4.7, -2.0 - .8 * sin(t)), V(-.1, -.9, .2))}, wind=(-5, 0, 0), tip=(cap(side=-1.2), .05), **ground(t)), lambda t: dict(look=(27, -3), lid=.34, mouth=(.85, .5, 0.), glow=.62 + .1 * sin(t)))


# ---------------------------------------------------------------- her own actions. They begin and end in picture 0 of hang.
FIRST = {s: scull(s, 0.) for s in (1, -1)}
def boo_hands(t):
    fold = both((V(3.0, -5.3, -1.0), V(-.35, -.8, .4))); up = both((V(9.7, -3.2, 6.3), V(.50, -.65, .75))); claw = both((V(9.9, -4.0, 5.6), V(.42, -.95, .25))); mouth = {1: (V(1.5, -5.9, -.9), V(-.5, -.7, .55)), -1: (V(-5.6, -3.6, -2.6), V(-.3, -.8, -.2))}
    return keys([(0, FIRST), (.13, fold), (.155, fold), (.250, up), (.31, claw), (.365, up), (.42, claw), (.49, up), (.60, mouth), (.84, mouth), (1, FIRST)], t)
laugh = lambda t: bump(t, .56, .62, .82, .90) * math.sin(TAU * 13 * t); fright = lambda t: bump(t, .225, .25, .46, .53) * math.sin(TAU * 17 * t)
add('act-boo', lambda t: dict(grow=path([(0, 1.), (.13, .87), (.155, .87), (.225, 1.27), (.27, 1.23), (.47, 1.25), (.57, .96), (.66, 1.)], t), at=(.22 * fright(t) + .12 * laugh(t), 0, path([(0, 0), (.13, -2.1), (.155, -2.1), (.225, .1), (.31, .2), (.47, -.3), (.57, -.9), (.88, -.4), (1, 0)], t) + .42 * laugh(t)), stretch=path([(0, 1.), (.13, .84), (.155, .84), (.225, 1.13), (.28, 1.03), (.48, 1.04), (.57, .93), (.68, 1.), (1, 1.)], t) + .02 * laugh(t),
    pitch=path([(0, 0), (.13, 9), (.155, 9), (.225, -5), (.48, -3), (.58, 5), (.86, 3), (1, 0)], t), roll=1.6 * fright(t) + path([(.5, 0), (.6, -5), (.84, -4), (1, 0)], t), hands=boo_hands(t), press=path([(0, 3), (.13, -4), (.16, -4), (.22, 18), (.255, 6), (.33, 6), (.40, 14), (.47, 14), (.56, -4), (.7, 3)], t), wind=(0, 0, path([(.15, 0), (.2, -2), (.235, -26), (.29, -18), (.38, 2), (.48, 4), (.56, -6), (.66, 0)], t)), waves=air(t, path([(0, 1.), (.16, .8), (.22, 1.9), (.48, 1.6), (.6, .8), (1, 1.)], t), (4, 5, 6, 2))),
    lambda t: dict(look=(path([(0, 0), (.05, 14), (.12, 14), (.17, 0)], t), path([(0, 0), (.12, 4), (.6, 0)], t)), lid=max(bump(t, .05, .10, .15, .19) * .5, blink(t, .955, long=.02)), joy=bump(t, .52, .57, .84, .89), wide=path([(0, 1.), (.155, .95), (.215, 1.30), (.48, 1.24), (.56, 1.)], t), scare=bump(t, .17, .22, .48, .54), mouth=path([(0, V(1.12, .5, 0)), (.10, V(1., .62, 0)), (.155, V(.9, .6, 0)), (.215, V(1.75, .15, 2.5)), (.47, V(1.62, .12, 2.15)), (.55, V(1.25, .6, .7)), (.84, V(1.25, .62, .45)), (.93, V(1.12, .5, 0))], t) + V(0, 0, .30 * abs(laugh(t))),
        glow=path([(0, 1.), (.12, .30), (.155, .28), (.21, 2.5), (.26, 1.8), (.47, 1.8), (.56, 1.0), (.66, 1.4), (.86, 1.3), (1, 1.)], t) + .18 * fright(t) + .12 * laugh(t), warm=bump(t, .52, .62, .86, .97), blush=1 + .8 * bump(t, .52, .6, .88, .97) - .5 * bump(t, .17, .22, .48, .54)))
gone = lambda t: 1 - path([(.07, 1.), (.15, .60), (.235, .40), (.32, .20), (.40, 0.), (.60, 0.), (.68, .20), (.75, .40), (.82, .60), (.90, 1.)], t)
def thin(t):
    wide_ = both((V(8.2, -2.4, .6), V(.9, -.4, .4))); return keys([(0, FIRST), (.14, wide_), (.62, wide_), (.80, both((V(7.6, -2.8, 1.4), V(.9, -.5, .5)))), (1, FIRST)], t)
add('act-fade', lambda t: dict(at=(.5 * math.sin(TAU * t) , 0, path([(0, 0), (.1, -.5), (.35, .8), (.62, .8), (.72, -.4), (.82, .4), (1, 0)], t)), stretch=path([(0, 1.), (.1, .95), (.35, 1.05), (.64, 1.05), (.72, .95), (.82, 1.03), (1, 1.)], t), yaw=0, hands=thin(t), wind=(0, 0, 9 * bump(t, .1, .2, .6, .72)), press=3 + 6 * bump(t, .1, .2, .7, .85), waves=air(t, 1.2, (4, 4, 5, 2))),
    lambda t: dict(solid=1 - gone(t), look=(path([(0, 0), (.06, 0), (.40, 0), (.43, -26), (.50, -26), (.53, 26), (.60, 26), (.64, 0)], t), 0), lid=max(blink(t, .10, .52, .955, long=.018), .30 * bump(t, .03, .08, .16, .24)), mouth=path([(0, V(1.12, .5, 0)), (.12, V(1.3, .62, 0)), (.42, V(1.55, .80, .0)), (.56, V(1.75, .95, .38)), (.70, V(1.6, .8, .3)), (.9, V(1.12, .5, 0))], t), glow=path([(0, 1.), (.38, .10), (.64, .10), (.80, 1.6), (1, 1.)], t), blush=1 - gone(t) * .4))
knot_on = lambda t: bump(t, .13, .23, .60, .612); tug = lambda t: max(0., math.sin(TAU * 13.5 * (t - .30))) ** .6 * bump(t, .30, .32, .485, .50) if .30 < t < .50 else 0.
def knot_at(t): return V(.0 + .35 * math.sin(TAU * 13.5 * t) * bump(t, .3, .32, .48, .5), -1.0, -7.1 - 1.1 * tug(t) + 1.0 * bump(t, .5, .59, .6, .61))
def tie(t):
    k = knot_at(t); down = both((V(3.2, -4.6, -6.4), V(-.4, -.6, -.6))); wind_ = lambda a: {1: (V(1.5 * math.cos(a), -3.7 + .9 * math.sin(a), -6.7 + 1.0 * math.sin(a)), V(-.7, -.5, -.3)), -1: (V(-1.5 * math.cos(a), -3.7 - .9 * math.sin(a), -6.7 - 1.0 * math.sin(a)), V(.7, -.5, -.3))}
    grab = {s: (k + V(s * (1.7 + 2.0 * tug(t)), -2.6, .35 + .4 * tug(t)), V(-.6 * s, -.6, -.3)) for s in (1, -1)}; puff = both((V(6.6, -3.2, -1.2), V(.8, -.6, 0))); fling = both((V(9.3, -1.8, .2), V(1., -.15, -.1))); a = TAU * 1.5 * ease((t - .10) / .12)
    if t < .23: return mix_hands(mix_hands(FIRST, down, ease(t / .09)), wind_(a), ease((t - .08) / .05))
    if t < .52: return mix_hands(wind_(a), grab, ease((t - .23) / .06))
    return keys([(.52, grab), (.575, puff), (.60, puff), (.65, fling), (.80, fling), (.90, both((V(7.4, -2.4, -1.4), WAY))), (1, FIRST)], t)
SPUN = .265; spin = lambda t: 720 * (1 - (1 - clamp((t - .605) / SPUN)) ** 1.7) if t > .605 else 0.
whirling = lambda t: (1 - clamp((t - .605) / SPUN)) ** 1.1 * ease((t - .612) / .02)      # she turns so fast that the skirt would stand out like a plate: the heavier it is, the more it hangs as a bell
dizzy = lambda t: bump(t, .85, .88, .93, .985)
add('act-knot', lambda t: dict(at=(.5 * dizzy(t) * math.sin(TAU * 8 * t), 0, path([(0, 0), (.10, -.9), (.22, -.7), (.30, -.3), (.50, -.3), (.59, .55), (.606, .55), (.66, 1.0), (.80, .4), (1, 0)], t) - 1.0 * tug(t)), stretch=path([(0, 1.), (.1, .94), (.24, .98), (.30, 1.02), (.50, 1.0), (.55, .94), (.595, 1.10), (.63, 1.07), (.72, .97), (.86, 1.), (1, 1.)], t) + .13 * tug(t), pitch=path([(0, 0), (.09, 12), (.22, 11), (.28, 1), (.34, 9), (.50, 9), (.55, 0), (.6, -4), (.7, 0)], t), yaw=spin(t), roll=7 * dizzy(t) * math.sin(TAU * 8 * t + 1) + 7 * tug(t) * (1 if int((t - .30) * 13.5) % 2 else -1),
        hands=tie(t), knot=(knot_on(t), knot_at(t), 66, .34), heavy=1 + 24 * whirling(t), press=path([(0, 3), (.20, 5), (.50, 8), (.545, 2), (.595, 46), (.612, 46), (.63, 12), (.8, 3)], t), wind=(0, 0, 0), waves=air(t, .8 + 2.2 * bump(t, .60, .64, .80, .90), (4, 5, 6, 2))),
    lambda t: dict(look=(9 * dizzy(t) * math.sin(TAU * 8 * t + 2), path([(0, 0), (.06, -26), (.21, -26), (.255, 0), (.285, 0), (.33, -25), (.52, -22), (.56, 3), (.7, 0)], t)), knot=1. if .20 <= t < .606 else 0., lid=max(.55 * tug(t), blink(t, .245, .965, long=.016), bump(t, .55, .58, .600, .608)), joy=max(bump(t, .255, .27, .285, .30), bump(t, .63, .66, .83, .865)), wide=path([(.5, 1.), (.608, 1.2), (.64, 1.)], t), swirl=dizzy(t),
        mouth=path([(0, V(1.12, .5, 0)), (.08, V(.8, .2, 0)), (.21, V(.8, .3, .05)), (.255, V(1.3, .65, .5)), (.29, V(1.2, .6, .3)), (.32, V(.95, -.25, .05)), (.50, V(.95, -.45, .12)), (.545, V(.7, -.2, .7)), (.575, V(.62, .1, .0)), (.603, V(.62, .1, .0)), (.63, V(1.45, .55, 1.3)), (.83, V(1.3, .6, .8)), (.88, V(.9, -.1, .35)), (.94, V(1., .3, .1)), (1, V(1.12, .5, 0))], t), glow=path([(0, 1.), (.5, .9), (.595, 1.9), (.63, 1.7), (.85, 1.), (1, 1.)], t), blush=1 + 1.2 * bump(t, .3, .4, .58, .66), puff=bump(t, .55, .59, .600, .612)))
def orb(t):
    """Where the light is while it is out: place, how much of it is outside."""
    p = path([(.10, V(0, -4.4, -3.0)), (.17, V(0, -7.4, -3.2)), (.33, V(0, -7.5, -2.8)), (.345, V(0, -7.5, -3.0)), (.41, V(4.4, -9.6, -1.2)), (.47, V(7.5, -9.4, 4.2)), (.54, V(8.6, -8.0, 8.6)), (.60, V(8.8, -8.0, 8.8)), (.66, V(7.6, -9.4, 5.6)), (.70, V(4.6, -9.4, .8)), (.738, V(.35, -7.5, .1)), (.765, V(0, -4.6, -.1)), (.83, V(0, -1.5, -2.4))], t); return p + V(.35 * math.sin(TAU * 5 * t), 0, .35 * math.sin(TAU * 4 * t)) * bump(t, .40, .46, .66, .72), bump(t, .12, .17, .752, .768)
def cup(t):
    p, _ = orb(t); hold_ = both((V(2.05, -7.1, -4.3), V(-.40, -.55, .62))); lift = {1: (V(4.6, -6.6, -2.4), V(.35, -.6, .8)), -1: (V(-2.6, -6.6, -2.8), V(.05, -.7, .7))}; after = {1: (V(8.0, -3.6, 4.2), V(.5, -.4, 1.)), -1: (V(-4.6, -4.8, -.6), V(-.3, -.8, .3))}; call = {1: (V(5.4, -5.6, 2.4), V(.3, -.7, .7)), -1: (V(-4.8, -5.2, .8), V(-.2, -.8, .6))}; belly = both((V(3.4, -5.2, -3.1), V(-.45, -.8, -.1)))
    return keys([(0, FIRST), (.11, hold_), (.31, hold_), (.345, both((V(2.05, -7.1, -4.8), V(-.40, -.55, .62)))), (.41, lift), (.53, after), (.60, after), (.68, call), (.76, belly), (.90, belly), (1, FIRST)], t)
add('act-lantern', lambda t: dict(at=(path([(.35, 0), (.53, .7), (.62, .7), (.76, 0)], t), 0, path([(0, 0), (.10, -.5), (.31, -.4), (.345, -.7), (.42, .2), (.60, .3), (.735, .1), (.77, .7), (.81, -.8), (.86, .35), (.92, -.1), (1, 0)], t)), stretch=path([(.0, 1.), (.31, .98), (.345, .95), (.42, 1.03), (.70, 1.02), (.755, 1.08), (.805, .89), (.86, 1.05), (.92, .99), (1, 1.)], t), pitch=path([(0, 0), (.10, 8), (.30, 8), (.44, -5), (.60, -8), (.72, -3), (.80, 2), (1, 0)], t), yaw=path([(.35, 0), (.53, 14), (.62, 14), (.74, 0)], t), roll=path([(.35, 0), (.54, -6), (.64, -4), (.76, 0)], t),
        hands=cup(t), press=path([(0, 3), (.75, 3), (.79, 20), (.84, 14), (.92, 3)], t), waves=air(t, .8, (4, 5, 6, 2))),
    lambda t: dict(orb=orb(t), look=(path([(.34, 0), (.52, 25), (.62, 25), (.70, 8), (.75, 0)], t), path([(0, 0), (.07, -26), (.33, -24), (.44, 12), (.52, 27), (.62, 27), (.72, -4), (.80, -20), (.88, 0)], t)), lid=blink(t, .235, .965, long=.016), joy=bump(t, .80, .83, .92, .955), wide=path([(.40, 1.), (.50, 1.10), (.66, 1.08), (.74, 1.12), (.80, 1.)], t),
        mouth=path([(0, V(1.12, .5, 0)), (.12, V(1.05, .5, .1)), (.30, V(1.2, .6, .22)), (.44, V(1., .35, .5)), (.60, V(1.05, .5, .45)), (.68, V(1.2, .5, 1.0)), (.735, V(1.35, .3, 2.1)), (.768, V(.6, .3, .0)), (.80, V(.95, .5, .0)), (.86, V(1.35, .66, .35)), (.95, V(1.12, .5, 0))], t), glow=path([(0, 1.), (.10, 1.1), (.17, .16), (.745, .14), (.775, 1.2), (.82, 2.3), (.90, 1.5), (1, 1.)], t), warm=max(bump(t, .05, .14, .70, .74), bump(t, .74, .78, .88, .985)), lamp=orb(t)[0] if .10 < t < .17 or .745 < t < .86 else None, blush=1 + .7 * bump(t, .78, .84, .92, .98)))


# ---------------------------------------------------------------- from a move to the sheet
def wish(row, t, clock=0.):
    """What cloth.mjs needs to know: the head and the hands in the scene."""
    d = MOVES[row]['drive'](t); kind = TABLE[row][0]; turn = ry(d.get('roll', 0)) @ rx(d.get('pitch', 0)) @ rz(d.get('yaw', 0)); pivot = V(0, 0, 8.4 if kind == 'rope' else -2.); swing_ = ry(d.get('roll', 0)); at = V(*d.get('at', (0, 0, 0))) + pivot - swing_ @ pivot; big = d.get('grow', 1.)
    o = dict(turn=turn, at=at, grow=big, stretch=d.get('stretch', 1.), wind=d.get('wind', (0, 0, 0)), waves=d.get('waves', ()), press=d.get('press', 2.), heavy=d.get('heavy', 1.), whirl=d.get('whirl', 0.), hands={}, floor=kind == 'floor')
    for s, h in d['hands'].items():
        p, way, *fixed = h; out = p if fixed else at + turn @ (V(*p) * big); w = V(*way) if fixed else turn @ V(*way); o['hands'][s] = dict(at=out, root=at + turn @ (ROOT * (flip if s < 0 else 1) * big), axes=HANDS[s].turn(w), arm=.95)
    def let_out(h, s): p = (np.asarray(o['hands'][s]['at']) - at) @ turn / big; return float(max(ease((p[2] + 2.) / 6.5), .7 * ease((abs(p[0]) - 7.4) / 3.5), .6 * ease((-p[1] - 4.6) / 3.)))
    o['sleeve'] = tuple(let_out(d['hands'], s) if s in o['hands'] else 0. for s in (-1, 1))
    if kind == 'rope': o['pin'] = GRIP
    if 'tip' in d: line_, w = d['tip']; base = at + turn @ V(0, 0, (ZROW[cloth.TIPS - 1] + .6) * d.get('stretch', 1.) - .6); o['tip'] = (base + line_ @ turn.T, w)
    if 'knot' in d: o['knot'] = d['knot']
    return o


VERSION = '2'
def sheet(row, keep=os.path.join(folder('wisp'))):
    """The sheet in every picture of a row, worked out once and kept in sim/ together with what was wished for. It is used again
    as long as the wishes are the same but for rounding: Blender's numpy and this one differ in the last digit."""
    m = MOVES[row]; say = np.concatenate([np.array([cloth.record(wish(row, i / 97, 0.)) for i in range(98)], float).ravel(), np.array([TABLE[row][1], TABLE[row][2], secs(row), *cloth.SETTINGS.values(), cloth.LOW, cloth.WIDE, cloth.ACROSS.sum(), cloth.HOLD.sum(), cloth.SLEEVE[1].sum(), float(VERSION)]), np.array(cloth.PROFILE).ravel()]); f, g = (os.path.join(keep, f'{row}{q}.npy') for q in ('', '-wish'))
    def same(): old = np.load(g) if os.path.exists(f) and os.path.exists(g) else say[:0]; return old.shape == say.shape and np.allclose(old, say, rtol=1e-4, atol=2e-3)
    if not same():
        import time; t0 = time.time(); n = TABLE[row][1]; hang = (lambda: sheet('hang')[0]) if row in ACTS else (lambda: None); first, last = m.get('first', hang)(), m.get('last', hang)(); x, gap = cloth.play(row, lambda t, c: wish(row, t, c), secs(row), n, os.path.join(keep, f'work-{os.getpid()}'), runin=m.get('runin', 3.), still=m.get('still', False), first=first, last=last); np.save(f, x.astype('f4')); np.save(g, say); print('SHEET %s %.0fs, seam %.3f' % (row, time.time() - t0, gap), flush=True)
    return np.load(f)


def portrait():
    """The sheet for the notch: she looks straight ahead, no hands, the tip tucked away."""
    f = os.path.join(folder('wisp'), 'portrait.npy')
    if not os.path.exists(f):
        o = dict(turn=np.eye(3), at=V(0, 0, 0), press=3., waves=air(0.2, .8), tip=(cap(stiff=1.15) * .55 + V(0, 0, 6.3), .10), hands={}); x = cloth.solve('portrait', np.array([cloth.record(o)] * 1700), [1700], cloth.START, os.path.join(folder('wisp'), f'work-{os.getpid()}')); np.save(f, x[0])
    x = np.load(f).astype(float); j0 = int(np.abs(ZROW - 6.3).argmin()); top = x[j0]; mid = top.mean(0)      # a round crown in place of the tip
    for j in range(j0): k = j / j0; x[j] = mid + (top - mid) * V(k, k, 1.) + V(0, 0, 1.25 * (1 - k * k))
    x[:, :, :2] *= (1 - .20 * cloth.ss(ZROW, -.5, -7.))[:, None, None]; return x      # the hem gathered in a little, there is not much room in the notch
def mitten():
    """One hand under a bit of sheet, for the notch: points and faces."""
    n, m = 40, 60; a = np.linspace(.02, math.pi - .02, n); b = np.linspace(0, TAU, m, False); A, B = np.meshgrid(a, b, indexing='ij'); k = 1 + .035 * np.cos(7 * B + 1) * np.sin(A) * (np.cos(A) < .4) ; co = np.stack([1.98 * np.sin(A) * np.sin(B) * k, -1.5 * np.sin(A) * np.cos(B) * k, 2.24 * np.cos(A)], 2).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 1); return co, np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)


if __name__ == '__main__':
    for r in sys.argv[1:] or MOVES: sheet(r)
