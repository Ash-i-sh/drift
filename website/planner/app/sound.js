/* Sound for the Drift planner. No recordings and no network: a felt piano, rain, wind, waves, fire, a night and
   bowls, all worked out here.
     sound.worker.js   the kitchen: turns the name of a sound into samples, beside the page
     Kit               asks the kitchen for a sound the first time it is needed and keeps it
     Composer          writes the music, bar by bar. Pure: the same seed always gives the same pieces
     Engine            plays it all through the Web Audio API and keeps the level safe
     Player            the one door for the page: asleep until asked, and asleep again soon after it falls silent
     Manners           decides when to be quiet: other music and calls always come first */
import {gust} from './gust.js';
const TAU = Math.PI * 2;
export function rng(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const gauss = r => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(TAU * r()), between = (r, a, b) => a + (b - a) * r(), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), wave = m => 440 * Math.pow(2, (m - 69) / 12), db = x => Math.pow(10, x / 20), mod = (a, n) => (a % n + n) % n;

/* ---------------------------------------------------------------------- Kit */
export class Kit {
  constructor(rate, { lite = false, worker = globalThis.demoKitchen || new URL('sound.worker.js', import.meta.url).href } = {}) { this.rate = rate; this.lite = lite; this.url = worker; this.have = new Map(); this.wait = new Map(); this.bytes = 0; }
  need(names) { return Promise.all(names.map(n => this.one(n))); }
  one(name) {
    if (this.have.has(name)) return Promise.resolve(this.have.get(name));
    if (!this.wait.has(name)) this.wait.set(name, this.ask(name).then(v => {
      const b = new AudioBuffer({ numberOfChannels: v.ch.length, length: v.ch[0].length, sampleRate: v.rate });
      v.ch.forEach((c, i) => b.copyToChannel(c, i)); this.bytes += v.ch.length * v.ch[0].length * 4; this.have.set(name, b); this.wait.delete(name); return b;
    }));
    return this.wait.get(name);
  }
  get(name) { return this.have.get(name); }
  hands() {                                  // Up to three workers. When they are not allowed here, null.
    if (this.workers !== undefined) return this.workers; this.jobs = new Map(); this.count = 0;
    try { this.workers = Array.from({ length: this.lite ? 1 : clamp((navigator.hardwareConcurrency || 2) >> 1, 1, 3) }, () => { const w = new Worker(this.url); w.onmessage = e => { const j = this.jobs.get(e.data[0]); this.jobs.delete(e.data[0]); j?.done(e.data[1]); }; w.onerror = e => { e.preventDefault?.(); this.alone(); }; return w; }); } catch { this.workers = null; }
    return this.workers;
  }
  alone() { if (!this.workers) return; for (const w of this.workers) w.terminate(); this.workers = null; const left = [...this.jobs.values()]; this.jobs.clear(); for (const j of left) this.here(j.name).then(j.done); }   // A worker that could not start: do its work on the page.
  here(name) { return this.queue = (this.queue || import(this.url)).then(() => new Promise(done => setTimeout(() => done(globalThis.DriftKitchen.make(name, this.rate, this.lite))))); }
  ask(name) { if (!this.hands()) return this.here(name); return new Promise(done => { const i = ++this.count; this.jobs.set(i, { name, done }); this.workers[i % this.workers.length].postMessage([i, name, this.rate, this.lite]); }); }
  close() { for (const w of this.workers || []) w.terminate(); this.workers = undefined; }
}
export const KEYS = []; for (let m = 34; m <= 88; m += 3) KEYS.push(m);
const all = (name, n) => Array.from({ length: n }, (_, i) => `${name}:${i}`), N = { knock: 6, lift: 3, plip: 6, crackle: 12, pop: 5, lap: 6 };
export const NEEDS = {
  music: ['room', ...KEYS.slice().sort((a, b) => Math.abs(a - 60) - Math.abs(b - 60)).map(m => 'piano:' + m), ...all('knock', N.knock), ...all('lift', N.lift), ...[45, 52, 59, 66].map(m => 'pad:' + m), 'pink'],
  rain: ['pink', 'drops', ...all('plip', N.plip)], waves: ['pink', 'drops', ...all('lap', N.lap)], wind: ['pink'], laps: all('lap', N.lap),
  fire: ['flame', ...all('crackle', N.crackle), ...all('pop', N.pop)], crickets: ['meadow', ...all('chirp', 3)],
  bowl: ['room', 'knock:0'], breath: ['pink']
};
/* The places one can choose, and what each of them is made of. */
export const PLACES = { rain: { rain: 1 }, waves: { waves: 1 }, fire: { fire: 1 }, night: { crickets: 1, wind: .85, laps: .6 } };
/* What brings every layer to the same loudness, measured. */
const LEVEL = { rain: 1.08, waves: 1.42, fire: 1.34, crickets: 1.56, wind: 1.35, laps: 1.4 };
/* placesFor(['rain', 'fire']) or placesFor({rain: .6, fire: 1}), each with its own loudness. The more there are, the more each steps back. */
export function placesFor(want) { const all = Array.isArray(want) ? Object.fromEntries(want.map(n => [n, 1])) : want || {}, names = Object.keys(all).filter(n => PLACES[n] && all[n] > 0), out = {}, less = [1, 1, .82, .7, .62][names.length] || .6; for (const n of names) for (const k in PLACES[n]) out[k] = Math.max(out[k] || 0, PLACES[n][k] * less * all[n]); return out; }

/* ----------------------------------------------------------------- Composer */

/* Chords as steps above the home note. must: the notes that name the chord. may: colour, chosen by how near it lies. */
export const CHORDS = {
  I:   { bass: 0,  must: [4],     may: [7, 11, 2] },
  I3:  { bass: 4,  must: [0, 7],  may: [2] },
  ii:  { bass: 2,  must: [5],     may: [9, 0, 4] },
  iii: { bass: 4,  must: [7],     may: [11, 2] },
  IV:  { bass: 5,  must: [9],     may: [0, 4, 7] },
  iv:  { bass: 5,  must: [8],     may: [0, 2, 7] },
  V:   { bass: 7,  must: [0, 2],  may: [5, 9] },
  V7:  { bass: 11, must: [2, 7],  may: [9] },
  vi:  { bass: 9,  must: [0],     may: [4, 7, 11, 2] },
  bVII:{ bass: 10, must: [2],     may: [5, 9, 0] }
};
const NEXT = {
  I:   { IV: 3, vi: 2.4, ii: 1.4, iii: 1.1, V7: 1.2, I3: .8, V: .6 },
  I3:  { IV: 3.2, ii: 2, vi: .8 },
  ii:  { V: 2.6, IV: 1, I3: 1.2, vi: 1, iii: .7 },
  iii: { IV: 2.8, vi: 2.2, ii: .6 },
  IV:  { I: 2.2, V: 1.6, I3: 1.6, ii: 1.1, vi: 1, iv: .35 },
  iv:  { I: 3, I3: 1.4 },
  V:   { I: 2.2, vi: 2.2, IV: 1.5, I3: .7 },
  V7:  { vi: 3.4, I: 1 },
  vi:  { IV: 2.8, ii: 1.8, iii: 1, V: 1, I3: 1.1 },
  bVII:{ IV: 2.6, I: 1.4 }
};
const INSTEAD = { I: ['I3', 'vi', 'iii'], I3: ['I', 'iii'], ii: ['IV', 'vi'], iii: ['I3', 'V'], IV: ['ii', 'vi', 'I3'], iv: ['IV', 'ii'], V: ['ii', 'iii', 'V7'], V7: ['V', 'iii'], vi: ['IV', 'I3', 'iii'], bVII: ['IV', 'ii'] };
/* seat: the key around which the melody lives. three: how often a piece walks in three. hush: how often a bar is left empty. */
export const MOODS = {
  morning:   { bpm: [56, 63], home: [2, 7, 9, 4],  first: ['I', 'IV'],  lean: {},                                    ways: { rock: 3, stream: 2.4, open: 2, bell: 1 },   three: .3, seat: [72, 77], sing: 1,   hush: .18, bright: 1,   pad: .5,  gap: [6, 11],  loud: 1 },
  afternoon: { bpm: [53, 60], home: [5, 0, 10],    first: ['I', 'vi'],  lean: { V: .6, iii: 1.4 },                   ways: { still: 2, rock: 2, bell: 2, open: 2 },      three: .25, seat: [70, 75], sing: .62, hush: .22, bright: .82, pad: .7, gap: [6, 11],  loud: .94 },
  evening:   { bpm: [46, 53], home: [10, 3, 8, 5], first: ['IV', 'vi'], lean: { iv: 2.6, bVII: 1, V7: 1.3 },         ways: { still: 2, bell: 2.6, open: 2, stream: 1 },  three: .5, seat: [69, 74], sing: .9,  hush: .25, bright: .72, pad: .75, gap: [8, 14],  loud: 1 },
  rain:      { bpm: [45, 52], home: [3, 8, 0],     first: ['vi', 'ii'], lean: { vi: 1.8, ii: 1.4, iii: 1.4, I: .7 }, ways: { still: 2, stream: 2, open: 2, bell: 1 },    three: .35, seat: [69, 74], sing: .8,  hush: .26, bright: .7,  pad: .75, gap: [8, 14],  loud: 1.03 },
  night:     { bpm: [38, 45], home: [1, 8, 6],     first: ['I', 'IV'],  lean: { iv: 1.8, V: .4 },                    ways: { still: 4, bell: 1.4, open: 1.6 },           three: .3, seat: [68, 72], sing: .55, hush: .36, bright: .56, pad: .85, gap: [9, 16],  loud: .95 }
};
/* The first bar of a thought: when its notes come, in beats. The last one is held. */
const CELLS = { 4: [[0, 1, 2], [0, 1.5, 2], [0, 1, 1.5, 2], [.5, 1, 2], [0, 2, 3], [0, .5, 1, 2], [1, 1.5, 2], [0, 1.5, 2, 3], [.5, 1, 1.5, 2.5], [0, 2, 2.5, 3]], 3: [[0, 1, 2], [0, 1.5, 2], [0, 2], [0, 1], [.5, 1, 2], [0, 1, 1.5, 2], [1, 1.5, 2]] };
const ANSWERS = { 4: [[0], [0, 2], [0, 1], [.5, 2], [1], [0, 1.5]], 3: [[0], [0, 1], [0, 2], [1]] };
const SCALE = [0, 2, 4, 5, 7, 9, 11];
const pitch = (home, d, chord) => { const s = mod(d, 7); return home + 60 + 12 * Math.floor(d / 7) + (chord === 'iv' && s === 5 ? 8 : chord === 'bVII' && s === 6 ? 10 : SCALE[s]); };
const HARSH = new Set([1, 13, 25]);
const nearest = (want, pcs, home, lo, hi) => { let best = null; for (let m = lo; m <= hi; m++) if (pcs.includes(mod(m - home, 12)) && (best === null || Math.abs(m - want) < Math.abs(best - want))) best = m; return best; };

