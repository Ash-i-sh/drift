"""Time. Every move is a function of t from 0 to 1. In a loop the end meets the beginning by itself, because everything
that lags behind is worked out for a movement that has been going on for ever."""
import math
import numpy as np
TAU = 2 * math.pi
R = math.radians
lerp = lambda a, b, k: a + (b - a) * k
V = lambda *a: np.array(a, float)
sin = lambda t, lag=0., h=1: math.sin(TAU * (t * h - lag))
clamp = lambda v, a=0., b=1.: max(a, min(b, v))


def ease(q): q = clamp(q); return q * q * (3 - 2 * q)


def curve(keys, t):
    """A looping value through (time, value) points with soft starts and stops. Values may be arrays."""
    t %= 1; keys = sorted(((a % 1, v) for a, v in keys), key=lambda k: k[0]); ks = [(keys[-1][0] - 1, keys[-1][1])] + keys + [(keys[0][0] + 1, keys[0][1])]
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if a <= t <= b: return u + (v - u) * ease((t - a) / max(1e-6, b - a))


def path(keys, t):
    """The same without a loop: before the first point and after the last one it stands still."""
    if t <= keys[0][0]: return keys[0][1]
    for (a, u), (b, v) in zip(keys, keys[1:]):
        if t <= b: return u + (v - u) * ease((t - a) / max(1e-6, b - a))
    return keys[-1][1]


def blink(t, *at, long=.030):
    """0 open, 1 shut: down fast, up slower. `at` are the moments, `long` the share of the loop one blink takes to close."""
    return max(curve([(a - long, 0), (a, 1), (a + long * .3, 1), (a + long * 1.7, 0)], t) for a in at) if at else 0.


def loop(fn, n=192): return np.array([fn(i / n) for i in range(n)], float)


def follow(fn, seconds, hz, damping=.35, n=192):
    """A weight on a spring that chases fn, in a loop `seconds` long. hz is how fast it wobbles by itself, damping how soon it
    rests (1 = no wobble). Worked out from the frequencies of the loop, so it closes exactly and nothing has to run in."""
    x = fn if isinstance(fn, np.ndarray) else loop(fn, n); n = len(x); f = np.fft.rfftfreq(n, seconds / n) / hz; h = 1 / (1 - f ** 2 + 2j * damping * f)
    y = np.fft.irfft(np.fft.rfft(x, axis=0) * (h if x.ndim == 1 else h[:, None]), n, axis=0); return at(y)


def speed(fn, seconds, n=192):
    """How fast fn moves, in units a second."""
    x = fn if isinstance(fn, np.ndarray) else loop(fn, n); n = len(x); f = np.fft.rfftfreq(n, seconds / n); w = 2j * math.pi * f; w[-1] = 0
    return at(np.fft.irfft(np.fft.rfft(x, axis=0) * (w if x.ndim == 1 else w[:, None]), n, axis=0))


def at(rows):
    """A list of values round a loop as a function of t."""
    n = len(rows)
    def f(t):
        x = (t % 1) * n; i = int(x); k = x - i; return rows[i % n] * (1 - k) + rows[(i + 1) % n] * k
    f.rows = rows; return f


# ---------------------------------------------------------------- turning, as 3 by 3 matrices: x right, y away from the camera, z up
def rx(a): c, s = math.cos(R(a)), math.sin(R(a)); return np.array(((1, 0, 0), (0, c, -s), (0, s, c)))
def ry(a): c, s = math.cos(R(a)), math.sin(R(a)); return np.array(((c, 0, s), (0, 1, 0), (-s, 0, c)))    # positive leans to the right in the picture
def rz(a): c, s = math.cos(R(a)), math.sin(R(a)); return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))    # positive turns the front to the right in the picture
one = np.eye(3)
def unit(v): return np.asarray(v, float) / max(1e-9, float(np.linalg.norm(v)))


def swing(a, b):
    """The shortest turn that takes direction a to direction b."""
    a, b = unit(a), unit(b); c = float(a @ b); v = np.cross(a, b)
    if c < -.99999: v = unit(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0))); return 2 * np.outer(v, v) - np.eye(3)
    k = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); return np.eye(3) + k + k @ k / (1 + c)


def lean(m):
    """How far a turned body leans in the picture, in degrees clockwise: what hats need (head-a)."""
    up = m @ (0, 0, 1); return math.degrees(math.atan2(up[0], up[2]))


def knee(a, c, l1, l2, pole):
    """The middle joint of a limb of two parts from a to c, bent towards pole. Too far away: c comes as near as the limb is long."""
    a, c, pole = (np.asarray(v, float) for v in (a, c, pole)); d = c - a; far = float(np.linalg.norm(d)); most = (l1 + l2) * .995
    if far > most: c = a + d * (most / far); d = c - a; far = most
    far = max(far, abs(l1 - l2) + 1e-3); u = unit(d); x = (l1 * l1 - l2 * l2 + far * far) / (2 * far); h = math.sqrt(max(0., l1 * l1 - x * x))
    side = pole - a - u * float((pole - a) @ u); return a + u * x + unit(side) * h, c
