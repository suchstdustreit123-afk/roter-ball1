// Die Geschichte in fünf Kapiteln, danach freies Leben im Rudel
import { ground } from './bild.js';
import { ORT, WEIDEN } from './welt.js';
import { clamp, lerp, sstep, wrap } from './rechnen.js';
const R = Math.random; export const KAPITEL = 5;
const an = (s, o, r) => () => Math.hypot(s.p.x - o.x, s.p.y - o.y) < r;

function herde(s, o, n = 6) { const L = []; for (let i = 0; i < n; i++) { const a = i * 2.4, r = 3 + i * 1.7, t = s.w.add('rentier', o.x + Math.cos(a) * r, o.y + Math.sin(a) * r, R() * 6, { team: 'wild', scale: i === 1 ? .86 : .94 + R() * .12, tint: i % 3 === 1 ? [1.25, 1.2, 1.12] : [1, 1, 1] }); t.slot = i; t.weak = i === 1; t.ai = 'grasen'; L.push(t); } return L; }
function fremde(s, n, ziel = ORT.bau, d = 46) { const L = [], a0 = -1.0 + R() * 1.2; for (let i = 0; i < n; i++) { const a = a0 + (i - n / 2) * .16, t = s.w.add('wolf', ziel.x + Math.cos(a) * (d + i * 3), ziel.y + Math.sin(a) * (d + i * 3), a + Math.PI, { team: 'fremd', tint: [.30, .27, .29], hp: 62, scale: 1.02, glow: 1.4 }); t.slot = i; t.ai = 'feind'; L.push(t); } return L; }
const vertreiben = (s, L) => { for (const t of L) if (t.dead && !t.gone) { t.dead = false; t.hp = 1; t.limp = 0; t.flees = true; t.want = 9; s.ton.play('winseln', { x: t.x, y: t.y, v: .8 }); } };

/** Jagd auf Rentiere: anschleichen, hetzen, fressen */
async function jagd(s, ort, titel, lehr) {
  const L = herde(s, ort); s.rudelAI('folgen'); const zahl = () => L.filter(t => !t.dead && !t.gone); s.marker = { x: ort.x, y: ort.y, nah: 34 }; s.ziel(titel, 'Folge der Fährte zur Herde'); await s.until(() => zahl().some(t => t.dist(s.p) < 48) || L.some(t => t.dead));
  if (lehr) s.sag('Da ist die Herde. Der Wind steht gut.'); s.marker = () => { const z = s.w.nearest(s.p, zahl().filter(t => t.weak)) || s.w.nearest(s.p, zahl()); return z && { x: z.x, y: z.y, nah: 9, h: 2.6 }; };
  s.ziel(titel, `Schleich dich an: ${s.taste('schleichen')}`); await s.until(() => s.p.sneak || L.some(t => t.flucht > 0 || t.dead)); s.ziel(titel, `Fang ein Rentier. ${s.taste('heulen')} hetzt das Rudel los`); if (lehr) s.sag('Such dir das schwächste Tier. Es ist langsamer als die anderen.');
  let ruf = s.time + 40; await s.until(() => { if (s.time > ruf && !L.some(t => t.dead)) { ruf = s.time + 45; s.hinweis(`Allein ist es schwer. Heule mit ${s.taste('heulen')}, dann hilft dein Rudel.`, 5); } return L.some(t => t.dead); }); const k = L.find(t => t.dead); s.w.angriff = 0; s.w.beute = null; for (const t of L) if (t !== k) { t.flucht = 14; t.lauf = 0; }
  s.marker = { x: k.x, y: k.y, nah: 3 }; s.ziel(titel, 'Friss dich satt'); const f0 = s.time; s.rudelAI('folgen'); s.rudel.forEach((t, i) => { t.regie = true; t.angry = t.sneak = false; }); s.tick = () => s.rudel.forEach((t, i) => { const a = i * 1.45 + .7, x = k.x + Math.cos(a) * 1.75, y = k.y + Math.sin(a) * 1.75; if (Math.hypot(x - t.x, y - t.y) > .6) s.w.avoid(t, x, y, 4); else { t.want = 0; t.wyaw = t.to(k); t.grazing = s.time - f0 > 3; } });
  await s.until(() => s.gefressen > f0); s.tick = null; s.rudel.forEach(t => { t.regie = false; t.grazing = false; }); s.marker = null; for (const t of L) if (t !== k) { t.team = 'wild'; } s.beuteRest = L; return k;
}
const raeumen = s => { for (const t of s.w.tiere) if (t.team !== 'rudel' && t !== s.p) t.remove(); s.w.clean(); s.w.beute = null; s.w.angriff = 0; s.tick = null; };

