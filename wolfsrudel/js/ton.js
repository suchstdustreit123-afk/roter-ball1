// Klang: Filmklänge als Spielklänge, räumlich verteilt; Musikschleifen blenden je nach Lage über
const EFF = ['heulen1', 'heulen2', 'heulen3', 'knurren', 'knurren2', 'bellen', 'bellen2', 'winseln', 'trompeten', 'trompeten2', 'brummen', 'baer', 'ren', 'stampfen', 'schritt1', 'schritt2', 'schritt3', 'biss', 'wusch', 'treffer'], LOOP = { wind: 16, ruhe: 32, jagd: 16 };
export class Ton {
  constructor() { this.b = {}; this.on = true; this.x = null; this.g = {}; this.li = [0, 0, 0, 1, 0]; }
  start(get) { // nur aus einer Nutzeraktion heraus
    if (this.x) { this.x.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return; const x = this.x = new A(); x.resume(); const c = x.createDynamicsCompressor(); c.threshold.value = -14; c.ratio.value = 4; c.connect(x.destination); this.m = x.createGain(); this.m.gain.value = this.on ? .9 : 0; this.m.connect(c);
    for (const n of [...EFF, ...Object.keys(LOOP)]) get(`ton/${n}.mp3`).then(d => new Promise((ok, no) => x.decodeAudioData(d, ok, no))).then(b => { this.b[n] = b; if (LOOP[n]) this.loop(n, b); }).catch(() => { });
  }
  loop(n, b) { const x = this.x, s = x.createBufferSource(), g = x.createGain(), extra = Math.max(0, b.duration - LOOP[n] - .5); s.buffer = b; s.loop = true; s.loopStart = .25 + extra / 2; s.loopEnd = s.loopStart + LOOP[n]; g.gain.value = 0; s.connect(g).connect(this.m); s.start(0, s.loopStart); this.g[n] = g; }
  mix(w, r, j) { if (!this.x) return; const t = this.x.currentTime, q = { wind: w, ruhe: r, jagd: j }; for (const n in this.g) this.g[n].gain.setTargetAtTime(q[n], t, n === 'jagd' && q[n] ? .5 : 1.4); }
  listen(x, y, z, fx, fy) { this.li = [x, y, z, fx, fy]; }
  play(n, o = {}) { const b = this.b[n]; if (!b || !this.on || !this.x || this.x.state !== 'running') return; let g = o.v ?? 1, p = 0; if (o.x !== undefined) { const [x, y, z, fx, fy] = this.li, dx = o.x - x, dy = o.y - y, d = Math.hypot(dx, dy), R = o.r || 9; g *= R / (R + d); p = d > .5 ? (dx * fy - dy * fx) / d * .75 : 0; } if (g < .008) return; const s = this.x.createBufferSource(), v = this.x.createGain(); s.buffer = b; s.playbackRate.value = (o.p || 1) * (.95 + Math.random() * .1); v.gain.value = g; if (this.x.createStereoPanner) { const q = this.x.createStereoPanner(); q.pan.value = Math.max(-1, Math.min(1, p)); s.connect(v).connect(q).connect(this.m); } else s.connect(v).connect(this.m); s.start(this.x.currentTime + (o.t || 0)); }
  mute(m) { this.on = !m; if (this.m) this.m.gain.setTargetAtTime(m ? 0 : .9, this.x.currentTime, .05); }
  pause(p) { if (this.x) p ? this.x.suspend() : this.x.resume(); }
}
