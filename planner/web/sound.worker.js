/* The kitchen: pure maths that turns the name of a sound into samples. Nothing here is a recording.
   It runs beside the page as a worker, so the picture never stutters. Where a window does not allow workers,
   sound.js imports this same file and cooks on the page, one sound at a time. */
(function (root) {
'use strict';
const TAU = Math.PI * 2;

function rng(seed) {                         // mulberry32: the same seed, the same sound
  let a = seed >>> 0;
  return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
const gauss = r => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(TAU * r());
const between = (r, a, b) => a + (b - a) * r();
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const wave = m => 440 * Math.pow(2, (m - 69) / 12);
const db = x => Math.pow(10, x / 20);
const stereo = n => [new Float32Array(n), new Float32Array(n)];
const noise = (n, r) => { const a = new Float32Array(n); for (let i = 0; i < n; i++) a[i] = r() * 2 - 1; return a; };

function ifft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
  }
  const half = n >> 1, cos = new Float64Array(half), sin = new Float64Array(half);
  for (let i = 0; i < half; i++) { cos[i] = Math.cos(TAU * i / n); sin[i] = Math.sin(TAU * i / n); }
  for (let len = 2; len <= n; len <<= 1) {
    const h = len >> 1, step = n / len;
    for (let i = 0; i < n; i += len)
      for (let j = 0, k = 0; j < h; j++, k += step) {
        const a = i + j, b = a + h, x = re[b] * cos[k] - im[b] * sin[k], y = re[b] * sin[k] + im[b] * cos[k];
        re[b] = re[a] - x; im[b] = im[a] - y; re[a] += x; im[a] += y;
      }
  }
}

function level(ch, target) {                 // Bring a pair of channels to one loudness.
  let e = 0;
  for (const c of ch) for (let i = 0; i < c.length; i++) e += c[i] * c[i];
  const g = target / Math.sqrt(e / (ch.length * ch[0].length) + 1e-20);
  for (const c of ch) for (let i = 0; i < c.length; i++) c[i] *= g;
  return ch;
}

/* Draw a spectrum, give every line a random phase, turn it into sound once. The result is noise of exactly that colour
   which loops with no seam. Low notes are the same in both ears, high ones differ, as in a real place. */
function paint(n, rate, shape, r, centre = 260) {
  const re = new Float64Array(n), im = new Float64Array(n), half = n >> 1;
  for (let k = 1; k < half; k++) {
    const f = k * rate / n, a = typeof shape === 'function' ? shape(f) : shape[k];
    if (!a) continue;
    const p = TAU * r(), q = TAU * r(), same = 1 / (1 + (f / centre) * (f / centre)), other = Math.sqrt(1 - same * same);
    const ax = a * Math.cos(p), ay = a * Math.sin(p), bx = same * ax + other * a * Math.cos(q), by = same * ay + other * a * Math.sin(q);
    re[k] = ax - by; im[k] = ay + bx; re[n - k] = ax + by; im[n - k] = -ay + bx;
  }
  ifft(re, im);
  return [Float32Array.from(re), Float32Array.from(im)];
}

/* Adds one ringing, fading tone. Wraps round the end when the buffer is a loop. attack: seconds until it is there. */
function ring(ch, at, rate, f, amp, decay, pan, phase, loop, attack) {
  const [A, B] = ch, n = A.length, count = Math.min(loop ? n : n - at, Math.ceil(7.5 / decay * rate));
  const two = B && B !== A, gl = two ? Math.cos((pan + 1) * Math.PI / 4) * Math.SQRT2 : 1, gr = two ? Math.sin((pan + 1) * Math.PI / 4) * Math.SQRT2 : 0;
  const k = Math.exp(-decay / rate), w = TAU * f / rate, c = k * Math.cos(w), s = k * Math.sin(w), ramp = Math.max(1, (attack || 0) * rate);
  let x = amp * Math.cos(phase || 0), y = amp * Math.sin(phase || 0);
  for (let i = 0, j = at; i < count; i++, j++) {
    if (j >= n) j -= n;
    const v = i < ramp ? y * (.5 - .5 * Math.cos(Math.PI * i / ramp)) : y;
    A[j] += v * gl; if (two) B[j] += v * gr;
    const t = x * c - y * s; y = x * s + y * c; x = t;
  }
}

/* One air bubble in water: its pitch is 3 divided by its radius in metres, and it slides up as it fades. */
function bubble(ch, at, rate, f, amp, pan, loop) {
  const [A, B] = ch, n = A.length, d = Math.PI * f * (.014 + 1.1e-5 * f), rise = .1 * d;
  const count = Math.min(loop ? n : n - at, Math.ceil(6.5 / d * rate)), ramp = rate * .0004;
  const gl = Math.cos((pan + 1) * Math.PI / 4) * Math.SQRT2, gr = Math.sin((pan + 1) * Math.PI / 4) * Math.SQRT2;
  for (let i = 0, j = at; i < count; i++, j++) {
    if (j >= n) j -= n;
    const t = i / rate, v = amp * Math.sin(TAU * f * t * (1 + rise * t)) * Math.exp(-d * t) * Math.min(1, i / ramp);
    A[j] += v * gl; if (B) B[j] += v * gr;
  }
}
const radius = (r, a, b, p) => {             // Small bubbles are far more common than big ones: a power law.
  const u = r(), q = 1 - p;
  return Math.pow(Math.pow(a, q) + u * (Math.pow(b, q) - Math.pow(a, q)), 1 / q);
};

/* A small echo baked into a short sound, so that outdoor drops, pops and crickets need no echo while playing. */
function place(v, r, secs, amount, dark) {
  const { rate, ch } = v, n = ch[0].length, add = rate * secs | 0, taps = 70, out = stereo(n + add);
  for (let c = 0; c < 2; c++) {
    const from = ch[c] || ch[0], soft = new Float32Array(n); let low = 0; for (let i = 0; i < n; i++) { low += dark * (from[i] - low); soft[i] = low; }
    for (let t = 0; t < taps; t++) { const at = (.012 + .97 * secs * Math.pow(r(), 1.6)) * rate | 0, g = amount * (r() < .5 ? -1 : 1) * Math.exp(-5 * at / add) / Math.sqrt(taps) * 3; for (let i = 0; i < n && at + i < n + add; i++) out[c][at + i] += soft[i] * g; }
    for (let i = 0; i < n; i++) out[c][i] += from[i];
  }
  return { rate, ch: out };
}
/* One dry crack of wood. */
function snap(ch, at, rate, r, amp, tone, pan, loop) {
  pan = clamp(pan, -1, 1);
  for (let i = 0; i < 3; i++) ring(ch, at, rate, between(r, 700, 3600) * tone, amp * between(r, .3, .8), between(r, 380, 1300), pan, TAU * r(), loop, .00016);
  if (amp > .3) ring(ch, at, rate, between(r, 220, 560) * tone, amp * .6, between(r, 85, 170), pan, 0, loop, .0009);
}

/* The wooden body of the piano. Every note is heard through the same board, so all keys belong to one instrument:
   a fixed, uneven curve in decibels, with the board's own bottom at about 70 Hz. */
const BOARD = (() => { const r = rng(1887), a = []; for (let i = 0; i < 64; i++) a.push(2.8 * gauss(r)); return a; })();
function board(f) {
  const x = Math.max(0, Math.log2(f / 40) * 6), i = Math.floor(x), u = x - i, s = u * u * (3 - 2 * u), a = BOARD[i % 64], b = BOARD[(i + 1) % 64];
  return (a + (b - a) * s) * clamp(1.15 - Math.log2(f / 40) / 9, .4, 1) - 10 * Math.log10(1 + Math.pow(72 / f, 4));
}

const cook = {
  /* A felt piano note. What was measured on struck strings and is kept here:
     the lowest tone is the strongest and each one above it is weaker, more so through felt;
     low tones need a few swings until they are there, high ones are there at once;
     every tone first fades quickly and then slowly, high ones much sooner than low ones;
     two or three strings are never quite in tune, and that is the slow glow behind the note. */
  piano(m) {
    const rate = 24000, r = rng(900 + m), f0 = wave(m) * Math.pow(2, ((m - 62) * .16 + .9 * gauss(r)) / 1200), secs = m < 48 ? 9.5 : m < 64 ? 8 : m < 76 ? 6 : 4.2, n = Math.round(secs * rate), ch = stereo(n);
    const stiff = Math.exp(.0926 * m - 13.64) + Math.exp(-.0847 * m - 5.82), felt = 345 * Math.pow(f0 / 262, .52), strings = m < 40 ? 2 : 3;
    const list = []; let top = -1e9;
    for (let k = 1; k < 48; k++) {
      const f = k * f0 * Math.sqrt((1 + stiff * k * k) / (1 + stiff)); if (f > 6800) break;
      const hammer = k < 4 ? 0 : 20 * Math.log10(Math.min(1, 1.25 * Math.abs(Math.sin(Math.PI * k / 8.3)) + .14));   // It strikes at an eighth of the string and leaves out the tone that rests there.
      const loud = -10 * Math.log10(1 + Math.pow(f / felt, 3.9)) + hammer + board(f) * (k > 1 ? 1 : .5) + (k > 1 ? 1.7 * gauss(r) : 0); top = Math.max(top, loud); list.push({ k, f, loud });
    }
    for (const { k, f, loud } of list) {
      if (loud < top - 74) continue;
      const a = db(loud - top), fall = (4.1 * Math.pow(f0 / 131, .6) + 18 * Math.pow(f / 1000, 1.15)) * Math.exp((k > 2 ? .3 : .1) * gauss(r)) / 8.686;   // Decibels a second, as nature counts them.
      const rise = clamp(.006 + 3.2 / f, .007, .055) * between(r, .85, 1.2), wide = Math.min(1, f / 420), after = db(-11.5 + (k > 2 ? 3 : 1) * gauss(r)), out = f * between(r, .00016, .00048);
      const modes = [[1, 1, 0], [after, .3, out], [strings > 2 ? after * between(r, .4, .9) : 0, .22, -out * between(r, .5, 1.1)]];
      const p0 = (k % 2 ? 0 : Math.PI) + .5 * gauss(r);
      for (const [amp, slow, off] of modes) {
        if (!amp) continue; const p = off ? p0 + (k > 2 ? Math.PI : 1) * between(r, -1, 1) : p0, tilt = wide * .17 * gauss(r), turn = wide * .5 * gauss(r);
        ring([ch[0], ch[0]], 0, rate, f + off, a * amp * (1 + tilt), fall * slow, 0, p, false, off ? rise * 1.6 : rise);
        ring([ch[1], ch[1]], 0, rate, f + off, a * amp * (1 - tilt), fall * slow, 0, p + turn, false, off ? rise * 1.6 : rise);
      }
    }
    let e = 0; const span = Math.round(rate * .45);
    for (const c of ch) for (let i = 0; i < span; i++) e += c[i] * c[i];
    const pan = clamp((m - 62) / 62, -.4, .4), from = Math.round(n * .55), even = .13 / Math.sqrt(e / span / 2) * db(.7 * gauss(r));
    for (const [j, c] of ch.entries()) for (let i = 0, g = even * Math.sqrt(1 + (j ? pan : -pan)); i < n; i++) c[i] *= g * (i < from ? 1 : .5 + .5 * Math.cos(Math.PI * (i - from) / (n - from)));
    return { rate, ch };
  },
  /* What is heard beside the string when a key goes down: the bed of the key, the board as a dull thump, and felt meeting wire. */
  knock(v) {
    const rate = 24000, r = rng(40 + v), n = rate * .34 | 0, ch = stereo(n);
    for (let i = 0; i < 18; i++) { const f = 74 * Math.pow(7.4, Math.pow(r(), .85)); ring(ch, 0, rate, f, between(r, .3, 1) * 80 / (f + 50), between(r, 17, 50), between(r, -.4, .4), TAU * r(), false, between(r, .004, .009)); }
    level(ch, .06); const x = paint(8192, rate, f => f < 220 ? 0 : Math.pow(f, -.8) / (1 + Math.pow(f / 1500, 3)), r); level(x, .1);
    for (let c = 0; c < 2; c++) for (let i = 0; i < n && i < 8192; i++) { const t = i / rate; ch[c][i] += x[c][i] * .62 * (1 - Math.exp(-t / .003)) * Math.exp(-t / .017); }
    return { rate, ch: level(ch, .06) };
  },
  /* The key comes up and the damper lies down: a breath of felt and a small dull tap. */
  lift(v) {
    const rate = 24000, r = rng(1300 + v), n = 8192, ch = paint(n, rate, f => f < 140 ? 0 : Math.pow(f, -.9) / (1 + Math.pow(f / 1100, 3)), r); level(ch, .1);
    for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) { const t = i / rate; ch[c][i] *= (1 - Math.exp(-t / .02)) * Math.exp(-t / .05) * Math.min(1, (n - 1 - i) / 900); }
    const at = rate * .035 | 0; for (let i = 0; i < 7; i++) ring(ch, at, rate, between(r, 90, 380), .05 * between(r, .3, 1), between(r, 40, 80), between(r, -.3, .3), TAU * r(), false, .004);
    return { rate, ch: level(ch, .04) };
  },
  /* Pad: the PADsynth idea of Paul Nasca (public domain). Each harmonic is a hill, not a line, so one note is many strings, bowed very softly. */
  pad(m) {
    const rate = 24000, n = 131072, r = rng(70 + m), f0 = wave(m), amp = new Float64Array(n / 2);
    for (let k = 1; k < 20; k++) {
      const f = k * f0; if (f > 4200) break;
      const width = f * .0085 + .22, a = Math.pow(k, -1.9) * (k % 2 ? 1 : .75) / Math.sqrt(width);
      for (let j = Math.max(1, (f - 3.5 * width) * n / rate | 0), to = (f + 3.5 * width) * n / rate; j < to; j++) { const z = (j * rate / n - f) / width; amp[j] += a * Math.exp(-z * z); }
    }
    return { rate, ch: level(paint(n, rate, amp, r, 90), .1), loop: true };
  },
  /* Even fall of 3 dB for every octave, the colour most natural noise starts from. */
  pink() { const rate = 32000, n = 524288; return { rate, ch: level(paint(n, rate, f => f < 18 ? 0 : 1 / Math.sqrt(f) / (1 + Math.pow(f / 13500, 8)), rng(5)), .1), loop: true }; },
  /* Rain close by. Two in three drops only tap; the third traps a bubble and rings. No drop is loud enough to be known again when the loop returns. */
  drops() {
    const rate = 32000, n = 524288, r = rng(17), ch = stereo(n), secs = n / rate;
    for (let i = 0; i < 128 * secs; i++) {
      const at = r() * n | 0, pan = between(r, -.95, .95), far = Math.exp(clamp(.55 * gauss(r), -1.4, .75));
      if (r() < .64) {
        const f = between(r, 1200, 4600), a = .34 * far;
        ring(ch, at, rate, f, a, between(r, 330, 900), pan, TAU * r(), true, .0004);
        ring(ch, at, rate, f * between(r, .42, .7), a * .8, between(r, 260, 620), pan, TAU * r(), true, .0005);
      } else bubble(ch, at, rate, 3 / radius(r, .0009, .0046, 2.8), .3 * far, pan, true);
    }
    return { rate, ch: level(ch, .06), loop: true };
  },
  /* A single fat drop: a tap, one deep bubble and a small one after it. */
  plip(v) {
    const rate = 32000, r = rng(300 + v), n = rate * .34 | 0, ch = stereo(n), f = between(r, 420, 1080);
    ring(ch, 0, rate, f * 3.1, .1, 500, 0, 0, false, .0005);
    bubble(ch, rate * between(r, .012, .03) | 0, rate, f, .8, between(r, -.15, .15), false);
    if (r() < .7) bubble(ch, rate * between(r, .05, .1) | 0, rate, f * between(r, 1.4, 2.1), .3, between(r, -.3, .3), false);
    return place({ rate, ch: level(ch, .05) }, r, .7, .5, .3);
  },
  /* Water against a stone at the shore: a small swell of low water with bubbles in it. */
  lap(v) {
    const rate = 24000, r = rng(1700 + v), secs = between(r, 1.3, 2.1), n = rate * secs | 0, ch = stereo(n), x = paint(65536, rate, f => f < 90 ? 0 : Math.pow(f, -.7) / (1 + Math.pow(f / 900, 3)), r); level(x, .1);
    const peak = between(r, .3, .5); for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) { const u = i / n, e = u < peak ? Math.pow(Math.sin(Math.PI / 2 * u / peak), 2) : Math.pow(Math.cos(Math.PI / 2 * (u - peak) / (1 - peak)), 2.4); ch[c][i] = x[c][i] * e * .5; }
    for (let i = 0; i < 26; i++) { const u = clamp(peak + .2 * gauss(r), .05, .92); bubble(ch, u * n | 0, rate, 3 / radius(r, .0028, .0085, 1.8), .055 * Math.exp(.5 * gauss(r)), between(r, -.5, .5), false); }
    return { rate, ch: level(ch, .04) };
  },
  /* Flames: low noise that laps, with a breath of hiss that only comes with the strongest laps. */
  flame() {
    const rate = 32000, n = 524288, r = rng(23), ch = paint(n, rate, f => f < 34 ? 0 : Math.pow(f, -.62) / (1 + Math.pow(f / 480, 2.2)), r);
    const hiss = paint(n, rate, f => f < 600 ? 0 : Math.pow(f, -.45) / (1 + Math.pow(f / 5200, 4)), r), lap = paint(n, rate, f => f > 9 ? 0 : f < .25 ? .5 : 1 / (1 + Math.pow(f / 3.2, 2)), r, 9);
    level(ch, .1); level(hiss, .1); level(lap, .4);
    for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) { const w = .72 * Math.exp(clamp(lap[c][i], -1.1, .95)); ch[c][i] = ch[c][i] * w + hiss[c][i] * .075 * w * w * w; }   // It leans and gathers itself, and never goes out.
    return { rate, ch: level(ch, .08), loop: true };
  },
  /* One handful of crackle, many tiny, few loud. Handfuls are thrown one by one while the fire burns, so no pattern ever returns. */
  crackle(v) {
    const rate = 32000, r = rng(3100 + v), secs = between(r, .5, 1.5), n = rate * secs | 0, ch = stereo(n), pan = between(r, -.3, .3), tone = between(r, .75, 1.25); let at = 0;
    for (let i = 0, count = 2 + Math.pow(r(), 1.6) * 16 | 0; i < count; i++) { snap(ch, at | 0, rate, r, Math.min(.3, .07 * Math.pow(1 - r(), -.62)), tone, pan + .2 * gauss(r), false); at += rate * -Math.log(1 - r()) * between(r, .015, .13); if (at > n - 900) break; }
    return { rate, ch };                       // Not brought to one loudness: small handfuls are small.
  },
  pop(v) {
    const rate = 32000, r = rng(500 + v), n = rate * .4 | 0, ch = stereo(n);
    snap(ch, 0, rate, r, 1, between(r, .5, .8), 0, false);
    for (let i = 0, t = 0; i < 2 + r() * 5; i++) { t += between(r, .012, .07); if (t < .33) snap(ch, t * rate | 0, rate, r, between(r, .08, .35), between(r, .9, 1.5), between(r, -.3, .3), false); }
    return place({ rate, ch: level(ch, .05) }, r, .5, .4, .2);
  },
  /* One chirp of a snowy tree cricket: eight pulses near 3 kHz, as two, three and three. */
  chirp(v) {
    const rate = 32000, r = rng(610 + v), f = 2780 * (1 + .035 * (v - 1)), n = rate * .3 | 0, c = new Float32Array(n);
    let t = .004;
    for (const [last, gap] of [[0, 0], [1, 1], [0, 0], [0, 0], [1, 1], [0, 0], [0, 0], [1, 0]]) {
      const d = last ? .019 : .0125, at = t * rate | 0, m = d * rate | 0;
      for (let i = 0; i < m && at + i < n; i++) { const x = i / m; c[at + i] += Math.sin(TAU * f * (i / rate) * (1 - .012 * x)) * Math.pow(Math.sin(Math.PI * Math.pow(x, .7)), 1.4) * (.9 + .1 * r()); }
      t += d + .0075 + gap * .011;
    }
    return place({ rate, ch: level([c], .1) }, r, .5, .55, .5);
  },
  /* The meadow on the other side: thirty crickets too far away to tell apart, each with its own pace, so together they only shimmer. */
  meadow() {
    const rate = 24000, n = 393216, r = rng(660), ch = stereo(n), secs = n / rate;
    for (let who = 0; who < 30; who++) {
      const f = 2500 * Math.exp(.09 * gauss(r)), times = Math.round(secs / between(r, .6, .82)), pan = between(r, -.95, .95), far = Math.exp(.5 * gauss(r)), gl = far * Math.cos((pan + 1) * Math.PI / 4), gr = far * Math.sin((pan + 1) * Math.PI / 4), shift = r() * n;
      for (let i = 0; i < times; i++) {
        const at = shift + (i + .06 * gauss(r)) * n / times, len = .13 * rate, e0 = between(r, .7, 1);
        for (let j = 0; j < len; j++) { const u = j / len, e = e0 * Math.sin(Math.PI * u) * (.62 + .38 * Math.sin(TAU * 46 * j / rate)), x = Math.sin(TAU * f * j / rate) * e, p = ((at + j | 0) % n + n) % n; ch[0][p] += x * gl; ch[1][p] += x * gr; }
      }
    }
    return { rate, ch: level(ch, .1), loop: true };
  },
  /* A small wooden room: a few early echoes, then a tail that grows darker as it fades. Must be made at the player's own rate. */
  room(rate, lite) {
    const long = lite ? 1.6 : 2.6, secs = long * 1.2, n = rate * secs | 0, r = rng(3), ch = stereo(n);
    for (let c = 0; c < 2; c++) {
      let low = 0, base = 0;
      for (let i = 0; i < n; i++) {
        const t = i / rate, cut = 700 + 5600 * Math.exp(-t / .34), k = 1 - Math.exp(-TAU * cut / rate);
        low += k * ((r() * 2 - 1) - low); base += (1 - Math.exp(-TAU * 150 / rate)) * (low - base);
        const u = t - .014, env = u < 0 ? 0 : Math.min(1, u / .05) * Math.exp(-6.91 * t / long);
        ch[c][i] = (low - base) * env / Math.sqrt(k);
      }
    }
    for (let i = 0; i < 22; i++) { const at = rate * between(r, .006, .064) | 0, g = .5 * (r() < .5 ? -1 : 1) * Math.exp(-at / rate / .045), pan = between(r, -.9, .9), wide = 9 + (r() * 10 | 0); for (let j = 0; j < wide; j++) { const w = Math.sin(Math.PI * (j + 1) / (wide + 1)) * 3.2 / wide; ch[0][at + j] += g * w * (1 - pan); ch[1][at + j] += g * w * (1 + pan); } }
    /* With the pedal down every free string answers a note faintly: a second echo made only of the piano's own pitches.
       It is laid into the same room, so it costs nothing to play. */
    level(ch, .02); const strings = stereo(n);
    for (let m = 36; m < 84; m++) for (const k of [1, 2]) { const f = wave(m) * k; ring(strings, 0, rate, f * (1 + .0004 * gauss(r)), Math.pow(f, -.6) / k, 2.4 + f / 600, between(r, -.8, .8), TAU * r(), false, .03); }
    level(strings, .0085); const end = rate * .4 | 0;
    for (let c = 0; c < 2; c++) for (let i = 0; i < n; i++) ch[c][i] = (ch[c][i] + strings[c][i]) * Math.min(1, (n - 1 - i) / end);
    if (lite) for (let i = 0; i < n; i++) ch[0][i] = (ch[0][i] + ch[1][i]) * .7;
    return { rate, ch: lite ? [ch[0]] : ch };
  }
};
const make = (name, rate, lite) => { const [k, a] = name.split(':'); return cook[k](k === 'room' ? rate : +a, lite); };

root.DriftKitchen = { cook, make, rng, gauss, between, wave };
if (typeof WorkerGlobalScope !== 'undefined' && root instanceof WorkerGlobalScope) root.onmessage = e => { const [i, name, rate, lite] = e.data, v = make(name, rate, lite); root.postMessage([i, v], v.ch.map(c => c.buffer)); };
})(typeof globalThis !== 'undefined' ? globalThis : self);