/* Writes one bar at a time: { at, secs, beat, bar, bars, piece, chord, home, notes: [{ at, m, v, d, part }], pad }.
   A piece has a tune of eight bars, a second one, and comes back to the first, a little different every time. It lasts two and a half
   to five minutes, ends properly, leaves a silence, and the next one is in another key. */
export class Composer {
  constructor(seed = 1, mood = 'morning') { this.r = rng(seed); this.mood = mood; this.time = 0; this.pieces = 0; this.told = new Map(); this.paths = []; this.ring = []; this.drift = 0; this.hand = 0; this.piece(); }
  any(a) { return a[this.r() * a.length | 0]; }
  pick(w) { const e = Object.entries(w); let u = this.r() * e.reduce((s, a) => s + a[1], 0); for (const [k, x] of e) if ((u -= x) <= 0) return k; return e[0][0]; }

  /* --- the plan of a piece */
  piece() {
    const r = this.r, M = this.M = MOODS[this.mood], three = r() < M.three; this.pieces++;
    this.home = this.any(M.home.filter(h => h !== this.home)); this.beats = three ? 3 : 4; this.bpm = between(r, ...M.bpm) * (three ? 1.12 : 1);
    const step = m => { let d = 0; while (pitch(this.home, d) < m) d++; return d; }; this.low = step(63); this.top = step(84);
    const A = this.tune(step(between(r, ...M.seat)), true), B = this.tune(step(between(r, ...M.seat)) + this.any([1, 2, -2]), false), up = r() < .3 ? 7 : 0, way = not => this.pick(Object.fromEntries(Object.entries(M.ways).filter(([k]) => k !== not)));
    const w1 = way(), w2 = way(w1), w3 = way(w2), a = this.path(8, true), b = this.path(8, false), sings = () => r() < M.sing;
    const part = (name, tune, path, way, force, more = {}) => ({ name, tune, path, way, force, bars: path.length, high: 0, sings: true, ...more });
    const form = [part('in', null, a.slice(0, r() < .5 ? 2 : 4), 'still', .74, { sings: false }), part('A', A, a, w1, .86)];
    if (r() < .7) form.push(part('A', A, this.other(a), r() < .5 ? w1 : w2, .95, { again: true, sings: sings() }));
    form.push(part('B', B, b, w2, 1.04, { high: up, sings: sings() || M.sing > .7 }));
    if (r() < .35) form.push(part('air', null, this.other(a), 'still', .7, { sings: false, bars: 4 }));
    form.push(part('A', A, this.other(a), r() < .5 ? w3 : w1, .92, { again: true, high: up ? 0 : r() < .3 ? 7 : 0 }));
    if (r() < .4) form.push(part('B', B, this.other(b), w3, .9, { again: true, sings: sings() }), part('A', A, this.other(a), 'still', .78, { again: true }));
    form.push(part('out', null, ['IV', this.any(['V', M.lean.iv ? 'iv' : 'ii']), 'I', 'I'], 'still', .66, { sings: false }));
    this.form = form; this.at = 0; this.bar = 0; this.count = 0; this.bars = form.reduce((s, p) => s + p.bars, 0); this.voices = null; this.bass = null; this.chord = null; this.mean = 0;
  }
  /* Chords for a stretch of bars. home: whether it comes to rest at the end. No run of eight is used again. */
  path(n, home) {
    const M = this.M; let p;
    for (let go = 0; go < 30; go++) {
      p = [home ? this.any(M.first) : this.any(['vi', 'IV', 'ii', 'iii'])];
      while (p.length < n) {
        const i = p.length, now = p[i - 1];
        if (i === n - 1) { p.push(home ? 'I' : this.any(['V', 'ii', 'IV'])); break; }
        if (i === n - 2 && home) { p.push(this.any(M.lean.iv ? ['V', 'iv', 'IV'] : ['V', 'IV', 'V7'])); continue; }
        if (this.r() < .14 && p[i - 2] !== now) { p.push(now); continue; }                          // One chord may last two bars.
        const w = { ...NEXT[now] }; if (M.lean.bVII && now === 'I') w.bVII = .7; if (i === 3) { w.V = (w.V || 0) * 2; delete w.I; } if (i === 4 && home && w.I) w.I *= 2;
        for (const k in w) { w[k] *= M.lean[k] || 1; if (p.slice(-3).includes(k)) w[k] *= .3; } p.push(this.pick(w));
      }
      if (this.unused(p)) break;
    }
    return p;
  }
  unused(p) { const s = p.join(); if (this.paths.includes(s)) return false; this.paths.push(s); if (this.paths.length > 60) this.paths.shift(); return true; }
  /* The same way home with one to three other steps in it. */
  other(p) { let q; for (let go = 0; go < 30; go++) { q = p.slice(); for (let i = 0, n = 1 + this.r() * 3 | 0; i < n; i++) { const j = this.r() * (q.length - 1) | 0; const k = this.any(INSTEAD[q[j]]); if (q[j - 1] !== k && q[j + 1] !== k) q[j] = k; } if (this.unused(q)) break; } return q; }
  /* A tune of eight bars as steps of the scale: a thought, its answer, the thought again a little further on, a rest; then once more, and home. */
  tune(seat, home) {
    const r = this.r, n = this.beats, cell = this.any(CELLS[n]), other = r() < .7 ? cell : this.any(CELLS[n]);
    const go = (d, leap) => { const u = r(), up = r() < clamp(.5 + (seat - d) * .13, .08, .92) ? 1 : -1; return leap ? -Math.sign(leap) : u < .66 ? up : u < .86 ? 2 * up : u < .93 ? 0 : up * this.any([3, 4]); };
    let d = seat + this.any([-2, 0, 2]), leap = 0; const line = beats => beats.map((b, i) => { if (i) { const s = go(d, leap); leap = Math.abs(s) > 2 ? s : 0; d = clamp(d + s, this.low, this.top); } return { b, d }; });
    const one = line(cell); d += this.any([-1, 1, -2]); const two = line(this.any(ANSWERS[n])); const shift = this.any([1, -1, 2, -2]), three = r() < .6 ? one.map(a => ({ b: a.b, d: clamp(a.d + shift, this.low, this.top) })) : line(other);
    d = three.at(-1).d; d += this.any([-1, 1]); const four = r() < .4 ? [] : [{ b: this.any([0, 0, 1]), d }]; d = one[0].d; const five = r() < .75 ? one : line(cell); d = five.at(-1).d; const six = line(this.any(ANSWERS[n]).concat(r() < .3 ? [n - 1] : []).filter((b, i, a) => a.indexOf(b) === i));
    d = clamp(d + this.any([1, 2, -1]), this.low, this.top); const seven = line(this.any(CELLS[n]).slice(0, 3)), rest = [0, 2, 4, 7, 9, 11].reduce((x, y) => Math.abs(y - d) < Math.abs(x - d) ? y : x), eight = [{ b: 0, d: home ? rest : d }];
    return [one, two, three, four, five, six, seven, eight];
  }
  /* The same thought said a little differently. */
  vary(bar, much) {
    const r = this.r, n = this.beats, a = bar.map(x => ({ ...x })); if (!a.length || r() > much) return a; const u = r();
    if (u < .22 && a.length > 2) a.splice(1 + r() * (a.length - 1) | 0, 1);
    else if (u < .44) { const i = a.findIndex((x, k) => a[k + 1] && Math.abs(a[k + 1].d - x.d) >= 2 && a[k + 1].b - x.b >= 1); if (i >= 0) a.splice(i + 1, 0, { b: (a[i].b + a[i + 1].b) / 2, d: a[i].d + Math.sign(a[i + 1].d - a[i].d), light: true }); else a.at(-1).d += this.any([-1, 1]); }
    else if (u < .6 && a[0].b === 0 && (a[1]?.b ?? 9) > .5) a[0].b = .5;
    else if (u < .8) a[r() * a.length | 0].d += this.any([-1, 1, 2]);
    else if (a.at(-1).b + 1 < n) a.push({ b: a.at(-1).b + 1, d: a.at(-1).d + this.any([-1, 1, -2]), light: true });
    return a;
  }

