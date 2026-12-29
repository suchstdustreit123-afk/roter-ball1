// Gelände-Rauschen und Skelett-Animation: Portierung der Film-Skripte (noise.py, rig.py, wolf.py, mammoth.py)
export const D = Math.PI / 180, TP = Math.PI * 2;
export const clamp = (x, a, b) => x < a ? a : x > b ? b : x, lerp = (a, b, t) => a + (b - a) * t;
export const sstep = (x, a = 0, b = 1) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
export const wrap = a => { a = (a + Math.PI) % TP; return (a < 0 ? a + TP : a) - Math.PI; };
export const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const interp = (x, xs, ys) => { if (x <= xs[0]) return ys[0]; for (let i = 1; i < xs.length; i++) if (x <= xs[i]) return lerp(ys[i - 1], ys[i], (x - xs[i - 1]) / (xs[i] - xs[i - 1])); return ys[ys.length - 1]; };

function hash(x, y, s) { let n = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 1274126177)) >>> 0; n = Math.imul(n ^ (n >>> 13), 1274126177) >>> 0; return ((n ^ (n >>> 16)) & 0xffffff) / 16777215; }
function vnoise(x, y, s) {
  const X = Math.floor(x), Y = Math.floor(y); let a = x - X, b = y - Y; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10);
  return (hash(X, Y, s) * (1 - a) + hash(X + 1, Y, s) * a) * (1 - b) + (hash(X, Y + 1, s) * (1 - a) + hash(X + 1, Y + 1, s) * a) * b;
}
const C6 = Math.cos(.6), S6 = Math.sin(.6);
export function fbm(x, y, oct, seed) {
  let s = 0, a = 1, t = 0;
  for (let o = 0; o < oct; o++) { s += a * vnoise(x, y, seed + o * 17); t += a; a *= .5; const u = (x * C6 - y * S6) * 2.03 + 3.1; y = (x * S6 + y * C6) * 2.03 + 1.7; x = u; }
  return s / t;
}
export function rawHeight(x, y) {
  const h = (fbm(x * .035, y * .035, 3, 1) - .5) * 1.3 + (fbm(x * .16 + 5, y * .16, 3, 2) - .5) * .34, far = sstep(Math.hypot(x - 20, y), 60, 420);
  return h + (far ? far * (fbm(x * .006 + 7, y * .006, 4, 8) - .42) * 34 : 0);
}

