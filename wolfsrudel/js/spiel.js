// Wolfsrudel: Ablauf, Steuerung, Kamera, Oberfläche
import { T, Gfx, QUAL, loadAnimals, buildHeight, ground, SUN } from './bild.js';
import { Welt, ORT, FLACH } from './welt.js';
import { Ton } from './ton.js';
import { geschichte, KAPITEL } from './geschichte.js';
import { clamp, lerp, damp, wrap, sstep, D } from './rechnen.js';
const $ = s => document.querySelector(s), par = new URLSearchParams(location.search), R = Math.random;
const get = async f => { let w; for (let i = 0; i < 4; i++) { if (i) await new Promise(r => setTimeout(r, 400 * 2 ** i)); try { const r = await fetch(f); if (r.ok) return await r.arrayBuffer(); w = 'Status ' + r.status; } catch (e) { w = e.message; } } throw Object.assign(new Error(`${f}: ${w}`), { art: 'netz' }); };
const tex = async n => {
  const blob = new Blob([await get(`data/${n}.webp`)], { type: 'image/webp' }); let t;
  try { t = new T.Texture(await createImageBitmap(blob, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' })); t.flipY = false; }
  catch { const i = new Image(), u = URL.createObjectURL(blob); await new Promise((ok, no) => { i.onload = ok; i.onerror = () => no(Object.assign(new Error('Bild ' + n), { art: 'bild' })); i.src = u; }); t = new T.Texture(i); } // ältere Browser
  t.needsUpdate = true; return t;
};
const RAT = {
  webgl: 'Der Browser gibt die 3D-Grafik (WebGL 2) nicht frei. Am PC: Schalte in den Browser-Einstellungen unter „System“ die Grafikbeschleunigung ein und starte den Browser neu. Am Handy: Öffne den Link direkt in Chrome oder Safari statt in einer App. Beim iPhone muss der Blockierungsmodus aus sein.',
  netz: 'Eine Spieldatei kam nicht an. Prüfe deine Verbindung und versuch es noch einmal.', bild: 'Dieser Browser kann die Bilder des Spiels nicht lesen. Aktualisiere ihn oder nimm einen anderen.',
  verloren: 'Das Gerät hat die 3D-Grafik angehalten, meist wegen zu wenig Speicher. Schließ andere Tabs und versuch es noch einmal.', sonst: 'Beim Start ist etwas schiefgegangen. Versuch es noch einmal.'
};
function panne(e) { // echten Grund zeigen
  console.error(e); if (panne.da) return; panne.da = true; const S = window.spiel; S.state = 'aus'; document.body.classList.remove('kino'); $('#hud').hidden = $('#touch').hidden = $('#ladebalken').hidden = $('#start').hidden = true; $('#blende').classList.remove('an'); $('#titel').classList.remove('weg'); $('#lade').hidden = false; $('#lade').textContent = RAT[e.art] || RAT.sonst; $('#grund').textContent = 'Grund: ' + String(e.message || e).slice(0, 260); $('#panne').hidden = false; $('#nochmal').onclick = () => location.reload();
}
const merk = { lies() { try { return JSON.parse(localStorage.getItem('wolfsrudel') || '{}'); } catch { return {}; } }, setz(o) { this.d = { ...this.d, ...o }; try { localStorage.setItem('wolfsrudel', JSON.stringify(this.d)); } catch { } } }; merk.d = merk.lies();
export const NAMEN = [{ name: 'Graupelz', tint: [1.02, 1.02, 1.08], scale: 1.08 }, { name: 'Nebel', tint: [1.45, 1.42, 1.40] }, { name: 'Asche', tint: [.62, .62, .68] }, { name: 'Runa', tint: [1.12, .92, .74], scale: .96 }];

class Spiel {
  constructor() { this.time = 0; this.keys = new Set(); this.stick = [0, 0]; this.camYaw = 1.1; this.camPitch = .13; this.camD = 4.4; this.free = 0; this.state = 'laden'; this.waits = []; this.ausdauer = 100; this.satt = merk.d.satt ?? 80; this.ton = new Ton(); this.kap = merk.d.kap || 0; this.tag = merk.d.tag || 1; this.auto = false; }
  async laden() {
    const touch = matchMedia('(pointer:coarse)').matches; this.touch = touch; let q = par.get('q') || merk.d.q || (touch ? 'mittel' : 'hoch'); if (!QUAL[q]) q = 'mittel'; this.qname = q; const lb = $('#ladebalken b'), P = x => lb.style.width = Math.round(x * 100) + '%';
    this.gfx = new Gfx($('#bild'), q); $('#bild').addEventListener('webglcontextlost', () => panne(Object.assign(new Error('WebGL-Kontext verloren'), { art: 'verloren' }))); const js = async f => JSON.parse(new TextDecoder().decode(await get(f))); this.w = new Welt(this.gfx, this.ton, await js('data/baeume.json')); await buildHeight(p => P(p * .55), FLACH); this.w.place(); await loadAnimals(await js('data/tiere.json'), get); P(.75);
    await this.gfx.load(get, tex, this.w.trees, this.w.rocks, (x, y) => Math.hypot(x, y - 6) < 10); P(.95); this.w.onFlucht = () => { }; this.w.onDeath = t => { if (t.kind === 'rentier') this.ton.play('treffer', { x: t.x, y: t.y, v: .4 }); }; await document.fonts?.ready; P(1);
  }
  aufstellen() { // Spieler, Rudel, Welpen
    const w = this.w; for (const t of w.tiere) t.remove(); w.clean(); const p = this.p = w.spieler = w.add('wolf', 1.5, -4, 1.1, { player: true, team: 'rudel', name: 'Du', tint: [1.18, 1.08, .98] }); this.rudel = NAMEN.map((n, i) => { const t = w.add('wolf', -4 + i * 2.6, 1.5 + (i % 2) * 2.5, R() * 6, { ...n, team: 'rudel', immortal: true }); t.slot = i; t.ai = 'lager'; return t; });
    this.welpen = [0, 1].map(i => { const t = w.add('wolf', i * 1.4 - .5, 3.5, R() * 6, { team: 'rudel', scale: .44, fur: 1.15, tint: i ? [1.2, 1.05, .9] : [.75, .75, .8], hp: 70, immortal: true, name: i ? 'Flocke' : 'Kiesel' }); t.slot = i; t.ai = 'welpe'; return t; }); w.angriff = 0; w.beute = null; this.ziel(); this.marker = null;
  }
  rudelAI(ai) { for (const t of this.rudel) { t.ai = ai; t.regie = false; t.sitting = false; } }
  versammeln(x, y, a = 0) { const p = this.p; Object.assign(p, { x, y, yaw: a, wyaw: a, v: 0, hp: 100, down: 0, dead: false }); p.z = ground(x, y); this.camYaw = a; this.rudel.forEach((t, i) => { const b = a + Math.PI + (i - 1.5) * .6, r = 3.2 + i % 2; Object.assign(t, { x: x + Math.cos(b) * r, y: y + Math.sin(b) * r, yaw: a, v: 0, down: 0, hp: t.maxhp }); t.z = ground(t.x, t.y); }); }

  // ---- Ablaufhilfen für die Geschichte (Zeit läuft mit dem Spiel)
  until(f, lim = 1e9) { return new Promise((ok, no) => this.waits.push({ f, ok, no, t: this.time + lim })); }
  sleep(s) { const t = this.time + s; return this.until(() => this.time >= t); }
  abbruch() { const w = this.waits; this.waits = []; for (const q of w) q.no('abbruch'); }
  sag(t, d) { const e = $('#untertitel'); if (t) { e.innerHTML = t; e.classList.add('an'); this.sagEnd = this.time + (d || 1.6 + t.length * .055); } else { e.classList.remove('an'); this.sagEnd = 0; } }
  async rede(...l) { for (const t of l) { this.sag(t); await this.sleep(1.9 + t.length * .055); } }
  hinweis(t, d = 3) { const e = $('#hinweis'); if (t) { if (e.dataset.t !== t) { e.dataset.t = t; e.innerHTML = t; } e.classList.add('an'); this.hinEnd = this.time + d; } else { e.classList.remove('an'); this.hinEnd = 0; } }
  ziel(a = '', b = '') { $('#zieltitel').textContent = a; $('#zieltext').innerHTML = b; }
  async kapitel(t) { const e = $('#kapitel'); e.firstElementChild.textContent = t; e.classList.add('an'); await this.sleep(3.2); e.classList.remove('an'); }
  async blende(f) { $('#blende').classList.add('an'); await this.sleep(.75); f && await f(); await this.sleep(.15); $('#blende').classList.remove('an'); }
  kino(f, stop = true) { this.cine = f; document.body.classList.toggle('kino', !!f); if (f && stop) { this.p.want = 0; this.cineT = this.time; } if (!f) this.camInit = false; }
  taste(k) { return this.touch ? { biss: '„Beißen“', heulen: '„Heulen“', schleichen: '„Schleichen“', sprung: '„Sprung“' }[k] : { biss: '<kbd>E</kbd>', heulen: '<kbd>Q</kbd>', schleichen: '<kbd>C</kbd>', sprung: '<kbd>Leertaste</kbd>' }[k]; }
  sichern(o) { merk.setz({ satt: Math.round(this.satt), ...o }); }

  // ---- Handlungen des Spielers
  biss() {
    const p = this.p; if (this.cine || p.down > 0 || p.act || p.stun > 0 || this.state !== 'spiel') return; const k = this.kadaver(); if (k) { p.act = { k: 'fressen', t: 0, d: 3.2 }; p.wyaw = p.to(k); this.frisst = k; this.ton.play('biss', { v: .3 }); this.ton.play('biss', { v: .25, t: 1.1 }); this.ton.play('biss', { v: .25, t: 2.2 }); return; }
    if (this.ausdauer < 6) { this.hinweis('Zu erschöpft. Lauf kurz langsamer.', 1.6); return; } this.ausdauer -= 6; const L = this.w.tiere.filter(b => b.team !== 'rudel' && !b.dead && !b.zahm && this.w.reach(p, b) < 3.6 && p.face(b) < 1.5), z = this.w.nearest(p, L); if (z) { p.wyaw = p.to(z); p.yaw += clamp(wrap(p.wyaw - p.yaw), -.8, .8); } const s = z ? clamp(this.w.reach(p, z) * 5, 0, 9) : 3; p.vx += Math.cos(p.yaw) * s; p.vy += Math.sin(p.yaw) * s; p.bite(15); if (R() < .4) this.ton.play('knurren2', { v: .4 });
  }
  sprung() { const p = this.p; if (this.cine || p.down > 0 || p.air > 0 || p.stun > 0 || this.state !== 'spiel') return; if (this.ausdauer < 12) return this.hinweis('Zu erschöpft für einen Sprung.', 1.4); this.ausdauer -= 12; p.act = null; p.hop(4.1); const m = this.input(), a = m[2] ? m[3] : p.yaw; p.vx += Math.cos(a) * 6.5; p.vy += Math.sin(a) * 6.5; this.ton.play('wusch', { v: .3, p: .8 }); }
  heulen() {
    const p = this.p; if (this.cine || p.howl > 0 || p.down > 0 || this.heulCd > 0 || this.state !== 'spiel') return; p.howl = 3; this.heulCd = 11; this.geheult = this.time; this.ton.play('heulen1', { v: .8 }); this.rudel.forEach((t, i) => { if (!(t.down > 0)) this.ton.play(i % 2 ? 'heulen2' : 'heulen3', { x: t.x, y: t.y, v: .35, t: 1.1 + i * .45, r: 26 }); });
    if (this.rudel[0].ai === 'folgen') { this.w.angriff = 15; const z = this.w.nearest(p, this.w.tiere.filter(b => !b.dead && b.team !== 'rudel' && !b.zahm && b.dist(p) < 60 && (b.kind !== 'rentier' || true)).map(b => b)); if (z) { this.w.beute = z.kind === 'rentier' ? this.w.nearest(p, this.w.tiere.filter(b => b.kind === 'rentier' && !b.dead && b.dist(p) < 60)) : null; this.hinweis('Das Rudel greift an!', 2.2); } }
  }
  schleichen(v = !this.p.sneak) { if (this.state === 'spiel') this.p.sneak = v; }
  kadaver() { const p = this.p; return this.w.nearest(p, this.w.tiere.filter(b => b.dead && b.fade > 1 && !b.leer && p.dist(b) < b.r + 1.7)); }
  input() { let x = this.stick[0], y = this.stick[1]; const k = this.keys; if (k.has('KeyW') || k.has('ArrowUp')) y += 1; if (k.has('KeyS') || k.has('ArrowDown')) y -= 1; if (k.has('KeyA') || k.has('ArrowLeft')) x -= 1; if (k.has('KeyD') || k.has('ArrowRight')) x += 1; const m = Math.min(1, Math.hypot(x, y)); return [x, y, m > .12 ? m : 0, this.camYaw + Math.atan2(-x, y)]; }

  // ---- Simulation
  update(dt) {
    const w = this.w, p = this.p; this.time += dt; if (this.sagEnd && this.time > this.sagEnd) this.sag(); if (this.hinEnd && this.time > this.hinEnd) this.hinweis(); this.heulCd = Math.max(0, (this.heulCd || 0) - dt); w.angriff = Math.max(0, w.angriff - dt); w.camYaw = this.camYaw;
    if (p && this.state === 'spiel') {
      if (!this.cine) {
        const [, , m, a] = this.input(), renn = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.stickRun) && m > .3 && !p.sneak && this.puste !== 1; const hungrig = this.satt < 15 ? .88 : 1; if (this.keys.has('ShiftLeft') || this.stickRun) { if (p.sneak && m) p.sneak = false; }
        p.want = p.act?.k === 'fressen' || p.howl > .4 ? 0 : m ? (p.sneak ? 1.7 * m : renn ? 9.4 * hungrig : (this.touch ? lerp(1.3, 5, sstep(m, .2, .95)) : 4.6)) : 0; if (m && p.want) p.wyaw = a; if (p.act?.k === 'fressen' && m > .5 && p.act.t > .4) p.act = null; const d = renn && p.v > 5; this.ausdauer = clamp(this.ausdauer + (d ? -7.5 : p.v > 3 ? 9 : 17) * dt * (d ? 1 : this.satt < 15 ? .6 : 1), 0, 100); if (this.ausdauer <= 0) this.puste = 1; if (this.ausdauer > 22) this.puste = 0; p.panting = p.v > 6 || this.ausdauer < 35; p.angry = w.foes(p).some(b => b.dist(p) < 14 && !b.zahm);
      }
      this.satt = Math.max(0, this.satt - dt * (this.kap >= KAPITEL ? .16 : .07)); if (p.hurtT > 6 && !(p.down > 0)) p.hp = Math.min(p.maxhp, p.hp + (this.satt > 15 ? 4.5 : 1.5) * dt); if (p.hurtT < dt * 1.5) { this.hurt = 1; }
      if (this.frisst && p.act?.k !== 'fressen') this.frisst = null; if (this.frisst && p.act.t > 2.6) { this.frisst.leer = true; this.frisst = null; this.satt = Math.min(100, this.satt + 55); p.hp = Math.min(p.maxhp, p.hp + 40); this.gefressen = this.time; }
      if (p.hp <= 0 && !this.tot) { this.tot = true; p.hp = 0; p.dead = false; p.down = 1e9; this.niederlage?.(); }
    }
    w.think(dt); for (const t of w.tiere) if (!t.gone) t.update(dt); if (p) p.dead = false; w.clean(); this.hurt = Math.max(0, (this.hurt || 0) - dt * 1.4);
    this.tick?.(dt); const q = this.waits; this.waits = []; for (const s of q) { let v; try { v = s.f(); } catch (e) { s.no(e); continue; } if (v || this.time > s.t) s.ok(v); else this.waits.push(s); }
    if (p) { const kampf = w.foes(p).some(b => b.dist(p) < 45) || w.tiere.some(b => b.flucht > 0 && b.dist(p) < 45); this.kampf = damp(this.kampf || 0, kampf ? 1 : 0, 1.2, dt); this.ton.mix(.55, this.state === 'titel' ? .5 : .34 * (1 - this.kampf), this.kampf > .25 ? .5 : 0); }
  }
  kamera(dt) {
    const g = this.gfx, p = this.p; if (this.cine) { const c = this.cine(this.time - this.cineT); g.setCam(c[0], c[1], c[2] || 45); this.camV = [0, 0, 0]; return c[3] || [p.x, p.y, p.z]; }
    const k = this.keys, rt = (k.has('Comma') ? 1 : 0) - (k.has('Period') ? 1 : 0); this.camYaw += rt * dt * 2; this.free = Math.max(0, this.free - dt); const [, , m, a] = this.input(); if (!this.free && m > .3 && p.v > .8) { const d = wrap(p.yaw - this.camYaw); if (Math.abs(d) < 2.5) this.camYaw = wrap(this.camYaw + d * Math.min(1, dt * (this.touch ? 1.5 : 1.1) * Math.min(1, p.v / 4))); this.camPitch = damp(this.camPitch, .13, .5, dt); }
    const big = this.w.tiere.some(b => (b.kind === 'mammut' || b.kind === 'baer') && !b.dead && b.dist(p) < 13), run = sstep(p.v, 5, 9), por = g.cam.aspect < 1; this.camD = damp(this.camD, (p.sneak ? 3.6 : 4.3) + (big ? 1.7 : 0) + run * .5 + (por ? 1.2 : 0), 2.5, dt);
    const t = [p.x, p.y, p.z + .92 + p.air * .4 + (big ? .25 : 0)]; if (!this.camInit) { this.camP = [...t]; this.camInit = true; } this.camP = this.camP.map((v, i) => damp(v, t[i], i < 2 ? 14 : 7, dt)); const cp = Math.cos(this.camPitch), y = this.camYaw, d = this.camD, c = [this.camP[0] - Math.cos(y) * d * cp, this.camP[1] - Math.sin(y) * d * cp, this.camP[2] + Math.sin(this.camPitch) * d + .25]; let gz = -99; for (const u of [0, .35]) gz = Math.max(gz, ground(lerp(c[0], t[0], u), lerp(c[1], t[1], u))); c[2] = Math.max(c[2], gz + .42);
    this.w.rocks.forEach(o => { const dx = c[0] - o.x, dy = c[1] - o.y, r = o.s * 1.35, e = Math.hypot(dx, dy); if (e < r && c[2] < o.z + o.s) { c[0] = o.x + dx / e * r; c[1] = o.y + dy / e * r; } });
    this.w.bump = Math.max(0, (this.w.bump || 0) - dt * .55); const s = this.w.bump * .55; for (let i = 0; i < 3; i++) c[i] += (R() - .5) * s; const f = lerp(62, 71, run); const tg = [this.camP[0] + Math.cos(y) * 2.2, this.camP[1] + Math.sin(y) * 2.2, this.camP[2] + .10]; g.setCam(c, tg, por ? f - 4 : f); this.camV = [Math.cos(p.yaw) * p.v, Math.sin(p.yaw) * p.v, 0]; this.ton.listen(c[0], c[1], c[2], Math.cos(y), Math.sin(y)); return [p.x + Math.cos(y) * 7, p.y + Math.sin(y) * 7, p.z];
  }
  zeichne(dt) { this.gfx.resize(innerWidth, innerHeight); const f = this.kamera(dt); this.gfx.pFin.u.hurt.value = Math.max(this.hurt || 0, this.p?.hp < 30 && this.state === 'spiel' ? .45 : 0); this.gfx.render(this.time, Math.min(dt, .05), f, this.camV || [0, 0, 0]); this.hudUpdate(); }
  hudUpdate() {
    const p = this.p; if (!p || this.state !== 'spiel') return; const S = this.S ||= { r: $('#lebenring'), a: $('#ausdauer'), h: $('#hunger'), st: $('#stand'), m: $('#marke'), g: $('#gegner'), bw: $('#bisswort'), kh: $('[data-t=heulen]'), ks: $('[data-t=schleichen]') }; S.r.style.strokeDasharray = `${Math.max(p.hp, 0)} 100`; S.a.style.transform = `scaleX(${this.ausdauer / 100})`; S.h.style.transform = `scaleX(${this.satt / 100})`; S.st.classList.toggle('wund', p.hp < 35); S.a.classList.toggle('leer', this.puste === 1); S.h.classList.toggle('leer', this.satt < 15); S.kh.classList.toggle('warte', this.heulCd > 0); S.ks.classList.toggle('an', !!p.sneak);
    const W = innerWidth, H = innerHeight, v = new T.Vector3(), pr = (x, y, z) => { v.set(x, y, z).applyMatrix4(this.gfx.cam.matrixWorldInverse); const b = v.z > -.2; v.set(x, y, z).project(this.gfx.cam); return [(v.x * .5 + .5) * W, (-v.y * .5 + .5) * H, b]; };
    const m = typeof this.marker === 'function' ? this.marker() : this.marker; if (m && !this.cine) { const d = Math.hypot(m.x - p.x, m.y - p.y); if (d > (m.nah ?? 7)) { let [x, y, b] = pr(m.x, m.y, ground(m.x, m.y) + (m.h || 2.2)); if (b || x < 50 || x > W - 50) { const a = wrap(Math.atan2(m.y - p.y, m.x - p.x) - this.camYaw); x = a > 0 ? 46 : W - 46; y = H * .42; } S.m.hidden = false; S.m.style.transform = `translate(${x.toFixed(1)}px,${clamp(y, H * .2, H * .66).toFixed(1)}px)`; S.m.lastElementChild.textContent = Math.round(d) + ' m'; } else S.m.hidden = true; } else S.m.hidden = true;
    const L = this.w.tiere.filter(b => !b.dead && !b.flees && b.team !== 'rudel' && b.hp < b.maxhp && b.dist(p) < 24), e = this.w.nearest(p, L); let s = false; if (e && !this.cine) { const [x, y, b] = pr(e.x, e.y, e.z + e.A.eye * 1.35 + .35); if (!b) { s = true; S.g.style.transform = `translate(${clamp(x, 70, W - 70).toFixed(1)}px,${clamp(y, H * .16, H * .7).toFixed(1)}px)`; S.g.firstElementChild.textContent = { rentier: 'Rentier', wolf: 'Fremder Wolf', baer: 'Höhlenbär', mammut: 'Mammut' }[e.kind]; S.g.querySelector('b').style.transform = `scaleX(${e.hp / e.maxhp})`; } } S.g.hidden = !s;
    const k = this.kadaver(); S.bw.textContent = k ? 'Fressen' : 'Beißen'; if (k && !p.act && !this.cine) this.hinweis(this.touch ? 'Tippe auf „Fressen“' : '<kbd>E</kbd> Fressen', .3); if (!this.cine && Math.hypot(p.x, p.y) > ORT.rand) this.hinweis('Hier endet dein Revier. Kehr um.', .5);
  }
  frame = (now) => {
    if (this.state === 'aus') return; requestAnimationFrame(this.frame); if (this.gfx.fehler) return panne(new Error('Shader: ' + this.gfx.fehler)); if (this.state === 'pause' || this.manuell) { this.last = now; return; } const ms = now - (this.last || now); this.last = now; let dt = Math.min(ms / 1000, .1); const n = Math.max(1, Math.ceil(dt / .034)); for (let i = 0; i < n; i++) this.update(dt / n); this.zeichne(dt);
    if (ms < 400 && ms > 0) { this.fs = (this.fs || 0) + ms; this.fn = (this.fn || 0) + 1; if (this.fn >= 50) { const a = this.fs / this.fn, g = this.gfx; this.fs = this.fn = 0; this.ms = a; if (a > 24 && g.dyn > .56) g.dyn = Math.max(.55, g.dyn - (a > 40 ? .2 : .1)); else if (a > 27 && g.q.fur > .36) { g.q = { ...g.q, fur: Math.max(.35, g.q.fur * .8), near: Math.max(.5, g.q.near * .88), far: Math.max(220, g.q.far * .85) }; } else if (a < 17.4 && g.dyn < 1 && (this.up = (this.up || 0) + 1) > 5) { g.dyn = Math.min(1, g.dyn + .05); this.up = 0; } } }
  }

  // ---- Eingaben
  eingaben() {
    const cv = $('#bild'), K = { KeyE: 'biss', KeyJ: 'biss', Enter: 'biss', Space: 'sprung', KeyQ: 'heulen', KeyC: 'schleichen', ControlLeft: 'schleichen' };
    addEventListener('keydown', e => { if (this.state !== 'spiel') { if (this.state === 'pause' && e.code === 'KeyP') this.pause(false); return; } if (e.code === 'Escape' || e.code === 'KeyP') { this.pause(true); return; } if (e.target.tagName === 'BUTTON' && (e.code === 'Enter' || e.code === 'Space')) e.target.blur(); if (/^(Arrow|Space)/.test(e.code)) e.preventDefault(); this.touchAus(); if (!e.repeat && K[e.code]) this[K[e.code]](); this.keys.add(e.code); });
    addEventListener('keyup', e => this.keys.delete(e.code)); addEventListener('blur', () => { this.keys.clear(); this.stick = [0, 0]; this.stickRun = false; }); document.addEventListener('visibilitychange', () => { if (document.hidden && this.state === 'spiel') this.pause(true); this.ton.pause(document.hidden); });
    const dreh = (dx, dy) => { this.camYaw = wrap(this.camYaw - dx * .0042); this.camPitch = clamp(this.camPitch + dy * .0032, -.12, .75); this.free = 2.2; }; let lok = false; document.addEventListener('pointerlockchange', () => { const w = lok; lok = document.pointerLockElement === cv; if (w && !lok && this.state === 'spiel' && !this.lokOk) this.pause(true); });
    this.lock = () => { if (this.touch) return; try { const r = cv.requestPointerLock?.(); r?.catch?.(() => { }); } catch { } }; const F = new Map(), st = $('#stick'), kn = st.firstElementChild;
    const stick = (x, y) => { const L = Math.hypot(x, y), m = 46, k = L > m ? m / L : 1; this.stick = [x * k / m, -y * k / m]; this.stickRun = L > m * 1.28; kn.style.transform = `translate(${x * k}px,${y * k}px)`; st.classList.toggle('renn', this.stickRun); };
    cv.addEventListener('pointerdown', e => { if (this.state !== 'spiel') return; if (e.pointerType === 'mouse') { if (!lok) this.lock(); if (e.button === 0 && lok) this.biss(); if (e.button === 2) this.heulen(); F.set(e.pointerId, { k: 'cam', x: e.clientX, y: e.clientY, klick: e.button === 0 && !lok, weg: 0 }); return; } this.touchAn(); try { cv.setPointerCapture(e.pointerId); } catch { } if (e.clientX < innerWidth * .45 && ![...F.values()].some(f => f.k === 'stick')) { const b = 62, x = clamp(e.clientX, b + 6, innerWidth * .45), y = clamp(e.clientY, innerHeight * .35, innerHeight - b - 6); st.style.left = x - b + 'px'; st.style.top = y - b + 'px'; st.style.bottom = 'auto'; F.set(e.pointerId, { k: 'stick', x, y }); stick(e.clientX - x, e.clientY - y); } else F.set(e.pointerId, { k: 'cam', x: e.clientX, y: e.clientY }); });
    addEventListener('pointermove', e => { if (lok && e.pointerType === 'mouse') { if (this.state === 'spiel') dreh(e.movementX * .6, e.movementY * .6); return; } const f = F.get(e.pointerId); if (!f) return; f.weg += Math.abs(e.clientX - f.x) + Math.abs(e.clientY - f.y); if (f.k === 'stick') stick(e.clientX - f.x, e.clientY - f.y); else { dreh((e.clientX - f.x) * (e.pointerType === 'mouse' ? 1 : 1.35), (e.clientY - f.y)); f.x = e.clientX; f.y = e.clientY; } });
    const up = e => { const f = F.get(e.pointerId); if (f?.klick && f.weg < 6) this.biss(); if (f?.k === 'stick') { stick(0, 0); st.removeAttribute('style'); } F.delete(e.pointerId); }; addEventListener('pointerup', up); addEventListener('pointercancel', up); cv.addEventListener('contextmenu', e => e.preventDefault()); addEventListener('contextmenu', e => { if (this.touch) e.preventDefault(); });
    for (const b of document.querySelectorAll('#touch button')) { b.addEventListener('pointerdown', e => { e.preventDefault(); b.classList.add('druck'); navigator.vibrate?.(8); this[b.dataset.t](); }); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, () => b.classList.remove('druck')); }
    $('#pauseknopf').onclick = () => this.pause(true); $('#weiter').onclick = () => this.pause(false); $('#menu').addEventListener('cancel', e => { e.preventDefault(); this.pause(false); }); const tk = $('#tonk'), tn = () => { tk.textContent = this.ton.on ? 'An' : 'Aus'; tk.setAttribute('aria-pressed', this.ton.on); }; this.ton.on = merk.d.ton !== false; tn(); tk.onclick = () => { this.ton.mute(this.ton.on); merk.setz({ ton: this.ton.on }); tn(); };
    for (const b of document.querySelectorAll('[data-q]')) { b.setAttribute('aria-pressed', b.dataset.q === this.qname); b.onclick = () => { this.qname = b.dataset.q; this.gfx.stufe(this.qname); this.sichern({ q: this.qname }); for (const c of document.querySelectorAll('[data-q]')) c.setAttribute('aria-pressed', c === b); }; }
    const ns = $('#neustart'); ns.onclick = () => { if (!ns.dataset.ja) { ns.dataset.ja = 1; ns.textContent = 'Wirklich alles neu beginnen? Nochmal drücken'; return; } delete ns.dataset.ja; ns.textContent = 'Geschichte von vorn beginnen'; this.pause(false); this.neu(); };
    this.tasten();
  }
  tasten() { $('#tasten').innerHTML = (this.touch ? [['Linker Daumen', 'Laufen, ganz nach außen: Rennen'], ['Rechter Daumen', 'Umsehen']] : [['<kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>', 'Laufen'], ['<kbd>Umschalt</kbd>', 'Rennen'], ['<kbd>E</kbd> oder Mausklick', 'Beißen, fressen'], ['<kbd>Leertaste</kbd>', 'Sprung, ausweichen'], ['<kbd>C</kbd>', 'Schleichen'], ['<kbd>Q</kbd>', 'Heulen'], ['Maus', 'Umsehen']]).map(([a, b]) => `<span>${a}</span><span>${b}</span>`).join(''); }
  touchAn() { if (!this.touch) { this.touch = true; this.tasten(); } $('#touch').hidden = false; } touchAus() { if (this.touch) { this.touch = false; this.tasten(); } $('#touch').hidden = true; }
  pause(an) { const m = $('#menu'); if (an && this.state === 'spiel') { this.state = 'pause'; this.keys.clear(); document.exitPointerLock?.(); m.showModal(); this.ton.pause(true); $('#weiter').focus(); } else if (!an && this.state === 'pause') { m.close(); this.state = 'spiel'; this.last = 0; this.ton.pause(false); this.lock(); $('#bild').focus?.(); } }
  neu() { merk.setz({ kap: 0, tag: 1, satt: 80 }); this.kap = 0; this.tag = 1; this.satt = 80; this.starten(); }
  starten() { this.abbruch(); this.lauf = (this.lauf || 0) + 1; this.state = 'spiel'; $('#titel').classList.add('weg'); $('#hud').hidden = false; if (this.touch) this.touchAn(); geschichte(this, this.lauf).catch(e => { if (e !== 'abbruch') { console.error(e); throw e; } }); }
  titelbild() { // Filmanfang als Titelbild
    const w = this.w, O = ORT.ebene; this.state = 'titel'; this.aufstellen(); for (const t of this.welpen) t.remove(); this.rudel[3].remove(); w.clean(); const S = [[this.p, -2.5, -10.9, .75], [this.rudel[0], 1.5, -7.2, 1.35], [this.rudel[1], 2.5, -10.4, 2.3]], q = [this.rudel[2], -1.3, -3.6, 1.7]; S.push(q); const pl = (t, x, y, a) => Object.assign(t, { x: O.x + x, y: O.y + y, yaw: a, wyaw: a, regie: true, z: ground(O.x + x, O.y + y) }); for (const l of S) pl(...l);
    const m = w.add('mammut', O.x - 5, O.y + 13, .15, { team: 'riese' }); m.zahm = true; m.phaseM = 'zieht'; m.ai = 'mammut'; m.weg = { x: O.x + 90, y: O.y + 26 }; for (const [t] of S) t.look = m; this.cineT = this.time; this.cine = t => { const u = Math.min(t, 60) * .02; if (m.x > O.x + 40) { m.x = O.x - 34; m.y = O.y + 12; m.z = ground(m.x, m.y); } const a = this.gfx.cam.aspect, b = a < 1 ? 5 : 0; return [[O.x - 1.4 + u, O.y - 16 - b, ground(O.x - 1, O.y - 16 - b) + 1.8], [O.x + 2.6 + u * .5, O.y + 4, ground(O.x, O.y + 4) + 2.0 + b * .4], a < 1 ? 62 : 58, [O.x + 2, O.y - 1, 0]]; };
  }
}
const S = window.spiel = new Spiel();
S.laden().then(async () => {
  S.eingaben(); S.titelbild(); S.frame(performance.now()); $('#lade').hidden = $('#ladebalken').hidden = true; $('#start').hidden = false; if (S.kap || S.tag > 1) { $('#los').textContent = 'Weiterspielen'; $('#neu').hidden = false; }
  const go = f => () => { S.ton.start(get); if (!S.ton.on) S.ton.mute(true); $('#start').inert = true; S.lock(); $('#blende').classList.add('an'); setTimeout(() => { f(); $('#blende').classList.remove('an'); }, S.manuell ? 0 : 750); }; $('#los').onclick = go(() => S.starten()); $('#neu').onclick = go(() => S.neu()); S.bereit = true;
}).catch(panne);