  /* --- one bar */
  /* Four notes in the middle of the keyboard, moving as little as possible from the four before. */
  voice(name) {
    const c = CHORDS[name], pcs = [...c.must, ...c.may], pool = [], before = this.voices || [57, 62, 65, 69]; for (let m = 54; m <= 71; m++) if (pcs.includes(mod(m - this.home, 12))) pool.push(m);
    let best = null, score = 1e9;
    const walk = (i, got) => {
      if (got.length === 4 || i === pool.length) {
        if (got.length < 3) return; const have = got.map(m => mod(m - this.home, 12)); if (!c.must.every(p => have.includes(p))) return;
        const sharp = [this.bass || 43, ...got].reduce((k, a, i, l) => k + l.slice(i + 1).filter(b => b - a === 11 || b - a === 6 || b - a === 23).length, 0);
        let s = (4 - got.length) * 3.5 + (sharp > 1 ? 14 * sharp : 0) + (new Set(have).size < got.length ? 5 : 0); got.forEach((m, j) => s += Math.abs(m - before[Math.min(j, before.length - 1)]));
        for (let a = 0; a < got.length; a++) for (let b = a + 1; b < got.length; b++) { const d = got[b] - got[a]; if (HARSH.has(d)) return; if (d === 2) s += got[a] < 60 ? 8 : 1.5; }
        s += Math.abs(got.reduce((a, b) => a + b) / got.length - 62.5) * .9 + this.r() * 1.6; if (s < score) { score = s; best = got.slice(); } return;
      }
      walk(i + 1, got); got.push(pool[i]); walk(i + 1, got); got.pop();
    };
    walk(0, []); return best;
  }
  next() {
    if (this.at >= this.form.length) { this.time += between(this.r, ...this.M.gap); this.piece(); }
    const S = this.form[this.at], i = this.bar, chord = S.path[i], fresh = chord !== this.chord || i === 0;
    if (fresh) { this.chord = chord; this.bass = nearest(this.bass || 43, [CHORDS[chord].bass], this.home, 36, 48); this.voices = this.voice(chord); }
    let held = 1; while (S.path[i + held] === chord && i + held < S.bars) held++;                    // How many bars this chord still has.
    let best = null; for (let go = 0; go < 16; go++) { best = this.write(go > 7 ? { ...S, way: this.pick(this.M.ways) } : S, i, chord, fresh, held); const seen = this.told.get(best.sig); if (best.notes.length < 4 || seen === undefined || best.at - seen > 1500) break; }   // No bar is ever played twice the same.
    this.told.set(best.sig, best.at); this.ring = this.ring.concat(best.notes).filter(n => n.at + n.d > best.at + best.secs - 6); this.drift = best.drift; this.hand = best.hand;
    this.time = best.at + best.secs; this.count++; if (++this.bar >= S.bars) { this.at++; this.bar = 0; if (this.at < this.form.length && this.at > 1) this.time += this.r() < .5 ? between(this.r, .4, 1.8) : 0; }   // A breath before what comes next.
    return best;
  }
  write(S, i, chord, fresh, held) {
    const r = this.r, M = this.M, home = this.home, n = this.beats, x0 = i % 4 / 4, last = i === S.bars - 1, end = last && S.name === 'out', c = CHORDS[chord], tones = [...c.must, ...c.may], notes = [];
    /* Time. A phrase leans forward in its middle and waits at its end, as a player does; under that, the pulse drifts slowly and never ticks. */
    const steps = [0]; let drift = this.drift, hand = this.hand; const pace = (i, k) => { const x = i % 4 / 4 + k / (n * 8), u = 2 * x - 1; return 30 / this.bpm * (1 + .05 * (u * u - .35) + (x > .8 ? (i === S.bars - 1 ? .22 : .1) * Math.pow((x - .8) / .2, 2) : 0) + (S.name === 'out' ? .05 * (i + 1) : 0)); };
    for (let k = 0; k < n * 2; k++) { drift = .9 * drift + .0055 * gauss(r); steps.push(steps[k] + pace(i, k) * (1 + drift)); }
    const secs = steps.at(-1) * (end ? 1.5 : 1), when = b => { const q = clamp(b, 0, n) * 2, k = Math.min(n * 2 - 1, Math.floor(q)); return steps[k] + (steps[k + 1] - steps[k]) * (q - k); }, beat = secs / n, T = this.time; let over = T + secs; for (let j = 1; j < held; j++) for (let k = 0; k < n * 2; k++) over += pace(i + j, k) * .985;
    const swell = S.force * (.84 + .22 * Math.sin(Math.PI * clamp(x0 + .12))) * (last ? .9 : 1);
    /* part: bass, chord, sing, halo. early: how much sooner than the beat it is played. */
    const put = (b, m, v, d, part, early = 0) => { hand = .7 * hand + .0042 * gauss(r); const off = b % 1 ? .012 * beat : 0, at = Math.max(T - .03, T + when(b) + off + hand + .0035 * gauss(r) - early), a = { at, m, v: clamp(v * swell * (1 + .07 * gauss(r)), .07, .8), d: Math.max(.2, d), part, b }; notes.push(a); return a; };
    const rubs = (m, from, to, not) => { for (const l of [this.ring, notes]) for (const o of l) if (o !== not && HARSH.has(Math.abs(o.m - m)) && Math.min(to, o.at + o.d) - Math.max(from, o.at) > .15) return o; return null; };
    const tense = (m, from, to) => { let k = 0; for (const l of [this.ring, notes]) for (const o of l) { const d = Math.abs(o.m - m); if ((d === 11 || d === 6 || d === 2 && Math.min(m, o.m) < 54) && Math.min(to, o.at + o.d) - Math.max(from, o.at) > .15) k++; } return k > 1; };   // One sweet seventh is warm, two at once are not.
    const pedal = over + .13;                                                                         // It is changed just after the new chord, never with it.
    if (fresh || r() < .5) put(0, this.bass, fresh ? .44 : .33, pedal - T, 'bass', .006);

    /* The melody first: everything else makes room for it. */
    const say = S.tune && S.sings ? this.vary(S.tune[i % 8], S.again ? .62 : 0) : [], quiet = S.name !== 'in' && i % 4 === 3 && r() < M.hush * 2.2; let before = null;
    say.forEach((a, k) => {
      const strong = !a.light && a.b % (n === 3 ? 3 : 2) === 0 || k === say.length - 1, next = say[k + 1]?.b ?? n + (i % 4 === 3 ? 0 : .5), from = T + when(a.b), len = (next - a.b) * beat;
      const want = a.d + S.high, order = [0, -1, 1, -2, 2, -3, 3, 4, -4].map(s => want + s), fits = strict => order.find(d => { const m = pitch(home, d, chord); return m >= 62 && m <= 87 && (!strict || tones.includes(mod(m - home, 12))) && !(before && HARSH.has(Math.abs(m - before.m)) && strong) && !rubs(m, from, from + len + .5, before) && (!strict || !tense(m, from, from + len)); });
      const d = fits(strong) ?? fits(false); if (d === undefined) return; const m = pitch(home, d, chord);
      this.mean = this.mean ? this.mean + .1 * (m - this.mean) : m; if (before && HARSH.has(Math.abs(before.m - m))) before.d = Math.min(before.d, from - before.at + .06);
      const lead = .008 + .02 * r(), v = (.5 + .011 * clamp(m - this.mean, -8, 8)) * (strong ? 1.03 : .9) * (S.high ? .86 : 1);
      before = put(a.b, m, v, len + (strong ? .55 : .25), 'sing', lead); before.d = Math.min(before.d, Math.max(len, pedal + .1 - before.at));
      if (S.high && strong && r() < .5) { const h = nearest(m - 8, tones, home, m - 10, m - 3); if (h && !rubs(h, from, from + len)) put(a.b, h, v * .6, len + .3, 'halo'); }
    });
    if (end && r() < .75) { const m = nearest(79, [0, 7, 2, 4], home, 72, 86); if (!rubs(m, T + when(1.5), T + 9)) put(1.5, m, .3, 6, 'sing'); }

    /* Then the hands below it. A note that would rub against the melody is left out. */
    const V = this.voices, soft = (b, m, v, early) => { if (m == null) return; const at = T + when(b), to = end ? T + secs + 3 : pedal; if (rubs(m, at, to) || tense(m, at, to) || notes.some(o => o.m === m && Math.abs(o.at - at) < .7)) return; put(b, m, v, to - at, 'chord', early); };
    const roll = (b, v, gap) => V.forEach((m, k) => soft(b, m, v * (.9 + .08 * k), -(k + .5) * gap * (1 - .07 * k))), some = p => r() < p, up = nearest(this.bass + 7, tones, home, this.bass + 5, this.bass + 11), ten = nearest(this.bass + 16, tones, home, this.bass + 12, this.bass + 19), gap = between(r, .02, .05);
    if (quiet) { if (fresh) roll(0, .24, gap * 1.3); }
    else if (S.way === 'still') { if (fresh || S.name === 'in') roll(this.any([0, 0, 0, .5, 1]), .3, gap); else if (some(.6)) soft(this.any([1, 2]), this.any(V), .22); if (some(.3)) soft(n - 1, V[1 + r() * 2 | 0], .2); }
    else if (S.way === 'rock') { const order = this.any([[0, 2, 1], [1, 3, 2], [0, 1, 2], [2, 1, 3]]); for (let b = 1; b < n; b++) if (some(.74)) soft(b, V[order[(b - 1) % 3]], .27 - .02 * (b % 2)); if (some(.25)) soft(n - .5, V[0], .2); if (fresh && some(.4)) soft(0, V[3], .26, -.02); }
    else if (S.way === 'stream') { const run = [up, ten, ...V.filter(m => m > (ten || 0) + 1)], walk = n === 4 ? [0, 1, 2, 3, 4, 3, 2] : [0, 1, 2, 3, 2]; walk.forEach((k, j) => { if (some(j ? .76 : .95)) soft((j + 1) / 2, run[Math.min(k, run.length - 1)], .21 + .035 * Math.sin(Math.PI * (j + 1) / walk.length)); }); }
    else if (S.way === 'bell') { const [p, q] = some(.5) ? [[1, 3], [0, 2]] : [[0, 2], [1, 3]]; for (const k of p) soft(1, V[k], .26, k > 1 ? -.012 : 0); if (some(.72)) for (const k of q) soft(n - 1, V[k], .22, k > 1 ? -.014 : 0); if (some(.3)) soft(n === 4 ? 2 : 1.5, up, .2); }
    else { soft(1, up, .27); soft(some(.5) ? 2 : 1.5, ten, .28); if (fresh) { if (some(.45)) V.forEach((m, k) => soft(k * .5 + (some(.5) ? 0 : 1), m, .24 + .02 * k)); else roll(some(.6) ? 0 : 1, .27, gap); } else if (some(.5)) soft(n - 1, V[2], .21); }

    notes.sort((a, b) => a.at - b.at); if (!end) for (const a of notes) a.d = Math.min(a.d, Math.max(.2, pedal + (a.part === 'sing' ? .04 : 0) - a.at));   // Nothing rings on into a chord it does not belong to.
    const pad = fresh && M.pad && (S.way === 'still' || S.way === 'bell' || S.name === 'in') ? { d: secs * held * (end ? 1.2 : 1), m: [this.bass + 12, ...V.slice(0, 3)], v: M.pad * S.force } : null;
    return { at: T, secs, beat, beats: n, bar: this.count, bars: this.bars, section: S.name, piece: this.pieces, chord, home, voices: V, bass: this.bass, notes, pad, drift, hand, sig: notes.map(a => a.m + '@' + Math.round(a.b * 4)).sort().join() };
  }
}

