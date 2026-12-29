// Welt: Orte, Zusammenstöße, Verhalten von Rudel, Beute und Gegnern
import { ground, SUN } from './bild.js';
import { Tier } from './tiere.js';
import { clamp, lerp, wrap, rng, sstep } from './rechnen.js';
const R = Math.random;
export const ORT = { bau: { x: 0, y: 0 }, huegel: { x: 58, y: -34 }, herde: { x: 128, y: 74 }, ebene: { x: -70, y: -196 }, rand: 385 };
export const WEIDEN = [ORT.herde, { x: -150, y: 90 }, { x: 160, y: -120 }, { x: -40, y: 215 }];
const FREI = [[0, 0, 30], [58, -34, 16], [128, 74, 40], [-70, -196, 62], [-150, 90, 34], [160, -120, 34], [-40, 215, 34]];
export const FLACH = [{ x: 0, y: 0, r0: 16, r1: 46, h: .1 }];
const HOEHLE = [[-8.6, 9.4, 2.5, .3, .85, 1.25], [-.2, 11.4, 2.4, 1.9, .85, 1.3], [-5.2, 17.6, 3.2, 4.0, 1.1, 1.3], [-4.4, 12.4, 2.9, 2.75, 1.5, .55, 2.9], [-11.6, 12.4, 1.9, 5.2, 1, 1], [2.6, 15.4, 2.1, .8, 1, .9], [-9.0, 6.2, .8, 2.2, 1, .8], [2.2, 10.2, .7, 1.2, 1, .8], [8.5, 9.5, 1.1, 3.3, 1, .8], [-15.5, 7.5, 1.0, 4.4, 1, .8], [9.5, -8.5, .8, 1.4, 1, .7], [-12, -7, .6, 3.4, 1, .7]];
export class Welt {
  constructor(gfx, ton, places) {
    this.gfx = gfx; this.ton = ton; this.tiere = []; this.grid = new Map(); const r = rng(21), free = (x, y, m = 0) => FREI.every(f => Math.hypot(x - f[0], y - f[1]) > f[2] + m) && Math.hypot(x, y) < 505;
    this.trees = places.filter(p => free(p[0], p[1])).map(([x, y, s], i) => ({ x, y, s, r: i * 2.4, v: i % 4 })); this.rocks = HOEHLE.map(([x, y, s, q, w, h, z]) => ({ x, y, s, r: q, w, h, up: z || 0 }));
    for (let i = 0; i < 190; i++) { const x = (r() - .5) * 820, y = (r() - .5) * 820, s = .28 + .9 * r() ** 2.4; if (free(x, y, -12) && Math.hypot(x, y) > 24) this.rocks.push({ x, y, s, r: r() * 6.28, w: 1, h: .8 + .3 * r(), up: 0 }); }
    for (const t of this.trees) this.put(t, .24 * t.s + .12); for (const t of this.rocks) if (!t.up) this.put(t, t.s * 1.05);
  }
  place() { for (const t of this.trees) t.z = ground(t.x, t.y) - .25; for (const t of this.rocks) t.z = ground(t.x, t.y) + (t.up || t.s * .12); }
  put(o, rad) { const k = (Math.floor(o.x / 8) + 200) * 1000 + Math.floor(o.y / 8) + 200; if (!this.grid.has(k)) this.grid.set(k, []); this.grid.get(k).push({ x: o.x, y: o.y, r: rad }); }
  near(x, y, f) { const X = Math.floor(x / 8) + 200, Y = Math.floor(y / 8) + 200; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const o of this.grid.get((X + i) * 1000 + Y + j) || []) f(o); }
  blocked(x, y) { let b = false; this.near(x, y, o => { if (Math.hypot(o.x - x, o.y - y) < o.r + .25) b = true; }); return b; }
  collide(t) {
    this.near(t.x, t.y, o => { const dx = t.x - o.x, dy = t.y - o.y, d = Math.hypot(dx, dy) || .01, m = o.r + t.r * .7; if (d < m) { t.x = o.x + dx / d * m; t.y = o.y + dy / d * m; if (t.kind !== 'mammut') t.v *= .97; } });
    if (t.dead) return; for (const b of this.tiere) if (b !== t && !b.gone && Math.abs(b.x - t.x) < 4) { const mb = b.kind === 'mammut' || b.kind === 'baer' || b.dead; let px = b.x, py = b.y; if (b.kind === 'mammut') { const c = Math.cos(b.yaw), s = Math.sin(b.yaw), u = clamp((t.x - b.x) * c + (t.y - b.y) * s, -1, 1.1); px += c * u; py += s * u; } const dx = t.x - px, dy = t.y - py, d = Math.hypot(dx, dy) || .01, m = (t.kind === 'mammut' ? 1 : t.r) + (b.kind === 'mammut' ? 1.0 : b.r) * (b.dead ? .5 : .9); if (d < m) { const k = (t.kind === 'mammut' && !mb ? 0 : mb ? 1 : .5) * (m - d) / d; t.x += dx * k; t.y += dy * k; } }
    const d = Math.hypot(t.x, t.y); if (d > ORT.rand + 60) { t.x *= (ORT.rand + 60) / d; t.y *= (ORT.rand + 60) / d; }
  }
  add(kind, x, y, yaw, o) { const t = new Tier(this, kind, x, y, yaw, o); this.tiere.push(t); return t; }
  clean() { this.tiere = this.tiere.filter(t => !t.gone); }
  foes(t) { return this.tiere.filter(b => !b.dead && !b.gone && !(b.down > 0) && b.team !== t.team && b.team !== 'wild' && !b.flees && !b.zahm); }
  nearest(t, l) { let b = null, m = 1e9; for (const q of l) { const d = t.dist(q); if (d < m) { m = d; b = q; } } return b; }
  foot(t, big) { if (big) { this.shake(t, .05); if (t.v > 3 || R() < .5) this.ton.play('stampfen', { x: t.x, y: t.y, v: .22 + .04 * t.v, r: 14 }); } else if (t.o.player) this.ton.play('schritt' + (1 + (R() * 3 | 0)), { v: .07 + .02 * t.v }); }
  shake(t, a) { const c = this.gfx.cam.position, d = Math.hypot(c.x - t.x, c.y - t.y); this.bump = Math.max(this.bump || 0, a * clamp(1 - d / 32, 0, 1)); }
  /** Abstand der Schnauze zum Körper des Ziels */
  reach(t, b) { let px = b.x, py = b.y, r = b.r; if (b.kind === 'mammut') { const c = Math.cos(b.yaw), s = Math.sin(b.yaw), u = clamp((t.x - b.x) * c + (t.y - b.y) * s, -1.1, 1.3); px += c * u; py += s * u; r = 1; } return Math.hypot(px - t.x, py - t.y) - r - t.r; }
  /** Treffer zum Zeitpunkt des Zuschnappens */
  strike(t, f) {
    if (t.kind === 'wolf') {
      const L = this.tiere.filter(b => b !== t && !b.dead && !b.gone && !b.zahm && b.team !== t.team && (t.team === 'fremd' ? b.team === 'rudel' : true)); let best = null, m = t.o.player ? 1.35 : 1.1;
      for (const b of L) { const d = this.reach(t, b); if (d < m && (b.kind === 'mammut' || t.face(b) < 1.35)) { m = d; best = b; } }
      if (!best) { if (t.o.player) this.ton.play('wusch', { v: .4 }); return; }
      const a = Math.abs(wrap(Math.atan2(t.y - best.y, t.x - best.x) - best.yaw)); let k = 1; if (best.kind === 'mammut') k = a > 1.9 ? 1.5 : a > 1 ? 1 : .3; else if (a > 1.9) k = 1.3;
      best.hit(f * k, t, best.kind === 'wolf' ? 2.4 : 0); this.ton.play('biss', { x: best.x, y: best.y, v: t.o.player ? .8 : .4 }); if (best.kind === 'wolf' && R() < .5) this.ton.play('winseln', { x: best.x, y: best.y, v: .35 }); if (t.o.player) { this.bump = Math.max(this.bump || 0, .07); this.onBite?.(best, k); } return;
    }
    const stomp = t.act?.k === 'stampf', rad = stomp ? 5.2 : t.kind === 'mammut' ? 5.0 : 2.7; if (stomp) { this.ton.play('treffer', { x: t.x, y: t.y, r: 22 }); this.shake(t, .30); for (let i = 0; i < 9; i++) { const a = i / 9 * 6.28; this.gfx.fx.kick(t.x + Math.cos(t.yaw) * 1.4 + Math.cos(a) * 1.2, t.y + Math.sin(t.yaw) * 1.4 + Math.sin(a) * 1.2, ground(t.x, t.y), a, 8, true, 0); } } else this.ton.play('wusch', { x: t.x, y: t.y, v: .8, r: 16 });
    const cx = t.x + Math.cos(t.yaw) * (stomp ? 1.2 : 0), cy = t.y + Math.sin(t.yaw) * (stomp ? 1.2 : 0); for (const b of this.tiere) if (b.team === 'rudel' && !b.dead && !(b.down > 0)) { const d = Math.hypot(b.x - cx, b.y - cy); if (d < rad && (stomp || t.face(b) < .95) && !(b.air > .25)) { b.hit(b.o.player ? f : f * .5, t, stomp ? 5 : 8); this.ton.play('treffer', { x: b.x, y: b.y, v: .7 }); if (b.o.player) this.bump = .3; else this.ton.play('winseln', { x: b.x, y: b.y, v: .5 }); } }
  }
  avoid(t, x, y, v) { // einfache Ausweichhilfe um Bäume und Felsen
    let a = Math.atan2(y - t.y, x - t.x); const L = Math.min(5, 1.5 + t.v * .5, Math.hypot(x - t.x, y - t.y)); for (const o of [0, .5, -.5, 1, -1, 1.5, -1.5]) if (!this.blocked(t.x + Math.cos(a + o) * L, t.y + Math.sin(a + o) * L)) { a += o; break; } t.wyaw = a; t.want = v;
  }
  think(dt) { for (const t of this.tiere) { if (t.dead || t.gone || t.o.player) continue; if (t.down > 0 || t.regie) continue; t.ai && this[t.ai](t, dt); } }

  // ---- Rudel
  folgen(t, dt) {
    const p = this.spieler, q = t.slot || 0, foes = this.foes(t).filter(b => b.dist(t) < 26 || b.dist(p) < 20); t.angry = false; t.sitting = false; const mode = this.angriff > 0;
    const prey = mode && this.beute && !this.beute.dead ? this.beute : null, foe = this.nearest(t, foes), z = (foe && (foe.kind !== 'mammut' || mode)) ? foe : prey; if (z) { this.jagen(t, z, dt, 5.5); return; }
    const a = (p.v > .6 ? p.yaw : (t.aYaw ??= R() * 6)) + Math.PI + (q - 1.5) * .62, r = 3 + (q % 2) * 1.7, x = p.x + Math.cos(a) * r, y = p.y + Math.sin(a) * r, d = Math.hypot(x - t.x, y - t.y); t.sneak = p.sneak && d < 12; t.panting = p.v > 6;
    if (d > 70) { const s = 34; t.x = p.x - Math.cos(this.camYaw) * s + R() * 4; t.y = p.y - Math.sin(this.camYaw) * s + R() * 4; }
    if (d > 1.3 || p.v > .8) this.avoid(t, x, y, d > 14 ? 9.9 : d > 5 ? Math.max(p.v * 1.12, 4) : d > 1 ? Math.max(p.v * (d > 2.5 ? 1.08 : .97), 1.1) : p.v * .9); else { t.want = 0; t.look = p; if (p.v > .2) t.aYaw = undefined; }
  }
  jagen(t, z, dt, dmg) { // von hinten und von der Seite angreifen
    t.angry = true; t.panting = true; t.sneak = false; const n = t.slot || 0, big = z.kind === 'mammut' || z.kind === 'baer'; const a = z.yaw + Math.PI + (n - 1.5) * (big ? .62 : .35), rr = big ? (t.cool > .5 ? z.r + 3 : z.r + .5) : .6, x = z.x + Math.cos(a) * rr, y = z.y + Math.sin(a) * rr, d = this.reach(t, z); if (big && z.act && (z.act.k === 'stampf' || z.act.k === 'tatze') && d < 5) { this.avoid(t, t.x * 2 - z.x, t.y * 2 - z.y, 7); return; }
    if (d < 1.0 && t.cool <= 0 && (big || t.face(z) < 1)) { t.wyaw = t.to(z); t.bite(dmg); t.cool = 1.5 + R() * 1.6; if (R() < .3) this.ton.play(R() < .5 ? 'bellen' : 'knurren2', { x: t.x, y: t.y, v: .35 }); }
    if (d < .7 && z.v < 1) { t.wyaw = t.to(z); t.want = 0; } else this.avoid(t, x, y, Math.hypot(x - t.x, y - t.y) > 4 ? 9.7 : Math.max(z.v * 1.03, 2.6));
  }
  lager(t, dt) { // Leben am Bau
    const foe = this.nearest(t, this.foes(t).filter(b => b.dist(t) < 30)); if (foe && t.scale > .6) { t.sitting = false; this.jagen(t, foe, dt, 5.5); return; } t.angry = t.panting = t.sneak = false;
    t.wait = (t.wait ?? R() * 4) - dt; if (t.wait < 0) { t.wait = 5 + R() * 9; t.goal = R() < .5 ? { x: (R() - .5) * 15 - 1, y: (R() - .6) * 13 } : null; t.sitz = R() < .6; } const p = this.spieler; t.look = p && t.dist(p) < 14 ? p : null;
    if (t.goal && Math.hypot(t.goal.x - t.x, t.goal.y - t.y) > 1) { t.sitting = false; this.avoid(t, t.goal.x, t.goal.y, 1.4); } else { t.goal = null; t.want = 0; t.sitting = t.sitz; }
  }
  welpe(t, dt) {
    const foe = this.nearest(t, this.foes(t).filter(b => b.dist(t) < 34)); t.look = null; t.sitting = false; if (foe) { t.wag = false; const h = { x: -4.8 + (t.slot || 0) * 1.1, y: 10.6 }; const d = Math.hypot(h.x - t.x, h.y - t.y); t.sneak = d < 1.5; d > .8 ? (this.avoid(t, h.x, h.y, 5), t.wyaw = Math.atan2(h.y - t.y, h.x - t.x)) : (t.want = 0, t.wyaw = t.to(foe)); return; }
    t.sneak = false; t.wag = true; t.wait = (t.wait ?? R() * 3) - dt; if (t.wait < 0) { t.wait = 1.2 + R() * 3; const p = this.spieler, m = p && t.dist(p) < 16 && Math.hypot(p.x, p.y) < 22 ? p : { x: 0, y: 1 }, a = R() * 6.28, r = 1.4 + R() * 4; t.goal = { x: m.x + Math.cos(a) * r, y: m.y + Math.sin(a) * r, v: R() < .5 ? 4.5 : 1.6 }; if (R() < .3) t.hop(2.2); if (R() < .12) this.ton.play('bellen2', { x: t.x, y: t.y, v: .22, p: 1.75 }); }
    if (t.goal && Math.hypot(t.goal.x - t.x, t.goal.y - t.y) > .8) this.avoid(t, t.goal.x, t.goal.y, t.goal.v); else { t.want = 0; t.sitting = R() < .5; t.look = this.spieler; }
  }
  // ---- Beute
  grasen(t, dt) {
    const p = this.spieler; let d = 1e9, th = null; for (const b of this.tiere) if (b.team === 'rudel' && !b.dead) { const q = b.dist(t), hear = b.sneak ? 6.5 : b.v > 5 ? 34 : b.v > 1 ? 19 : 12; if (q < hear && q < d) { d = q; th = b; } } const pd = p.dist(t);
    if (t.flucht > 0) {
      t.grazing = false; t.look = null; t.flucht -= dt; t.lauf = (t.lauf || 0) + dt; const v = lerp(8.7, 6.1, sstep(t.lauf, 5, 20)) * (t.weak ? .86 : 1) * (.72 + .28 * t.hp / t.maxhp); const b = this.nearest(t, this.tiere.filter(b => b.team === 'rudel' && !b.dead)); let a = b && b.dist(t) < 40 ? Math.atan2(t.y - b.y, t.x - b.x) : t.yaw; const m = Math.hypot(t.x, t.y); if (m > 300) { const h = Math.atan2(-t.y, -t.x); a += wrap(h - a) * sstep(m, 300, 370); } a += Math.sin(t.t * .8 + (t.slot || 0)) * .35; this.avoid(t, t.x + Math.cos(a) * 9, t.y + Math.sin(a) * 9, v); if (d < 24 || pd < 26) t.flucht = Math.max(t.flucht, 2.5); if (t.flucht <= 0) t.heim = { x: t.x, y: t.y }; return;
    }
    t.lauf = Math.max(0, (t.lauf || 0) - dt * .6); if (th) { for (const b of this.tiere) if (b.ai === 'grasen' && !b.dead && b.dist(t) < 26) { b.flucht = 6 + R() * 3; } this.ton.play('ren', { x: t.x, y: t.y, v: .5, r: 18 }); this.onFlucht?.(t); return; }
    const near = pd < (p.sneak ? 15 : 34); t.alarm = clamp((t.alarm || 0) + (near ? dt * (p.sneak ? .25 : .9) : -dt * .5), 0, 1); t.look = t.alarm > .3 ? p : null; t.grazing = t.alarm < .3 && t.want === 0; t.wait = (t.wait ?? R() * 5) - dt; const h = t.heim ||= { x: t.x, y: t.y }; if (t.wait < 0) { t.wait = 5 + R() * 8; t.goal = R() < .55 ? { x: h.x + (R() - .5) * 16, y: h.y + (R() - .5) * 16 } : null; } if (t.goal && t.alarm < .3 && Math.hypot(t.goal.x - t.x, t.goal.y - t.y) > 1) this.avoid(t, t.goal.x, t.goal.y, 1.1); else { t.want = 0; t.goal = null; }
  }
  // ---- Gegner
  feind(t, dt) {
    if (t.flees) { t.angry = false; t.panting = true; const m = Math.hypot(t.x, t.y) || 1; this.avoid(t, t.x + t.x / m * 20, t.y + t.y / m * 20, 9.4); if (t.dist(this.spieler) > 75 || m > 420) t.remove(); return; }
    t.angry = true; const L = this.tiere.filter(b => b.team === 'rudel' && !b.dead && !(b.down > 0)); if (!t.ziel || t.ziel.dead || t.ziel.down > 0 || (t.neu = (t.neu || 0) - dt) < 0) { t.neu = 3 + R() * 3; t.ziel = R() < .42 ? this.spieler : this.nearest(t, L.filter(b => (b.scale > .6 || t.tapfer) && b !== this.spieler)) || this.spieler; } if (t.by?.o.player && t.hurtT < .3) t.ziel = t.by; const z = t.ziel; if (!z) return; const d = this.reach(t, z);
    if (d < .75 && t.cool <= 0 && t.face(z) < .8) { t.bite(z.scale < .6 ? 5 : z.o.player ? 8 : 6); t.cool = 1.5 + R() * 1.5; t.umkreis = .8 + R() * 1.2; if (R() < .5) this.ton.play('knurren', { x: t.x, y: t.y, v: .5 }); }
    if (t.umkreis > 0) { t.umkreis -= dt; const a = z.to(t) + ((t.slot || 0) % 2 ? .8 : -.8); this.avoid(t, z.x + Math.cos(a) * 3.6, z.y + Math.sin(a) * 3.6, 4.4); t.look = z; } else if (d < .45) { t.want = 0; t.wyaw = t.to(z); } else { this.avoid(t, z.x, z.y, d > 7 ? 7.6 : 4.8); if (d < 3) t.wyaw = t.to(z); }
  }
  baer(t, dt) {
    if (t.flees) { t.angry = false; const m = Math.hypot(t.x, t.y) || 1; this.avoid(t, t.x + t.x / m * 20, t.y + t.y / m * 20, 6.6); if (t.dist(this.spieler) > 75 || m > 420) t.remove(); return; }
    t.angry = true; const L = this.tiere.filter(b => b.team === 'rudel' && !b.dead && !(b.down > 0) && b.scale > .6); if (!t.ziel || t.ziel.down > 0 || (t.neu = (t.neu || 0) - dt) < 0) { t.neu = 5 + R() * 3; t.ziel = R() < .65 ? this.spieler : this.nearest(t, L) || this.spieler; } const z = t.ziel, d = this.reach(t, z); if (t.act) { t.want = 0; if (t.act.t < .6) t.wyaw = t.to(z); return; }
    if (t.cool <= 0 && d < 1.3 && t.face(z) < .7) { t.act = { k: 'tatze', t: 0 }; t.cool = 2.3 + R(); this.ton.play('baer', { x: t.x, y: t.y, v: .8, r: 16 }); return; } if (t.cool <= 0 && t.hp < t.maxhp * .55 && !t.wut) { t.wut = true; t.act = { k: 'bruell', t: 0 }; t.cool = 2.4; this.ton.play('baer', { x: t.x, y: t.y, p: .8, r: 22 }); this.shake(t, .15); return; }
    if (d < .7) { t.want = 0; t.wyaw = t.to(z); } else this.avoid(t, z.x, z.y, d > 5 ? 6.4 : t.wut ? 4.4 : 3.2);
  }
  mammut(t, dt) {
    if (t.phaseM === 'zieht') { t.want = 1.5; const g = t.weg; if (g) this.avoid(t, g.x, g.y, 1.4); return; }
    if (t.phaseM === 'flucht') { t.ear = .4; const c = ORT.ebene, a = Math.atan2(t.y - c.y, t.x - c.x) + .55; this.avoid(t, c.x + Math.cos(a) * 40, c.y + Math.sin(a) * 40, 6.2 * (.8 + .2 * t.hp / t.maxhp)); return; }
    if (t.phaseM === 'kampf') {
      t.angry = true; const p = this.spieler, L = this.tiere.filter(b => b.team === 'rudel' && !b.dead && !(b.down > 0) && b.scale > .6); if (!t.ziel || t.ziel.down > 0 || (t.neu = (t.neu || 0) - dt) < 0) { t.neu = 6; t.ziel = R() < .7 ? p : this.nearest(t, L) || p; } const z = t.ziel, d = this.reach(t, z); if (t.act) { t.want = 0; if (t.act.k === 'stoss' && t.act.t < .4) t.wyaw = t.to(z); else t.wyaw = t.yaw; return; }
      if (t.cool <= 0) { const nah = L.filter(b => this.reach(t, b) < 2.2).length; if (d < 3.4 && t.face(z) < .7) { t.act = { k: 'stoss', t: 0, s: R() < .5 ? 1 : -1 }; t.cool = 2.8 + R() * 1.3; return; } if (nah >= 2 || d < 2.5) { t.act = { k: 'stampf', t: 0 }; t.cool = 3.4 + R() * 1.6; this.ton.play('trompeten2', { x: t.x, y: t.y, v: .7, r: 24 }); return; } if (R() < .25) { t.act = { k: 'ruf', t: 0 }; t.cool = 3; this.ton.play('trompeten', { x: t.x, y: t.y, r: 26 }); return; } t.cool = .8; }
      t.wyaw = t.to(z); t.want = t.face(z) < .6 && d > 2.5 ? (t.hp < t.maxhp * .3 ? 5 : 2.4) : .5;
    }
  }
}