/** Angriff fremder Wölfe */
async function abwehr(s, wellen, titel) {
  s.marker = { ...ORT.bau, nah: 16 }; for (const t of s.welpen) { t.hp = t.maxhp; t.down = 0; } let w = 0; for (const n of wellen) {
    const L = fremde(s, n); s.ton.play('heulen2', { x: L[0].x, y: L[0].y, v: .6, p: .82, r: 40 }); s.ziel(titel, wellen.length > 1 ? `Vertreibe die fremden Wölfe (${++w} von ${wellen.length})` : 'Vertreibe die fremden Wölfe'); s.tick = () => { vertreiben(s, L); s.marker = s.w.nearest(s.p, L.filter(t => !t.flees && !t.gone && !t.dead)); if (s.marker) s.marker.nah = 9; if (s.welpen.some(t => t.down > 0)) s.sag('Die Fremden sind bei den Welpen! Beschütze sie!', 3); }; await s.until(() => L.every(t => t.flees || t.gone)); s.tick = null; s.marker = null; if (w < wellen.length) { s.sag('Sie sammeln sich. Da kommen noch mehr!'); await s.sleep(4); }
  }
}
async function baerKampf(s, titel) { const b = s.w.add('baer', 34, -32, 2.4, { team: 'fremd', hp: 300 }); b.ai = 'baer'; s.ton.play('baer', { x: b.x, y: b.y, r: 40 }); s.marker = () => b.gone || b.flees ? null : { x: b.x, y: b.y, nah: 9, h: 2.6 }; s.ziel(titel, 'Vertreibe den Bären vom Bau'); s.tick = () => vertreiben(s, [b]); return b; }

const fahrt = (s, a, b, ta, tb, f, d, foc) => t => { const u = sstep(t, 0, d), m = (p, q) => p.map((v, i) => lerp(v, q[i], u)); const c = m(a, b); c[2] = Math.max(c[2], ground(c[0], c[1]) + .3); return [c, m(ta, tb), f, foc]; };