/* ------------------------------------------------------------------- Engine */

/* The browser's own limiter adds gain by itself. This works out how much, so it can be taken away again. */
export function makeup(threshold, knee, ratio) {
  const end = threshold + knee, line = db(threshold), curve = (x, k) => x < line ? x : line + (1 - Math.exp(-k * (x - line))) / k;
  const slope = k => { const x = db(end), y = x * 1.001; return (20 * Math.log10(curve(y, k)) - 20 * Math.log10(curve(x, k))) / (20 * Math.log10(y) - 20 * Math.log10(x)); };
  let lo = .1, hi = 10000, k = 5; for (let i = 0; i < 40; i++) { k = Math.sqrt(lo * hi); if (slope(k) < 1 / ratio) hi = k; else lo = k; }
  return Math.pow(1 / db(20 * Math.log10(curve(db(end), k)) + (0 - end) / ratio), .6);
}

export class Engine {
  /* wind: seconds to add to the clock of the sound, so that the gust you hear is the gust that bends the grass. told(event): what is about to sound, for the picture. */
  constructor(ctx, kit, { seed = 7, wind = 0, told = null } = {}) {
    this.ctx = ctx; this.kit = kit; this.seed = seed; this.r = rng(seed); this.wind0 = wind; this.told = told; this.live = new Set(); this.layers = {}; this.waves = []; this.ears = {}; this.bowls = [];
    const g = v => new GainNode(ctx, { gain: v }), f = (type, frequency, Q = .5, gain = 0) => new BiquadFilterNode(ctx, { type, frequency, Q, gain });
    /* Tape: a very small wandering of speed, soft rounding of loud moments, less top. */
    const tape = this.tape = g(1), wow = new DelayNode(ctx, { delayTime: .012, maxDelayTime: .05 }), round = new WaveShaperNode(ctx, { oversample: '2x' }), curve = new Float32Array(2049);
    for (let i = 0; i < 2049; i++) { const x = i / 1024 - 1; curve[i] = Math.tanh(1.5 * x + .06) / 1.5 - Math.tanh(.06) / 1.5; } round.curve = curve;
    this.lfo = [[.47, .00022], [.29, .0003], [6.1, .000006]].map(([frequency, depth]) => { const o = new OscillatorNode(ctx, { frequency }), d = g(depth); o.connect(d).connect(wow.delayTime); o.start(); return o; });
    this.music = g(0); this.piano = g(1.08); this.pads = g(1.9); this.nature = g(1); this.sum = g(1); this.vol = g(.64); this.duck = g(1);
    const padTone = this.padTone = f('lowpass', 760, .3), sway = new OscillatorNode(ctx, { frequency: .041 }), swing = g(200); sway.connect(swing).connect(padTone.frequency); sway.start(); this.lfo.push(sway);
    this.roomIn = g(1); this.roomOut = g(.60); this.piano.connect(tape); this.pads.connect(padTone).connect(tape);
    const pr = g(.35), rm = g(.42); this.musicRoom = g(0); this.piano.connect(rm).connect(this.musicRoom); padTone.connect(pr).connect(this.musicRoom); this.musicRoom.connect(this.roomIn);
    tape.connect(wow).connect(round).connect(f('lowpass', 8200, .4)).connect(f('lowshelf', 160, .5, 1.5)).connect(this.music).connect(this.sum);
    this.nature.connect(this.sum); this.roomOut.connect(this.sum);
    /* The safe end of the chain: no rumble, a gentle limiter, the volume, and a ceiling nothing can pass. */
    const set = { threshold: -13, knee: 8, ratio: 12, attack: .004, release: .24 }, limit = new DynamicsCompressorNode(ctx, set), top = this.top = new WaveShaperNode(ctx, { oversample: 'none' }), c = new Float32Array(4097);
    for (let i = 0; i < 4097; i++) { const x = i / 2048 - 1, a = Math.abs(x); c[i] = a < .5 ? x : Math.sign(x) * (.5 + .2 * Math.tanh((a - .5) / .2)); } top.curve = c;
    this.sum.connect(f('highpass', 28, .7)).connect(limit).connect(g(1 / makeup(set.threshold, set.knee, set.ratio))).connect(this.vol).connect(this.duck).connect(top).connect(ctx.destination);
  }
  rooms() { if (this.roomed || !this.kit.get('room')) return; this.roomed = true; this.roomIn.connect(new ConvolverNode(this.ctx, { buffer: this.kit.get('room') })).connect(this.roomOut); }
  /* Every knob moves this way and no other. It starts from wherever the value is now, so it can never click and can be turned round at any moment. */
  ease(param, to, secs, at) { param.setTargetAtTime(to, at === undefined ? this.ctx.currentTime : at, Math.max(.004, secs / 4)); }
  volume(v, secs = .1) { this.ease(this.vol.gain, v * v, secs); }
  shot(name, at, { gain = 1, rate = 1, pan, out = this.nature, send = 0, loop = false, offset = 0, secs, cut } = {}) {
    const b = this.kit.get(name); if (!b) return null;
    const s = new AudioBufferSourceNode(this.ctx, { buffer: b, playbackRate: rate, loop }), g = new GainNode(this.ctx, { gain }); let end = s, p = g;
    if (cut) end = end.connect(new BiquadFilterNode(this.ctx, { type: 'lowpass', frequency: cut, Q: .4 }));
    end.connect(g); if (pan) p = g.connect(new StereoPannerNode(this.ctx, { pan })); p.connect(out); if (send) p.connect(new GainNode(this.ctx, { gain: send })).connect(this.roomIn);
    secs ? s.start(at, offset, secs) : s.start(at, offset); const v = { s, g, p, at }; this.live.add(v); s.onended = () => { this.live.delete(v); p.disconnect(); }; return v;
  }

