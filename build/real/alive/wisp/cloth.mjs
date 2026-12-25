// The small steps of the sheet, worked out by Node because it is ten times faster than numpy. Started by cloth.py:
//   node cloth.mjs JOB.json      reads the arrays and the wishes for every step, writes the pictures it was asked for
import fs from 'node:fs'
const job = JSON.parse(fs.readFileSync(process.argv[2])), {M, N, dt, wish, tips, floor} = job
const read = f => {const b = fs.readFileSync(job.dir + '/' + f); return new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4)}
const rest = read('rest.f32'), across = read('across.f32'), down = read('down.f32'), hold = read('hold.f32'), low = read('low.f32'), slv = read('sleeve.f32'), O = read(job.name + '.in'), P = M * N
const hand = [read('hand0.f32'), read('hand1.f32')]      // for each point of the mitten: which point, x, y, z on a ball, weight
const x = Float64Array.from(read(job.name + '.start')), old = new Float64Array(3 * P), v = new Float64Array(3 * P), nor = new Float64Array(3 * P)
const [MID, WIDE, DEEP, HIGH, LOW] = job.head
// ---- what holds the cloth together: pairs of points, how far apart, how strongly. kind 1 only pushes.
const A = [], B = [], D = [], K = [], Q = [], R1 = [], R2 = []; let let1 = 0, let2 = 0
const at = (j, i) => j * N + (i + N) % N
const link = (a, b, d, k, q, c = -1) => {A.push(a); B.push(b); D.push(d); K.push(k * .5); Q.push(q); R1.push(c < 0 ? 0 : slv[c]); R2.push(c < 0 ? 0 : slv[P + c])}
for (const q of [0, 1]) for (let j = q; j + 1 < M; j += 2) for (let i = 0; i < N; i++) link(at(j, i), at(j + 1, i), down[j * N + i], .95, 0)
for (const q of [0, 1]) for (let j = 0; j < M; j++) for (let i = q; i < N; i += 2) link(at(j, i), at(j, i + 1), across[j * N + i], .95, 0, j * N + i)
for (const s of [1, -1]) for (const q of [0, 1]) for (let j = q; j + 1 < M; j += 2) for (let i = 0; i < N; i++) {
  const c = s > 0 ? i : (i + N - 1) % N, w = (across[j * N + c] + across[(j + 1) * N + c]) / 2, d = (down[j * N + i] + down[j * N + (i + s + N) % N]) / 2; link(at(j, i), at(j + 1, i + s), Math.hypot(w, d), job.shear, 0, j * N + c)}
for (let q = 0; q < 4; q++) for (let j = 0; j < M; j++) for (let i = q; i < N; i += 4) link(at(j, i), at(j, i + 2), (across[j * N + i] + across[j * N + (i + 1) % N]) * .985, job.bend, 1, j * N + i)
for (let q = 0; q < 4; q++) for (let j = q; j + 2 < M; j += 4) for (let i = 0; i < N; i++) link(at(j, i), at(j + 2, i), (down[j * N + i] + down[(j + 1) * N + i]) * .985, job.bend * .7, 1)
for (let q = 0; q < 2; q++) for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) if (((i / 5 | 0) & 1) === q && i % 5 === 0) link(at(j, i), at(j, i + 5), (across[j * N + i] * 5) * .93, job.bend * .6, 1)
const a_ = Int32Array.from(A, i => 3 * i), b_ = Int32Array.from(B, i => 3 * i), d_ = Float64Array.from(D), k_ = Float64Array.from(K), q_ = Uint8Array.from(Q), r1 = Float64Array.from(R1), r2 = Float64Array.from(R2), E = a_.length
function links(big) {
  for (let e = 0; e < E; e++) {
    const a = a_[e], b = b_[e], dx = x[b] - x[a], dy = x[b + 1] - x[a + 1], dz = x[b + 2] - x[a + 2], l = Math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9, r = d_[e] * big * (1 + r1[e] * let1 + r2[e] * let2); let c = l - r
    if (q_[e] && c > 0) continue
    c *= k_[e] / l; x[a] += dx * c; x[a + 1] += dy * c; x[a + 2] += dz * c; x[b] -= dx * c; x[b + 1] -= dy * c; x[b + 2] -= dz * c}}
function normals() {
  for (let j = 0; j < M; j++) {const u = Math.max(0, j - 1) * N, w = Math.min(M - 1, j + 1) * N
    for (let i = 0; i < N; i++) {const p = 3 * (j * N + i), a = 3 * (u + i), b = 3 * (w + i), c = 3 * (j * N + (i + N - 1) % N), d = 3 * (j * N + (i + 1) % N)
      const ax = x[b] - x[a], ay = x[b + 1] - x[a + 1], az = x[b + 2] - x[a + 2], bx = x[d] - x[c], by = x[d + 1] - x[c + 1], bz = x[d + 2] - x[c + 2]
      const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx, l = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9); nor[p] = nx * l; nor[p + 1] = ny * l; nor[p + 2] = nz * l}}}