/** Kampf gegen das Mammut wie im Film: Hetze, Stand, Ende */
async function mammutJagd(s, titel, gross) {
  const o = ORT.ebene, m = s.w.add('mammut', o.x + 8, o.y - 10, 1.2, { team: 'riese', hp: gross ? 1150 : 950 }); m.ai = 'mammut'; m.zahm = true; m.phaseM = 'zieht'; m.weg = { x: o.x + 22, y: o.y + 26 }; s.mammut = m; s.rudelAI('folgen');
  s.marker = { x: o.x, y: o.y, nah: 40 }; s.ziel(titel, 'Führe das Rudel auf die Ebene'); let wz = 0; s.tick = () => { if (s.time > wz) { wz = s.time + 9; const a = R() * 6.28; m.weg = { x: o.x + Math.cos(a) * 24, y: o.y + Math.sin(a) * 24 }; } }; await s.until(() => m.dist(s.p) < 46);
  // Einstellung wie im Film
  s.tick = null; const p = s.p, d = Math.atan2(m.y - p.y, m.x - p.x); m.weg = { x: m.x + Math.cos(d + 1.5) * 60, y: m.y + Math.sin(d + 1.5) * 60 }; s.rudel.forEach((t, i) => { t.regie = true; t.want = 0; t.look = m; const a = d + Math.PI + (i - 1.5) * .7; t.x = p.x + Math.cos(a) * 3; t.y = p.y + Math.sin(a) * 3; t.yaw = t.wyaw = d; }); const cz = ground(p.x, p.y); s.kino(t => [[p.x - Math.cos(d + .3) * (6.5 - t * .15), p.y - Math.sin(d + .3) * (6.5 - t * .15), cz + 1.5], [m.x, m.y, m.z + 1.9], 42, [p.x + Math.cos(d) * 9, p.y + Math.sin(d) * 9, 0]]); await s.sleep(1); await s.rede('Da ist es. Größer als alles, was du je gejagt hast.', 'Keiner von uns schafft das allein. Aber wir sind ein Rudel.');
  m.zahm = false; m.phaseM = 'flucht'; s.ton.play('trompeten', { x: m.x, y: m.y, r: 40 }); s.kino(null); s.rudelAI('folgen'); s.w.angriff = 12; s.ziel(titel, 'Hetze das Mammut. Beiß von hinten zu'); s.marker = () => m.dead ? null : { x: m.x, y: m.y, nah: 14, h: 4.2 }; const h0 = m.hp, t0 = s.time; s.tick = () => { if (m.phaseM === 'flucht' && m.dist(p) < 40) s.w.angriff = Math.max(s.w.angriff, 1); }; await s.until(() => m.hp < h0 * .80 || s.time - t0 > 50);
  // Es stellt sich
  m.phaseM = 'kampf'; m.want = 0; m.v *= .4; m.act = { k: 'ruf', t: 0 }; m.cool = 3; s.w.bump = .2; s.ton.play('trompeten', { x: m.x, y: m.y, r: 40 }); s.ziel(titel, `Weich den Stoßzähnen aus: ${s.taste('sprung')}. Greif von hinten an`); s.sag('Es stellt sich! Pass auf die Füße auf!'); s.tick = () => { if (m.dist(p) < 45) s.w.angriff = Math.max(s.w.angriff, 1); }; await s.until(() => m.hp < m.maxhp * .3 || m.dead); if (!m.dead) { s.sag('Es wird müde. Gebt jetzt nicht auf!'); m.act = { k: 'ruf', t: 0 }; s.ton.play('trompeten2', { x: m.x, y: m.y, r: 40, p: .85 }); }
  await s.until(() => m.dead); s.tick = null; s.w.angriff = 0; s.ton.play('brummen', { x: m.x, y: m.y, r: 40 }); s.ton.play('trompeten2', { x: m.x, y: m.y, v: .5, p: .7, r: 40 }); s.marker = null; s.ziel(); p.hp = Math.max(p.hp, 50); p.sneak = false;
  // Schlussbild: Kamera steigt und kreist wie im Film
  const mx = m.x, my = m.y, mz = m.z; [p, ...s.rudel].forEach((t, i) => { t.regie = true; t.down = 0; const a = i * 1.256 + .4; t.zx = mx + Math.cos(a) * 5.4; t.zy = my + Math.sin(a) * 5.4; }); s.tick = () => [p, ...s.rudel].forEach(t => { const d = Math.hypot(t.zx - t.x, t.zy - t.y); t.angry = false; if (d > .7) s.w.avoid(t, t.zx, t.zy, 2.6); else { t.want = 0; t.wyaw = t.to(m); } });
  s.kino(t => { const a = -2.2 + t * .075, r = 9.5 + t * .35, z = 1.7 + t * .32; return [[mx + Math.cos(a) * r, my + Math.sin(a) * r, Math.max(mz + z, ground(mx + Math.cos(a) * r, my + Math.sin(a) * r) + .5)], [mx, my, mz + 1.2], 52, [mx, my, mz]]; }); await s.sleep(3); await s.rede('Es ist vorbei. Der Riese ruht.', 'Dieses Mammut bringt uns durch den Winter.'); s.ton.play('heulen1', { v: .8 }); [p, ...s.rudel].forEach((t, i) => { t.howl = 3; if (i) s.ton.play(i % 2 ? 'heulen2' : 'heulen3', { v: .4, t: .6 + i * .4 }); }); await s.sleep(4.5); return m;
}
const heim = async (s, titel, text = 'Bring das Rudel nach Hause') => { s.rudelAI('folgen'); s.marker = { ...ORT.bau, nah: 14 }; s.ziel(titel, text); await s.until(an(s, ORT.bau, 20)); s.marker = null; };