  /* --- music */
  play(mood = 'morning', at = this.ctx.currentTime, fade = 1.2) {
    this.rooms(); this.song = new Composer(this.seed += 101, mood); this.song.time = at + .12; for (const p of [this.music.gain, this.musicRoom.gain]) this.ease(p, this.much ?? 1, fade, at);
    if (this.kit.get('pink') && !this.hiss) this.hiss = this.shot('pink', at, { gain: .0026, loop: true, out: this.tape }); this.playing = mood;
  }
  /* Another hour, another mood: the piece that is playing is played to its end. */
  turn(mood) { if (this.song) this.song.mood = mood; this.playing = mood; }
  /* Quieter while something else matters more, such as a breath. */
  under(much = 1, secs = 3) { this.much = much; if (this.song) for (const p of [this.music.gain, this.musicRoom.gain]) this.ease(p, much, secs); }
  stop(secs = 1.8) {
    const now = this.ctx.currentTime; this.song = null; this.playing = null; for (const p of [this.music.gain, this.musicRoom.gain]) this.ease(p, 0, secs); if (this.hiss) { this.hiss.s.stop(now + secs * 1.6); this.hiss = null; }
    for (const v of this.live) if (v.key) { if (v.at > now) v.s.stop(now); else { this.ease(v.g.gain, 0, secs); v.s.stop(now + secs * 2); } }   // What is written but not yet heard never starts.
  }
  key(n, M = MOODS.evening) {
    const near = KEYS.filter(k => Math.abs(k - n.m) < 3 && this.kit.get('piano:' + k)).sort((a, b) => Math.abs(a - n.m) - Math.abs(b - n.m)), root = near[1] !== undefined && this.r() < .4 ? near[1] : near[0]; if (root === undefined) return;   // The same key twice is never the same sound twice.
    const v = n.v, out = n.out || this.piano, own = (n.m * 7919 % 13 - 6) * .16, s = this.shot('piano:' + root, n.at, { gain: 1.75 * Math.pow(v, 1.4) * (M.loud || 1) * Math.pow(2, (n.m - 60) / 160), rate: Math.pow(2, (n.m - root + own / 100) / 12), out, send: n.send || 0, cut: (520 + 5200 * Math.pow(v, 1.25)) * (M.bright || 1) * Math.pow(2, (n.m - 60) / 34) });   // Struck softly, felt lets less of the top through.
    s.key = true; const end = n.at + n.d, fall = n.m < 48 ? 1.1 : n.m < 72 ? .8 : .6; this.ease(s.g.gain, 0, fall, end); const stop = end + fall * 2, len = this.kit.get('piano:' + root).duration / s.s.playbackRate.value; if (stop < n.at + len) s.s.stop(stop);   // The damper comes down softly. The highest keys of a piano have hardly any.
    const k = this.shot('knock:' + (this.r() * N.knock | 0), Math.max(0, n.at - .002), { gain: .3 * Math.pow(v, .85) * (n.part === 'halo' ? .5 : 1), rate: between(this.r, .84, 1.16) * (n.m > 64 ? 1.12 : 1), out }); if (k) k.key = true;
    if (n.d > .5 && out === this.piano && this.r() < .4) { const l = this.shot('lift:' + (this.r() * N.lift | 0), end, { gain: between(this.r, .05, .12), rate: between(this.r, .85, 1.2), out }); if (l) l.key = true; }
    this.told?.({ kind: 'note', at: n.at, pitch: clamp((n.m - 36) / 50), force: v, secs: n.d, part: n.part || 'touch' });
  }
  bed(p, at) {
    (this.kit.lite ? p.m.slice(0, 3) : p.m).forEach((m, i) => {
      let root = 45; for (const k of [45, 52, 59, 66]) if (Math.abs(k - m) < Math.abs(root - m)) root = k;
      const s = this.shot('pad:' + root, at, { gain: 0, rate: Math.pow(2, (m - root) / 12), loop: true, offset: this.r() * 5, out: this.pads, pan: [0, -.4, .4, .1][i] || 0 }); if (!s) return; s.key = true;
      this.ease(s.g.gain, [.15, .11, .1, .08][i] * p.v, 4.2, at + .3); this.ease(s.g.gain, 0, 5.2, at + p.d - .3); s.s.stop(at + p.d + 8);
    });
  }

