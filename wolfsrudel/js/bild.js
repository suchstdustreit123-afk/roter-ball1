// Darstellung: Fell, Schnee, Himmel, Schatten und der Farblook aus dem Film
import * as T from './three.module.min.js';
import { rawHeight, fbm, rng, clamp, lerp, sstep, D } from './rechnen.js';
export { T };
export const SUN = [Math.cos(62 * D) * Math.cos(9 * D), Math.sin(62 * D) * Math.cos(9 * D), Math.sin(9 * D)];
const V3 = (a) => new T.Vector3(...a);
export const U = { // gemeinsame Uniforms aller Shader
  uSun: { value: V3(SUN) }, uSH: { value: [] }, uTime: { value: 0 }, uShadow: { value: null }, uShM: { value: new T.Matrix4() }, uMist: { value: 1.1 }, uCamH: { value: 1.5 },
  uStrand: { value: null }, uH: { value: null }, uHN: { value: null }, uDet: { value: null }, uTrail: { value: null }, uFocus: { value: new T.Vector3() }, uShOn: { value: 1 }
};
const COMMON = `precision highp float;precision highp int;precision highp sampler3D;precision highp sampler2DShadow;
#define PI 3.14159265
uniform vec3 uSun;uniform vec3 uSH[9];uniform float uTime;uniform float uMist;uniform float uCamH;uniform vec3 cameraPosition;
const vec3 ESUN=vec3(9.5,5.7,3.04);
vec3 irr(vec3 n){return max(uSH[0]*.282095+uSH[1]*.488603*n.y+uSH[2]*.488603*n.z+uSH[3]*.488603*n.x+uSH[4]*1.092548*n.x*n.y+uSH[5]*1.092548*n.y*n.z+uSH[6]*.315392*(3.*n.z*n.z-1.)+uSH[7]*1.092548*n.x*n.z+uSH[8]*.546274*(n.x*n.x-n.y*n.y),0.);}
vec3 fogc(float cs){float w=cs*cs*cs*cs;float h=pow(cs,24.);return vec3(.37,.40,.50)*(1.-w)+vec3(1.05,.62,.38)*w+vec3(1.,.52,.22)*h*.7;}
vec3 fog(vec3 c,vec3 wp){vec3 v=wp-cameraPosition;float d=length(v);v/=d;float haze=1.-exp(-d*.00021*uMist);float hs=5.5;float k=v.z/hs;if(abs(k)<2e-4)k=2e-4;
 float od=.0030*uMist*exp(-uCamH/hs)*(1.-exp(-clamp(k*min(d,900.),-6.,60.)))/k;float low=1.-exp(-clamp(od,0.,9.));float q=(1.-(1.-haze)*(1.-low*.8))*.93;return mix(c,fogc(max(dot(v,uSun),0.)),q);}
`;
const SHADOW = `uniform sampler2DShadow uShadow;uniform mat4 uShM;uniform float uShOn;
float shadow(vec3 p){if(uShOn<.5)return 1.;vec3 s=(uShM*vec4(p,1.)).xyz;vec2 e=abs(s.xy-.5);float f=1.-smoothstep(.42,.5,max(e.x,e.y));if(f<=0.||s.z>1.)return 1.;float r=0.;const float o=.75/2048.;
 r+=texture(uShadow,vec3(s.xy+vec2(-o,-o*2.),s.z));r+=texture(uShadow,vec3(s.xy+vec2(o*2.,-o),s.z));r+=texture(uShadow,vec3(s.xy+vec2(o,o*2.),s.z));r+=texture(uShadow,vec3(s.xy+vec2(-o*2.,o),s.z));return mix(1.,r*.25,f);}
`;
// Ersatzweg für Geräte ohne Fließkomma-Bildpuffer: Helligkeit komprimiert in 8 Bit
let LDR = false; const SQ = () => LDR ? 'vec3 DEC(vec3 c){return c*c*12.;}vec3 ENC(vec3 c){return sqrt(clamp(c/12.,0.,1.));}\n' : 'vec3 DEC(vec3 c){return c;}vec3 ENC(vec3 c){return c;}\n';
const mat = (vs, fs, uni = {}, o = {}) => new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: COMMON + 'uniform mat4 viewMatrix,projectionMatrix,modelMatrix;\n' + vs, fragmentShader: COMMON + SHADOW + SQ() + 'out vec4 o_;\n' + (LDR ? fs.replace('void main()', 'void bild()') + '\nvoid main(){bild();o_.rgb=ENC(o_.rgb);}' : fs), uniforms: { ...U, ...uni }, ...o });

// ---------------------------------------------------------------- Höhenfeld
export const HN = 1024, HS = HN / 2; let HM = null, HMX = 0;
export async function buildHeight(progress, flat) {
  const n = HN + 1; HM = new Float32Array(n * n);
  for (let j = 0; j < n; j++) { for (let i = 0; i < n; i++) { const x = i - HS, y = j - HS; let h = rawHeight(x, y); for (const f of flat) { const d = Math.hypot(x - f.x, y - f.y); if (d < f.r1) h = lerp(f.h, h, sstep(d, f.r0, f.r1)); } HM[j * n + i] = h; } if (j % 48 === 0) { progress(j / n); await new Promise(r => setTimeout(r)); } }
  const t = new T.DataTexture(HM, n, n, T.RedFormat, T.FloatType); t.needsUpdate = true; U.uH.value = t;
  const N = new Uint8Array(n * n * 4); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = HM[j * n + Math.min(i + 1, HN)] - HM[j * n + Math.max(i - 1, 0)], b = HM[Math.min(j + 1, HN) * n + i] - HM[Math.max(j - 1, 0) * n + i], q = (j * n + i) * 4; N[q] = clamp(a / 2 / 1.2 * 127 + 128, 0, 255); N[q + 1] = clamp(b / 2 / 1.2 * 127 + 128, 0, 255); N[q + 3] = 255; }
  const tn = new T.DataTexture(N, n, n); tn.magFilter = tn.minFilter = T.LinearFilter; tn.needsUpdate = true; U.uHN.value = tn;
}
export function ground(x, y) { x = clamp(x + HS, 0, HN - .01); y = clamp(y + HS, 0, HN - .01); const n = HN + 1, i = x | 0, j = y | 0, a = x - i, b = y - j, q = j * n + i; return (HM[q] * (1 - a) + HM[q + 1] * a) * (1 - b) + (HM[q + n] * (1 - a) + HM[q + n + 1] * a) * b; }

// ---------------------------------------------------------------- Texturen
function strandTex() { // Haarquerschnitte: R = Haarlänge am Ort, G = Zufall je Haar
  const N = 64, C = 16, k = N / C, r = rng(7), pt = []; for (let i = 0; i < C * C * C; i++) pt.push([r(), r(), r(), .45 + .55 * r(), r()]);
  const d = new Uint8Array(N * N * N * 2);
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const px = (x + .5) / k, py = (y + .5) / k, pz = (z + .5) / k, X = px | 0, Y = py | 0, Z = pz | 0; let best = 0, g = .5;
    for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) { const q = pt[((X + a + C) % C) + ((Y + b + C) % C) * C + ((Z + c + C) % C) * C * C], e = Math.hypot(X + a + q[0] - px, Y + b + q[1] - py, Z + c + q[2] - pz), v = q[3] * (1 - e / .82) * 1.25; if (v > best) { best = v; g = q[4]; } }
    const o = (z * N * N + y * N + x) * 2; d[o] = clamp(best, 0, 1) * 255; d[o + 1] = g * 255;
  }
  const t = new T.Data3DTexture(d, N, N, N); t.format = T.RGFormat; t.type = T.UnsignedByteType; t.unpackAlignment = 1; t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
function detailTex() { // kachelbares Schneerelief als Normalen
  const N = 256, H = new Float32Array(N * N), r = rng(3), P = Array.from({ length: 4096 }, r), v = (x, y, p) => { const X = Math.floor(x), Y = Math.floor(y); let a = x - X, b = y - Y; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); const h = (i, j) => P[(((i % p + p) % p) * 73 + ((j % p + p) % p) * 179 + p * 31) & 4095]; return (h(X, Y) * (1 - a) + h(X + 1, Y) * a) * (1 - b) + (h(X, Y + 1) * (1 - a) + h(X + 1, Y + 1) * a) * b; };
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { let s = 0, a = 1; for (const p of [6, 13, 27, 55]) { s += a * v(i / N * p, j / N * p, p); a *= .52; } H[j * N + i] = s; }
  const d = new Uint8Array(N * N * 4); for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const q = (j * N + i) * 4, dx = H[j * N + (i + 1) % N] - H[j * N + (i + N - 1) % N], dy = H[((j + 1) % N) * N + i] - H[((j + N - 1) % N) * N + i]; d[q] = clamp(dx * 560 + 128, 0, 255); d[q + 1] = clamp(dy * 560 + 128, 0, 255); d[q + 2] = H[j * N + i] * 120; d[q + 3] = 255; }
  const t = new T.DataTexture(d, N, N); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