const K = [
  async s => { // 1
    s.aufstellen(); s.versammeln(3.5, -9, 1.75); s.rudelAI('lager'); const g = s.rudel[0]; g.x = -1; g.y = -1.5; g.regie = true; g.look = s.p; g.sitting = true; s.rudel.slice(1).forEach((t, i) => { t.x = -6 + i * 5; t.y = 3 + i; });
    s.kino(fahrt(s, [13, -14, 4.6], [6.5, -14, 1.7], [-2, 6, 1.6], [0, 2, 1.2], 50, 11, [0, 0, 0])); await s.sleep(.6); await s.kapitel('Das Rudel'); await s.rede('Du bist ein Wolf. Hier, zwischen den Felsen, ist dein Zuhause.', 'Das Rudel ist deine Familie. Allein bist du Beute. Zusammen seid ihr Jäger.'); s.kino(null);
    s.ziel('Das Rudel', s.touch ? 'Lauf zu Graupelz. Der linke Daumen steuert' : 'Lauf zu Graupelz: <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> und Maus'); s.marker = () => ({ x: g.x, y: g.y, nah: 3, h: 1.7 }); await s.until(() => s.p.dist(g) < 3.4); g.sitting = false; await s.rede('Graupelz führt das Rudel, seit du denken kannst. Heute sollst du zeigen, was du gelernt hast.');
    g.regie = false; s.rudelAI('folgen'); s.ziel('Das Rudel', s.touch ? 'Renn zum Hügel. Schieb den Daumen ganz nach außen' : 'Renn zum Hügel. Halte <kbd>Umschalt</kbd>'); s.marker = { ...ORT.huegel, nah: 5 }; await s.until(an(s, ORT.huegel, 7)); s.marker = null; s.ziel('Das Rudel', `Heule: ${s.taste('heulen')}`); s.sag('Von hier hört man dich im ganzen Tal.'); const t0 = s.time; await s.until(() => s.geheult > t0); await s.sleep(4.2); await s.rede('Sie antworten dir. Du gehörst dazu.');
  },
  async s => { // 2
    await s.kapitel('Die erste Jagd'); await s.rede('Der Hunger wächst. Im Osten ziehen Rentiere durch den Schnee.'); await jagd(s, ORT.herde, 'Die erste Jagd', true); await s.rede('Gut gemacht. Den Rest tragen wir zu den Welpen.');
  },
  async s => { // 3
    s.rudelAI('folgen'); s.rudel[3].ai = 'lager'; s.ziel('Heimweg', 'Bring das Rudel nach Hause'); s.marker = { ...ORT.bau, nah: 14 }; await s.until(an(s, ORT.bau, 84)); s.ton.play('heulen2', { x: 0, y: 0, v: 1, r: 60 }); s.sag('Das ist Runa! Am Bau stimmt etwas nicht!'); await s.kapitel('Eindringlinge'); s.ziel('Eindringlinge', 'Lauf zum Bau'); await s.until(an(s, ORT.bau, 40)); await abwehr(s, [3, 4], 'Eindringlinge'); await s.sleep(1.5); s.rudelAI('lager'); await s.rede('Sie fliehen. Die Welpen sind in Sicherheit.', 'Kiesel und Flocke sehen dich mit großen Augen an.');
  },
  async s => { // 4
    s.rudelAI('lager'); s.ziel('Am Bau', 'Ruh dich bei deinem Rudel aus'); await s.sleep(9); s.ton.play('brummen', { v: .8 }); s.sag('Der Boden zittert. Ein schwerer Geruch liegt in der Luft.'); await s.sleep(3); const b = await baerKampf(s, 'Der Höhlenbär'); b.regie = true; s.kino(t => { const u = Math.min(t, 5); return [[b.x + 3.4 - u * .2, b.y + 4.4, b.z + .9], [b.x, b.y, b.z + 1.1], 48, [b.x, b.y, b.z]]; }); b.wyaw = 2.4; b.act = { k: 'bruell', t: 0 }; s.w.bump = .2; await s.kapitel('Der Höhlenbär'); s.kino(null); b.regie = false; s.sag('Er will unsere Höhle. Wenn er sich aufrichtet: weg da!'); await s.until(() => b.flees || b.gone); s.tick = null; s.marker = null; s.ton.play('baer', { x: b.x, y: b.y, p: .85 }); await s.sleep(2); await s.rede('Der Bär trottet davon. So schnell kommt er nicht zurück.');
  },
  async s => { // 5
    if (s.nochmal) s.versammeln(ORT.ebene.x + 14, ORT.ebene.y + 66, -1.7); else { s.rudelAI('lager'); s.ziel(); await s.rede('Der Winter wird lang. Rentiere allein reichen nicht mehr.', 'Graupelz blickt nach Süden, wo die Riesen ziehen.'); await s.kapitel('Das Mammut'); } await mammutJagd(s, 'Das Mammut', true); await s.kapitel('Das Rudel lebt'); await s.blende(() => { raeumen(s); s.kino(null); s.p.regie = false; s.versammeln(2, -6, 1.6); s.rudelAI('lager'); s.satt = 100; }); await s.rede('Von heute an entscheidest du, wohin ihr zieht.');
  }
];