  /* --- weather and places: give each a strength from 0 to 1 */
  scene(want, fade = 4, at = this.ctx.currentTime) {
    for (const k in { ...this.layers, ...want }) {
      const v = want[k] || 0; let l = this.layers[k];
      if (!l && v) { l = this.layers[k] = { out: new GainNode(this.ctx, { gain: 0 }), next: at, r: rng(this.seed + k.length * 31), parts: [] }; l.out.connect(this.nature); this['_' + k]?.(l, at); }
      if (l) { l.v = v; this.ease(l.out.gain, v ? Math.pow(v, 1.3) * (LEVEL[k] || 1) : 0, fade, at); if (!v) { for (const p of l.parts) p.s.stop(at + fade * 2); delete this.layers[k]; } }
    }
  }
  /* A steady noise, shaped by filters. Returns the source and the filters so they can be moved. */
  air(l, name, at, gain, chain, rate = 1) {
    const b = this.kit.get(name), s = new AudioBufferSourceNode(this.ctx, { buffer: b, loop: true, playbackRate: rate }), g = new GainNode(this.ctx, { gain }); let end = s; const fs = chain.map(([type, frequency, Q, gn]) => { const f = new BiquadFilterNode(this.ctx, { type, frequency, Q: Q || .5, gain: gn || 0 }); end = end.connect(f); return f; });
    end.connect(g).connect(l.out); s.start(at, l.r() * b.duration); const v = { s, g, fs }; l.parts.push(v); return v;
  }
  _rain(l, at) {
    l.far = this.air(l, 'pink', at, .3, [['highpass', 150], ['lowpass', 1700], ['peaking', 520, .6, 3]]); l.body = this.air(l, 'pink', at, .62, [['bandpass', 210, .6]]);
    l.near = this.air(l, 'drops', at, .26, [['lowpass', 3300]]); l.more = this.air(l, 'drops', at, .4, [['lowpass', 1900]], .73);
  }
  rain(l, a, b) {
    for (let t = a; t < b; t += .5) { const w = this.gust(t); this.ease(l.far.g.gain, (.3 + .22 * w + .1 * Math.sin(t * .19 + 2) + .06 * Math.sin(t * .071)) * (.6 + .4 * l.v), 1.6, t); this.ease(l.far.fs[1].frequency, 1400 + 1300 * w, 2, t); this.ease(l.near.g.gain, .25 + .07 * Math.sin(t * .113) + .05 * Math.sin(t * .271 + 1), 2, t); }
    while (l.next < b) { this.shot('plip:' + (l.r() * N.plip | 0), Math.max(a, l.next), { gain: between(l.r, .14, .5), rate: between(l.r, .78, 1.25), pan: between(l.r, -.7, .7), out: l.out }); l.next += .15 - Math.log(1 - l.r()) * 1.25; }
  }
  gust(t) { return gust(t + this.wind0); }
  _wind(l, at) { l.low = this.air(l, 'pink', at, 0, [['lowpass', 320], ['highpass', 55]]); l.mid = this.air(l, 'pink', at, 0, [['bandpass', 430, 1.1]]); l.leaf = this.air(l, 'pink', at, 0, [['highpass', 1900], ['lowpass', 5600]]); }
  wind(l, a, b) { for (let t = a; t < b; t += .25) { const w = this.gust(t), late = this.gust(t - .35); this.ease(l.low.g.gain, .3 + .6 * w, .9, t); this.ease(l.mid.g.gain, .1 + 1.05 * w * w, .7, t); this.ease(l.mid.fs[0].frequency, 300 + 420 * w, 1, t); this.ease(l.leaf.g.gain, .01 + .2 * late * late * late, .6, t); } }
  /* Waves come one by one, in sets, and each is told before it breaks so the picture can break with it. */
  _waves(l, at) { l.far = this.air(l, 'pink', at, .15, [['lowpass', 560], ['highpass', 60]]); l.next = at + .2; l.n = 0; }
  waveAt(l, t) {
    const r = l.r, size = l.n++ % 6 === 3 ? 1 : between(r, .5, .82), rise = between(r, 2.7, 3.9), hit = t + rise, end = hit + between(r, 6.5, 8.5), side = between(r, -.45, .45), C = this.ctx;
    const part = (name, rate, filters, act) => { const b = this.kit.get(name), s = new AudioBufferSourceNode(C, { buffer: b, loop: true, playbackRate: rate }), g = new GainNode(C, { gain: 0 }), p = new StereoPannerNode(C, { pan: side }); let e = s; const fs = filters.map(([type, frequency]) => { const f = new BiquadFilterNode(C, { type, frequency, Q: .5 }); e = e.connect(f); return f; }); e.connect(g).connect(p).connect(l.out); s.start(t, r() * b.duration); s.stop(end + 2); act(g.gain, fs.map(f => f.frequency), p.pan); const v = { s, g, p, at: t }; this.live.add(v); s.onended = () => { this.live.delete(v); p.disconnect(); }; };
    part('pink', .7, [['lowpass', 130], ['highpass', 58]], (g, [f]) => { this.ease(g, 1.1 * size, rise * 1.5, t); this.ease(f, 620, rise, t + rise * .45); this.ease(g, 0, 4.4, hit + .25); this.ease(f, 190, 5, hit + .4); });
    part('pink', 1, [['lowpass', 700], ['highpass', 260]], (g, [f], p) => { this.ease(g, .16 * size, 1.8, t + rise * .5); this.ease(g, .74 * size, .9, hit - .25); this.ease(f, 3000, 1.2, hit - .3); this.ease(g, .2 * size, 3.4, hit + .55); this.ease(f, 1050, 5.5, hit + .8); this.ease(g, 0, 4.4, hit + 2.9); this.ease(p, -side, 9, hit); });
    part('drops', 1.3, [['highpass', 1300], ['lowpass', 5200]], (g, _, p) => { this.ease(g, .55 * size, 2.2, hit + .35); this.ease(g, 0, 5.4, hit + 2.5); this.ease(p, side * .3, 6, hit); });
    if (r() < .6) this.lap(l, hit + between(r, 3.6, 5.4), .5 * size, -side);
    const w = { kind: 'wave', at: hit, start: t, hit, end, size, side }; this.waves.push(w); if (this.waves.length > 8) this.waves.shift(); this.told?.(w);
  }
  waves_(l, a, b) { while (l.next < b) { this.waveAt(l, Math.max(a, l.next)); l.next += between(l.r, 6.4, 10.6); } }
  lap(l, at, gain, pan) { this.shot('lap:' + (l.r() * N.lap | 0), at, { gain, rate: between(l.r, .82, 1.2), pan, out: l.out }); }
  laps(l, a, b) { while (l.next < b) { const n = 1 + l.r() * 3 | 0; for (let i = 0; i < n; i++) this.lap(l, Math.max(a, l.next) + i * between(l.r, .5, 1.1), between(l.r, .5, 1.1) / (1 + i * .5), between(l.r, -.6, .6)); l.next += 3 - Math.log(1 - l.r()) * 5; } }
  _fire(l, at) { l.low = this.air(l, 'flame', at, .6, [['highpass', 80], ['lowpass', 5200]]); l.pop = at + 1.4; l.next = at + .2; l.busy = 0; }
  fire(l, a, b) {
    while (l.next < b) { l.busy = clamp(l.busy * .82 + .3 * gauss(l.r) + .06, -1, 1); this.shot('crackle:' + (l.r() * N.crackle | 0), Math.max(a, l.next), { gain: between(l.r, .2, .56) * (1 + .4 * l.busy), rate: between(l.r, .7, 1.22), pan: between(l.r, -.45, .45), out: l.out, cut: 5600 }); l.next += (.1 - Math.log(1 - l.r()) * .55) * (1 - .6 * l.busy); }   // Lively for a while, then calm for a while.
    while (l.pop < b) { const at = Math.max(a, l.pop), gain = between(l.r, .15, .46); this.shot('pop:' + (l.r() * N.pop | 0), at, { gain, rate: between(l.r, .66, 1.1), pan: between(l.r, -.3, .3), out: l.out, cut: 5200 }); this.told?.({ kind: 'pop', at, force: gain * 2 }); l.pop += 1.4 - Math.log(1 - l.r()) * 4.2; }
  }
  /* Real crickets are thermometers: 40 chirps a minute at 50 F, and 4 more for every degree. */
  _crickets(l, at) { l.far = this.air(l, 'meadow', at, .06, [['lowpass', 2700], ['highpass', 900]], .97); l.who = [0, 1, 2].map(i => ({ t: at + 1.2 + i * 2.37, i, pan: [-.6, .55, .1][i], g: [.075, .05, .034][i], k: [1, .94, 1.05][i], rest: 0 })); }
  crickets(l, a, b) { for (let t = a; t < b; t += 1) this.ease(l.far.g.gain, .062 + .03 * Math.sin(t * .083 + 1) + .016 * Math.sin(t * .31), 2, t); const F = (this.celsius ?? 18) * 1.8 + 32, per = 60 / clamp(40 + 4 * (F - 50), 24, 150); for (const c of l.who) while (c.t < b) { if (c.t >= a && --c.rest < 0) { this.shot('chirp:' + c.i, c.t, { gain: c.g * between(l.r, .8, 1), pan: c.pan, cut: 3900, out: l.out }); this.told?.({ kind: 'chirp', at: c.t, who: c.i }); } if (l.r() < .05) c.rest = 5 + l.r() * 14 | 0; c.t += per / c.k * (1 + .02 * gauss(l.r)); } }

  /* Singing bowl. The four measured tones of a real one stand at 1, 2.79, 5.06 and 7.68. Each is a pair a hair apart: that is the slow beating. */
  bowl({ m = 53, v = .7, at = this.ctx.currentTime, out = this.nature, rub = 0 } = {}) {
    this.rooms(); const f = wave(m), C = this.ctx, g = new GainNode(C, { gain: .2 * v }), send = new GainNode(C, { gain: .3 }); g.connect(out); g.connect(send).connect(this.roomIn);
    const mine = { g, all: [] }; this.bowls.push(mine); if (this.bowls.length > 3) { const old = this.bowls.shift(); this.ease(old.g.gain, 0, 2, at); for (const o of old.all) o.stop(at + 3); }   // A bowl rings for half a minute. Three at once is plenty.
    [[1, 1, 30, .55], [2.79, .5, 17, .9], [5.06, .17 * v, 8.5, 1.6], [7.68, .06 * v, 4, 2.4], [10.6, .025 * v, 2, 3]].forEach(([k, a, t60, split], i) => {
      for (const side of [-1, 1]) {
        const o = new OscillatorNode(C, { frequency: f * k + side * split / 2 }), e = new GainNode(C, { gain: 0 }), p = new StereoPannerNode(C, { pan: side * .35 }), amp = a * (side > 0 ? 1 : .62) * (rub && i > 1 ? .25 : 1);
        o.connect(e).connect(p).connect(g); e.gain.setValueAtTime(0, at); e.gain.setTargetAtTime(amp, at, rub ? rub / 4 : .006 + .004 * (4 - i)); e.gain.setTargetAtTime(0, at + (rub || .05 + .01 * i), t60 / 6.91);
        o.start(at); o.stop(at + (rub || 0) + t60 * 1.2); mine.all.push(o); if (!i && side > 0) o.onended = () => { g.disconnect(); send.disconnect(); this.bowls = this.bowls.filter(b => b !== mine); };
      }
    });
    if (!rub) this.shot('knock:0', at, { gain: .8 * v, rate: .9, out, send: .2, cut: 700 });
  }