// ---- 3x3-Matrizen, zeilenweise
const Rx = a => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, c, -s, 0, s, c]; };
const Ry = a => { const c = Math.cos(a), s = Math.sin(a); return [c, 0, s, 0, 1, 0, -s, 0, c]; };
const Rz = a => { const c = Math.cos(a), s = Math.sin(a); return [c, -s, 0, s, c, 0, 0, 0, 1]; };
const mm = (A, B) => { const o = new Array(9); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[i * 3 + j] = A[i * 3] * B[j] + A[i * 3 + 1] * B[j + 3] + A[i * 3 + 2] * B[j + 6]; return o; };
const mul = (...a) => a.reduce(mm);
const mv = (A, v) => [A[0] * v[0] + A[1] * v[1] + A[2] * v[2], A[3] * v[0] + A[4] * v[1] + A[5] * v[2], A[6] * v[0] + A[7] * v[1] + A[8] * v[2]];
const mtv = (A, v) => [A[0] * v[0] + A[3] * v[1] + A[6] * v[2], A[1] * v[0] + A[4] * v[1] + A[7] * v[2], A[2] * v[0] + A[5] * v[1] + A[8] * v[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mix3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
const aff = (R, jw, jr) => { const t = mv(R, jr); return { R, t: [jw[0] - t[0], jw[1] - t[1], jw[2] - t[2]] }; };
export const ap = (M, p) => add(mv(M.R, p), M.t);

function ik(A, P, F, a, b, c) {
  const d = mtv(P, sub(F, A)), dy0 = c[1] - a[1], r = Math.hypot(d[1], d[2]), h = Math.sqrt(Math.max(r * r - dy0 * dy0, 1e-6));
  const phi = Math.atan2(d[2], d[1]) - Math.atan2(-h, dy0), v1x = b[0] - a[0], v1z = b[2] - a[2], v2x = c[0] - b[0], v2z = c[2] - b[2], l1 = Math.hypot(v1x, v1z), l2 = Math.hypot(v2x, v2z);
  const dc = clamp(Math.hypot(d[0], h), Math.abs(l1 - l2) * 1.02 + 1e-4, (l1 + l2) * .997), al = Math.atan2(-h, d[0]), be = Math.acos(clamp((l1 * l1 + dc * dc - l2 * l2) / (2 * l1 * dc), -1, 1));
  const a1 = al - Math.sign(v1x * v2z - v1z * v2x) * be, ex = Math.cos(al) * dc - Math.cos(a1) * l1, ez = Math.sin(al) * dc - Math.sin(a1) * l1, B = mm(P, Rx(phi));
  return [mm(B, Ry(Math.atan2(v1z, v1x) - a1)), mm(B, Ry(Math.atan2(v2z, v2x) - Math.atan2(ez, ex)))];
}
function legcycle(ph, duty, L, lift, slope) {
  if (ph < duty) { const s = ph / duty; return [L * (.5 - s), 0, s, -1]; }
  const u = (ph - duty) / (1 - duty), m = -L / duty * (1 - duty) * slope, u2 = u * u, u3 = u2 * u;
  return [(2 * u3 - 3 * u2 + 1) * (-L / 2) + (u3 - 2 * u2 + u) * m + (-2 * u3 + 3 * u2) * (L / 2) + (u3 - u2) * m, lift * Math.sin(Math.PI * Math.pow(u, .85)), -1, u];
}
const frac = x => x - Math.floor(x);

const GQ = {
  gallop: { hL: 0, hR: .11, fL: .46, fR: .58, duty: .27, lf: .17, lh: .16 },
  trot: { hL: 0, hR: .5, fL: .5, fR: 0, duty: .45, lf: .11, lh: .09 },
  walk: { hL: 0, hR: .5, fL: .25, fR: .75, duty: .62, lf: .09, lh: .07 }
};
const K0 = { phase: 0, speed: 0, freq: 1, gait: 'walk', still: false, jaw: .3, headp: 0, heady: 0, neckp: 0, turn: 0, tailp: 0, amp: 1, crouch: 0, sink: .03, slope: 0, earb: 0, roll: 0, lunge: 0, air: 0, stance: 0, limp: 0, limpF: 0, rear: 0, sit: 0, trunk: 0, trsw: 0, headr: 0, ear: 0, t: 0, sway: 0, dz: 0, lift: 0 };

/** Vierbeiner (Wolf, Rentier, Bär), Koordinaten relativ zum Tier (Blick +x). ground(x,y) = Bodenhöhe relativ. */
export function poseQuad(J, kk, ground) {
  const k = { ...K0, ...kk }, g = GQ[k.gait], ph = frac(k.phase), M = {}, gal = k.gait === 'gallop', sc = J.femL[2] / .67, amp = k.amp;
  let flex = 0, bob, pit = 0, f1 = 0;
  if (gal) { flex = Math.cos(TP * (ph - .84)) * amp; bob = (.035 * Math.cos(TP * (ph - .30)) + .018 * Math.cos(2 * TP * (ph - .32))) * amp - .045; pit = -(5.5 * Math.cos(TP * (ph - .20))) * D * amp; f1 = (flex * 15 + 2) * D * (sc > 1.2 ? .75 : 1); }
  else if (k.gait === 'trot') { bob = .014 * Math.cos(2 * TP * (ph - .1)) * amp - .03; f1 = D * Math.sin(2 * TP * ph) * amp; }
  else bob = .006 * Math.cos(2 * TP * ph) * amp - .02;
  bob = bob * sc - k.crouch - k.limp * (J.sp1[2] - .15 * sc);
  pit -= k.sit * .72; const up = k.rear;
  const base = mul(Ry(pit - k.slope - up), Rx(k.roll)), org = [0, 0, bob + k.air - k.sit * .27 * sc], sway = 1.5 * Math.sin(TP * ph) * D * (gal ? 0 : 1) * amp;
  const set = (b, par, R) => { M[b] = aff(R, ap(M[par], J[b]), J[b]); };
  const piv = up || k.sit ? [J.femL[0], 0, J.femL[2]] : [J.sp1[0], 0, J.sp1[2]];
  M.sp1 = aff(base, add(add(org, add(piv, [gal ? .03 : 0, 0, flex * .022])), mv(base, sub(J.sp1, piv))), J.sp1);
  set('sp2', 'sp1', mul(base, Rz(k.turn * .5 + sway), Ry(f1 * .9 - k.lunge * .3)));
  const Rh = mul(base, Rz(-k.turn * .5 - sway), Ry(-f1 * 1.35)); M.hips = aff(Rh, ap(M.sp1, J.sp1), J.sp1);
  const live = 1 - k.limp, nk = -(f1 * .9) + pit * -.8;
  set('neck', 'sp2', mul(M.sp2.R, Rz(k.turn * .4 + k.heady * .45), Ry(live * (nk * .7 + (gal ? 12 : 6) * D - k.headp * .55 + 3 * D * Math.sin(TP * (ph - .1)) * amp - k.lunge * .4 + k.neckp + up * .55))));
  const lvl = mul(k.limp > .5 ? base : Rx(k.roll * .3), Rz(k.turn * .9 + k.heady), Ry(live * (-k.headp - k.lunge * .2 + 2 * D * Math.sin(TP * (ph + .1)) * amp + (gal ? 6 * D : 0) + k.neckp * .35 - up * .25)));
  set('head', 'neck', lvl); set('jaw', 'head', mm(lvl, Ry(24 * D * (k.jaw - 1))));
  for (const [s, y] of [['L', 1], ['R', -1]]) { const e = (k.earb * 55 + 3 * Math.sin(TP * ph + y)) * D; set('ear' + s, 'head', mul(lvl, Ry(-e), Rx(y * e * .3))); }
  let ta = Rh; const bt = gal ? -52 : k.gait === 'trot' ? -22 : -8;
  for (let i = 1; i < 5; i++) {
    const w = (gal ? 9 : 4) * Math.sin(TP * (ph - .1 * i)) * amp;
    ta = mul(ta, Ry(((i === 1 ? -bt : gal ? 6 : 0) + w + (i === 1 ? k.tailp : k.tailp * .2)) * D * live), Rz(5 * Math.sin(TP * (ph - .15 * i) + 1 + k.t * 1.7) * D + k.turn * -.2)); set('tail' + i, i === 1 ? 'hips' : 'tail' + (i - 1), ta);
  }
  const L = k.speed / Math.max(k.freq, .1) * g.duty, feet = {};
  for (const [s, y] of [['L', 1], ['R', -1]]) for (const fr of [1, 0]) {
    const id = (fr ? 'f' : 'h') + s, jt = J[(fr ? 'ftoe' : 'htoe') + s], jm = J[(fr ? 'mc' : 'mt') + s], p = frac(k.phase - g[id]);
    let fx = 0, lz = 0, ss = .5, u = -1;
    if (k.still) fx = k.stance * (fr ? 1 : -1) + .03 * sc * y * (fr ? 1 : -1); else[fx, lz, ss, u] = legcycle(p, g.duty, L, (fr ? g.lf : g.lh) * amp * sc, .55);
    const cx = gal ? (fr ? J.humL[0] - .035 : J.femL[0] + .04) : jt[0] + .02, yo = y * (gal ? .68 : .82) * Math.abs(jt[1]);
    let w = [cx + fx + (gal ? .03 : 0) + (fr ? -k.sit * .10 * sc : k.sit * .24 * sc), yo, 0]; w[2] = ground(w[0], w[1]) - k.sink + lz + jt[2] + k.air;
    if (fr && k.lift && y > 0) w[2] += k.lift;
    let a, toe;
    if (k.still) a = 2 - (fr ? 0 : k.sit * -35);
    else if (gal) a = fr ? (u < 0 ? interp(ss, [0, .5, 1], [-22, 8, 42]) : interp(u, [0, .15, .42, .75, 1], [42, 85, 118, 35, -22])) : (u < 0 ? interp(ss, [0, .5, 1], [-2, 12, 48]) : interp(u, [0, .2, .5, .8, 1], [48, 72, 62, 14, -2]));
    else a = (fr ? (u < 0 ? interp(ss, [0, .6, 1], [-10, 6, 30]) : interp(u, [0, .35, .75, 1], [30, 75, 15, -10])) : (u < 0 ? interp(ss, [0, .6, 1], [-6, 4, 28]) : interp(u, [0, .35, .8, 1], [28, 42, 4, -6]))) * Math.min(1, amp + .1);
    toe = u < 0 ? interp(ss, [0, .7, 1], [-8, 0, 18]) : interp(u, [0, .25, .7, 1], [18, 70, 25, -8]);
    let Rm = Ry(a * D), Rt = Ry(toe * D); const lm = Math.max(k.limp, fr ? Math.max(k.limpF, sstep(up, .15, .5)) : 0);
    if (lm > .01) { const B = fr ? M.sp2 : M.hips, rest = ap(B, add(jt, fr ? [up ? .22 : .08, 0, .12 * sc * (1 + up)] : [-.10, 0, .10 * sc])); w = mix3(w, rest, lm); if (lm > .5) { Rm = mm(B.R, Ry(up ? 1.0 : .3)); Rt = Rm; } }
    let pr, A, n;
    if (fr) { set('scap' + s, 'sp2', mm(M.sp2.R, Ry(interp(fx, [-.45, .45], [16, -20]) * D))); pr = M.sp2.R; A = ap(M['scap' + s], J['hum' + s]); n = ['hum', 'rad', 'mc', 'ftoe']; }
    else { pr = Rh; A = ap(M.hips, J['fem' + s]); n = ['fem', 'tib', 'mt', 'htoe']; }
    const [Ra, Rb] = ik(A, pr, add(w, mv(Rm, sub(jm, jt))), J[n[0] + s], J[n[1] + s], jm);
    M[n[0] + s] = aff(Ra, A, J[n[0] + s]); set(n[1] + s, n[0] + s, Rb); set(n[2] + s, n[1] + s, Rm); set(n[3] + s, n[2] + s, Rt); feet[id] = [w[0], w[1], u < 0 && !k.air && lm < .3 ? 1 : 0];
  }
  return [M, feet];
}

const GM = { walk: { hL: 0, fL: .22, hR: .5, fR: .72, duty: .62, lift: .22 }, run: { hL: 0, fL: .20, hR: .5, fR: .70, duty: .44, lift: .42 } };
const TA0 = [8, 2, -2, -5, -8, -12, -18], TA1 = [-34, -72, -104, -124, -128, -114, -92];
export function poseMammoth(J, kk, ground) {
  const k = { ...K0, sink: .10, gait: 'walk', ...kk }, g = GM[k.gait] || GM.walk, run = k.gait === 'run', ph = k.phase, M = {}, amp = k.amp, S = Math.sin, t = k.t;
  const bob = (run ? .075 : .03) * Math.cos(2 * TP * (ph - .12)) * amp - (run ? .09 : .05) + k.dz, rol = (run ? 3.2 : 2) * S(TP * (ph - .05)) * D * amp, pit = (run ? 2.4 : 1) * S(2 * TP * (ph - .05)) * D * amp;
  const base = mul(Ry(pit - k.slope - k.rear), Rx(rol + k.sway + k.roll)), org = [0, 0, bob], set = (b, par, R) => { M[b] = aff(R, ap(M[par], J[b]), J[b]); };
  const piv = k.rear ? [-.9, 0, 1.6] : J.sp1; M.sp1 = aff(base, add(add(org, piv), mv(base, sub(J.sp1, piv))), J.sp1); const ys = 3 * S(TP * (ph - .1)) * D * amp;
  set('sp2', 'sp1', mul(base, Rz(k.turn * .4 + ys), Ry(-pit * .5))); M.hips = aff(mm(base, Rz(-k.turn * .4 - ys)), ap(M.sp1, J.sp1), J.sp1);
  const hb = (run ? 4.5 : 2.5) * S(2 * TP * (ph - .22)) * D * amp;
  set('neck', 'sp2', mul(M.sp2.R, Rz(k.turn * .3 + k.heady * .45), Ry(-k.headp * .45 + hb * .5), Rx(k.headr * .3))); set('head', 'neck', mul(Rz(k.turn * .6 + k.heady), Ry(-k.headp + hb - k.rear * .4), Rx(k.headr + rol * .4 + k.roll * .7)));
  const RH = M.head.R; set('jaw', 'head', mm(RH, Ry(28 * D * k.jaw)));
  for (const [s, y] of [['L', 1], ['R', -1]]) { const e = k.ear + .22 * S(TP * 2 * ph - .8) * amp + .05 * S(1.7 * t + y); set('ear' + s, 'head', mm(RH, Rz(-y * (.05 + Math.max(e, -.05) * .9)))); }
  const hang = Rz(k.turn * .6 + k.heady * .9), tr = k.trunk;
  for (let i = 0; i < 7; i++) {
    const sw = (3 + 2.2 * i) * S(TP * (ph * 2 - .09 * i)) * amp * (1 - .6 * tr) * (run ? 1.2 : .7) + (2 + 1.2 * i) * S(1.3 * t - .5 * i) * (1 - .5 * tr);
    const lat = (2 + 1.6 * i) * S(TP * (ph - .1 * i)) * amp + k.trsw * (i + 1) * 4 + (1.5 + i) * S(.9 * t - .6 * i + 1), w = Math.min(i / 3, 1) * (1 - tr * .8);
    set('tr' + (i + 1), i ? 'tr' + i : 'head', mul(hang, Rx(lat * D), Ry((TA0[i] * (1 - tr) + TA1[i] * tr + sw) * D + (-k.headp + hb) * (1 - w) * .8)));
  }
  let Rt = M.hips.R; for (const i of [1, 2]) { Rt = mul(Rt, Ry((6 * S(2 * TP * (ph - .1 * i)) + (run ? 14 : 0)) * D), Rx((10 * S(TP * ph - .6 * i) * amp + 6 * S(1.1 * t)) * D)); set('tail' + i, i === 1 ? 'hips' : 'tail1', Rt); }
  const L = k.speed / Math.max(k.freq, .1) * g.duty, feet = {};
  for (const [s, y] of [['L', 1], ['R', -1]]) for (const fr of [1, 0]) {
    const id = (fr ? 'f' : 'h') + s, n = fr ? ['hum', 'rad', 'ff'] : ['fem', 'tib', 'hf'], jm = J[n[2] + s], e = [fr ? .74 : -1.08, y * (fr ? .42 : .40), 0];
    const [fx, lz, ss, u] = legcycle(frac(ph - g[id]), g.duty, L, g.lift * amp * (fr ? 1 : .8), .45), w = [e[0] + fx - (k.dz < -.3 ? (fr ? .25 : -.15) * -k.dz : 0), y * .36, 0];
    w[2] = ground(w[0], w[1]) - k.sink + lz + (fr && y > 0 ? k.lift : 0);
    let a = (u < 0 ? interp(ss, [0, .55, 1], [-6, 0, 26]) : interp(u, [0, .3, .7, 1], [26, fr ? 52 : 38, 8, -6])) * Math.min(amp, 1) + (fr && y > 0 ? k.lift * 70 : 0) + (k.dz < -.3 ? -k.dz * 55 : 0);
    const Rf = Ry(a * D), pr = (fr ? M.sp2 : M.hips).R, A = ap(M[fr ? 'sp2' : 'hips'], J[n[0] + s]), [Ra, Rb] = ik(A, pr, add(w, mv(Rf, sub(jm, e))), J[n[0] + s], J[n[1] + s], jm);
    M[n[0] + s] = aff(Ra, A, J[n[0] + s]); set(n[1] + s, n[0] + s, Rb); set(n[2] + s, n[1] + s, Rf); feet[id] = [w[0], w[1], u < 0 && !(fr && y > 0 && k.lift > .05) ? 1 : 0];
  }
  return [M, feet];
}
