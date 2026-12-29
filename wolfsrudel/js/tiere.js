// Lebewesen: Bewegung, Haltung, Verhalten
import { Body, TIERE, ground } from './bild.js';
import { poseQuad, poseMammoth, clamp, lerp, damp, wrap, sstep, D } from './rechnen.js';
const R = Math.random;
export const ART = {
  wolf: { walk: 1.5, trot: 3.6, run: 9.4, hp: 100, rad: .45, acc: 3.2, turn: 3.4, foot: .058, kick: 0, fur: .06, eye: .85 },
  rentier: { walk: 1.3, trot: 4, run: 8.9, hp: 60, rad: .6, acc: 2.2, turn: 2.2, foot: .062, kick: 0, fur: .04, eye: 1.4 },
  baer: { walk: 1.5, trot: 3.4, run: 6.8, hp: 260, rad: .9, acc: 1.8, turn: 1.9, foot: .12, kick: 0, fur: .05, eye: 1.2 },
  mammut: { walk: 1.7, trot: 3.4, run: 6.4, hp: 620, rad: 1.55, acc: 1.1, turn: 1.0, foot: .24, kick: 1, fur: .085, eye: 2.6 }
};
export class Tier {
  constructor(w, kind, x, y, yaw = 0, o = {}) {
    this.w = w; this.kind = kind; this.A = ART[kind]; this.o = o; this.scale = o.scale || 1; this.name = o.name || ''; this.team = o.team || 'wild'; this.body = new Body(w.gfx, kind, o); this.x = x; this.y = y; this.yaw = yaw; this.z = ground(x, y); this.v = 0; this.phase = R(); this.maxhp = this.hp = (o.hp || this.A.hp); this.vx = this.vy = 0;
    this.want = 0; this.wyaw = yaw; this.freq = 1; this.gait = 'walk'; this.still = 1; this.t = R() * 50; this.dead = false; this.limp = 0; this.turn = 0; this.slope = 0; this.roll = 0; this.jaw = .15; this.headp = 0; this.heady = 0; this.crouch = 0; this.lunge = 0; this.air = 0; this.vz = 0; this.earb = 0; this.sit = 0; this.rear = 0; this.howl = 0; this.stun = 0; this.cool = R(); this.flash = 0; this.fade = 0; this.trunk = 0; this.trsw = 0; this.lift = 0; this.dz = 0; this.ear = .1; this.neckp = 0; this.tailp = 0; this.prev = {}; this.act = null; this.look = null; this.ai = null; this.T = {}; this.breath = R() * 2;
  }
  get r() { return this.A.rad * this.scale; }
  dist(b) { return Math.hypot(b.x - this.x, b.y - this.y); }
  to(b) { return Math.atan2(b.y - this.y, b.x - this.x); }
  face(b) { return Math.abs(wrap(this.to(b) - this.yaw)); }
  steer(x, y, v) { this.wyaw = Math.atan2(y - this.y, x - this.x); this.want = v; }
  hit(d, by, push = 0) {
    if (this.dead) return; this.hp -= d; this.flash = 1; this.hurtT = 0; this.by = by; if (push && by) { const a = by.to(this); this.vx += Math.cos(a) * push; this.vy += Math.sin(a) * push; if (this.kind === 'wolf' || this.kind === 'rentier') this.stun = Math.max(this.stun, .12 * push); }
    const h = this.z + this.A.eye * this.scale * .7; for (let i = 0; i < 5; i++) this.w.gfx.fx.puff(this.x, this.y, h, R() - .5, R() - .5, R(), .05, .28, .6, .22, .7);
    if (this.hp <= 0) { if (this.o.immortal) { this.hp = 1; this.down = 9; } else this.die(); }
  }
  die() { this.dead = true; this.hp = 0; this.want = 0; this.side = R() < .5 ? 1 : -1; this.w.onDeath?.(this); }
  hop(v = 3.4) { if (this.air <= 0 && !this.vz) { this.vz = v; } }
  bite(force) { this.act = { k: 'biss', t: 0, hit: false, f: force }; }
  update(dt) {
    const A = this.A, s = this.scale; this.t += dt; this.cool -= dt; this.stun = Math.max(0, this.stun - dt); this.flash = Math.max(0, this.flash - dt * 5); this.hurtT = (this.hurtT || 0) + dt; if (this.down > 0) { this.down -= dt; this.want = 0; if (this.down <= 0) this.hp = this.maxhp * .7; }
    const lame = this.dead || this.down > 0; let want = lame || this.stun ? 0 : this.want * (.55 + .45 * s); const dy = wrap(this.wyaw - this.yaw);
    // Drehen: langsam beim Rennen, auf der Stelle zügig
    const tr = A.turn * (this.v < 1 ? 1 : lerp(1, .55, clamp(this.v / A.run, 0, 1))) * (this.o.player ? 1.5 : 1), da = lame ? 0 : clamp(dy * 5, -tr, tr) * dt; if (want > .1 && Math.abs(dy) > 1.7) want *= .45; if (!this.noTurn) this.yaw = wrap(this.yaw + da); this.turn = damp(this.turn, clamp(da / Math.max(dt, .001) * .16, -.5, .5), 7, dt);
    this.v = want > this.v ? Math.min(want, this.v + A.acc * (this.o.player ? 2.6 : 1.6) * dt * (1 + 1.2 * (this.v < 2))) : Math.max(want, this.v - A.acc * (lame ? 5 : 3.4) * dt * (1 + (this.v > 5)));
    this.vx *= Math.exp(-5 * dt); this.vy *= Math.exp(-5 * dt); this.x += (Math.cos(this.yaw) * this.v + this.vx) * dt; this.y += (Math.sin(this.yaw) * this.v + this.vy) * dt; this.w.collide(this);
    if (this.vz || this.air > 0) { this.air += this.vz * dt; this.vz -= 13 * dt; if (this.air <= 0) { this.air = 0; this.vz = 0; this.w.gfx.fx.kick(this.x, this.y, ground(this.x, this.y), this.yaw, 5, false, 0); } }
    const gz = ground(this.x, this.y); this.z = damp(this.z, gz, 14, dt); const c = Math.cos(this.yaw), sn = Math.sin(this.yaw), L = this.kind === 'mammut' ? 1 : .5; this.slope = damp(this.slope, Math.atan((ground(this.x + c * L * s, this.y + sn * L * s) - ground(this.x - c * L * s, this.y - sn * L * s)) / (2 * L * s)), 8, dt);
    this.limp = damp(this.limp, lame ? 1 : 0, 4.2, dt); if (this.dead || this.down > 0) this.roll = damp(this.roll, (this.side || 1) * (this.kind === 'mammut' ? .32 : 1.35), 4, dt); else this.roll = damp(this.roll, clamp(-this.turn * this.v * .05, -.16, .16), 6, dt);
    if (this.kind === 'mammut') this.dz = damp(this.dz, this.dead ? -.78 : 0, 1.4, dt);
    this.doAct(dt); this.pose(dt); if (this.dead) this.fade += dt;
  }
  doAct(dt) { // kurze Aktionen mit Trefferprüfung
    const a = this.act; let jaw = this.panting ? .42 + .08 * Math.sin(this.t * 13) : .12, lunge = 0, rear = 0, lift = 0, trsw = Math.sin(this.t * .7) * .6, trunk = 0, headp = this.hpBase || 0, heady = 0, neckp = 0, earb = this.angry ? .7 : 0, sit = this.sitting ? 1 : 0, cr = this.sneak ? .13 : 0;
    if (this.look && !this.dead) { heady = clamp(wrap(Math.atan2(this.look.y - this.y, this.look.x - this.x) - this.yaw), -.9, .9); }
    if (this.angry) { jaw = Math.max(jaw, .5 + .1 * Math.sin(this.t * 17)); headp += .10; } if (this.sneak) { headp += .16; neckp += .22; }
    if (this.grazing) { neckp = this.kind === 'rentier' ? 1.0 : .5; headp = .5; jaw = .3 + .2 * Math.sin(this.t * 7); }
    if (this.howl > 0) { this.howl -= dt; const u = sstep(this.howl, 0, .5) * sstep(3 - this.howl, 0, .5); neckp = -.55 * u; headp = -.75 * u; jaw = lerp(jaw, 1, u); heady = 0; }
    if (a) {
      a.t += dt; const t = a.t;
      if (a.k === 'biss') { lunge = Math.sin(Math.PI * clamp(t / .38, 0, 1)); jaw = t < .16 ? 1.3 : t < .24 ? .1 : .3; if (!a.hit && t > .14) { a.hit = true; this.w.strike(this, a.f); } if (t > .42) this.act = null; }
      if (a.k === 'tatze') { rear = .95 * sstep(t, 0, .55) * (1 - sstep(t, .75, .95)); jaw = 1; if (!a.hit && t > .85) { a.hit = true; this.w.strike(this, 26); } if (t > 1.25) this.act = null; }
      if (a.k === 'stampf') { rear = .30 * sstep(t, 0, .7) * (1 - sstep(t, .85, 1.0)); lift = .7 * sstep(t, .1, .7) * (1 - sstep(t, .85, 1.0)); trunk = .6 * sstep(t, 0, .6); if (!a.hit && t > .98) { a.hit = true; this.w.strike(this, 34); } if (t > 1.5) this.act = null; }
      if (a.k === 'stoss') { const q = t / 1.1; heady = (a.s || 1) * lerp(-.75, .85, sstep(q, .25, .75)) * (1 - sstep(q, .8, 1)); headp = .34 * sstep(q, 0, .25) * (1 - sstep(q, .75, 1)); jaw = .6; if (!a.hit && q > .5) { a.hit = true; this.w.strike(this, 30); } if (q > 1) this.act = null; }
      if (a.k === 'ruf') { trunk = sstep(t, 0, .5) * (1 - sstep(t, 1.7, 2.2)); headp = -.35 * trunk; jaw = 1; if (t > 2.2) this.act = null; }
      if (a.k === 'bruell') { rear = .75 * sstep(t, 0, .6) * (1 - sstep(t, 1.5, 2)); jaw = 1.2; headp = -.2; if (t > 2.1) this.act = null; }
      if (a.k === 'fressen') { neckp = .75; headp = .6; jaw = .5 + .4 * Math.sin(t * 9); cr = .10; if (t > a.d) this.act = null; }
    }
    if (this.dead || this.down > 0) { jaw = .5; headp = heady = neckp = lunge = rear = lift = trunk = 0; sit = 0; cr = 0; trsw = 0; }
    const q = (k, v, s) => this[k] = damp(this[k], v, s, dt); q('jaw', jaw, 24); q('headp', headp, 9); q('heady', heady, 6); q('neckp', neckp, 7); q('lunge', lunge, 24); q('rear', rear, 16); q('lift', lift, 14); q('trunk', trunk, 7); q('trsw', trsw, 5); q('earb', earb, 8); q('sit', sit, 5); q('crouch', cr, 7); q('ear', this.angry ? .55 : .12, 5); q('tailp', this.angry ? 38 : this.howl > 0 ? -12 : 0, 5);
  }
  pose(dt) {
    const s = this.scale, v = this.v / s, mam = this.kind === 'mammut'; let g, f;
    if (mam) { g = v > 3.1 ? 'run' : 'walk'; f = g === 'run' ? lerp(.85, 1.32, sstep(v, 3, 6.6)) : lerp(.35, .72, sstep(v, 0, 3)); }
    else { const h = this.gait; g = v > (h === 'gallop' ? 4.6 : 5.4) ? 'gallop' : v > (h === 'walk' ? 2.2 : 1.8) ? 'trot' : 'walk'; f = g === 'gallop' ? lerp(1.95, 2.5, sstep(v, 5, 9)) : g === 'trot' ? lerp(1.35, 2.0, sstep(v, 2, 5)) : lerp(.65, 1.25, sstep(v, 0, 2.2)); if (this.kind !== 'wolf') f *= .84; }
    this.gait = g; this.freq = damp(this.freq, f / Math.sqrt(s), 8, dt); this.phase += this.freq * dt * (v > .12 || mam ? Math.min(1, v * 2.5 + (mam && v > .05 ? .3 : 0)) : 0); const still = v < .12 && !mam; this.still = damp(this.still, still ? 1 : 0, 9, dt);
    const c = Math.cos(this.yaw), sn = Math.sin(this.yaw), x = this.x, y = this.y, z = this.z, gr = (a, b) => (ground(x + (a * c - b * sn) * s, y + (a * sn + b * c) * s) - z) / s, amp = clamp(v / (mam ? 1.4 : 1.1), mam ? .02 : .12, 1), br = Math.sin(this.t * (this.panting ? 9 : 2.1)) * .006;
    const k = { phase: this.phase, speed: v, freq: this.freq, gait: g, still, jaw: this.jaw, headp: this.headp, heady: this.heady, neckp: this.neckp, turn: this.turn, tailp: this.tailp + (this.wag ? 14 * Math.sin(this.t * 14) : 0), amp, crouch: this.crouch - br, slope: this.slope, earb: this.earb, roll: this.roll, lunge: this.lunge, air: this.air / s, limp: this.limp, rear: this.rear, sit: this.sit, trunk: this.trunk, trsw: this.trsw, ear: this.ear, t: this.t, dz: this.dz, lift: this.lift, headr: 0 };
    let P = this.dead && this.limp > .985 && this.fade > 4 ? null : (mam ? poseMammoth : poseQuad)(TIERE[this.kind].joints, k, gr); if (P) { this.M = P[0]; this.F = P[1]; } const near = Math.hypot(x - this.w.gfx.cam.position.x, y - this.w.gfx.cam.position.y);
    if (P && near < 60 && !this.dead) for (const id in P[1]) { const q = P[1][id], p = this.prev[id]; if (p !== undefined && q[2] && !p && this.air <= 0) { const wx = x + (q[0] * c - q[1] * sn) * s, wy = y + (q[0] * sn + q[1] * c) * s, wz = ground(wx, wy); this.w.gfx.trail.add(wx, wy, this.yaw, this.A.foot * s, mam ? .12 : this.kind === 'baer' ? .08 : .055); if (v > 2.4 || mam) this.w.gfx.fx.kick(wx, wy, wz, this.yaw, Math.min(v, 9) * s, mam, 0); this.w.foot(this, mam); } this.prev[id] = q[2]; }
    // Atemwolke
    this.breath -= dt * (this.panting ? 2.4 : 1); if (this.breath < 0 && near < 26 && !this.dead && this.M) { this.breath = 1.9; const h = this.M.head, j = TIERE[this.kind].joints.head, R_ = h.R, o = [.24, 0, -.03], p = [0, 1, 2].map(i => h.R[i * 3] * j[0] + h.R[i * 3 + 1] * j[1] + h.R[i * 3 + 2] * j[2] + h.t[i] + R_[i * 3] * o[0] * (mam ? 2.5 : 1) + R_[i * 3 + 2] * o[2]); const wx = x + (p[0] * c - p[1] * sn) * s, wy = y + (p[0] * sn + p[1] * c) * s; for (let i = 0; i < 3; i++) this.w.gfx.fx.puff(wx, wy, z + p[2] * s, c * (.7 + this.v * .8) + (R() - .5) * .2, sn * (.7 + this.v * .8) + (R() - .5) * .2, .12, .03 * (mam ? 3 : 1), .22 * (mam ? 2.2 : 1) * s, 1.0 + R() * .5, .10, .75); }
    const fv = this.v * A_(this); this.body.u.uFlash.value = this.flash; if (this.M) this.body.update(this.M, x, y, z, this.yaw, [-fv * c - .10, -fv * sn - .03, 0]);
  }
  mouth() { return [this.x + Math.cos(this.yaw) * .9 * this.scale, this.y + Math.sin(this.yaw) * .9 * this.scale, this.z + .8 * this.scale]; }
  remove() { this.body.remove(); this.gone = true; }
}
const A_ = t => t.kind === 'mammut' ? .085 : .032;