  /* Breathing: the air swells in through the nose and falls out lower and longer. sip: one small breath more on top. Returns when each part begins. */
  breath(shape = [4, 1, 6, 1], at = this.ctx.currentTime, much = 1, sip = 0) {
    const [i, h, o] = shape, out = at + i + h + sip, l = { out: this.nature, r: this.r, parts: [] }, a = this.air(l, 'pink', at, 0, [['bandpass', 560, .7], ['highpass', 160]]), f = a.fs[0].frequency;
    this.ease(a.g.gain, .5 * much, i * 1.1, at); this.ease(f, 930, i * 1.2, at); this.ease(a.g.gain, 0, .9, at + i - .2); if (sip) { this.ease(f, 1150, .3, at + i + h); this.ease(a.g.gain, .42 * much, sip * .7, at + i + h); this.ease(a.g.gain, 0, .5, out - .3); }
    this.ease(f, 700, .3, out - .2); this.ease(a.g.gain, .6 * much, 1.2, out); this.ease(f, 300, o, out + .2); this.ease(a.g.gain, 0, o * .8, out + o * .35); a.s.stop(out + o + 2); const v = { ...a, at, p: a.g, breath: true }; this.live.add(v); a.s.onended = () => { this.live.delete(v); a.g.disconnect(); };
    return { in: at, hold: at + i, sip: at + i + h, out, next: out + o + (shape[3] || 0) };
  }
  /* The person has left: no breath may go on without them. */
  exhale(secs = .8) { const now = this.ctx.currentTime; for (const v of this.live) if (v.breath) { if (v.at > now) v.s.stop(now); else { v.g.gain.cancelScheduledValues(now); this.ease(v.g.gain, 0, secs, now); v.s.stop(now + secs * 2); } } for (const b of this.bowls) { this.ease(b.g.gain, 0, secs * 2); for (const o of b.all) o.stop(now + secs * 3); } this.bowls = []; }

  /* Write everything that sounds before `until`. The live player calls this once a second, a test calls it once. */
  fill(until) {
    while (this.song && this.song.time < until) { const b = this.song.next(), M = MOODS[this.song.mood] || MOODS.evening; for (const n of b.notes) this.key(n, M); if (b.pad) this.bed(b.pad, b.at); this.now = b; }
    for (const k in this.layers) { const l = this.layers[k], go = this[k === 'waves' ? 'waves_' : k], from = Math.max(l.done || 0, this.ctx.currentTime); if (go && until > from) { go.call(this, l, from, until); l.done = until; } }
  }
  /* For the picture, 0 to 1: how strong the low, middle and high sounds are right now, or how loud one thing is: 'piano', 'rain', 'waves', 'fire', 'crickets'. */
  heard(what) {
    const node = !what ? this.top : what === 'piano' ? this.music : this.layers[what]?.out; if (!node) return what ? 0 : { low: 0, mid: 0, high: 0 }; let e = this.ears[what || 'all'];
    if (!e || e.of !== node) { e = this.ears[what || 'all'] = { of: node, a: new AnalyserNode(this.ctx, { fftSize: what ? 512 : 1024, smoothingTimeConstant: .82 }) }; node.connect(e.a); e.x = what ? new Float32Array(512) : new Uint8Array(512); }
    if (what) { e.a.getFloatTimeDomainData(e.x); let s = 0; for (const x of e.x) s += x * x; return clamp(Math.sqrt(s / 512) * 9); }
    e.a.getByteFrequencyData(e.x); const s = (a, b) => { let x = 0; for (let i = a; i < b; i++) x += e.x[i]; return x / (b - a) / 255; }; return { low: s(1, 6), mid: s(6, 40), high: s(40, 180) };
  }
  busy() { return !!this.song || Object.keys(this.layers).length > 0 || this.live.size > (this.hiss ? 1 : 0) || this.bowls.length > 0; }
}

/* ------------------------------------------------------------------- Player */

/* Two things may ask for music and places: what the person has chosen (follow), and a calm session (rest), which lies on top while it lasts. */
export class Player {
  constructor({ volume = .8, seed, worker, lite = false } = {}) { this.v = volume; this.seed = seed; this.worker = worker; this.lite = lite; this.feel = 'full'; this.goes = 0; this.chosen = { music: null, much: 1, scene: null, level: 1 }; this.over = null; this.playing = null; this.places = '{}'; this.ears = { note: new Set(), any: new Set() }; this.timers = new Set(); }
  open() { if (!this.ctx) { this.ctx = new AudioContext({ latencyHint: 'playback' }); this.kit = new Kit(this.ctx.sampleRate, { lite: this.lite, ...(this.worker ? { worker: this.worker } : {}) }); } return this.kit; }
  async wake(kinds = []) {
    this.open(); clearTimeout(this.dozing); if (this.ctx.state !== 'running') { this.ctx.resume().catch(() => {}); this.unlock(); }
    await this.kit.need([...new Set(kinds.flatMap(k => NEEDS[k] || []))]);
    this.build();
    this.quiet = 0; if (!this.beating) this.beat(); return this.engine;
  }
  build() {
    if (!this.engine) { this.engine = new Engine(this.ctx, this.kit, { seed: this.seed || (Date.now() / 1000 | 0), told: e => this.tell(e) }); this.engine.volume(this.v, .02); this.engine.nature.gain.value = this.chosen.level; if (this.kit.get('room')) this.engine.rooms(); }
    this.engine.wind0 = performance.now() / 1000 - this.ctx.currentTime; return this.engine;   // The clock of the sound stands still while the speakers sleep; the wind does not.
  }
  /* A browser may keep the speakers shut until the first click or key. Then that click opens them. */
  unlock() { if (this.locked) return; this.locked = true; const go = () => { this.ctx.resume().then(() => { for (const k of ['pointerdown', 'keydown']) removeEventListener(k, go, true); this.locked = false; }).catch(() => {}); }; for (const k of ['pointerdown', 'keydown']) addEventListener(k, go, true); this.ctx.addEventListener('statechange', () => { if (this.ctx.state === 'running') { for (const k of ['pointerdown', 'keydown']) removeEventListener(k, go, true); this.locked = false; } }, { once: true }); }
  /* The clock is a silent sound that ends every second. Unlike a page timer it is not slowed when the window is covered. */
  beat() {
    const c = this.ctx, s = new ConstantSourceNode(c, { offset: 0 }); this.beating = true; s.connect(c.destination); s.start(); s.stop(c.currentTime + 1); this.engine.fill(c.currentTime + 4.5); this.sands();
    s.onended = () => { s.disconnect(); if (this.ended) return; this.engine.wind0 = performance.now() / 1000 - c.currentTime; this.quiet = this.engine.busy() ? 0 : this.quiet + 1; if (this.quiet > 4) { this.beating = false; c.suspend(); this.doze(); } else this.beat(); };
  }
  /* After five silent minutes the big sounds are given back. */
  doze() { clearTimeout(this.dozing); this.dozing = setTimeout(() => { if (this.beating) return; for (const k of [...this.kit.have.keys()]) if (/^(piano|pad|pink|drops|flame|meadow)/.test(k)) { const b = this.kit.have.get(k); this.kit.bytes -= b.length * b.numberOfChannels * 4; this.kit.have.delete(k); } }, 3e5); }
  /* Goes out by itself after so many seconds, over the last minute, so that nobody notices when. 0: it plays on. */
  until(secs = 0) { this.goes = secs ? performance.now() / 1000 + secs : 0; if (this.engine) this.engine.ease(this.engine.duck.gain, 1, 2); }
  left() { return this.goes ? Math.max(0, this.goes - performance.now() / 1000) : 0; }
  sands() {
    if (!this.goes || this.over) return; const left = this.left(), e = this.engine; if (left < 60) e.ease(e.duck.gain, Math.pow(left / 60, 1.4), 1.6);
    if (!left) { this.goes = 0; this.stop(.6).then(() => setTimeout(() => this.engine?.ease(this.engine.duck.gain, 1, .1), 2500)); for (const fn of [...this.ears.any]) try { fn({ kind: 'over' }); } catch (x) { console.error(x); } }
  }
  /* Make the sounds ahead of time, silently, so the first press answers at once. */
  async ready(...kinds) { if (!this.ctx) { this.open(); this.ctx.suspend(); } await this.kit.need([...new Set(kinds.flatMap(k => NEEDS[k] || []))]); }

