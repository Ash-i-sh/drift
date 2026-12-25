"""How Echo moves. Every function says what she wants at t (0 to 1); echo.settle() lets ears, head and fingers come after it.
She hangs head down, so in these pictures up is where her head is: down on the screen."""
from echo_names import *


def moves(me):
    E = lambda lean=0, nod=0, turn=0, tip=0, tip2=0: EAR + V(lean, nod, turn, tip, tip2)
    REST = dict(z=.1, hz=.25, pitch=-2, hpitch=-3, lookx=0, looky=-2, wr=plus(COAT, out=.32), wl=plus(COAT, hum=-2, fore=1.5, d3=1), er=E(2), el=E(-1, 2, -4), ms=.42, mw=1.25)
    STAND = dict(REST, z=0., hz=0., pitch=1, wr=plus(COAT, out=.32, l3=-.10, l4=-.09, l5=-.08), wl=plus(COAT, hum=-2, fore=1.5, d3=1, l3=-.10, l4=-.09, l5=-.08), curl=0.)
    AIR = dict(STAND, wr=OPEN, wl=OPEN, curl=.35)
    c = curve; H0 = H

    # ---------------------------------------------------------------- on the rope
    def hang(t):
        """Two breaths. A sound on one side: first that ear, then the eyes, then the head. She sniffs. The other side. Then she tucks her coat in."""
        br = sin(t, 0, 2); a = lambda *k: c(list(k), t)
        r = a((.0, 0), (.055, 0), (.085, 1), (.36, 1), (.42, 0), (.50, 0), (.55, -.75), (.72, -.75), (.79, 0)); l = a((.0, 0), (.10, 0), (.14, -.75), (.34, -.75), (.40, 0), (.455, 0), (.485, 1), (.74, 1), (.80, 0))
        eye = a((.0, 0), (.095, 0), (.115, 1), (.36, 1), (.385, 0), (.49, 0), (.51, -1), (.73, -1), (.76, 0)); head = a((.0, 0), (.13, 0), (.20, 1), (.35, 1), (.43, 0), (.52, 0), (.60, -1), (.72, -1), (.81, 0)); sn = sniff(t, (.23, .33), (.62, .68), n=4); tuck = a((.80, 0), (.855, 1), (.89, .9), (.95, 0)); tw = a((.26, 0), (.275, 1), (.29, 0), (.31, .7), (.325, 0))
        return dict(roll=2.2 * sin(t, .02) + 3.4 * head, yaw=5 * head, x=.16 * sin(t, .05), z=.1 + .11 * br - .34 * tuck, stretch=1 + .012 * br - .025 * tuck, fat=1.0 + .032 * br, hyaw=15 * head, hroll=7 * head, hpitch=-3 - 3.5 * sn - 3 * abs(head) + 6 * tuck, lookx=22 * eye, looky=-2 + 5 * abs(eye), lid=blink(t, .165, .455, .835, long=.012), low=.12 + .22 * tuck, nose=sn, mo=.0, ms=.42 + .06 * tuck,
            er=E(2 + 13 * r, -3 * r, 44 * r, 10 * r), el=E(-1 + 13 * l + 12 * tw, 2 - 3 * l, -4 + 44 * l - 20 * tw, -10 * l),
            wr=plus(REST['wr'], phi=1.3 * br - 6 * tuck, hum=15 * tuck, fore=9 * tuck, d3=-5 * tuck, d4=-4 * tuck, d5=-3 * tuck, out=.05 * br, bil=.4 * tuck), wl=plus(REST['wl'], phi=1.3 * br - 6 * tuck, hum=13 * tuck, fore=9 * tuck, d3=-5 * tuck, d4=-4 * tuck, d5=-3 * tuck, out=.05 * br, bil=.4 * tuck), curl=.3 + .1 * tuck)
    def sway(t):
        """From one end to the other: the body hangs behind the rope, the ears behind the head, the far wing lifts off."""
        s = 1 - 2 * t; k = abs(s); p, q = max(0, s), max(0, -s)
        return dict(x=2.7 * s, z=.1 - .25 * k, roll=13 * s, hroll=8 * s, hyaw=-14 * s, lookx=-26 * s, looky=-2, mo=.55 * max(0, k - .4), ms=.42 - .12 * k, low=.15 * (1 - k), er=E(2 + 30 * p - 16 * q, 0, 8 * s, 26 * s), el=E(-1 + 30 * q - 16 * p, 2, -8 * s, 26 * s), windx=.8 * s,
            wr=plus(between(REST['wr'], HALF, .62 * p, .52 * p, .56 * p, .6 * p), bil=1.6 * p, phi=8 * q), wl=plus(between(REST['wl'], HALF, .62 * q, .52 * q, .56 * q, .6 * q), bil=1.6 * q, phi=8 * p))
    def climb(t):
        """Feet first: one foot takes the rope, draws it in, lets go and reaches on. Her elbows pump along inside the coat."""
        def foot(u, z0):
            u %= 1
            if u < CLIMB: return V(0, 0, z0 - 1.8 + PULL * u / CLIMB), 1.
            q = (u - CLIMB) / (1 - CLIMB); return V(0, 0, z0 - 1.8 + PULL * (1 - ease(q))), 1 - math.sin(math.pi * q)
        fr, hr = foot(t, 0.); fl, hl = foot(t + .5, -1.3); w = sin(t, .02); b2 = sin(t, .08, 2)
        return dict(fr=fr, hr=hr, fl=fl, hl=hl, curl=.2, x=.45 * w, z=-.5 + .35 * b2, roll=6 * w, stretch=1 + .035 * b2, hroll=-9 * w, hpitch=13, pitch=5, looky=-26, lookx=4 * w, lid=0, mo=.18, ms=.3, mw=1.05, er=E(8, -10, 0, 8 * w), el=E(8, -10, 0, 8 * w),
            wr=plus(between(REST['wr'], HALF, .20 + .16 * w), bil=.5 * b2), wl=plus(between(REST['wl'], HALF, .20 - .16 * w), bil=.5 * b2))
    def aim(t):
        a = lerp(REACH[0], REACH[1], t); f = a - 90; return dict(roll=lerp(-4, 5, t), x=.2, yaw=12, hyaw=12, hroll=lerp(6, 10, t), lookx=26, looky=lerp(-20, 24, t), low=.24, mo=.12, mw=1.1, ms=.36, er=E(14, 0, 34, 6), el=E(0, 0, -18, 6),
            wr=wing(hum=lerp(f * .8 - 6, f - 26, t), fore=f + 4, d3=lerp(-62, -58, t), d4=lerp(-84, -80, t), d5=lerp(-104, -104, t), l3=.60, l4=.60, l5=.64, phi=24, kap=1.2, thumb=f, scallop=.2, bil=.5))
    def greeting(t):
        """One wing opens like a coat and waves, with everything that is on it."""
        k = c([(.0, 0), (.04, -.06), (.20, 1), (.80, 1), (.98, 0)], t); f = c([(.0, 0), (.08, 0), (.27, 1), (.76, 1), (.93, 0)], t); on = window(t, .16, .82, .08); w = math.sin(TAU * 3 * (t - .17) / .66) * on; wl = math.sin(TAU * 3 * (t - .205) / .66) * on
        UP = wing(hum=22, fore=56, d3=40, d4=-4, d5=-52, c3=-3.4, c4=-2.4, c5=-1.2, l3=.92, l4=.94, l5=.95, phi=20, kap=1.5, thumb=95, bil=.3, scallop=.17)
        return dict(roll=-5 * k + 1.6 * w, x=-.5 * k, z=.1 + .22 * abs(w) - .25 * window(t, .0, .1, .05), hroll=9 * k + 3 * wl, hyaw=6 * k, looky=2 * k - 2, lookx=6 * k, low=.12 + .34 * k, lid=blink(t, .90, long=.03), mw=1.25 + .15 * k, ms=.42 + .06 * k, mo=.55 * k + .12 * abs(w), er=E(2 + 10 * k, 0, 14 * k, 8 * wl), el=E(-1 + 10 * k, 2, 0, 8 * wl),
            wr=plus(between(REST['wr'], UP, k, f, f, f), hum=10 * w, fore=21 * w, d3=26 * wl, d4=20 * wl, d5=13 * wl, bil=-1.6 * wl), wl=plus(REST['wl'], phi=-3 * k, hum=4 * k))
    def cheer(t):
        p = TAU * 2 * t; up = .5 + .5 * math.cos(p); q = math.sin(p); fan = wing(OPEN, hum=30, fore=30, d3=10, d4=-34, d5=-80)
        w = lambda s: plus(fan, hum=30 * math.cos(p), fore=26 * math.cos(p - .5), d3=26 * math.cos(p - 1.), d4=21 * math.cos(p - 1.), d5=12 * math.cos(p - 1.), bil=2. * q, phi=10 * q)
        return dict(z=-.5 + 1.1 * up, stretch=.97 + .07 * up, roll=4 * sin(t), hroll=6 * sin(t, .08), hpitch=-8 * up, looky=4, low=.62, lid=.0, mo=.55 + .35 * up, mw=1.4, ms=.5, er=E(8 + 10 * up, 0, 6), el=E(8 + 10 * up, 0, 2), wr=w(1), wl=w(-1))
    def worried(t):
        """She pulls the coat up to her eyes and trembles in it, all of her. She peers to one side, starts, ducks, and peers to the other."""
        j = math.sin(TAU * 8 * t) * (.75 + .25 * sin(t, .1)); d = c([(.04, -1), (.34, -1), (.46, 1), (.90, 1)], t); duck = c([(.33, 0), (.38, 1), (.46, .85), (.62, 0)], t); shut = plus(SHY, bil=.35 * j, out=.10 * j, hum=5 * duck, phi=-4 * duck)
        return dict(x=.26 * j + .45 * d, roll=2.3 * j + 2.5 * d, z=-.30 - .75 * duck, stretch=.965 + .012 * j - .035 * duck, fat=1 + .03 * duck, hz=-.35 - .45 * duck, hroll=5 * d - 2.6 * j, hyaw=9 * d + 2.6 * j, hpitch=8 + 6 * duck, lookx=28 * d, looky=8, low=.0, lid=blink(t, .37, long=.03), brow=15, mw=.8, ms=-.3, mo=.1, er=E(38 + 14 * duck, 24, -8, 10 + 9 * j), el=E(38 + 14 * duck, 24, -8, -10 + 9 * j), wr=plus(shut, out=.35), wl=shut, curl=.6, esize=.98)
    def music(t):
        """Two beats. The hips give the beat, the ears clap it, the thumbs snap it, eyes shut in the best part."""
        beat = abs(math.sin(TAU * t)); b = beat ** .7; side = sin(t, .0); late = sin(t, .10); r, l = max(0, sin(t, .06)), max(0, -sin(t, .06))
        return dict(x=1.1 * side, z=-.55 + .85 * b, roll=9 * side, stretch=.96 + .06 * b, hroll=-15 * late, hyaw=7 * late, hpitch=-6 + 11 * (1 - b), looky=0, lookx=8 * side, low=.55, lid=c([(.28, 0), (.36, 1), (.66, 1), (.74, 0)], t), mw=1.3, ms=.46, mo=c([(0, .7), (.13, .15), (.25, .6), (.38, .1), (.5, .8), (.66, .2), (.8, .55), (.9, .1)], t),
            er=E(6 + 34 * r - 8 * l, 10 * r, 10, 20 * r), el=E(6 + 34 * l - 8 * r, 10 * l, 10, -20 * l), wr=plus(between(REST['wr'], HALF, .34 + .22 * side), fore=12 * b, thumb=30 * b, bil=.8 * side), wl=plus(between(REST['wl'], HALF, .34 - .22 * side), fore=12 * b, thumb=30 * b, bil=-.8 * side))
    def work(t):
        """She holds the pad by its edges, with the thumbs over them. They tap, eyes and head go along the lines, its light falls on her face. Then a surprise: ears up, head back, and closer than before."""
        line = c([(.0, -1), (.36, 1), (.50, 1), (.58, -1), (.88, .8), (.97, -1)], t); on = c([(.0, 1), (.36, 1), (.40, 0), (.58, 0), (.62, 1), (.90, 1), (.95, .2)], t); tap = lambda s: max(0, math.sin(TAU * (7 * t + (.5 if s > 0 else 0)))) * on; oh = c([(.37, 0), (.42, 1), (.51, 1), (.58, -.45), (.80, -.2), (.95, 0)], t); up = max(0, oh)
        g = lambda s: wing(HUG, hum=-83 + 3 * tap(s), fore=42 + 7 * tap(s), phi=58, kap=13.2, thumb=26 - 48 * tap(s), out=.5, l3=.50, l4=.52, l5=.54, d3=-94, d4=-102, d5=-114, scallop=.12)
        return dict(z=-.05 + .10 * sin(t, .1, 2) + .30 * oh, x=.22 * line, roll=2.6 * line, stretch=1 + .015 * oh, hz=.35 + .15 * up, hpitch=15 - 13 * oh, hyaw=11 * line, hroll=4.5 * line - 5 * up, lookx=15 * line, looky=-24 + 4 * up, low=.18 - .1 * up, lid=max(.12 - .1 * up, blink(t, .595, long=.02)), mw=lerp(.9, .75, up), ms=.25 + .1 * up, mo=.65 * up, er=E(4 - 2 * up, 4 - 8 * up, 20 * up + 8 * line, 6 * up), el=E(2 - 2 * up, 6 - 8 * up, 20 * up - 8 * line, -6 * up), wr=g(1), wl=g(-1))
    def pad(t, o): me.pad.pose(me.out(V(0, -5.80, 2.95)), me.turn @ rx(16)); me.shine(me.out(V(0, -6.7, 5.0)), 1 + .16 * sin(t, 0, 3) + .10 * sin(t, .3, 7))
    def eat(t):
        """She holds the berry with both thumbs, sniffs at it, and nibbles fast, as bats do."""
        up = c([(.0, 0), (.10, .25), (.19, .3), (.27, 1), (.80, 1), (.92, 0)], t); sn = sniff(t, (.08, .20)); chew = window(t, .28, .84, .03); n = math.sin(TAU * 9 * t) * chew; a = abs(n); g = plus(HUG, hum=7 * up, fore=4 + 10 * up, thumb=10, out=.35)
        return dict(z=-.05 + .05 * a, roll=1.5 * sin(t, 0, 2) * chew, hz=.2, hpitch=9 - 5 * up - 3 * sn + 2.5 * n, hroll=5 * sin(t, .2), lookx=0, looky=lerp(-24, -20, up), low=.15 + .35 * chew, lid=max(blink(t, .24), .55 * window(t, .55, .78, .05)), nose=sn + .5 * a, mw=lerp(1.2, .85, chew), ms=.36, mo=.95 * window(t, .24, .285, .025) + .40 * max(0, n), er=E(3 + 4 * n, 0, 12 * chew), el=E(1 - 4 * n, 2, 12 * chew), wr=plus(g, fore=2 * n), wl=plus(g, fore=2 * n))
    def eaten(t, o):
        k = 1. if t < .30 else lerp(1., .34, clamp((t - .30) / .48)) if t < .80 else 0. if t < .90 else ease((t - .90) / .08)
        if k > .03: a, b = me.wings[1].tip, me.wings[-1].tip; m = (a + b) / 2; m[1] -= .55; me.berry.pose(m + V(0, 0, .15), ry(14), k * 1.05)
    def nap(t):
        """Rolled up in her wings, one laid over the other like a blanket; only the muzzle looks out of the hood. A deep slow breath lifts it all, in a dream the nose works, one ear flicks and she pulls the blanket closer."""
        br = sin(t, .0); sn = sniff(t, (.56, .74), n=4); tw = c([(.60, 0), (.64, 1), (.69, -.3), (.74, 0)], t); hug = c([(.70, 0), (.78, 1), (.86, .8), (.97, 0)], t)
        def g(s): v = plus(NAP, phi=2.6 - 1.2 * br + .6 * hug, out=.16 * br + (.42 if s > 0 else 0), gap=(5.6 if s > 0 else 4.4) + .25 * br - .5 * hug, bil=.2 * br, fore=1.8 * br + 2 * hug); return plus(v, d3=8, d4=3, d5=0) if s > 0 else plus(v, d3=-1.5, d4=-6, d5=-12)
        return dict(z=-.30 + .24 * br - .12 * hug, fat=1 + .05 * br - .02 * hug, stretch=.985 + .02 * br, roll=4 + 1.6 * br, hroll=9 + 2 * br, hz=-.55 + .12 * br - .1 * hug, hpitch=-2 + 2.5 * br - 5 * sn + 3 * hug, lid=1, low=.4, nose=1.2 * sn, mw=1.05, ms=.44, er=E(24 + 14 * tw, 42, -6, 14 + 20 * tw), el=E(26, 42, -6, -14), wr=g(1), wl=g(-1), curl=.7, esize=.86)

    # ---------------------------------------------------------------- what only she does
    def chirp(t):
        """Breath in, three chirps. The rings go out, come back, and first the ear, then the eyes, then the head turn after them."""
        take = c([(.0, 0), (.09, 1), (.145, 1), (.17, 0)], t); call = max(math.exp(-((t - q) / .014) ** 2) for q in (.175, .215, .255)) if .1 < t < .35 else 0.; on = window(t, .15, .27, .02); out_ = c([(.05, 0), (.14, 1), (.28, 1), (.37, .3), (.46, .3), (.54, 1.25), (.76, 1.25), (.90, 0)], t); hear = c([(.40, 0), (.45, 1), (.76, 1), (.88, 0)], t); hit = max(0, sum(math.exp(-((t - q) / .016) ** 2) for q in (.500, .545, .590))); glad = window(t, .66, .86, .05); listen = window(t, .30, .48, .04)
        return dict(z=.1 - .30 * take + .35 * on, stretch=1 - .02 * take + .02 * on, fat=1 + .05 * take, roll=-5 * out_ + 4 * take, yaw=8 * out_, hyaw=20 * out_, hroll=9 * out_ + 7 * glad, hpitch=8 * take - 13 * on - 3 * hit, lookx=24 * c([(.0, 0), (.06, 0), (.10, 1), (.30, 1), (.38, .4), (.44, 1), (.76, 1), (.84, 0)], t), looky=2, low=.12 + .5 * glad, lid=max(blink(t, .33, .92, long=.02), .45 * call), mw=lerp(1.25, .85, on), ms=lerp(.42, .12, on) + .1 * glad, mo=1.0 * call + .30 * on + .5 * glad, nose=.6 * call,
            er=E(2 + 16 * hear - 12 * take + 9 * hit, -6 * hear, 52 * hear + 14 * listen, 14 * hear + 26 * hit), el=E(-1 + 4 * hear - 12 * take + 7 * hit, 2, -4 - 46 * hear - 10 * listen, 16 * hear + 22 * hit), wr=plus(between(REST['wr'], HALF, .18 * on), phi=-5 * take), wl=plus(REST['wl'], phi=-5 * take), curl=.4)
    def rings(t, o):
        lines, thick = [], []; m = me.onhead((0, -5.4, -3.4)); d = me.ht @ V(.80, -.60, 0); d = unit(d * (1, 0, 1) + V(0, 0, 0)); ear = me.ears[1].sheet.now.reshape(45, 60, 3)[22, 20]
        for i in range(6):
            back = i >= 3; q = (t - ((.395 if back else .170) + .042 * (i % 3))) / .185; a = np.radians(np.linspace(-34, 34, 48)); ok = 0 < q < 1; q = clamp(q)
            if back: far = lerp(21., 1.2, q ** .9); size = lerp(1., .18, q ** .9); mid = ear + d * (far - 9 * size); r = 9. * size; show = min(1, q * 5) * min(1, (1 - q) * 9)
            else: r = 1.4 + 17.5 * q ** .85; mid = m; show = min(1, q * 9) * (1 - ease((q - .55) / .45))
            u = V(-d[2], 0, d[0]); lines.append(mid + r * (np.cos(a)[:, None] * d + np.sin(a)[:, None] * u) + V(0, -2.5, 0) if ok else MID + u * np.linspace(0, .1, 48)[:, None]); thick.append((.05 + .20 * np.cos(np.linspace(-1.5, 1.5, 48)) ** .6) * show if ok else np.full(48, 1e-4))
        me.rings.pose(lines, thick); me.rings.o.hide_render = not any(np.max(x) > .01 for x in thick)
    def stretch(t):
        """Wind-up, then both wings open to the very tips and tremble, with a yawn. Folded again finger by finger."""
        a = lambda *k: c(list(k), t); arm = a((.04, 0), (.08, -.10), (.22, 1), (.62, 1), (.84, 0)); f5 = a((.08, 0), (.25, 1), (.50, 1), (.60, 0)); f4 = a((.10, 0), (.28, 1), (.59, 1), (.69, 0)); f3 = a((.12, 0), (.31, 1.), (.68, 1), (.80, 0)); hold = window(t, .30, .51, .04); j = math.sin(TAU * 14 * t) * hold; j2 = math.sin(TAU * 14 * t + 1.3) * hold; tuck = a((.0, 0), (.06, 1), (.12, 0)); shrug = a((.82, 0), (.87, 1), (.95, 0)); yawn = a((.17, 0), (.30, 1), (.44, 1), (.54, 0)); push = a((.15, 0), (.33, 1), (.50, 1), (.62, 0)); BIG = wing(OPEN, hum=44, fore=15, d3=1, d4=-46, d5=-93, c3=-2.0, l3=1.03, l4=1.03, l5=1.03, phi=6, kap=.5, bil=.9)
        def w(s): v = between(REST['wr' if s > 0 else 'wl'], BIG, arm, f3, f4, f5); return plus(v, hum=-5 * tuck + 5 * push + .5 * j + 12 * shrug, fore=.9 * j2 + 6 * shrug, d3=1.8 * j, d4=1.6 * j2, d5=1.4 * j, bil=.35 * j, phi=6 * tuck - 5 * shrug)
        return dict(z=.1 - .55 * tuck + .75 * push + .05 * j - .3 * shrug, stretch=1 - .035 * tuck + .055 * push, fat=1 + .02 * tuck - .02 * push, roll=1.5 * sin(t, .1) * push, hz=.25 + .35 * push, hpitch=7 * tuck - 14 * yawn + 5 * shrug, hroll=6 * a((.60, 0), (.70, 1), (.86, 0)), lid=max(a((.19, 0), (.28, 1), (.47, 1), (.54, 0)), blink(t, .85, long=.02)), low=.12 + .5 * yawn + .3 * shrug, looky=-2 - 8 * a((.55, 0), (.60, 1), (.76, 1), (.82, 0)), lookx=18 * a((.55, 0), (.59, 1), (.66, 1), (.70, -1), (.77, -1), (.83, 0)), hyaw=11 * a((.57, 0), (.63, 1), (.67, 1), (.73, -1), (.78, -1), (.86, 0)), mw=lerp(1.25, 1.12, yawn), ms=lerp(.42, .10, yawn), mo=1.15 * yawn + .05 * j, er=E(2 + 26 * push, 16 * yawn, 0, 1.5 * j), el=E(-1 + 26 * push, 18 * yawn, -4, 1.5 * j), wr=w(1), wl=w(-1), curl=.3 + .5 * push)
    def shake(t):
        """Wet ears. She squeezes her eyes shut, winds up, shakes from the hips out to the ear tips, and is fluffy afterwards."""
        a = lambda *k: c(list(k), t); up = a((.06, 0), (.18, 1), (.22, 1), (.25, 0)); on = window(t, .22, .56, .035) * (1 - .35 * ease((t - .40) / .16)); w = math.sin(TAU * 11.5 * (t - .22)) * on; hw = math.sin(TAU * 11.5 * (t - .22) - .9) * on; more = math.sin(TAU * 11.5 * (t - .64)) * window(t, .64, .72, .02); puff = a((.44, 0), (.58, 1), (.80, .85), (.98, 0)); drip = a((.0, .15), (.06, 1), (.18, 1), (.25, 0), (.90, 0)); glad = window(t, .76, .92, .04)
        return dict(roll=-9 * up + 11 * w, yaw=12 * w, z=.1 - .5 * up + .15 * on, stretch=1 - .04 * up + .02 * on, fat=1 + .035 * puff, hroll=-7 * up + 14 * hw + 17 * more, hyaw=16 * hw + 14 * more, hpitch=9 * up, lid=max(a((.08, 0), (.14, 1), (.60, 1), (.64, 0)), blink(t, .75, long=.02), .9 * window(t, .635, .72, .015)), low=.12 + .5 * on + .45 * glad, ms=.42 - .5 * (up + on), mw=1.1, mo=.0, puff=puff, windz=.35 * puff,
            er=E(2 + 26 * drip + 30 * up, 18 * drip, 0, 30 * drip + 34 * hw + 30 * more), el=E(-1 + 26 * drip + 30 * up, 18 * drip, -4, -30 * drip + 34 * hw + 30 * more), wr=plus(between(REST['wr'], HALF, .13 * on), hum=6 * hw, d3=6 * hw, d4=6 * hw, d5=5 * hw, bil=1.2 * hw, out=.10 * on), wl=plus(between(REST['wl'], HALF, .13 * on), hum=-6 * hw, d3=-6 * hw, d4=-6 * hw, d5=-5 * hw, bil=-1.2 * hw, out=.10 * on), curl=.6)
    rng = np.random.default_rng(8); N = 40; born = np.r_[np.linspace(.03, .18, 6), .235 + .30 * rng.random(N - 6) ** 1.2]; side_ = np.where(rng.random(N) < .5, 1, -1); hi = rng.random(N); fast = rng.uniform(26, 46, N); lift = rng.uniform(-10, 14, N); big = rng.uniform(.20, .40, N)
    def drops(t, o):
        q = (t - born) * 46 / 17; x0 = side_ * lerp(4.2, 6.4, hi); z0 = np.where(np.arange(N) < 6, 17., lerp(-3, 17, hi)); y0 = np.full(N, -4.2); still = np.arange(N) < 6; vx = np.where(still, 0, side_ * fast); vz = np.where(still, 0, lift); g = 95.   # head down: what falls goes up in this picture
        p = np.stack([np.where(still, side_ * 6.6, x0) + vx * q * np.exp(-q), y0, z0 + vz * q + .5 * g * q ** 2], 1); v = np.stack([vx * (1 - q) * np.exp(-q), 0 * q, vz + g * q], 1); far = (np.abs(p[:, 0]) > 21.5) | (p[:, 2] > 21.4); p[(q <= 0) | (q >= .5) | far] = MID; me.drops.pose(p, np.where((q > 0) & (q < .5) & ~far, big * np.minimum(1, q * 14 + .3), 0), v)
    def peek(t):
        """She hides behind her wings, one eye comes out on one side, looks, hides, comes out on the other side, and has to laugh."""
        a = lambda *k: c(list(k), t); hide = a((.02, 0), (.10, 1), (.84, 1), (.93, 0)); one_ = a((.18, 0), (.245, 1), (.37, 1), (.41, 0)); two = a((.49, 0), (.55, 1), (.76, 1), (.84, .0)); gig = window(t, .62, .80, .03); j = math.sin(TAU * 9 * t) * gig; HID = plus(NAP, fore=1, out=.1)
        # a wing that lets an eye look out: its hand goes down and out to its own side
        SLOT = wing(hum=8, fore=34, d3=-84, d4=-88, d5=-94, c3=-.2, c5=.3, l3=.9, l4=.92, l5=.94, phi=64, kap=9.4, thumb=100, scallop=.08, out=.15)
        def w(s): v = between(REST['wr' if s > 0 else 'wl'], HID, hide); v = between(v, SLOT, one_ if s > 0 else two); mid = 4 * clamp(hide) * (1 - clamp(hide)); return plus(v, d3=-34 * mid, d4=-22 * mid, d5=-8 * mid, l3=-.16 * mid, l4=-.14 * mid, l5=-.12 * mid, out=(.34 if s > 0 else 0) * hide, bil=.25 * j)      # on the way up and down the fingers stay closed
        look = a((.0, 0), (.20, 0), (.24, 1), (.29, 1), (.315, -.5), (.36, -.5), (.40, 0), (.50, 0), (.55, -1), (.60, -1), (.64, .3), (.80, .3), (.88, 0))
        return dict(x=.55 * (one_ - two), roll=6 * (one_ - two) + 1.2 * j, z=.1 - .4 * hide + .12 * abs(j), hz=.25 - .55 * hide, hroll=9 * (one_ - two) + 2 * j, hyaw=10 * (one_ - two), hpitch=4 * hide, lookx=24 * look, looky=1, lid=max(blink(t, .06, long=.02), .0), low=.12 + .55 * gig, mw=1.3, ms=.46, mo=.55 * gig + .1 * abs(j), er=E(2 + 14 * one_, 10 * hide - 8 * one_, 30 * one_, 6 * j), el=E(-1 + 14 * two, 12 * hide - 8 * two, -4 + 30 * two, 6 * j), wr=w(1), wl=w(-1), curl=.5, nose=sniff(t, (.27, .34)))

    # ---------------------------------------------------------------- off the rope
    def beat(t, k=1., n=1, base=OPEN, lag=0.):
        """One stroke: down with the skin full, up with the hand folded in, the fingers after the arm."""
        p = TAU * n * t - lag; co, si = math.cos(p), math.sin(p); fold = max(0, -si) ** 1.5; v = plus(base, hum=34 * k * co - 6, fore=27 * k * math.cos(p - .55), d3=26 * k * math.cos(p - 1.05), d4=22 * k * math.cos(p - 1.15), d5=15 * k * math.cos(p - 1.2), phi=22 * k * si, bil=2.7 * k * math.sin(p - .35))
        return between(v, HALF, .34 * k * fold)
    def air(t):
        """Falling: she brakes with both wings, the skin stands full of air."""
        w = beat(t, 1.); up = math.cos(TAU * t); return dict(z=.8 * math.sin(TAU * t - .3), stretch=1.02 + .02 * up, hpitch=6, pitch=-4, looky=-14, low=0, brow=6, mo=.6 + .15 * up, mw=.95, ms=.1, wr=w, wl=w, er=E(4, 14, 0, 12), el=E(4, 14, 0, -12), windz=.55, curl=.5 + .3 * up, fr=V(.45 * sin(t, .10), -.5 + .5 * sin(t, .1), .45 + .75 * math.cos(TAU * (t - .18))), fl=V(-.45 * sin(t, .30), -.5 - .5 * sin(t, .1), .45 - .75 * math.cos(TAU * (t - .30))))
    def flight(t):
        """Her own flying: strong and glad, body laid forward, ears back."""
        w = beat(t, 1.08); up = math.cos(TAU * t); return dict(z=.95 * math.sin(TAU * t - .3), roll=4, yaw=15, pitch=10, hyaw=10, hpitch=-12, hroll=-2, looky=2, lookx=16, low=.4, mo=.45 + .15 * up, mw=1.3, ms=.46, wr=w, wl=w, er=E(-2, 26, 0, 4), el=E(-2, 26, 0, -4), windz=.3, windx=-.35, curl=.35 + .3 * math.cos(TAU * (t - .3)), fr=V(-1.5 + .95 * math.cos(TAU * (t - .22)), .6, .35 + .5 * math.cos(TAU * (t - .22))), fl=V(-1.3 + .95 * math.cos(TAU * (t - .32)), .6, .75 + .5 * math.cos(TAU * (t - .32))))
    def drag(t):
        """Held by the pointer: she flaps to get free, first one wing harder, then the other."""
        k = .10 * sin(t); w1, w2 = beat(t, .92 + k, 1), beat(t, .92 - k, 1, lag=.35); up = math.cos(TAU * t); return dict(z=.4 * math.sin(TAU * t - .3), roll=5 * sin(t, .1), hroll=-7 * sin(t, .2), looky=16, lookx=8 * sin(t, .1), brow=8, low=0, mo=.5 + .25 * up, mw=1.0, ms=.12, wr=w1, wl=w2, er=E(10, 6, 0, 8), el=E(10, 6, 0, -8), curl=.5 + .4 * sin(t, .2), fr=V(.35 * sin(t), .3 * sin(t, .25), .3 * sin(t)), fl=V(.35 * sin(t), -.3 * sin(t, .25), -.3 * sin(t)))
    def land(t):
        """Down on both feet, deep into the knees, and the coat goes on."""
        k = path([(0, .85), (.12, 1), (.45, .45), (.85, -.05), (1, 0)], t); f3 = path([(0, .8), (.2, 1), (.62, .5), (1, 0)], t); f5 = path([(0, .8), (.14, 1), (.45, .3), (.8, 0)], t); low = path([(0, .35), (.18, 1), (.55, .1), (.78, -.18), (1, 0)], t); w = lambda q: plus(between(q, wing(OPEN, hum=28, fore=16, d3=12), k, f3, (f3 + f5) / 2, f5), bil=-2.4 * path([(0, .7), (.2, 1), (.5, 0)], t), hum=9 * path([(0, 0), (.2, 0), (.36, 1), (.6, 0)], t))
        return dict(z=-1.7 * low, stretch=1 - .10 * low, fat=1 + .04 * low, hz=-.35 * low, hpitch=9 * low, looky=-6 * low, low=.12 + .3 * low, lid=.0 + .5 * path([(0, 0), (.16, 1), (.4, 0)], t), mo=.25 * low, er=E(2 + 16 * low, 10 * low, 0, -26 * low), el=E(-1 + 16 * low, 10 * low, -4, 26 * low), wr=w(STAND['wr']), wl=w(STAND['wl']))
    def idle(t):
        """On her feet, in her coat. Weight from one foot to the other, ears on everything, a little hop of the shoulders."""
        a = lambda *k: c(list(k), t); br = sin(t, 0, 2); w = sin(t, .02); r = a((.0, 0), (.05, 0), (.09, 1), (.38, 1), (.45, 0), (.54, 0), (.59, -.7), (.80, -.7), (.88, 0)); l = a((.0, 0), (.13, 0), (.17, -.7), (.36, -.7), (.42, 0), (.50, 0), (.54, 1), (.82, 1), (.90, 0)); eye = a((.0, 0), (.09, 0), (.115, 1), (.38, 1), (.41, 0), (.53, 0), (.555, -1), (.80, -1), (.84, 0)); head = a((.0, 0), (.13, 0), (.21, 1), (.37, 1), (.46, 0), (.57, 0), (.65, -1), (.79, -1), (.90, 0)); sn = sniff(t, (.26, .35), n=4)
        return dict(x=.42 * w, roll=2.8 * w, z=.05 * br, fat=1 + .032 * br, stretch=1 + .014 * br, hyaw=18 * head, hroll=6 * head - 2 * w, hpitch=-3.5 * sn, lookx=22 * eye, looky=2, nose=sn, lid=blink(t, .17, .49, .87, long=.016), er=E(2 + 13 * r, 0, 44 * r, 10 * r), el=E(-1 + 13 * l, 2, -4 + 44 * l, -10 * l), wr=plus(STAND['wr'], phi=1.4 * br, out=.05 * br), wl=plus(STAND['wl'], phi=1.4 * br, out=.05 * br))
    def walk(t):
        """Two light steps a round, wings half open for balance: a small hop from foot to foot. The foot on the floor goes back exactly as fast as the ground."""
        G = 23.92; D_ = .27; L_ = G * D_; w = sin(t, -.13); hop = abs(math.sin(TAU * (t - .135))); up = math.cos(TAU * 2 * (t - .06))
        def foot(u):
            u %= 1
            if u < D_: return V(L_ * (.5 - u / D_), 0, 0)
            q = (u - D_) / (1 - D_); return V(L_ * (ease(q) - .5), 0, 2.0 * math.sin(math.pi * q) ** .8)
        fr, fl = foot(t), foot(t + .5); arm = lambda s: plus(HALF, l3=-.18, l4=-.20, l5=-.22, phi=-8 if s > 0 else -24, kap=-2.2, hum=6 + 15 * up + 5 * s * w, fore=-10 + 14 * math.cos(TAU * 2 * (t - .10)), d3=14 + 14 * math.cos(TAU * 2 * (t - .15)), d4=6 + 11 * math.cos(TAU * 2 * (t - .15)), d5=8 * math.cos(TAU * 2 * (t - .15)), bil=1.4 * math.sin(TAU * 2 * (t - .10)))
        return dict(feet=.3, fr=fr - V(.55, 0, 0), fl=fl + V(.55, 0, 0), x=.9, z=-.55 + 1.35 * hop, roll=8 + 4 * w, yaw=34, pitch=4, stretch=.975 + .045 * hop, hyaw=8, hroll=-6 - 5 * w, hpitch=-3, lookx=14, looky=0, low=.35, mo=.4 + .15 * hop, mw=1.25, ms=.45, wr=arm(1), wl=arm(-1), er=E(2, 12, 0, -4), el=E(2, 12, 0, -10), windx=-.4)
    def jump(t):
        p = TAU * 2 * t; up = .5 - .5 * math.cos(p); q = math.sin(p); fan = wing(OPEN, hum=40, fore=34, d3=16, d4=-30, d5=-78); w = plus(fan, hum=26 * math.cos(p - 2.4), fore=24 * math.cos(p - 2.9), d3=25 * math.cos(p - 3.4), d4=20 * math.cos(p - 3.4), d5=12 * math.cos(p - 3.4), bil=1.8 * math.sin(p - 2.4))
        lift = 2.4 * max(0, up - .3) / .7; return dict(z=-1.1 + 3.4 * up, stretch=.94 + .10 * up, roll=4 * sin(t), hpitch=-8 * up, looky=8, low=.6, mo=.5 + .4 * up, mw=1.4, ms=.5, fr=V(0, 0, lift), fl=V(0, 0, lift), er=E(6 + 14 * (1 - up), 0, 6), el=E(6 + 14 * (1 - up), 0, 2), wr=w, wl=w)
    def still(t, **o): br = sin(t); return {**dict(z=.05 * br, fat=1 + .02 * br, stretch=1 + .01 * br, wl=plus(STAND['wl'], phi=1.5 * br, out=.05 * br)), **o}
    ARM = lambda f, **k: wing(**{**dict(hum=f * .8 - 8, fore=f, d3=-60, d4=-82, d5=-104, l3=.50, l4=.50, l5=.54, phi=26, kap=1.2, thumb=f + 6, scallop=.2, bil=.4), **k})
    def offer(t): return still(t, roll=3, yaw=10, hyaw=10, hroll=8, lookx=20, looky=-3 + 3 * sin(t, .1), low=.42, lid=blink(t, .6, long=.05), mo=.35, ms=.46, er=E(8, 0, 26, 4 * sin(t, .15)), el=E(2, 2, -14, 4 * sin(t, .15)), wr=ARM(-2, phi=34, bil=.4 + .5 * sin(t, .2)))
    def reach(t): w = sin(t); return still(t, z=.55 + .12 * w, stretch=1.045, roll=-6, yaw=8, hroll=12, hyaw=8, hpitch=-12, lookx=18, looky=24, mo=.45, er=E(4, 10, 20, 4 * w), el=E(4, 10, -10, 4 * w), fr=V(0, 0, 0), wr=ARM(56 + 2 * w, hum=18, d3=-40, phi=14, kap=.4, thumb=74 + 5 * w, bil=.4 + .6 * w), wl=plus(between(STAND['wl'], HALF, .30), hum=5 * w))
    def punch(t): w = sin(t); return still(t, x=.9 + .2 * w, roll=8 + w, yaw=30, hyaw=8, hroll=-6, lookx=16, low=.5, lid=.16, brow=-14, ms=.05, mo=.35 + .1 * w, er=E(-4, 22, 0, -6), el=E(-4, 22, 0, -6), wr=ARM(6 + 1.5 * w, phi=12, thumb=8, bil=.5 + .4 * w), wl=plus(between(STAND['wl'], HALF, .32), hum=6 + 4 * w, bil=.6 * w))
    def wind(t): w = sin(t); j = sin(t, .1, 3); a_ = plus(OPEN, hum=20 + 3 * w, fore=26, d3=16 + 4 * j, d4=10 + 3 * j, d5=6, bil=-1.6 + .4 * j); return still(t, x=-.5, z=.2, roll=-6, pitch=-6, hpitch=-6, looky=-4, lookx=10, low=0, brow=13, mw=.8, ms=-.05, mo=.7 + .1 * j, er=E(16, 6, 0, 6 * j), el=E(16, 6, 0, 6 * j), wr=a_, wl=a_)
    def crouch(t): br = sin(t); return still(t, z=-1.35 + .07 * br, stretch=.91 + .01 * br, fat=1.03, hz=-.4, hpitch=4, lookx=14 * sin(t, .05), looky=12, lid=blink(t, .5, long=.05), er=E(18, 8, 0), el=E(18, 8, 0), wr=plus(STAND['wr'], phi=1.5 * br, hum=8, out=.1))
    def sneak(t):
        u = lambda q: max(0, sin(t, q)); return still(t, z=.25 + .1 * sin(t, .1, 2), stretch=1.03, roll=4 + 3 * sin(t, .1), yaw=26, hyaw=10, hroll=-5, lookx=22, looky=-2, low=.45, lid=.2, mw=.9, ms=.5, er=E(4, 0, 30), el=E(0, 0, -24), fr=V(.3 * u(.0), 0, 1.3 * u(.0)), fl=V(.3 * u(.5), 0, 1.3 * u(.5)), wr=plus(SHY, out=.35, fore=-6, l3=-.18, l4=-.2, l5=-.2), wl=plus(SHY, fore=-6, l3=-.18, l4=-.2, l5=-.2))
    return {'hang': (hang, REST, None), 'sway': (sway, REST, None), 'climb': (climb, REST, None), 'aim': (aim, REST, None), 'greeting': (greeting, REST, None), 'cheer': (cheer, REST, None), 'worried': (worried, REST, None), 'music': (music, REST, lambda t, o: me.phones.pose(me.headl)), 'work': (work, REST, pad), 'eat': (eat, REST, eaten), 'nap': (nap, REST, None),
        'act-chirp': (chirp, REST, rings), 'act-stretch': (stretch, REST, None), 'act-shake': (shake, REST, drops), 'act-peek': (peek, REST, None),
        'air': (air, AIR, None), 'flight': (flight, AIR, None), 'drag': (drag, AIR, None), 'land': (land, STAND, None), 'idle': (idle, STAND, None), 'walk': (walk, STAND, None), 'pose-cheer': (jump, STAND, None), 'pose-offer': (offer, STAND, None), 'pose-reach': (reach, STAND, None), 'pose-punch': (punch, STAND, None), 'pose-wind': (wind, STAND, None), 'pose-crouch': (crouch, STAND, None), 'pose-sneak': (sneak, STAND, None)}