// ---- cloth does not go through itself: points that come too near push each other away
const CELL = job.thick, table = new Int32Array(1 << 15), next = new Int32Array(P)
function apart() {
  const H = table.length - 1, h = (a, b, c) => (Math.imul(a, 73856093) ^ Math.imul(b, 19349663) ^ Math.imul(c, 83492791)) & H; table.fill(-1)
  for (let i = 0; i < P; i++) {const g = h(Math.floor(x[3 * i] / CELL), Math.floor(x[3 * i + 1] / CELL), Math.floor(x[3 * i + 2] / CELL)); next[i] = table[g]; table[g] = i}
  for (let i = 0; i < P; i++) {const p = 3 * i, cx = Math.floor(x[p] / CELL), cy = Math.floor(x[p + 1] / CELL), cz = Math.floor(x[p + 2] / CELL), ji = i / N | 0
    if (ji < 14) continue
    for (let u = -1; u < 2; u++) for (let w = -1; w < 2; w++) for (let t = -1; t < 2; t++) for (let k = table[h(cx + u, cy + w, cz + t)]; k >= 0; k = next[k]) {
      if (k <= i) continue
      const q = 3 * k, dx = x[q] - x[p], dy = x[q + 1] - x[p + 1], dz = x[q + 2] - x[p + 2], d2 = dx * dx + dy * dy + dz * dz; if (d2 >= CELL * CELL || d2 < 1e-12) continue
      const jk = k / N | 0; let di = Math.abs(i % N - k % N); di = Math.min(di, N - di); if (di * di + (ji - jk) * (ji - jk) < 20) continue
      const l = Math.sqrt(d2), c = .18 * (CELL - l) / l; x[p] -= dx * c; x[p + 1] -= dy * c; x[p + 2] -= dz * c; x[q] += dx * c; x[q + 1] += dy * c; x[q + 2] += dz * c}}}