  /* notes(fn): fn({pitch, force, secs, at, part}) for every piano note, at the moment it is heard. events(fn): notes, and {kind:'wave'}, {kind:'pop'}, {kind:'chirp'} too, and {kind:'over'} when the time is up. */
  notes(fn) { this.ears.note.add(fn); return () => this.ears.note.delete(fn); }
  events(fn) { this.ears.any.add(fn); return () => this.ears.any.delete(fn); }
  tell(e) {
    if (!this.ears.note.size && !this.ears.any.size) return; const c = this.ctx, wait = (e.at - c.currentTime + (c.outputLatency || c.baseLatency || 0)) * 1000, song = this.engine?.song; if (wait > 12000) return;
    const t = setTimeout(() => { this.timers.delete(t); if (e.at + .6 < c.currentTime || e.kind === 'note' && this.engine?.song !== song && !this.engine?.song) return; for (const set of e.kind === 'note' ? [this.ears.note, this.ears.any] : [this.ears.any]) for (const fn of [...set]) try { fn(e); } catch (x) { console.error(x); } }, Math.max(0, wait)); this.timers.add(t);
  }
  heard(what) { return this.engine && this.ctx.state === 'running' ? this.engine.heard(what) : what ? 0 : { low: 0, mid: 0, high: 0 }; }

  /* What should sound now: the session's wishes over the person's. */
  async settle(fade = 4) {
    const o = this.over, c = this.chosen, music = o ? o.music : c.music, scene = (o ? o.scene : c.scene) || {}, much = o ? o.much : c.much, places = JSON.stringify(scene), back = (o ? 1 : c.level) * (music && !o ? .8 : 1);   // Behind a piano, rain and fire step back.
    if (this.engine) { this.engine.under(much, 3); this.engine.ease(this.engine.nature.gain, back, fade); }
    const jobs = [];
    if (places !== this.places) { this.places = places; if (places !== '{}' || this.engine) jobs.push((async () => { const e = await this.wake(Object.keys(scene)); if (this.places !== places) return; e.scene(scene, fade); e.ease(e.nature.gain, back, fade); e.fill(e.ctx.currentTime + 4.5); })()); }
    if (music !== this.playing) {
      const was = this.playing; this.playing = music;
      if (!music) this.engine?.stop(Math.min(fade, 2)); else if (was && this.engine?.song) this.engine.turn(music); else jobs.push((async () => { const e = await this.wake(['music']); if (this.playing !== music || e.song) return; e.under(much, .1); e.play(music); e.fill(e.ctx.currentTime + 4.5); })());
    }
    await Promise.all(jobs);
  }
  /* Do what Manners says: {music: mood or null, much: how loud the piano is, scene, level, touch, fade}. */
  follow(s) { this.silenced = false; this.feel = s.touch; this.chosen = { music: s.music || null, much: s.much ?? 1, scene: s.scene || null, level: s.level ?? 1 }; if (s.touch === 'none') { this.over = null; this.engine?.exhale(); } return this.settle(s.fade); }
  /* A calm session begins with its "sound" from sessions.json: {music, musicLevel, scene, breath}. What somebody has chosen already goes on as it is.
     music: a mood; 'now', the mood of this hour; or null. Beside other music ours stays away. rest(null) gives everything back. */
  rest(s, fade = 3) {
    if (!s) { this.over = null; this.engine?.exhale(); return this.settle(Math.max(fade, 3)); } if (this.feel === 'none') return Promise.resolve();
    const c = this.chosen, own = c.music || Object.keys(c.scene || {}).length, music = own ? c.music : this.feel === 'plain' || !s.music ? null : s.music === 'now' ? this.fits() : s.music; this.over = { music, much: own ? c.much : s.musicLevel ?? .4, scene: own ? c.scene || {} : s.scene || {}, breath: s.breath ?? 1 }; return this.settle(fade);
  }
  fits() { return moodFor(new Date().getHours()); }
  async bowl(o) { if (this.feel !== 'none') (await this.wake(['bowl'])).bowl(o); }
  /* breath([in, hold, out, rest], at, {sip, level}): at in seconds of clock(). Answers when each part begins. */
  async breath(shape, at, { sip = 0, level = this.over?.breath ?? 1 } = {}) { if (this.feel === 'none') return null; const e = await this.wake(['breath']); return e.breath(shape, at === undefined ? undefined : Math.max(at, e.ctx.currentTime), level, sip); }
  clock() { return this.ctx ? this.ctx.currentTime : 0; }
  stop(secs = 1.8) { this.over = null; this.silenced = true; this.chosen = { ...this.chosen, music: null, scene: null }; this.engine?.exhale(secs / 2); return this.settle(secs); }
  volume(v) { this.v = clamp(v); this.engine?.volume(this.v); }
  end() { this.ended = true; this.off?.(); for (const t of this.timers) clearTimeout(t); clearTimeout(this.dozing); this.kit?.close(); this.ctx?.close(); this.engine = this.ctx = this.kit = null; this.beating = false; }
}

/* ------------------------------------------------------------------ Manners */

/* What to do beside other sound. Pure, so it can be tested without any. Tell it what happens; it answers with what should be heard. Times are seconds. */
export class Manners {
  constructor(o = {}) { this.o = { under: false, openWith: false, wait: 5, forget: 1800, ...o }; this.music = null; this.scene = null; this.other = undefined; this.held = 0; this.gone = 0; this.asked = false; }
  /* What Drift sees: undefined when it cannot tell, null when nothing plays, else { app, call }. */
  hears(other, now) {
    const was = this.other; this.other = other;
    if (other) { this.gone = 0; if ((this.music || this.scene) && !this.held && !(this.asked && !other.call)) this.held = now; } else { this.asked = false; if (was) this.gone = now; }
    return this.now(now);
  }
  opened(now) { if (this.o.openWith && this.other === null) { this.music = this.o.openWith.music || null; this.scene = this.o.openWith.scene || null; } return this.now(now); }
  /* The person pressed play here. That is being asked, so ours begins. beside: something else is playing too. It is never paused from here, only when the person says so. */
  music_(mood, now) { this.music = mood; const beside = !!(mood && this.other && !this.other.call); if (this.other?.call) this.held = mood || this.scene ? now : 0; else { this.held = 0; if (mood) this.asked = beside; } return { ...this.now(now), beside }; }
  /* Rain may lie softly under somebody else's music, but only when it is asked for while that plays. */
  scene_(want, now) { this.scene = want; if (this.other && !this.asked && want) { if (this.other.call) this.held = now; else { this.o.under = true; this.held = this.music ? now : 0; } } return this.now(now); }
  closed(now) { this.music = this.scene = null; this.held = 0; return this.now(now); }
  now(now) {
    if (this.held && !this.other && this.gone && now - this.gone >= this.o.wait) { if (now - this.held > this.o.forget) this.music = this.scene = null; this.held = 0; }
    const other = this.other, call = !!other?.call, free = !this.held;
    return { music: free ? this.music : null, scene: call ? null : free ? this.scene : other && this.o.under ? this.scene : null, level: other && !this.asked ? this.o.under ? .5 : 1 : 1, touch: call ? 'none' : other && !this.asked ? 'plain' : 'full', fade: this.held ? 1.2 : 3, resting: this.held ? other && other.app || 'soon' : null };
  }
}

/* Which mood fits the hour and the sky. */
export const moodFor = (hour, rain = false) => hour >= 22 || hour < 5 ? 'night' : rain ? 'rain' : hour < 12 ? 'morning' : hour < 17 ? 'afternoon' : 'evening';
export const DriftSound = { Kit, Composer, Engine, Player, Manners, NEEDS, MOODS, CHORDS, KEYS, PLACES, placesFor, gust, moodFor, makeup, rng };
globalThis.DriftSound = DriftSound;