async function frei(s) { // freies Leben: Hunger, Angriffe, große Jagd
  s.rudelAI('folgen'); let letzte = '', runde = 0; const tag = () => `Tag ${s.tag}`;
  for (; ;) {
    raeumen(s); const L = herde(s, WEIDEN[s.tag % WEIDEN.length]); s.rudelAI('folgen'); const dauer = runde ? 35 + R() * 35 : 22, t0 = s.time; s.ziel(tag(), 'Streif mit dem Rudel durch dein Revier'); s.marker = null; await s.until(() => s.time - t0 > dauer || s.satt < 35 || L.some(t => t.dead || t.dist(s.p) < 30));
    let was = s.satt < 45 || L.some(t => t.dead || t.dist(s.p) < 30) ? 'jagd' : ['fremde', 'baer', 'jagd', 'mammut'].filter(x => x !== letzte && (x !== 'mammut' || s.tag % 3 === 0))[(R() * 3) | 0] || 'jagd'; if (s.tag % 4 === 0 && letzte !== 'mammut') was = 'mammut'; letzte = was; runde++; raeumen(s);
    if (was === 'jagd') { s.sag(s.satt < 45 ? 'Dein Magen knurrt. Das Rudel braucht Beute.' : 'Eine Herde ist in der Nähe.'); await jagd(s, naechste(s), 'Rentierjagd'); await s.rede('Alle sind satt.'); }
    if (was === 'fremde') { s.ton.play('heulen2', { x: 0, y: 0, v: 1, r: 90 }); s.sag('Dein Rudel ruft! Fremde Wölfe sind am Bau!'); s.ziel('Dein Rudel ruft', 'Lauf zum Bau'); s.marker = { ...ORT.bau, nah: 14 }; await s.until(an(s, ORT.bau, 42)); await abwehr(s, s.tag > 4 ? [3, 4, 5] : s.tag > 1 ? [3, 4] : [4], 'Dein Rudel ruft'); await s.sleep(1); await s.rede('Der Bau ist sicher.'); }
    if (was === 'baer') { s.ton.play('heulen2', { x: 0, y: 0, v: 1, r: 90 }); s.sag('Dein Rudel ruft! Ein Bär ist am Bau!'); s.ziel('Dein Rudel ruft', 'Lauf zum Bau'); s.marker = { ...ORT.bau, nah: 14 }; await s.until(an(s, ORT.bau, 48)); const b = await baerKampf(s, 'Dein Rudel ruft'); await s.until(() => b.flees || b.gone); s.tick = null; s.marker = null; await s.rede('Der Bär gibt auf.'); }
    if (was === 'mammut') { s.sag('Auf der Ebene im Süden zieht ein Mammut.'); await mammutJagd(s, 'Mammutjagd', false); await s.blende(() => { raeumen(s); s.kino(null); s.p.regie = false; s.versammeln(2, -6, 1.6); s.satt = 100; }); }
    s.tag++; s.sichern({ tag: s.tag }); s.kapitel(tag()).catch(() => { });
  }
}
const naechste = s => WEIDEN.map(o => [Math.abs(Math.hypot(o.x - s.p.x, o.y - s.p.y) - 95), o]).sort((a, b) => a[0] - b[0])[0][1];

export async function geschichte(s, lauf) {
  const frisch = () => { raeumen(s); s.kino(null); s.tot = false; s.frisst = null; s.p.act = null; s.p.regie = false; s.ausdauer = 100; s.sag(); s.hinweis(); document.querySelector('#kapitel').classList.remove('an'); };
  s.aufstellen(); s.kino(null); s.p.look = null; s.versammeln(2, -6, 1.6); s.rudelAI('folgen'); s.tot = false;
  s.niederlage = () => { s.abbruch(); s.lauf++; const l = s.lauf; (async () => { s.kino(null); s.tick = null; s.marker = null; s.ziel(); s.sag('Du bist am Ende deiner Kraft. Dein Rudel zieht dich zurück zum Bau.', 5); await s.sleep(3.2); await s.blende(() => { frisch(); s.aufstellen(); s.versammeln(2, -6, 1.6); s.rudelAI('folgen'); s.satt = Math.max(s.satt, 40); s.nochmal = true; }); weiter(l); })().catch(e => { if (e !== 'abbruch') console.error(e); }); };
  const weiter = async l => { try { while (s.kap < KAPITEL && l === s.lauf) { frisch(); if (s.kap === 2 && Math.hypot(s.p.x, s.p.y) < 60) { s.versammeln(108, 58, -2.6); } await K[s.kap](s); s.kap++; s.nochmal = false; s.sichern({ kap: s.kap }); } if (l === s.lauf) { frisch(); await frei(s); } } catch (e) { if (e !== 'abbruch') { console.error(e); throw e; } } };
  await weiter(lauf);
}