// ---- one step
const f32 = new Float32Array(3 * P), out = fs.openSync(job.dir + '/' + job.name + '.out', 'w'), steps = O.length / wish; let shot = 0
const W = job.at
for (let n = 0; n <= steps; n++) {
  while (shot < job.shots.length && job.shots[shot] === n) {f32.set(x); fs.writeSync(out, Buffer.from(f32.buffer)); shot++}
  if (n === steps) break
  const o = n * wish, g = k => O[o + k], big = g(0), S = g(1), fat = 1 / Math.sqrt(S), ax = g(2), ay = g(3), az = g(4), T = O.subarray(o + 5, o + 14), wx = g(14), wy = g(15), wz = g(16), air = g(17), heavy = g(18), press = g(19), whirl = g(20)
  normals()
  for (let i = 0; i < P; i++) {
    const p = 3 * i, l = low[i / N | 0], X = x[p], Y = x[p + 1], Z = x[p + 2]; let ux = wx, uy = wy, uz = wz
    for (let w = W.waves; w < W.waves + 32; w += 8) if (g(w)) {const s = Math.sin(g(w + 1) * X + g(w + 2) * Y + g(w + 3) * Z - g(w + 7)) * g(w) * l; ux += s * g(w + 4); uy += s * g(w + 5); uz += s * g(w + 6)}
    const rx = ux - v[p], ry = uy - v[p + 1], rz = uz - v[p + 2], nx = nor[p], ny = nor[p + 1], nz = nor[p + 2], c = (rx * nx + ry * ny + rz * nz), k = dt * air, m = press * dt * (.25 + .75 * l) + c * 4.6 * k
    v[p] += rx * .9 * k + nx * m + Y * whirl * dt * l; v[p + 1] += ry * .9 * k + ny * m - X * whirl * dt * l; v[p + 2] += rz * .9 * k + nz * m - 62 * heavy * dt
    for (let q = 0; q < 3; q++) {v[p + q] *= 1 - .5 * dt; old[p + q] = x[p + q]; x[p + q] += v[p + q] * dt}}
  let1 = g(W.sleeve); let2 = g(W.sleeve + 1); links(big)
  if (job.thick && n % 3 === 0) apart()
  // the head inside, and the part of the sheet that lies on the face
  if (g(21) > 0) {const h = g(22) * .16
    for (let i = 0; i < P; i++) {
      const p = 3 * i, X = x[p] - ax, Y = x[p + 1] - ay, Z = x[p + 2] - az, k = hold[i]; let a = X * T[0] + Y * T[3] + Z * T[6], b = X * T[1] + Y * T[4] + Z * T[7], c = X * T[2] + Y * T[5] + Z * T[8] - MID * big
      const sx = WIDE * fat * big, sy = DEEP * fat * big, sz = (c > 0 ? HIGH : LOW) * S * big, l = Math.sqrt((a / sx) ** 2 + (b / sy) ** 2 + (c / sz) ** 2)
      if (l < 1 && l > 1e-6) {a /= l; b /= l; c /= l; c += MID * big; x[p] = a * T[0] + b * T[1] + c * T[2] + ax; x[p + 1] = a * T[3] + b * T[4] + c * T[5] + ay; x[p + 2] = a * T[6] + b * T[7] + c * T[8] + az}
      if (k > .002) {a = rest[p] * fat * big; b = rest[p + 1] * fat * big; c = ((rest[p + 2] - MID) * S + MID) * big; const w = k * h; x[p] += (a * T[0] + b * T[1] + c * T[2] + ax - x[p]) * w; x[p + 1] += (a * T[3] + b * T[4] + c * T[5] + ay - x[p + 1]) * w; x[p + 2] += (a * T[6] + b * T[7] + c * T[8] + az - x[p + 2]) * w}}}
  // the arms
  for (let s = 0; s < 2; s++) {const h = W.hands + s * 19; if (!g(h)) continue
    const cx = g(h + 1), cy = g(h + 2), cz = g(h + 3), qx = g(h + 4), qy = g(h + 5), qz = g(h + 6), r0 = g(h + 7) * big, gx = cx - qx, gy = cy - qy, gz = cz - qz, g2 = gx * gx + gy * gy + gz * gz, R = O.subarray(o + h + 8, o + h + 17), size = g(h + 17) * job.mitten * big, firm = g(h + 18)
    if (g2 > .5) for (let i = 0; i < P; i++) {const p = 3 * i, a = x[p] - qx, b = x[p + 1] - qy, c = x[p + 2] - qz, t = Math.min(.97, Math.max(0, (a * gx + b * gy + c * gz) / g2)), nx = a - t * gx, ny = b - t * gy, nz = c - t * gz, l2 = nx * nx + ny * ny + nz * nz; if (l2 < r0 * r0 && l2 > 1e-9) {const k = (r0 / Math.sqrt(l2) - 1) * .6; x[p] += nx * k; x[p + 1] += ny * k; x[p + 2] += nz * k}}
    const H = hand[s]; for (let i = 0; i < H.length; i += 5) {const p = 3 * H[i], a = H[i + 1] * size, b = H[i + 2] * size, c = H[i + 3] * size, w = H[i + 4] * .45 * firm; x[p] += (cx + a * R[0] + b * R[3] + c * R[6] - x[p]) * w; x[p + 1] += (cy + a * R[1] + b * R[4] + c * R[7] - x[p + 1]) * w; x[p + 2] += (cz + a * R[2] + b * R[5] + c * R[8] - x[p + 2]) * w}}
  // tied together at the hem
  const kn = W.knot; if (g(kn) > 0) for (let j = 0; j < M; j++) {const w = Math.exp(-(((j - g(kn + 4)) / 2.6) ** 2)) * g(kn) * .5; if (w > .002) for (let i = 0; i < N; i++) {const p = 3 * (j * N + i), t = i / N * 2 * Math.PI, r = g(kn + 5) * (1 + .35 * Math.cos(11 * t)); x[p] += (g(kn + 1) + r * Math.sin(t) - x[p]) * w; x[p + 1] += (g(kn + 2) - r * Math.cos(t) * .8 - x[p + 1]) * w; x[p + 2] += (g(kn + 3) + (g(kn + 4) - j) * .3 - x[p + 2]) * w}}
  if (g(W.floor) > 0) for (let i = 0; i < P; i++) if (x[3 * i + 2] < floor) x[3 * i + 2] = floor
  if (g(23) > 0) {const c = Math.cos(g(27)), s = Math.sin(g(27)); for (let j = 0; j < 2; j++) for (let i = 0; i < N; i++) {const p = 3 * (j * N + i), a = rest[p], b = rest[p + 1]; x[p] = a * c - b * s + g(24); x[p + 1] = a * s + b * c + g(25); x[p + 2] = g(26) - .3 * j}}
  const tw = g(W.tip); if (tw > 0) for (let j = 0; j < tips; j++) for (let i = 0; i < N; i++) {const p = 3 * (j * N + i), q = W.tip + 1 + 3 * j; x[p] += (g(q) + rest[p] - x[p]) * tw; x[p + 1] += (g(q + 1) + rest[p + 1] - x[p + 1]) * tw; x[p + 2] += (g(q + 2) - x[p + 2]) * tw}
  let worst = 0
  for (let p = 0; p < 3 * P; p += 3) {let a = (x[p] - old[p]) / dt, b = (x[p + 1] - old[p + 1]) / dt, c = (x[p + 2] - old[p + 2]) / dt; const l = Math.sqrt(a * a + b * b + c * c); if (l > 140) {const k = 140 / l; a *= k; b *= k; c *= k} if (l > worst) worst = l; v[p] = a; v[p + 1] = b; v[p + 2] = c}
  if (!(worst < 1e6)) {console.log('BURST at step', n); process.exit(3)}
}
fs.closeSync(out); if (process.env.TELL) {const u = process.cpuUsage(); console.error('cpu', (u.user + u.system) / 1000 / steps, 'ms a step')}