// Spurenkarte: 40-m-Kachel, wandert mit der Kamera mit
const TRN = 1024, TRS = 40;
class Trail {
  constructor(gfx) { this.g = gfx; const d = new Uint8Array(TRN * TRN).fill(128); this.tex = new T.DataTexture(d, TRN, TRN, T.RedFormat); this.tex.wrapS = this.tex.wrapT = T.RepeatWrapping; this.tex.magFilter = this.tex.minFilter = T.LinearFilter; this.tex.unpackAlignment = 1; this.tex.needsUpdate = true; this.d = d; this.q = []; this.cx = this.cy = 1e9; U.uTrail.value = this.tex; }
  add(x, y, yaw, r, dep) { if (Math.abs(x - this.cx) < 19 && Math.abs(y - this.cy) < 19) this.q.push([x, y, yaw, r, dep]); }
  rect(x0, y0, w, h) { // in Pixeln, darf nicht umbrechen
    const gl = this.g.gl, t = this.g.r.properties.get(this.tex).__webglTexture; if (!t) return; this.g.r.state.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, TRN); gl.texSubImage2D(gl.TEXTURE_2D, 0, x0, y0, w, h, gl.RED, gl.UNSIGNED_BYTE, this.d, y0 * TRN + x0); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0);
  }
  update(cx, cy) {
    const px = TRN / TRS, m = TRN - 1;
    if (Math.abs(cx - this.cx) > 30 || Math.abs(cy - this.cy) > 30) { this.d.fill(128); this.rect(0, 0, TRN, TRN); this.cx = Math.round(cx); this.cy = Math.round(cy); }
    while (Math.abs(cx - this.cx) > 1) { const s = Math.sign(cx - this.cx); this.cx += s; const x0 = Math.floor((this.cx + s * 19.5) * px) & m, w = Math.min(32, TRN - x0); for (let y = 0; y < TRN; y++) this.d.fill(128, y * TRN + x0, y * TRN + x0 + w); this.rect(x0, 0, w, TRN); }
    while (Math.abs(cy - this.cy) > 1) { const s = Math.sign(cy - this.cy); this.cy += s; const y0 = Math.floor((this.cy + s * 19.5) * px) & m, h = Math.min(32, TRN - y0); this.d.fill(128, y0 * TRN, (y0 + h) * TRN); this.rect(0, y0, TRN, h); }
    let k = 0; for (const [x, y, yaw, r, dep] of this.q.splice(0, 24)) {
      const R = Math.ceil(r * 1.9 * px) + 1, X = Math.floor(x * px), Y = Math.floor(y * px), c = Math.cos(yaw), s = Math.sin(yaw);
      for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) { const dx = (i + X + .5) / px - x, dy = (j + Y + .5) / px - y, u = dx * c + dy * s, v = -dx * s + dy * c, q = Math.sqrt((u / 1.15) ** 2 + v * v) / r; const e = -dep * (1 - sstep(q, .65, 1.2)) + dep * .42 * Math.exp(-(((q - 1.4) / .28) ** 2)); const o = ((Y + j) & m) * TRN + ((X + i) & m); if (e < -.004) this.d[o] = Math.min(this.d[o], 128 + e * 640); else if (e > .004) this.d[o] = Math.min(255, this.d[o] + e * 500); }
      const x0 = (X - R) & m, y0 = (Y - R) & m, w = 2 * R + 1; for (const [a, b] of x0 + w > TRN ? [[x0, TRN - x0], [0, x0 + w - TRN]] : [[x0, w]]) for (const [e, f] of y0 + w > TRN ? [[y0, TRN - y0], [0, y0 + w - TRN]] : [[y0, w]]) this.rect(a, e, b, f); k++;
    }
  }
}

// ---------------------------------------------------------------- Tiere
const SKIN = `in vec4 aP;in vec4 aN;in vec4 aF;in vec4 aC;in vec4 aB;in vec4 aW;uniform vec4 uB[90];uniform vec3 uLo,uHi;uniform float uLen,uFur;uniform vec4 uPose;uniform vec2 uYaw;uniform vec3 uForce;uniform float uGrav;uniform mat3 uTilt;
vec3 rest;vec4 r0,r1,r2;float len;
void bone(){rest=uLo+(uHi-uLo)*aP.xyz;len=aP.w*uLen*uFur;ivec4 b=ivec4(aB+.5)*3;r0=uB[b.x]*aW.x+uB[b.y]*aW.y+uB[b.z]*aW.z+uB[b.w]*aW.w;b+=1;r1=uB[b.x]*aW.x+uB[b.y]*aW.y+uB[b.z]*aW.z+uB[b.w]*aW.w;b+=1;r2=uB[b.x]*aW.x+uB[b.y]*aW.y+uB[b.z]*aW.z+uB[b.w]*aW.w;}
vec3 pt(vec3 p){vec4 q=vec4(p,1.);return vec3(dot(r0,q),dot(r1,q),dot(r2,q));}
vec3 dr(vec3 p){return vec3(dot(r0.xyz,p),dot(r1.xyz,p),dot(r2.xyz,p));}
vec3 yw(vec3 p){return vec3(p.x*uYaw.x-p.y*uYaw.y,p.x*uYaw.y+p.y*uYaw.x,p.z);}
`;
const FURV = SKIN + `uniform float uN,uLift;out vec3 vR,vP,vN,vT,vC;out vec3 vH;
void main(){bone();float h=float(gl_InstanceID)/uN;vec3 n=normalize(dr(aN.xyz)),f=dr(aF.xyz);vec3 P=pt(rest);n=yw(n);f=yw(f);float fl=clamp(len*uPose.w/uGrav,0.,1.4);
 float wv=sin(P.x*3.1+P.z*2.3-uTime*6.5)*sin(P.y*2.7+uTime*3.7);vec3 d=normalize(f+n*uLift*step(1e-4,len)+(uForce*(.8+.4*wv)+vec3(0,0,-.55))*h*fl+vec3(0,0,1e-5));
 vec3 W=yw(P)*uPose.w+uPose.xyz+d*len*h*uPose.w;vR=rest;vP=W;vN=n;vT=normalize(f+n*.2+(uForce+vec3(0,0,-.55))*2.*h*fl+vec3(0,0,1e-5));vC=aC.rgb*aC.rgb;vH=vec3(h,len*uPose.w,aN.w);gl_Position=projectionMatrix*viewMatrix*vec4(W,1.);}`;
const FURF = `uniform sampler3D uStrand;uniform float uDens,uClump,uPep,uVar;uniform vec3 uTint;uniform vec2 uTuft;uniform float uFlash;in vec3 vR,vP,vN,vT,vC;in vec3 vH;
void main(){float h=vH.x;vec3 q=vR*uDens;vec2 s=vec2(1.,.5);float a=1.;vec3 c=max(vC,vec3(0.))*uTint;
 if(vH.y>.0022){vec3 cl=vec3(texture(uStrand,q*.19).rg,texture(uStrand,q*.17+.37).r)-.45;c*=clamp(1.+uVar*(cl.x+.02),.4,1.6);s=texture(uStrand,q+cl*h*h*uClump).rg;float tf=texture(uStrand,q*uTuft.x+.61).r*.75+texture(uStrand,q*uTuft.x*.45+.2).r*.45;float ty=uTuft.y*smoothstep(.012,.05,vH.y);s.r*=mix(1.,.38+.95*tf,ty);c*=mix(1.,.55+.75*tf,ty*.8);if(h>0.){float w=max(fwidth(s.r),.05);a=clamp((s.r-h*.92)/w+.5,0.,1.);if(a<.08)discard;}
  c*=mix(.40,1.55,h)*(.78+.44*s.g);if(s.g<.24)c*=mix(1.,.25,uPep*min(h*2.,1.));else if(s.g>.84)c=c*mix(1.,1.7,uPep*h)+.02*uPep*h;}
 else if(h>0.)discard;
 vec3 N=normalize(vN),V=normalize(cameraPosition-vP),L=uSun,Tt=normalize(vT);float sh=shadow(vP+N*.04+L*.05);float tl=dot(Tt,L),sl=sqrt(max(1.-tl*tl,0.));float ndl=dot(N,L);float dif=clamp((ndl+.30)/1.30,0.,1.);dif*=mix(.30,1.05,h)*mix(.55,1.,sl);
 vec3 H=normalize(L+V);float th=dot(Tt,H);float sp=pow(max(1.-th*th,0.),24.)*.05*step(0.,ndl+.3)*h;
 float back=max(dot(-V,L),0.);float rim=clamp(1.-abs(dot(N,V)),0.,1.);float st=shadow(vP+N*(.06+vH.y*.8)+L*.14);float tr=(pow(back,2.)*pow(rim,1.6)*1.15+.10*pow(rim,3.)*clamp(dot(N,L)+.6,0.,1.))*h*h*(vH.y>.0022?1.:.0);
 vec3 E=ESUN*mix(sh,1.,.0);vec3 col=c/PI*(E*dif*sh+irr(N)*mix(.45,1.45,h))+E*sh*sp+E*st*tr*sqrt(c)*2.3;
 if(vH.y<=.0022){float g=pow(max(dot(N,H),0.),60.);col+=E*sh*g*.12+irr(reflect(-V,N))*.012;}
 col=mix(col,vec3(1.4,.55,.35),uFlash*.35);o_=vec4(fog(col,vP),a);}`;
const EXTF = `uniform vec3 uTint;uniform float uFlash,uGlow;in vec3 vR,vP,vN,vT,vC;in vec3 vH;
void main(){vec3 N=normalize(vN),V=normalize(cameraPosition-vP),L=uSun,H=normalize(L+V);float eye=step(.6,vH.z);float sh=shadow(vP+N*.03+L*.05);vec3 c=max(vC,vec3(0.));float dif=max(dot(N,L),0.);float g=pow(max(dot(N,H),0.),mix(28.,400.,eye))*mix(.10,1.2,eye);float fr=pow(clamp(1.-dot(N,V),0.,1.),5.);
 vec3 col=c/PI*(ESUN*dif*sh+irr(N)*(1.15+eye*.8))+ESUN*sh*g*.5+irr(reflect(-V,N))/PI*(.04+fr*.5)*mix(.35,1.,eye);col+=eye*c*uGlow+c*ESUN*sh*pow(max(dot(-V,L),0.),2.)*.05*(1.-eye);col=mix(col,vec3(1.4,.55,.35),uFlash*.25);o_=vec4(fog(col,vP),1.);}`;
const SHV = SKIN + `void main(){bone();vec3 W=yw(pt(rest)+dr(aF.xyz)*len*.55)*uPose.w+uPose.xyz;gl_Position=projectionMatrix*viewMatrix*vec4(W,1.);}`;
export const TIERE = {};
export async function loadAnimals(man, get) {
  for (const k in man) {
    const m = man[k], b = Uint8Array.from(atob(JSON.parse(new TextDecoder().decode(await get(`data/${k}.json`))).base64), c => c.charCodeAt(0)).buffer; m.geo = m.lods.map(l => {
      const src = new DataView(b, l.vo, l.n * 28), P = new Uint16Array(l.n * 4), N = new Int8Array(l.n * 4), F = new Int8Array(l.n * 4), C = new Uint8Array(l.n * 4), B = new Uint8Array(l.n * 4), W = new Uint8Array(l.n * 4);
      for (let i = 0; i < l.n; i++) for (let j = 0; j < 4; j++) { const o = i * 28; P[i * 4 + j] = src.getUint16(o + j * 2, true); N[i * 4 + j] = src.getInt8(o + 8 + j); F[i * 4 + j] = src.getInt8(o + 12 + j); C[i * 4 + j] = src.getUint8(o + 16 + j); B[i * 4 + j] = src.getUint8(o + 20 + j); W[i * 4 + j] = src.getUint8(o + 24 + j); }
      const at = { aP: new T.BufferAttribute(P, 4, true), aN: new T.BufferAttribute(N, 4, true), aF: new T.BufferAttribute(F, 4, true), aC: new T.BufferAttribute(C, 4, true), aB: new T.BufferAttribute(B, 4, false), aW: new T.BufferAttribute(W, 4, true) }, ix = new T.BufferAttribute(new Uint16Array(b.slice(l.io, l.io + l.ni * 2)), 1);
      const mk = (cls, s, n) => { const g = new cls(); for (const a in at) g.setAttribute(a, at[a]); g.setIndex(ix); g.setDrawRange(s, n); g.boundingSphere = new T.Sphere(new T.Vector3(), 1e6); return g; };
      return { l, at, ix, mk, ext: l.ni > l.nfur ? mk(T.BufferGeometry, l.nfur, l.ni - l.nfur) : null, all: mk(T.BufferGeometry, 0, l.ni) };
    }); TIERE[k] = m;
  }
}
const LOOK = { wolf: { dens: 1 / .072, clump: .62, pep: .8, grav: .06, shells: 28, fur: 1.8, bright: 2.0, vr: .35, lift: .42, tuft: [.27, 1] }, mammut: { dens: 1 / .46, clump: .85, pep: .35, grav: .30, shells: 30, fur: 1.15, bright: 2.0, vr: .8, tuft: [.30, .45] }, rentier: { dens: 1 / .10, clump: .35, pep: .25, grav: .10, shells: 14, fur: 1.1, bright: 1.25, vr: .35 }, baer: { dens: 1 / .15, clump: .6, pep: .3, grav: .10, shells: 20, fur: 1.3, bright: 1.3, vr: .5, lift: .3, tuft: [.3, .7] } };
export class Body { // Darstellung eines Tieres
  constructor(gfx, kind, o = {}) {
    this.g = gfx; this.kind = kind; const m = this.m = TIERE[kind], K = this.K = LOOK[kind]; this.B = new Float32Array(360); this.scale = o.scale || 1; this.lod = -1; this.vis = true;
    const u = this.u = { uB: { value: this.B }, uLo: { value: new T.Vector3() }, uHi: { value: new T.Vector3() }, uLen: { value: 1 }, uFur: { value: (o.fur || 1) * K.fur }, uPose: { value: new T.Vector4(0, 0, 0, this.scale) }, uYaw: { value: new T.Vector2(1, 0) }, uForce: { value: new T.Vector3() }, uGrav: { value: K.grav }, uN: { value: 10 }, uDens: { value: K.dens }, uClump: { value: K.clump }, uPep: { value: o.pep ?? K.pep }, uVar: { value: K.vr }, uLift: { value: K.lift || .22 }, uTuft: { value: new T.Vector2(...(K.tuft || [.23, .35])) }, uTint: { value: V3((o.tint || [1, 1, 1]).map(v => v * K.bright)) }, uFlash: { value: 0 }, uGlow: { value: o.glow ?? .25 } };
    this.fm = mat(FURV, FURF, u, { alphaToCoverage: true }); this.em = mat(FURV, EXTF, u); this.sm = gfx.depthMat(SHV, u);
    this.fg = m.geo.map(G => { const g = G.mk(T.InstancedBufferGeometry, 0, G.l.nfur); g.instanceCount = 1; return g; });
    this.fur = new T.Mesh(this.fg[0], this.fm); this.ext = new T.Mesh(m.geo[0].ext, this.em); this.sh = new T.Mesh(m.geo[1].all, this.sm); for (const q of [this.fur, this.ext, this.sh]) { q.frustumCulled = false; q.matrixAutoUpdate = false; } this.fur.renderOrder = -1; this.ext.renderOrder = -2; gfx.scene.add(this.fur, this.ext); gfx.shScene.add(this.sh); gfx.bodies.add(this); this.setLod(0, 10);
  }
  setLod(i, n) { if (i !== this.lod) { this.lod = i; const l = this.m.geo[i].l; this.fur.geometry = this.fg[i]; this.ext.geometry = this.m.geo[i].ext; this.u.uLo.value.fromArray(l.lo); this.u.uHi.value.fromArray(l.hi); this.u.uLen.value = l.len; const s = this.m.geo[1].l; this.sm.uniforms.uLo.value.fromArray(s.lo); this.sm.uniforms.uHi.value.fromArray(s.hi); this.sm.uniforms.uLen.value = s.len; } this.fg[i].instanceCount = n; this.u.uN.value = n; }
  update(M, x, y, z, yaw, force) {
    const b = this.m.bones, B = this.B; for (let i = 0; i < b.length; i++) { const m = M[b[i]], q = i * 12; for (let r = 0; r < 3; r++) { B[q + r * 4] = m.R[r * 3]; B[q + r * 4 + 1] = m.R[r * 3 + 1]; B[q + r * 4 + 2] = m.R[r * 3 + 2]; B[q + r * 4 + 3] = m.t[r]; } }
    this.u.uPose.value.set(x, y, z, this.scale); this.u.uYaw.value.set(Math.cos(yaw), Math.sin(yaw)); this.u.uForce.value.set(...force); }
  cull() { const { x, y, z } = this.u.uPose.value; const c = this.g.cam.position, d = Math.hypot(c.x - x, c.y - y, c.z - z), big = this.kind === 'mammut' ? 2.4 : this.kind === 'wolf' ? 1 : 1.5, f = this.g.fwd, front = (x - c.x) * f.x + (y - c.y) * f.y + (z - c.z) * f.z > -4 * big && d < 420;
    this.fur.visible = this.ext.visible = this.vis && front; this.sh.visible = this.vis && Math.hypot(x - U.uFocus.value.x, y - U.uFocus.value.y) < 34; const e = d / big / this.g.q.near, S = this.K.shells * this.g.q.fur; this.setLod(e > 15 ? 1 : 0, Math.max(3, Math.round(e < 6 ? S : e < 14 ? S * .7 : e < 30 ? S * .42 : S * .2)));
  }
  remove() { this.g.bodies.delete(this); this.g.scene.remove(this.fur, this.ext); this.g.shScene.remove(this.sh); this.fm.dispose(); this.em.dispose(); this.sm.dispose(); }
}

// ---------------------------------------------------------------- Welt
function terrain(gfx) {
  const ax = []; { let s = .3, p = 0; const o = [0]; while (p < 940) { p += s; if (p > 11) s *= 1.075; o.push(p); } for (let i = o.length - 1; i > 0; i--) ax.push(-o[i]); ax.push(...o); }
  const n = ax.length, P = new Float32Array(n * n * 2), I = new Uint32Array((n - 1) * (n - 1) * 6); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { P[(j * n + i) * 2] = ax[i]; P[(j * n + i) * 2 + 1] = ax[j]; } let q = 0; for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; I.set([a, a + 1, a + n, a + 1, a + n + 1, a + n], q); q += 6; }
  const g = new T.BufferGeometry(); g.setAttribute('p', new T.BufferAttribute(P, 2)); g.setIndex(new T.BufferAttribute(I, 1)); const u = { uO: { value: new T.Vector2() } };
  const m = new T.Mesh(g, mat(`in vec2 p;uniform vec2 uO;uniform highp sampler2D uH;out vec3 vP;float H(vec2 w){vec2 t=clamp(w+${HS}.,0.,${HN}.-.01);ivec2 i=ivec2(t);vec2 f=t-vec2(i);return mix(mix(texelFetch(uH,i,0).r,texelFetch(uH,i+ivec2(1,0),0).r,f.x),mix(texelFetch(uH,i+ivec2(0,1),0).r,texelFetch(uH,i+ivec2(1,1),0).r,f.x),f.y);}
   void main(){vec2 w=p+uO;vP=vec3(w,H(w));gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    `uniform sampler2D uHN,uDet,uTrail;uniform vec3 uFocus;in vec3 vP;float tr(vec2 w){return texture(uTrail,w/${TRS}.).r;}
   void main(){vec2 w=vP.xy;float d=length(vP-cameraPosition);vec2 sl=(texture(uHN,(clamp(w+${HS}.,0.,${HN}.)+.5)/${HN + 1}.).rg-.50196)*2.4;
   vec2 r=vec2(w.x*.93+w.y*.36,-w.x*.36+w.y*.93);vec2 a=texture(uDet,r*vec2(.045,.13)).rg-.502;vec2 b=texture(uDet,r*vec2(.21,.34)+.3).rg-.502;vec2 c=texture(uDet,w*1.35).rg-.502;float n1=1./(1.+d*.02),n2=1./(1.+d*.07);
   vec2 k=(a*vec2(.55,1.)*.62*n1+b*.34*n2);k=vec2(k.x*.93-k.y*.36,k.x*.36+k.y*.93)+c*.30*exp(-d*.16);sl+=k;float ao=1.;vec2 e=abs(w-uFocus.xy);float tf=(1.-smoothstep(15.5,18.5,max(e.x,e.y)));
   if(tf>0.){float s=${TRS}./${TRN}.;float h0=tr(w);sl+=tf*vec2(tr(w+vec2(s,0.))-tr(w-vec2(s,0.)),tr(w+vec2(0.,s))-tr(w-vec2(0.,s)))*.40/(2.*s)*.62;ao=1.-tf*max(.502-h0,0.)*1.5;}
   vec3 N=normalize(vec3(-sl,1.)),V=normalize(cameraPosition-vP),L=uSun,H=normalize(L+V);float sh=shadow(vP+vec3(0,0,.03));vec3 al=vec3(.80,.84,.90);float nl=max(dot(N,L),0.);
   float sp=pow(max(dot(N,H),0.),14.)*.032+pow(max(dot(-V,L),0.),6.)*.050*pow(1.-max(dot(N,V),0.),2.);vec3 col=al/PI*(ESUN*(nl+.012)*sh+irr(N)*ao)+ESUN*sh*sp;
   if(d<16.){vec2 g=w*34.;vec2 id=floor(g);vec3 h3=fract(sin(vec3(dot(id,vec2(127.1,311.7)),dot(id,vec2(269.5,183.3)),dot(id,vec2(419.2,371.9))))*43758.5453);vec2 e2=fract(g)-.25-.5*h3.xy;float px=fwidth(g.x)+fwidth(g.y);float gt=step(.985,h3.z)*step(.45,fract(h3.x*7.+dot(V.xy,vec2(9.,13.))))*(1.-smoothstep(.10,.16+px*.6,length(e2)))*exp(-d*.16);col+=ESUN*gt*.30*sh;}o_=vec4(fog(col,vP),1.);}`, u)); m.frustumCulled = false; gfx.scene.add(m); gfx.terrO = u.uO.value;
}
function sky(gfx, tb, th) {
  const g = new T.BufferGeometry(); g.setAttribute('p', new T.BufferAttribute(new Float32Array([-1, -1, 3, -1, -1, 3]), 2)); g.setDrawRange(0, 3); const u = { uIP: { value: new T.Matrix4() }, uCW: { value: new T.Matrix4() }, uBerg: { value: tb }, uHim: { value: th } }; gfx.skyU = u;
  const m = new T.Mesh(g, mat(`in vec2 p;uniform mat4 uIP,uCW;out vec3 vD;void main(){vec4 q=uIP*vec4(p,1.,1.);vD=mat3(uCW)*(q.xyz/q.w);gl_Position=vec4(p,1.,1.);}`,
    `uniform sampler2D uBerg,uHim;in vec3 vD;vec3 dec(vec3 c){return pow(c,vec3(2.6))*8.;}void main(){vec3 d=normalize(vD);float el=degrees(asin(clamp(d.z,-1.,1.))),u=.5-atan(d.y,d.x)/(2.*PI);vec3 a=dec(textureLod(uBerg,vec2(u,clamp((el+4.)/30.,.002,.998)),0.).rgb),b=dec(textureLod(uHim,vec2(u,clamp((el+2.)/92.,.004,.996)),0.).rgb);vec3 c=mix(a,b,smoothstep(20.,25.5,el));
   float k=max(d.z,2e-4)/5.5;float od=.0030*uMist*exp(-uCamH/5.5)*(1.-exp(-clamp(k*900.,-6.,60.)))/k;float low=1.-exp(-clamp(od,0.,9.));c=mix(c,fogc(max(dot(d,uSun),0.)),low*.8*.93);o_=vec4(c,0.);}`, u, { depthWrite: false, depthFunc: T.LessEqualDepth })); m.frustumCulled = false; m.renderOrder = 5; gfx.scene.add(m);
}
function treeGeo(nb, seg, seed) {
  const r = rng(seed), P = [], UV = [], N = [], I = [], H = 9, box = (v, uv, n) => { P.push(...v); UV.push(...uv); N.push(...n); };
  for (let i = 0; i < 6; i++) { const a = i / 5 * 6.2832; box([Math.cos(a) * .12, Math.sin(a) * .12, -.4], [-1, 0], [Math.cos(a), Math.sin(a), 0]); box([Math.cos(a) * .015, Math.sin(a) * .015, H], [-1, 1], [Math.cos(a), Math.sin(a), 0]); } for (let i = 0; i < 5; i++) I.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
  for (let i = 0; i < nb; i++) {
    const q = .07 + .93 * (i + r()) / nb, z = q * H, L = (Math.pow(1 - q, .8) * H * .25 * (.72 + .5 * r()) + .22) * (nb < 40 ? 1.25 : 1), a = i * 2.399 + r() * .5, c = Math.cos(a), s = Math.sin(a), w = L * .40 + .13, o = P.length / 3, fold = .16 + .1 * r();
    for (let k = 0; k <= seg; k++) { const u = k / seg, zz = z - L * (.12 * u + .42 * u * u - .16 * u ** 4) + .05; for (const e of [-1, 0, 1]) { const ww = e * w * (1 - .25 * u); box([c * L * u - s * ww, s * L * u + c * ww, zz - Math.abs(e) * L * fold * (1 - .4 * u)], [u, .5 + e * .5], [c * (.35 + .3 * u) - s * e * .5, s * (.35 + .3 * u) + c * e * .5, .62]); } }
    for (let k = 0; k < seg; k++) for (let e = 0; e < 2; e++) { const b = o + k * 3 + e; I.push(b, b + 3, b + 1, b + 1, b + 3, b + 4); }
  }
  const g = new T.InstancedBufferGeometry(); g.setAttribute('p', new T.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(UV), 2)); g.setAttribute('n', new T.BufferAttribute(new Float32Array(N), 3)); g.setIndex(I); return g;
}
const instA = (g, name, n, k) => { const a = new T.InstancedBufferAttribute(new Float32Array(n * k), k); a.setUsage(T.DynamicDrawUsage); g.setAttribute(name, a); return a; };
function trees(gfx, list, tex, far) {
  const VS = `in vec3 p,n;in vec2 uv;in vec4 iP;in vec2 iR;out vec3 vP,vN;out vec2 vU;out float vA;void main(){float c=cos(iR.x),s=sin(iR.x);vec3 q=p*iP.w;q.xy=mat2(c,s,-s,c)*q.xy;float sw=sin(uTime*1.3+iP.x)*.012+sin(uTime*2.9+p.z+iP.y)*.006;q.x-=sw*q.z*(.4+.2*length(p.xy));vP=q+iP.xyz;vN=vec3(mat2(c,s,-s,c)*n.xy,n.z);vU=uv;vA=length(p.xy)/(.25+(9.-p.z)*.26);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
  const FS = `uniform sampler2D uAst;in vec3 vP,vN;in vec2 vU;in float vA;uniform float uNear;void main(){vec4 t=vU.x<0.?vec4(.22,.18,.155,1.):texture(uAst,vU);float a=clamp((t.a-.42)/max(fwidth(t.a),1e-3)+.5,0.,1.);if(a<.05)discard;vec3 al=t.rgb*t.rgb;vec3 N=normalize(vN),V=normalize(cameraPosition-vP);float dd=length(cameraPosition.xy-vP.xy);a*=(1.-smoothstep(uNear-7.,uNear,dd))*smoothstep(1.2,3.2,dd);float sn=smoothstep(.12,.45,al.g);al=mix(al,vec3(.028,.050,.034),sn*(1.-smoothstep(-.25,.55,dot(normalize(vN+vec3(0,0,.6)),V)+.35*N.z)));float ao=mix(.30,1.,clamp(vA,0.,1.));float sh=shadow(vP+uSun*.35);float dif=clamp((dot(N,uSun)+.25)/1.25,0.,1.);float b=pow(max(dot(-V,uSun),0.),4.);
   vec3 c=al/PI*(ESUN*sh*(dif*ao*ao+b*.32*ao)+irr(N)*ao);o_=vec4(fog(c,vP),a);}`, SV = `in vec3 p;in vec2 uv;in vec4 iP;in vec2 iR;out vec2 vU;void main(){float c=cos(iR.x),s=sin(iR.x);vec3 q=p*iP.w;q.xy=mat2(c,s,-s,c)*q.xy;vU=uv;gl_Position=projectionMatrix*viewMatrix*vec4(q+iP.xyz,1.);}`;
  const m = mat(VS, FS, { uAst: { value: tex }, uNear: gfx.uNear }, { side: T.DoubleSide, alphaToCoverage: true }), ms = gfx.depthMat(SV, { uAst: { value: tex } }, 'uniform sampler2D uAst;in vec2 vU;', 'if(vU.x>=0.&&texture(uAst,vU).a<.45)discard;'), L = [];
  for (const [nb, seg, d0, d1, seed] of [[150, 3, 0, 34, 1]]) { const g = treeGeo(nb, seg, seed), a = instA(g, 'iP', list.length, 4), b = instA(g, 'iR', list.length, 2), o = new T.Mesh(g, m); o.frustumCulled = false; gfx.scene.add(o); L.push({ g, a, b, d0, d1 }); { const gs = treeGeo(26, 2, 5), sa = instA(gs, 'iP', 90, 4), sb = instA(gs, 'iR', 90, 2), os = new T.Mesh(gs, ms); os.frustumCulled = false; gfx.shScene.add(os); L.sh = { g: gs, a: sa, b: sb }; } }
  far.generateMipmaps = true; const bg = new T.InstancedBufferGeometry(); bg.setAttribute('p', new T.BufferAttribute(new Float32Array([-1, 0, 1, 0, 1, 1, -1, 1]), 2)); bg.setIndex([0, 1, 2, 0, 2, 3]); const ba = instA(bg, 'iP', list.length, 4), bb = instA(bg, 'iR', list.length, 2);
  const bm = new T.Mesh(bg, mat(`in vec2 p;in vec4 iP;in vec2 iR;uniform float uNear;out vec3 vP;out vec2 vU,vV;out float vK,vF;void main(){vec2 d=cameraPosition.xy-iP.xy;float l=length(d);d/=l;float H=9.*iP.w;vec3 w=iP.xyz+vec3(-d.y,d.x,0.)*p.x*H*.265+vec3(0,0,p.y*1.06*H-.03*H);vP=w;float a=atan(d.y,d.x)/6.2831853*8.+8.;float k=floor(a);vK=smoothstep(.25,.75,a-k);vec2 c=vec2((p.x*.5+.5)*.98+.01,p.y);vU=vec2((mod(k,8.)+c.x)/8.,(3.-iR.x+c.y)/4.);vV=vec2((mod(k+1.,8.)+c.x)/8.,vU.y);vF=smoothstep(uNear-9.,uNear-3.,l);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
    `uniform sampler2D uAst;in vec3 vP;in vec2 vU,vV;in float vK,vF;void main(){vec4 a=texture(uAst,vU),b=texture(uAst,vV);vec4 t=mix(vec4(pow(a.rgb,vec3(2.2))*4.*a.a,a.a),vec4(pow(b.rgb,vec3(2.2))*4.*b.a,b.a),vK);float k=clamp((t.a-.38)*2.2+.5,0.,1.)*vF;if(k<.06)discard;o_=vec4(fog(t.rgb/max(t.a,.05),vP),k);}`, { uAst: { value: far }, uNear: gfx.uNear }, { alphaToCoverage: true, side: T.DoubleSide })); bm.frustumCulled = false; gfx.scene.add(bm); L.push({ g: bg, a: ba, b: bb, d0: 25, d1: 1e9 });
  gfx.updTrees = () => {
    const c = gfx.cam.position, f = gfx.fwd, k = gfx.q.near, fc = U.uFocus.value; for (const l of L) l.n = 0; let ns = 0;
    for (const t of list) { const dx = t.x - c.x, dy = t.y - c.y, d = Math.hypot(dx, dy); if (dx * f.x + dy * f.y > -12 && d < gfx.q.far) for (const l of L) if (d >= l.d0 * k && d < l.d1 * k) { l.a.array.set([t.x, t.y, t.z, t.s], l.n * 4); l.b.array.set([l.g === bg ? t.v : t.r, 0], l.n * 2); l.n++; } const ex = t.x - fc.x, ey = t.y - fc.y; if (ns < 90 && ex * ex + ey * ey < 70 * 70 && Math.abs(-ex * SUN[1] + ey * SUN[0]) < 34 && ex * SUN[0] + ey * SUN[1] > -32) { L.sh.a.array.set([t.x, t.y, t.z, t.s], ns * 4); L.sh.b.array.set([t.r, 0], ns * 2); ns++; } }
    for (const l of L) { l.g.instanceCount = l.n; l.a.clearUpdateRanges(); l.a.addUpdateRange(0, l.n * 4); l.b.clearUpdateRanges(); l.b.addUpdateRange(0, l.n * 2); l.a.needsUpdate = l.b.needsUpdate = true; } L.sh.g.instanceCount = ns; L.sh.a.needsUpdate = L.sh.b.needsUpdate = true;
  };
}
function grass(gfx, avoid) {
  const r = rng(5), P = [], A = [], I = [], nb = 24; for (let b = 0; b < nb; b++) { const a = r() * 6.2832, sp = Math.abs(r() + r() - 1) * .13, h = .45 + .65 * r(), lean = .1 + .95 * r(), o = P.length / 3, wx = -Math.sin(a), wy = Math.cos(a), cl = .5 + .85 * r(); for (let k = 0; k < 4; k++) { const t = k / 3, z = h * (t - .25 * lean * t ** 2.4), q = lean * h * t ** 1.8, w = .0034 * (1 - t * .85); for (const s of k < 3 ? [-1, 1] : [0]) { P.push(Math.cos(a) * (sp / .3 + q) + wx * w * s / .3, Math.sin(a) * (sp / .3 + q) + wy * w * s / .3, z); A.push(t, cl); } } I.push(o, o + 1, o + 2, o + 1, o + 3, o + 2, o + 2, o + 3, o + 4, o + 3, o + 5, o + 4, o + 4, o + 5, o + 6); }
  const g = new T.InstancedBufferGeometry(); g.setAttribute('p', new T.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('q', new T.BufferAttribute(new Float32Array(A), 2)); g.setIndex(I); const a = instA(g, 'iP', QUAL.hoch.grass, 4);
  const m = new T.Mesh(g, mat(`in vec3 p;in vec2 q;in vec4 iP;out vec3 vP;out vec2 vQ;void main(){float h=iP.w;float s=h*31.7;float c=cos(s),k=sin(s);vec3 v=p*h;v.xy=mat2(c,k,-k,c)*v.xy;float w=sin(uTime*2.2+iP.x*.6+iP.y*.4)*.10+sin(uTime*5.1+iP.x*2.)*.04-.22;v.x+=w*q.x*q.x*h;v.y+=w*.4*q.x*q.x*h;vP=v+iP.xyz;vQ=q;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
    `in vec3 vP;in vec2 vQ;void main(){vec3 c=vec3(.42,.31,.18)*vQ.y*mix(.55,1.1,vQ.x);vec3 V=normalize(cameraPosition-vP);float sh=shadow(vP+uSun*.1);float b=pow(max(dot(-V,uSun),0.),3.);c=c/PI*(ESUN*sh*(.42+b*.42)+irr(vec3(0,0,1))*mix(.5,1.,vQ.x));o_=vec4(fog(c,vP),1.);}`, {}, { side: T.DoubleSide })); m.frustumCulled = false; gfx.scene.add(m);
  let lx = 1e9, ly = 1e9; gfx.updGrass = () => { const c = gfx.cam.position, f = gfx.fwd, cx = c.x + f.x * 14, cy = c.y + f.y * 14; if (Math.hypot(cx - lx, cy - ly) < 2.5) return; lx = cx; ly = cy; let n = 0; const N = gfx.q.grass; const s = 1.15, R = gfx.q.grassR, X = Math.round(cx / s), Y = Math.round(cy / s), K = Math.ceil(R / s); for (let j = -K; j <= K && n < N; j++) for (let i = -K; i <= K && n < N; i++) { if (i * i + j * j > K * K) continue; const gx = X + i, gy = Y + j, q = rng(gx * 7919 + gy * 104729 + 13), x = (gx + q()) * s, y = (gy + q()) * s; if (fbm(x * .13 + 2, y * .13, 2, 51) + q() * .07 < .555 || avoid(x, y)) continue; const e = 1 - sstep(Math.hypot(x - cx, y - cy), R * .7, R); a.array.set([x, y, ground(x, y) - .04, .30 * (.45 + .8 * q()) * (.3 + .7 * e)], n++ * 4); } g.instanceCount = n; a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true; };
}
function rocks(gfx, list) {
  const VS = `in vec3 p,n;in float m;in vec4 iP;in vec4 iR;out vec3 vP,vN;out float vM;void main(){float c=cos(iR.x),s=sin(iR.x);mat2 R=mat2(c,s,-s,c);vec3 q=p*iR.yyz;q.xy=R*q.xy;vP=q*iP.w+iP.xyz;vN=vec3(R*n.xy,n.z);vM=m;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
  const m = mat(VS, `uniform sampler2D uDet;in vec3 vP,vN;in float vM;void main(){vec3 N=normalize(vN);vec2 d=texture(uDet,vP.xz*.5+vP.y*.3).rg-.502,e=texture(uDet,vP.yz*.9).rg-.502;float s=smoothstep(.35,.6,vM+(d.x+e.y)*.9);N=normalize(N+vec3(d*.9+e*.5,e.x*.4)*(1.-s*.75));vec3 al=mix(vec3(.062,.055,.052)*(1.+3.*d.y),vec3(.80,.84,.90),s);vec3 V=normalize(cameraPosition-vP);float sh=shadow(vP+N*.06);vec3 c=al/PI*(ESUN*sh*max(dot(N,uSun),0.)+irr(N))+ESUN*sh*pow(max(dot(N,normalize(uSun+V)),0.),18.)*.02;o_=vec4(fog(c,vP),1.);}`), ms = gfx.depthMat(`in vec3 p;in vec4 iP;in vec4 iR;void main(){float c=cos(iR.x),s=sin(iR.x);vec3 q=p*iR.yyz;q.xy=mat2(c,s,-s,c)*q.xy;gl_Position=projectionMatrix*viewMatrix*vec4(q*iP.w+iP.xyz,1.);}`, {});
  for (let v = 0; v < 3; v++) {
    const L = list.filter((_, i) => i % 3 === v), b = new T.IcosahedronGeometry(1, 14), P = b.attributes.position, M = new Float32Array(P.count), o = v * 17 + 3;
    for (let i = 0; i < P.count; i++) { let x = P.getX(i), y = P.getY(i), z = P.getZ(i); const f = 1 + .88 * (fbm(x * 1.3 + o, y * 1.3 + z * 1.1 + o * 2, 5, 3) - .5), nz = z, q = a => Math.sign(a) * Math.pow(Math.abs(a), .85); x = q(x * f) * 1.25; y = q(y * f); z = q(z * f) * .72; M[i] = sstep(nz + (fbm(x * 5, y * 5, 3, 9) - .5) * .5, .25, .65); P.setXYZ(i, x, y, z + M[i] * .06); }
    // gemeinsame Punkte zusammenfassen für glatte Normalen
    const key = new Map(), acc = []; const id = []; for (let i = 0; i < P.count; i++) { const k = P.getX(i).toFixed(4) + P.getY(i).toFixed(4) + P.getZ(i).toFixed(4); if (!key.has(k)) { key.set(k, acc.length); acc.push([0, 0, 0]); } id.push(key.get(k)); } const A = new T.Vector3(), B = new T.Vector3(), C = new T.Vector3(); for (let i = 0; i < P.count; i += 3) { A.fromBufferAttribute(P, i); B.fromBufferAttribute(P, i + 1).sub(A); C.fromBufferAttribute(P, i + 2).sub(A); B.cross(C); for (let j = 0; j < 3; j++) { const q = acc[id[i + j]]; q[0] += B.x; q[1] += B.y; q[2] += B.z; } } const N = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) { const q = acc[id[i]], l = Math.hypot(...q) || 1; N.set([q[0] / l, q[1] / l, q[2] / l], i * 3); }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('p', P); g.setAttribute('n', new T.BufferAttribute(N, 3)); g.setDrawRange(0, P.count); g.setAttribute('m', new T.BufferAttribute(M, 1)); const a = instA(g, 'iP', L.length, 4), c = instA(g, 'iR', L.length, 4); L.forEach((t, i) => { a.array.set([t.x, t.y, t.z, t.s], i * 4); c.array.set([t.r, t.w || 1, t.h || 1, 0], i * 4); }); g.instanceCount = L.length; for (const [mt, sc] of [[m, gfx.scene], [ms, gfx.shScene]]) { const o = new T.Mesh(g, mt); o.frustumCulled = false; sc.add(o); }
  }
}

// ---------------------------------------------------------------- Schnee in der Luft
class Fx {
  constructor(gfx, tex) {
    this.g = gfx; const quad = [-1, -1, 1, -1, 1, 1, -1, 1], mk = (attrs, n) => { const g = new T.InstancedBufferGeometry(); g.setAttribute('p', new T.BufferAttribute(new Float32Array(quad), 2)); g.setIndex([0, 1, 2, 0, 2, 3]); const o = {}; for (const [k, s] of attrs) o[k] = instA(g, k, n, s); return [g, o]; };
    const LIT = `vec3 lit(vec3 d,float k){float c=max(dot(d,uSun),0.);return vec3(.50,.54,.66)*1.0+vec3(2.3,1.28,.62)*(.30+.95*pow(c,5.)+.35*pow(c,1.5))*k;}`, bl = { transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.SrcAlphaFactor, blendDst: T.OneMinusSrcAlphaFactor, blendSrcAlpha: T.ZeroFactor, blendDstAlpha: T.OneFactor };
    this.NP = 420; this.NC = QUAL.hoch.chunks; [this.pg, this.pa] = mk([['iP', 4], ['iA', 4]], this.NP);[this.cg, this.ca] = mk([['iP', 4], ['iV', 4]], this.NC); this.P = []; this.C = [];
    const pm = mat(LIT + `in vec2 p;in vec4 iP,iA;out vec2 vU;out vec4 vC;void main(){vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),u=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);float c=cos(iA.z),s=sin(iA.z);vec2 q=mat2(c,s,-s,c)*p;vec3 w=iP.xyz+(r*q.x+u*q.y)*iP.w;vec3 d=iP.xyz-cameraPosition;float l=length(d);vU=(p*.5+.5)*vec2(.25,.5)+vec2(mod(iA.y,4.)*.25,floor(iA.y/4.)*.5);vC=vec4(lit(d/l,iA.w),iA.x*clamp((l-.6)/1.6,0.,1.));vec4 v=viewMatrix*vec4(w,1.);v.xyz*=1.-min(iP.w*.5/l,.5);gl_Position=projectionMatrix*v;}`, `uniform sampler2D uTex;in vec2 vU;in vec4 vC;void main(){float a=texture(uTex,vU).r*vC.a;if(a<.004)discard;o_=vec4(vC.rgb,a);}`, { uTex: { value: tex } }, bl);
    const ST = `vec4 st(vec3 a,vec3 b,float r,vec2 p,out float k){vec4 A=projectionMatrix*viewMatrix*vec4(a,1.),B=projectionMatrix*viewMatrix*vec4(b,1.);k=1.;if(A.w<.25||B.w<.25)return vec4(0,0,-2,1);vec2 x=A.xy/A.w*uRes,y=B.xy/B.w*uRes;vec2 d=y-x;float l=length(d);float w=r*projectionMatrix[1][1]*uRes.y/A.w;float w2=clamp(w,.7,3.);d=l>.01?d/l:vec2(1,0);k=min(1.,pow(w/w2,1.2))*pow(1.8*w2/(l+1.8*w2),.9);vec2 o=(p.x<0.?x:y)+d*p.x*w2+vec2(-d.y,d.x)*p.y*w2;vec4 E=p.x<0.?A:B;return vec4(o/uRes*E.w,E.z,E.w);}`, cf = `in vec2 vU;in vec4 vC;void main(){float a=vC.a*clamp((1.-abs(vU.y))*1.6,0.,1.);o_=vec4(vC.rgb,a);}`, u = { uRes: gfx.uRes, uVel: { value: new T.Vector3() } }; this.vel = u.uVel.value;
    const cm = mat('uniform vec2 uRes;uniform vec3 uVel;' + LIT + ST + `in vec2 p;in vec4 iP,iV;out vec2 vU;out vec4 vC;void main(){float k;vec3 d=normalize(iP.xyz-cameraPosition);gl_Position=st(iP.xyz,iP.xyz+(iV.xyz-uVel)*.018,iP.w,p,k);vU=p;vC=vec4(lit(d,.85),k*iV.w);}`, cf, u, bl);
    const N = QUAL.hoch.flakes, [fg, fa] = mk([['iP', 4]], N), r = rng(9); for (let i = 0; i < N * 4; i++) fa.iP.array[i] = r(); this.fg = fg; fg.instanceCount = gfx.q.flakes;
    const fm = mat('uniform vec2 uRes;uniform vec3 uVel;' + LIT + ST + `in vec2 p;in vec4 iP;out vec2 vU;out vec4 vC;void main(){vec3 B=vec3(26.,26.,9.);float vz=.75+.5*iP.w;float e=fract(iP.w*7.13)*6.28;vec3 of=vec3(-1.35*uTime+.25*sin(uTime*1.6+e),-.45*uTime+.25*sin(uTime*1.3+e*1.7),-vz*uTime);vec3 c0=cameraPosition+vec3(-viewMatrix[0][2],-viewMatrix[1][2],-viewMatrix[2][2])*11.;vec3 X=mod(iP.xyz*B+of-c0+B*.5,B)-B*.5+c0;float k;vec3 v=vec3(-1.35,-.45,-vz)-uVel;gl_Position=st(X,X+v*.018,.0032+.0045*iP.w*iP.w,p,k);vU=p;vC=vec4(lit(normalize(X-cameraPosition),.85),k*.85);}`, cf, u, bl);
    for (const [g, m, o] of [[this.pg, pm, 7], [this.cg, cm, 8], [fg, fm, 9]]) { const q = new T.Mesh(g, m); q.frustumCulled = false; q.renderOrder = o; gfx.scene.add(q); }
  }
  kick(x, y, z, yaw, v, big, off) {
    if (Math.hypot(x - this.g.cam.position.x, y - this.g.cam.position.y) > 60) return; const R = Math.random, f = [Math.cos(yaw), Math.sin(yaw)], n = (big ? 9 : 3) * this.g.q.fx, sp = .45 + .10 * Math.min(v, 8);
    for (let i = 0; i < n; i++) { const a = R() * 6.28, s = (.3 + .7 * R()) * (big ? 1.5 : 1) * sp, b = (off ? -.10 : .22) * v; this.puff(x, y, z + .05, Math.cos(a) * s + f[0] * b, Math.sin(a) * s + f[1] * b, (.25 + .75 * R()) * (big ? 1.9 : 1.35) * (.35 + .1 * Math.min(v, 7)), big ? .18 : .08, big ? .60 : .30, (.7 + R()) * (big ? 1.3 : 1), (.4 + .6 * R()) * (big ? .30 : .24)); }
    const m = (big ? 34 : 12) * (.35 + .09 * Math.min(v, 8)) * this.g.q.fx; for (let i = 0; i < m; i++) { const a = R() * 6.28, s = Math.abs(R() + R() + R() - 1.5) * 1.3 * (big ? 1.7 : 1.15) * sp, b = off ? (-.25 + .6 * R()) * v : R() * .5 * v; this.C.push([x, y, z + .03, Math.cos(a) * s + f[0] * b, Math.sin(a) * s + f[1] * b, (.4 + .6 * R()) * (big ? 3.3 : 2.5) * (.3 + .09 * Math.min(v, 8)), (.4 + .6 * R()) ** 2 * (big ? .026 : .014), 0]); } if (this.C.length > this.NC) this.C.splice(0, this.C.length - this.NC);
  }
  puff(x, y, z, vx, vy, vz, r0, r1, life, al, lit = .62) { if (this.P.length >= this.NP) this.P.shift(); this.P.push([x, y, z, vx, vy, vz, r0, r1, life, al, 0, Math.random() * 8 | 0, Math.random() * 6.28, lit]); }
  update(dt) {
    let n = 0; const A = this.pa.iP.array, B = this.pa.iA.array, c = this.g.cam.position; this.P = this.P.filter(p => (p[10] += dt) < p[8]); const dist = p => (p[0] - c.x) ** 2 + (p[1] - c.y) ** 2; this.P.sort((a, b) => dist(b) - dist(a));
    for (const p of this.P) { const a = p[10], u = a / p[8], q = (1 - Math.exp(-3 * a)) / 3; A.set([p[0] + p[3] * q - .17 * a * a, p[1] + p[4] * q, p[2] + p[5] * q - .17 * a * a, p[6] + p[7] * (1 - Math.exp(-3.2 * u))], n * 4); B.set([p[9] * Math.min(u * 14, 1) * (1 - u) ** 1.4, p[11], p[12] + a * .5, p[13]], n * 4); n++; } this.pg.instanceCount = n; this.pa.iP.needsUpdate = this.pa.iA.needsUpdate = true;
    n = 0; const C = this.ca.iP.array, E = this.ca.iV.array; this.C = this.C.filter(p => { p[7] += dt; const k = Math.exp(-1.3 * dt); p[3] *= k; p[4] *= k; p[5] = p[5] * k - 8 * dt; p[0] += p[3] * dt; p[1] += p[4] * dt; p[2] += p[5] * dt; return p[7] < 1.1 && (p[7] < .1 || p[2] > ground(p[0], p[1]) - .02); }); for (const p of this.C) { C.set([p[0], p[1], p[2], p[6]], n * 4); E.set([p[3], p[4], p[5], Math.min(1, (1.1 - p[7]) * 4) * .9], n * 4); n++; } this.cg.instanceCount = n; this.ca.iP.needsUpdate = this.ca.iV.needsUpdate = true;
  }
}

// ---------------------------------------------------------------- Renderer
export const QUAL = { hoch: { scale: 1.5, ms: 4, sh: 2048, fur: 1, near: 1, far: 620, grass: 1500, grassR: 34, flakes: 3600, chunks: 700, fx: 1 }, mittel: { scale: 1.25, ms: 4, sh: 2048, fur: .72, near: .8, far: 430, grass: 800, grassR: 25, flakes: 2000, chunks: 420, fx: .75 }, niedrig: { scale: 1, ms: 2, sh: 1024, fur: .5, near: .6, far: 300, grass: 350, grassR: 18, flakes: 1000, chunks: 220, fx: .5 } };
export class Gfx {
  constructor(canvas, q) {
    this.q = QUAL[q]; const at = { alpha: false, antialias: false, depth: true, stencil: false }; let gl = null, wieso = ''; canvas.addEventListener('webglcontextcreationerror', e => wieso = e.statusMessage || wieso); for (const p of [{ powerPreference: 'high-performance' }, {}, { powerPreference: 'low-power' }]) { try { gl = canvas.getContext('webgl2', { ...at, ...p }); } catch (e) { wieso = e.message; } if (gl) break; }
    if (!gl) throw Object.assign(new Error('WebGL 2 fehlt' + (wieso ? ': ' + wieso : '')), { art: 'webgl' });
    this.r = new T.WebGLRenderer({ canvas, context: gl, ...at }); this.gl = gl; this.r.debug.onShaderError = (g, p, v, f) => { this.fehler ||= (g.getShaderInfoLog(v) || '') + (g.getShaderInfoLog(f) || '') + (g.getProgramInfoLog(p) || '') || 'Shader'; }; this.r.autoClear = false; this.r.outputColorSpace = T.LinearSRGBColorSpace; this.r.info.autoReset = false; LDR = !gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float'); const sm = gl.getInternalformatParameter(gl.RENDERBUFFER, LDR ? gl.RGBA8 : gl.RGBA16F, gl.SAMPLES); this.maxMs = sm && sm.length ? sm[0] : 0;
    this.bodies = new Set(); this.scene = new T.Scene(); this.shScene = new T.Scene(); this.scene.matrixWorldAutoUpdate = this.shScene.matrixWorldAutoUpdate = false; this.cam = new T.PerspectiveCamera(40, 1, .12, 9000); this.cam.up.set(0, 0, 1); this.fwd = new T.Vector3(1, 0, 0); this.uRes = { value: new T.Vector2(1, 1) }; this.dyn = 1; this.expo = 1; this.uNear = { value: 34 * this.q.near };
    const S = this.q.sh, dt = new T.DepthTexture(S, S, T.UnsignedIntType); dt.compareFunction = T.LessEqualCompare; dt.minFilter = dt.magFilter = T.LinearFilter; this.shRT = new T.WebGLRenderTarget(S, S, { depthTexture: dt, depthBuffer: true, minFilter: T.NearestFilter, magFilter: T.NearestFilter }); U.uShadow.value = dt; this.shCam = new T.OrthographicCamera(-30, 30, 17, -17, 1, 190);
    U.uStrand.value = strandTex(); U.uDet.value = detailTex(); this.trail = new Trail(this); this.post();
  }
  depthMat(vs, uni, fd = '', fb = '') { return new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: 'precision highp float;precision highp int;uniform mat4 viewMatrix,projectionMatrix;uniform float uTime;\n' + vs, fragmentShader: 'precision highp float;out vec4 o_;' + fd + 'void main(){' + fb + 'o_=vec4(1.);}', uniforms: { uTime: U.uTime, ...Object.fromEntries(Object.entries(uni).map(([k, v]) => ['uLo', 'uHi', 'uLen'].includes(k) ? [k, { value: v.value.clone ? v.value.clone() : v.value }] : [k, v])) }, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: 2.5, polygonOffsetUnits: 6 }); }
  async load(get, tex, places, rk, avoid) { const L = JSON.parse(new TextDecoder().decode(await get('data/licht.json'))); U.uSH.value = L.sh.map(V3); const [tb, th, ta, tp, tt] = await Promise.all(['berge', 'himmel', 'ast', 'schnee', 'tannen'].map(tex)); for (const t of [tb, th]) { t.wrapS = T.RepeatWrapping; t.generateMipmaps = false; t.minFilter = T.LinearFilter; } ta.anisotropy = 4; terrain(this); sky(this, tb, th); trees(this, places, ta, tt); grass(this, avoid); rocks(this, rk); this.fx = new Fx(this, tp); }
  post() {
    const fs = (f, u) => { const g = new T.BufferGeometry(); g.setAttribute('p', new T.BufferAttribute(new Float32Array([-1, -1, 3, -1, -1, 3]), 2)); g.setDrawRange(0, 3); const m = new T.Mesh(g, new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: 'in vec2 p;out vec2 v;void main(){v=p*.5+.5;gl_Position=vec4(p,0,1);}', fragmentShader: 'precision highp float;in vec2 v;out vec4 o_;\n' + SQ() + f, uniforms: u, depthTest: false, depthWrite: false })); m.frustumCulled = false; const s = new T.Scene(); s.add(m); return { s, u }; };
    this.pBr = fs('uniform sampler2D t;uniform vec2 px;void main(){vec3 c=vec3(0);for(int i=0;i<4;i++){vec2 o=vec2(i%2,i/2)*2.-1.;vec3 q=min(DEC(texture(t,v+o*px).rgb),vec3(14.));c+=q*clamp((max(q.r,max(q.g,q.b))-1.8)/2.,0.,1.);}o_=vec4(ENC(c*.25),1.);}', { t: { value: null }, px: { value: new T.Vector2() } });
    this.pBl = fs('uniform sampler2D t;uniform vec2 px;void main(){vec3 c=texture(t,v).rgb*.227;c+=(texture(t,v+px*1.385).rgb+texture(t,v-px*1.385).rgb)*.316;c+=(texture(t,v+px*3.231).rgb+texture(t,v-px*3.231).rgb)*.0703;o_=vec4(c,1.);}', { t: { value: null }, px: { value: new T.Vector2() } });
    this.pFin = fs(`uniform sampler2D t,b0,b1,b2;uniform vec4 sun;uniform float asp,expo,time,fade,vig,hurt;float vis(vec2 s){float a=0.;for(int i=0;i<16;i++){float r=sqrt((float(i)+.5)/16.)*.018;float g=float(i)*2.4;a+=1.-texture(t,clamp(s+vec2(cos(g),sin(g)*asp)*r,.002,.998)).a;}return a/16.;}
     void main(){vec4 q=texture(t,v);vec3 im=DEC(q.rgb);im+=DEC(texture(b0,v).rgb)*.12+DEC(texture(b1,v).rgb)*.09+DEC(texture(b2,v).rgb)*.08;
     if(sun.z>.1){vec2 d=(v-sun.xy)*vec2(1.,1./asp);float r=length(d);vec2 o=max(max(-sun.xy,sun.xy-1.),0.);float vs=pow(vis(sun.xy)*exp(-max(o.x,o.y)*4.),.7);im+=clamp((.0085-r)/.0025,0.,1.)*(1.-q.a)*vec3(26.,17.,8.);im+=vs*(exp(-r*20.)*.55+exp(-r*6.)*.22)*vec3(1.9,1.,.42);
      vec2 c=sun.xy-.5;vec4 F[3]=vec4[3](vec4(-.35,.020,.020,0.),vec4(-.75,.045,.013,1.),vec4(-1.25,.085,.009,2.));for(int i=0;i<3;i++){vec2 g=(v-.5-c*F[i].x)*vec2(1.,1./asp);float R=F[i].y,rg=length(g);vec3 k=i==0?vec3(.5,1.,.7):i==1?vec3(1.,.6,.3):vec3(.6,.7,1.);im+=vs*F[i].z*clamp((R-rg)/(R*.18),0.,1.)*(.6+.4*rg/R)*k;}}
     vec2 e=(v-.5)*vec2(1.,.75);float vg=1.-.42*pow(clamp(length(e)-.18,0.,1.),1.5)*2.2*vig;vec3 x=im*expo*.33*vg;x=mat3(.84,.05,.03,.10,.88,.09,.06,.07,.88)*x;x=clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);
     float L=dot(x,vec3(.2126,.7152,.0722));x=L+(x-L)*1.12;float sh=(1.-L)*(1.-L)*(1.-L);x+=sh*vec3(-.012,.001,.022)+L*L*vec3(.010,.002,-.004);x=pow(clamp(x,0.,1.),vec3(1./2.2));x+=(x-.5)*x*(1.-x)*.42;
     float n=fract(sin(dot(gl_FragCoord.xy+fract(time)*61.,vec2(12.9898,78.233)))*43758.5453)-.5;x+=n*.034*(1.-.5*x);x=mix(x,x*vec3(1.,.35,.28),hurt*smoothstep(.28,.8,length(e))*.5);o_=vec4(x*fade,1.);}`, { t: { value: null }, b0: { value: null }, b1: { value: null }, b2: { value: null }, sun: { value: new T.Vector4() }, asp: { value: 1 }, expo: { value: 1 }, time: { value: 0 }, fade: { value: 1 }, vig: { value: 1 }, hurt: { value: 0 } });
    this.oc = new T.Camera();
  }
  stufe(q) { this.q = QUAL[q]; this.dyn = 1; this.W = 0; this.fx.fg.instanceCount = this.q.flakes; } // Grafikstufe im laufenden Spiel wechseln
  resize(w, h) {
    const p = Math.min(devicePixelRatio || 1, this.q.scale) * this.dyn, W = Math.max(2, Math.round(w * p)), H = Math.max(2, Math.round(h * p)); if (W === this.W && H === this.H) return; this.W = W; this.H = H; this.r.setSize(W, H, false); this.cam.aspect = W / H; this.uRes.value.set(W / 2, H / 2);
    const rt = (w, h, o = {}) => new T.WebGLRenderTarget(Math.max(2, w | 0), Math.max(2, h | 0), { type: LDR ? T.UnsignedByteType : T.HalfFloatType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false, ...o }); for (const t of [this.main, ...(this.bl || [])]) t?.dispose(); this.main = rt(W, H, { samples: Math.min(this.q.ms, this.maxMs), depthBuffer: true }); this.bl = []; for (let i = 0; i < 3; i++) { const s = 4 << i * 1; this.bl.push(rt(W / s, H / s), rt(W / s, H / s)); }
  }
  setCam(p, t, hfov, roll = 0) { // hfov wie im Film waagerecht; im Hochformat begrenzt
    const c = this.cam; c.position.set(...p); c.up.set(Math.sin(roll) * 0, 0, 1); c.lookAt(...t); const a = c.aspect, v = 2 * Math.atan(Math.tan(hfov * D / 2) / Math.max(a, 1)) / D; c.fov = a < 1 ? hfov : v; c.updateProjectionMatrix(); c.updateMatrixWorld(true); c.getWorldDirection(this.fwd); if (roll) { c.rotateZ(roll); c.updateMatrixWorld(true); }
  }
  render(time, dt, focus, drift) { for (const b of this.bodies) b.cull();
    const r = this.r, c = this.cam, fin = this.pFin.u; r.info.reset(); U.uTime.value = time; U.uFocus.value.set(...focus); U.uCamH.value = Math.max(c.position.z - ground(c.position.x, c.position.y), 0); this.terrO.set(Math.round(c.position.x / 2) * 2, Math.round(c.position.y / 2) * 2); this.skyU.uIP.value.copy(c.projectionMatrixInverse); this.skyU.uCW.value.copy(c.matrixWorld);
    if (!this.trail.ready) { r.initTexture(this.trail.tex); this.trail.ready = 1; } this.uNear.value = 34 * this.q.near; this.trail.update(focus[0], focus[1]); this.updTrees(); this.updGrass(); this.fx.vel.set(...drift); this.fx.update(dt);
    const s = this.shCam, sx = 60 / this.q.sh, d = 95, f = new T.Vector3(...focus); s.up.set(0, 0, 1); s.position.set(0, 0, 0); s.lookAt(-SUN[0], -SUN[1], -SUN[2]); s.updateMatrixWorld(true); const ax = new T.Vector3().setFromMatrixColumn(s.matrixWorld, 0), ay = new T.Vector3().setFromMatrixColumn(s.matrixWorld, 1), u = Math.round(f.dot(ax) / sx) * sx, v = Math.round((f.dot(ay) + 4) / sx) * sx, w = f.dot(U.uSun.value); s.position.copy(ax).multiplyScalar(u).addScaledVector(ay, v).addScaledVector(U.uSun.value, w + d); s.updateMatrixWorld(true); s.updateProjectionMatrix();
    U.uShM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(s.projectionMatrix).multiply(s.matrixWorldInverse);
    r.setRenderTarget(this.shRT); r.setClearColor(0, 1); r.clear(); r.render(this.shScene, s);
    r.setRenderTarget(this.main); r.setClearColor(0, 0); r.clear(); r.render(this.scene, c);
    const pass = (p, o) => { r.setRenderTarget(o); r.render(p.s, this.oc); }; let src = this.main.texture, W = this.W, H = this.H; this.pBr.u.t.value = src; this.pBr.u.px.value.set(1 / W, 1 / H); pass(this.pBr, this.bl[0]);
    for (let i = 0; i < 3; i++) { const a = this.bl[i * 2], b = this.bl[i * 2 + 1], U_ = this.pBl.u; if (i) { U_.t.value = this.bl[i * 2 - 2].texture; U_.px.value.set(1.2 / a.width, 0); pass(this.pBl, a); } for (let k = 0; k < 2; k++) { U_.t.value = a.texture; U_.px.value.set((1 + k * 1.3) / a.width, 0); pass(this.pBl, b); U_.t.value = b.texture; U_.px.value.set(0, (1 + k * 1.3) / a.height); pass(this.pBl, a); } fin['b' + i].value = a.texture; }
    const q = new T.Vector3(c.position.x + SUN[0] * 1000, c.position.y + SUN[1] * 1000, c.position.z + SUN[2] * 1000), z = this.fwd.dot(U.uSun.value); q.project(c); fin.sun.value.set(q.x * .5 + .5, q.y * .5 + .5, z, 0); fin.asp.value = W / H; fin.t.value = src; fin.time.value = time; fin.expo.value = this.expo; pass(this.pFin, null);
  }
}
