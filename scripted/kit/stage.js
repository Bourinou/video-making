// The scripted-video stage: a warm classroom at golden hour. A big wall display carries the lesson (text, code with a REPL,
// λ-terms with marks, boxes and arrows), small props on the desk act some ideas out, subtitles show what the voice says.
// The video's schedule (videos/<name>/sched_<v>.js) says what appears when; this file only draws it.
// Clawd, the host, is on every frame (bottom-right corner). RULE: everything is a pure function of t. URL: ?name=<video>&v=v1[&lj=0][&wm=<watermark text>]
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { W, H, clamp, lerp, seg, smooth, easeOut, easeInOut, backOut, spring, halton, hash } from './lib.js';

const Q = new URLSearchParams(location.search), VID = Q.get('v') || 'v1', NAME = Q.get('name'), WM = Q.get('wm') || '';
const { total, P, PAGES, SHOTS, CHUNKS, STAGE = {} } = await import(`../videos/${NAME}/sched_${VID}.js`);   // STAGE: optional stage options (pcLines, blend)
await Promise.all(['600 40px "Segoe UI"', '700 60px "Segoe UI"', '48px Consolas', '600 48px Consolas', '56px "Cambria Math"', '60px "Segoe Print"']
  .map((f) => document.fonts.load(f).catch(() => 0)));
export { total };
const SHUTTER = 0.5 / 30;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const WHITE = STAGE.board === 'white';
const DAY = STAGE.look === 'day';         // STAGE.look: 'day' = soft daylight, blurred shadows, no blind stripes (default: golden hour through blinds)   // STAGE.board: 'white' = a whiteboard with dark ink (default: the dark screen)
const PT = (k, i = 0) => (P[k] === undefined ? [1e9, 1e9] : Array.isArray(P[k]) ? P[k] : [P[k], 1e9])[i];

// ---------- renderer ----------
const stage = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({ canvas: stage, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = DAY ? THREE.VSMShadowMap : THREE.PCFShadowMap;
const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
const accum = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: false });

// ---------- helpers ----------
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x05040a);
const mat = (color, roughness = 0.7, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
function add(geo, material, x, y, z, parent = scene) { const m = new THREE.Mesh(geo, material); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; }
const boxG = (w, h, d) => new THREE.BoxGeometry(w, h, d);
const rbox = (w, h, d, r = 0.008) => new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.2, h / 2.2, d / 2.2));
const canvas2d = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
const texOf = (c, rep) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); } return t; };
function rod(a, b, r, material, parent = scene) { const d = b.clone().sub(a), m = add(new THREE.CylinderGeometry(r, r, d.length(), 10), material, 0, 0, 0, parent); m.position.copy(a).lerp(b, 0.5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return m; }
const CREAM = 0xe9dfc8, INK = '#231e18', TEAL = 0x2f7d8c, MUSTARD = 0xd9a441, CORAL = 0xd8664a, ORANGE = 0xe2672f, SLATE = 0x2a2b31;

function block(text, w, { h = 0.06, d = 0.045, color = CREAM, ink = INK, mono = true, size = 0.62 } = {}) {
  const g = new THREE.Group(); const material = mat(color, 0.5);
  const body = add(rbox(w, h, d), material, 0, h / 2, 0, g);
  const px = 220, cw = Math.round(px * w / h), c = canvas2d(cw, px), x = c.getContext('2d');
  let fs = px * size; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = ink;
  const font = (s) => `${mono ? '600' : '700'} ${s}px ${mono ? 'Consolas, monospace' : '"Segoe UI", sans-serif'}`;
  x.font = font(fs); while (x.measureText(text).width > cw * 0.86) { fs *= 0.92; x.font = font(fs); }
  x.fillText(text, cw / 2, px * 0.54);
  const label = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.96, h * 0.92), new THREE.MeshStandardMaterial({ map: texOf(c), transparent: true, roughness: 0.6 }));
  label.position.set(0, h / 2, d / 2 + 0.0008); g.add(label);
  g.userData = { body, material, h, w, base: new THREE.Color(color) }; return g;
}
const popK = (t, a, b = 1e9) => (t < a ? 0 : t < b ? backOut(seg(t, a, a + 0.34), 2.0) : 1 - smooth(seg(t, b, b + 0.2)));
function popScale(o, t, a, b) {
  const k = popK(t, a, b); o.visible = k > 0.002;
  const sq = 1 + 0.09 * spring(t, a + 0.3, 4.5, 7); const s = Math.max(k, 1e-4);
  o.scale.set(s / Math.sqrt(sq), s * sq, s / Math.sqrt(sq)); return k;
}

// ---------- procedural textures ----------
function woodCanvas(w, h, base, dark, seed) {
  const c = canvas2d(w, h), g = c.getContext('2d'); g.fillStyle = base; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 260; i++) { const y = h * hash(i + seed), a = 0.04 + 0.1 * hash(i + seed + 1);
    g.strokeStyle = `rgba(${dark},${a})`; g.lineWidth = 1 + 4 * hash(i + seed + 2); g.beginPath(); g.moveTo(0, y);
    for (let x = 0; x <= w; x += 32) g.lineTo(x, y + 6 * Math.sin(x * 0.004 + i) + 3 * Math.sin(x * 0.019 + i * 2)); g.stroke(); }
  for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(${dark},0.18)`; g.beginPath(); g.ellipse(w * hash(i + seed + 40), h * hash(i + seed + 41), 18 + 30 * hash(i), 5 + 6 * hash(i + 3), 0, 0, 7); g.fill(); }
  return c;
}
const deskTex = texOf(woodCanvas(2048, 1024, '#8a5a35', '60,30,12', 3));
const parquet = (() => { const c = canvas2d(1024, 1024), g = c.getContext('2d');
  for (let r = 0; r < 8; r++) for (let k = -1; k < 4; k++) { const x = k * 300 + (r % 2) * 150, y = r * 128, s = hash(r * 7 + k * 3 + 11);
    g.fillStyle = `hsl(${24 + 8 * s}, ${38 + 10 * s}%, ${24 + 9 * s}%)`; g.fillRect(x, y, 298, 126);
    for (let i = 0; i < 14; i++) { g.strokeStyle = `rgba(30,15,5,${0.05 + 0.08 * hash(i + r * 31 + k)})`; g.lineWidth = 2; g.beginPath(); const yy = y + 126 * hash(i + r * 17 + k * 5); g.moveTo(x, yy); g.bezierCurveTo(x + 100, yy + 4, x + 200, yy - 4, x + 298, yy + 2); g.stroke(); } }
  return texOf(c, [5, 5]); })();
const plaster = (() => { const c = canvas2d(1024, 1024), g = c.getContext('2d'); g.fillStyle = '#d2bea2'; g.fillRect(0, 0, 1024, 1024);
  for (let i = 0; i < 26000; i++) { const v = hash(i * 1.3); g.fillStyle = v > 0.5 ? `rgba(255,248,235,${0.05 * v})` : `rgba(90,70,50,${0.05 * (1 - v)})`; g.fillRect(1024 * hash(i * 2.1 + 1), 1024 * hash(i * 3.7 + 2), 2 + 5 * hash(i), 2 + 5 * hash(i + 1)); }
  return texOf(c, [6, 3]); })();

// ---------- the room ----------
const WALL_Z = -0.9;
add(new THREE.PlaneGeometry(9, 4.5), new THREE.MeshStandardMaterial({ map: plaster, roughness: 0.95 }), 0, 1.0, WALL_Z);
add(new THREE.PlaneGeometry(9, 9), new THREE.MeshStandardMaterial({ map: parquet, roughness: 0.55 }), 0, -0.75, 0).rotation.x = -Math.PI / 2;
const wainMat = mat(0x6b4529, 0.6);
add(boxG(9, 1.05, 0.02), wainMat, 0, -0.23, WALL_Z + 0.01); add(rbox(9, 0.035, 0.04, 0.01), mat(0x5a3820, 0.5), 0, 0.31, WALL_Z + 0.02);
for (let i = -12; i <= 12; i++) add(boxG(0.012, 0.9, 0.006), mat(0x5a3820, 0.6), i * 0.36, -0.25, WALL_Z + 0.022);
add(boxG(9, 0.08, 0.03), mat(0x4a2e1a, 0.6), 0, -0.71, WALL_Z + 0.03);   // skirting
// teacher's desk
const deskMat = new THREE.MeshStandardMaterial({ map: deskTex, roughness: 0.42 });
add(rbox(2.8, 0.05, 1.15, 0.012), deskMat, 0, -0.025, 0);
add(boxG(2.6, 0.62, 0.03), new THREE.MeshStandardMaterial({ map: deskTex, roughness: 0.6, color: 0xb59070 }), 0, -0.37, 0.5);
for (const x of [-1.3, 1.3]) add(boxG(0.05, 0.7, 1.05), new THREE.MeshStandardMaterial({ map: deskTex, roughness: 0.6, color: 0xa88060 }), x, -0.4, 0);

// the big wall display: the lesson surface
const PW = 1.92, PH = 1.08, PC = V(0, 1.0, WALL_Z + 0.035);
add(rbox(PW + 0.07, PH + 0.07, 0.045, 0.012), WHITE ? mat(0xb9bdc4, 0.3, 0.75) : mat(0x17181c, 0.35, 0.5), PC.x, PC.y, PC.z - 0.012);
// A 2D context that hashes every call and every property it is given: the same hash as the frame before means the same pixels,
// so the canvas is not sent to the GPU again (that upload is the main fixed cost of a frame).
function tracked(ctx) {
  const st = { h: 0, last: null }, fns = new Map();
  const mix = (v) => { const s = typeof v === 'number' ? v.toFixed(3) : typeof v === 'string' ? v : Array.isArray(v) ? v.join() : typeof v; let h = st.h; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); st.h = (h + 0x9e3779b9) | 0; };
  st.changed = () => { const c = st.h !== st.last; st.last = st.h; st.h = 0; return c; };
  return [new Proxy(ctx, {
    get(o, k) { const v = o[k]; if (typeof v !== 'function') return v; let f = fns.get(k); if (!f) fns.set(k, f = (...a) => { mix(k); for (const x of a) mix(x); return v.apply(o, a); }); return f; },
    set(o, k, v) { mix(k); mix(v); o[k] = v; return true; } }), st];
}
const panelCanvas = canvas2d(2048, 1152), [pg, pgState] = tracked(panelCanvas.getContext('2d')), panelTex = texOf(panelCanvas);
const panelMesh = add(new THREE.PlaneGeometry(PW, PH), new THREE.MeshBasicMaterial({ map: panelTex, color: WHITE ? new THREE.Color(1.12, 1.105, 1.08) : new THREE.Color(1.22, 1.22, 1.22) }), PC.x, PC.y, PC.z + 0.012);
panelMesh.castShadow = false;
if (!WHITE) add(new THREE.SphereGeometry(0.005, 10, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.3, 2.6, 0.9) }), PC.x + PW / 2 - 0.03, PC.y - PH / 2 - 0.021, PC.z + 0.014);
else {   // whiteboard: a tray with three markers and an eraser
  const ty = PC.y - PH / 2 - 0.05, tz = PC.z + 0.03;
  add(rbox(0.7, 0.012, 0.07, 0.004), mat(0xaeb2b9, 0.3, 0.75), PC.x, ty, tz);
  [0x1d2026, 0xd63a2f, 0x1c6fd1].forEach((c, i) => { const m = add(new THREE.CylinderGeometry(0.008, 0.008, 0.11, 16), mat(c, 0.4), PC.x - 0.2 + i * 0.13, ty + 0.014, tz + 0.008 - 0.006 * i); m.rotation.z = Math.PI / 2 + 0.04 * (i - 1); });
  add(rbox(0.11, 0.028, 0.045, 0.006), mat(0x2f4f6f, 0.8), PC.x + 0.24, ty + 0.02, tz);
}

// window on the left: a painted golden-hour garden behind a wooden frame
const WX = -1.62, WY = 1.0, WWd = 0.78, WHt = 1.1;
const outside = (() => { const c = canvas2d(1024, 1440), g = c.getContext('2d');
  const sk = g.createLinearGradient(0, 0, 0, 1440); sk.addColorStop(0, '#5f8fc8'); sk.addColorStop(0.45, '#b9c3c9'); sk.addColorStop(0.7, '#f6c88c'); sk.addColorStop(1, '#f39a55'); g.fillStyle = sk; g.fillRect(0, 0, 1024, 1440);
  const sg = g.createRadialGradient(260, 980, 10, 260, 980, 420); sg.addColorStop(0, 'rgba(255,236,190,1)'); sg.addColorStop(0.12, 'rgba(255,214,150,0.8)'); sg.addColorStop(1, 'rgba(255,190,120,0)'); g.fillStyle = sg; g.fillRect(0, 0, 1024, 1440);
  for (let i = 0; i < 7; i++) { g.fillStyle = `rgba(255,250,240,${0.18 + 0.1 * hash(i)})`; g.beginPath(); g.ellipse(1024 * hash(i + 3), 160 + 380 * hash(i + 4), 120 + 90 * hash(i + 5), 20 + 12 * hash(i), 0, 0, 7); g.fill(); }
  const hills = (y0, amp, c, s) => { g.fillStyle = c; g.beginPath(); g.moveTo(0, 1440); for (let x = 0; x <= 1024; x += 16) g.lineTo(x, y0 - amp * (0.6 * Math.sin(x * 0.006 + s) + 0.4 * Math.sin(x * 0.017 + 2 * s))); g.lineTo(1024, 1440); g.fill(); };
  hills(1060, 60, '#8a8fa0', 1); hills(1140, 50, '#6c7a6a', 3);
  const tree = (x, y, r, c) => { g.fillStyle = '#2b2218'; g.fillRect(x - r * 0.08, y, r * 0.16, r * 1.1); g.fillStyle = c; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(x + r * 0.7 * (hash(x + i) - 0.5), y - r * 0.2 - r * 0.6 * hash(x + i + 9), r * (0.45 + 0.25 * hash(i + x)), 0, 7); g.fill(); } };
  for (let i = 0; i < 9; i++) tree(60 + 120 * i + 40 * hash(i), 1170 + 30 * hash(i + 2), 70 + 50 * hash(i + 1), i % 2 ? '#3d5a33' : '#33502d');
  tree(820, 1160, 230, '#2c4628'); tree(130, 1250, 170, '#2a4426');
  g.fillStyle = '#4a6a3a'; g.fillRect(0, 1330, 1024, 110);
  return c; })();
add(new THREE.PlaneGeometry(WWd, WHt), new THREE.MeshBasicMaterial({ map: texOf(outside), color: new THREE.Color(1.35, 1.3, 1.25) }), WX, WY, WALL_Z + 0.004).castShadow = false;
const frameMat = mat(0xece4d4, 0.5);
for (const [w, h, x, y] of [[WWd + 0.1, 0.05, 0, WHt / 2 + 0.025], [WWd + 0.1, 0.05, 0, -WHt / 2 - 0.025], [0.05, WHt, -WWd / 2 - 0.025, 0], [0.05, WHt, WWd / 2 + 0.025, 0], [0.025, WHt, 0, 0], [WWd, 0.025, 0, 0.12]])
  add(rbox(w, h, 0.05, 0.006), frameMat, WX + x, WY + y, WALL_Z + 0.02);
add(rbox(WWd + 0.2, 0.03, 0.13, 0.008), frameMat, WX, WY - WHt / 2 - 0.06, WALL_Z + 0.06);

// bookshelf on the right
const SX = 1.62, shelfMat = mat(0x5c3a22, 0.55), SZ = WALL_Z + 0.15;
add(boxG(0.8, 2.3, 0.01), mat(0x4a2e1a, 0.7), SX, 0.4, WALL_Z + 0.008);
for (const x of [-0.39, 0.39]) add(boxG(0.025, 2.3, 0.3), shelfMat, SX + x, 0.4, SZ);
const SHELF_Y = [-0.7, 0.05, 0.42, 0.78, 1.14, 1.53];
for (const y of SHELF_Y) add(boxG(0.8, 0.025, 0.3), shelfMat, SX, y, SZ);
const BOOK_C = [0x7a2e2a, 0x2f4f6f, 0x3e6b48, 0xb8873a, 0x5b3d6b, 0x8c8f88, 0x234c4c, 0xa2482e, 0xd8c9a4, 0x3a3a46];
let bi = 0;
for (const y of SHELF_Y.slice(1, 5)) { let x = SX - 0.37; for (;;) { const w = 0.022 + 0.026 * hash(bi * 3.1), h = 0.17 + 0.11 * hash(bi * 1.7 + 4), gap = hash(bi * 5.3) > 0.9 ? 0.06 : 0.002;
    if (x + w > SX + 0.37) break; const m = mat(BOOK_C[Math.floor(hash(bi * 2.9 + 1) * BOOK_C.length)], 0.75);
    const b = add(rbox(w, h, 0.2, 0.004), m, x + w / 2, y + 0.0125 + h / 2, SZ + 0.02); if (hash(bi + 77) > 0.55) add(boxG(w + 0.001, 0.008, 0.2), mat(0xd9b45a, 0.4, 0.6), x + w / 2, y + 0.0125 + h * 0.8, SZ + 0.02);
    if (gap > 0.01) { b.rotation.z = -0.25; b.position.x += 0.02; } x += w + gap; bi++; } }
const globe = new THREE.Group(); globe.position.set(SX - 0.18, 1.5425, SZ); scene.add(globe);
add(new THREE.CylinderGeometry(0.04, 0.05, 0.015, 24), mat(0x3a2a1c, 0.5), 0, 0.0075, 0, globe);
add(new THREE.SphereGeometry(0.085, 32, 20), mat(0x2f6f8f, 0.45), 0, 0.12, 0, globe);
add(new THREE.TorusGeometry(0.095, 0.004, 8, 40), mat(0xb08a40, 0.3, 0.8), 0, 0.12, 0, globe).rotation.y = 0.5;
const pot2 = new THREE.Group(); pot2.position.set(SX + 0.2, 1.5425, SZ); scene.add(pot2);
add(new THREE.CylinderGeometry(0.05, 0.04, 0.08, 24), mat(0xe8dcc8, 0.6), 0, 0.04, 0, pot2);
for (let i = 0; i < 8; i++) { const p = new THREE.Group(); p.rotation.set(0.5 + 0.4 * hash(i + 50), i * 0.8, 0); p.position.y = 0.075; pot2.add(p); add(new THREE.SphereGeometry(1, 12, 8), mat(0x4f7d3a, 0.6), 0, 0.06, 0, p).scale.set(0.014, 0.065, 0.006); }
// wall clock above the shelf: real hands, driven by t
const clock = new THREE.Group(); clock.position.set(SX, 1.82, WALL_Z + 0.02); scene.add(clock);
const clockFace = (() => { const c = canvas2d(512, 512), g = c.getContext('2d'); g.fillStyle = '#f4efe4'; g.beginPath(); g.arc(256, 256, 250, 0, 7); g.fill();
  g.strokeStyle = '#2a2520'; for (let i = 0; i < 60; i++) { const a = i * Math.PI / 30, r0 = i % 5 ? 222 : 200; g.lineWidth = i % 5 ? 3 : 9; g.beginPath(); g.moveTo(256 + r0 * Math.sin(a), 256 - r0 * Math.cos(a)); g.lineTo(256 + 238 * Math.sin(a), 256 - 238 * Math.cos(a)); g.stroke(); }
  return texOf(c); })();
add(new THREE.CylinderGeometry(0.13, 0.13, 0.03, 48), mat(0x2a2520, 0.4, 0.3), 0, 0, 0, clock).rotation.x = Math.PI / 2;
add(new THREE.CircleGeometry(0.118, 48), new THREE.MeshStandardMaterial({ map: clockFace, roughness: 0.5 }), 0, 0, 0.016, clock);
const hourH = new THREE.Group(), minH = new THREE.Group(); hourH.position.z = minH.position.z = 0.019; clock.add(hourH, minH);
add(boxG(0.008, 0.06, 0.003), mat(0x1a1714, 0.4), 0, 0.025, 0, hourH); add(boxG(0.005, 0.09, 0.003), mat(0x1a1714, 0.4), 0, 0.04, 0.002, minH);

// retro computer (decor), mug, plant, a stack of books, desk lamp
const beige = mat(0xd8ccb2, 0.62);
const pc = new THREE.Group(); pc.position.set(0.78, 0, -0.3); pc.rotation.y = -0.45; scene.add(pc);
add(rbox(0.46, 0.07, 0.42), beige, 0, 0.035, 0, pc); add(rbox(0.44, 0.36, 0.40, 0.012), beige, 0, 0.25, -0.01, pc);
add(rbox(0.36, 0.27, 0.02, 0.006), mat(0x16130f, 0.4), 0, 0.26, 0.19, pc);
const pcScreen = (() => { const c = canvas2d(320, 240), g = c.getContext('2d'); g.fillStyle = '#0b1a12'; g.fillRect(0, 0, 320, 240);
  g.font = '600 18px Consolas'; g.fillStyle = '#7fd59a'; (STAGE.pcLines || ['>_']).forEach((l, i) => g.fillText(l, 18, 30 + i * 36)); for (let y = 0; y < 240; y += 3) { g.fillStyle = 'rgba(0,0,0,0.2)'; g.fillRect(0, y, 320, 1); } return texOf(c); })();
const pcScr = new THREE.Mesh(new THREE.PlaneGeometry(0.32, 0.24), new THREE.MeshBasicMaterial({ map: pcScreen, color: new THREE.Color(1.4, 1.4, 1.4) })); pcScr.position.set(0, 0.26, 0.2015); pc.add(pcScr);
add(rbox(0.42, 0.022, 0.15, 0.006), beige, 0, 0.011, 0.36, pc);
const keys = new THREE.InstancedMesh(rbox(0.026, 0.014, 0.026, 0.004), mat(0xe9e1cf, 0.5), 48); keys.castShadow = keys.receiveShadow = true; pc.add(keys);
{ const m = new THREE.Matrix4(); for (let i = 0; i < 48; i++) { const c = i % 12, r = Math.floor(i / 12); m.makeTranslation(-0.165 + c * 0.03, 0.028, 0.31 + r * 0.032); keys.setMatrixAt(i, m); } }
const mug = new THREE.Group(); mug.position.set(1.05, 0, 0.3); scene.add(mug);
add(new THREE.CylinderGeometry(0.042, 0.038, 0.095, 40), mat(0x2f5d73, 0.35), 0, 0.0475, 0, mug);
add(new THREE.TorusGeometry(0.025, 0.007, 12, 24, Math.PI), mat(0x2f5d73, 0.35), 0.045, 0.05, 0, mug).rotation.z = -Math.PI / 2;
for (let i = 0; i < 3; i++) add(rbox(0.26 - 0.02 * i, 0.04, 0.19 - 0.01 * i, 0.004), mat([0x7a2e2a, 0x2f4f6f, 0xd8c9a4][i], 0.7), 1.12, 0.02 + 0.04 * i, -0.28).rotation.y = 0.15 * i - 0.1;
const plant = new THREE.Group(); plant.position.set(-1.12, 0, 0.32); scene.add(plant);
add(new THREE.CylinderGeometry(0.07, 0.055, 0.11, 32), mat(0xb5643a, 0.8), 0, 0.055, 0, plant);
const leaves = []; { const crown = new THREE.Group(); crown.position.y = 0.1; plant.add(crown); const lm = mat(0x4d7a36, 0.6);
  for (let i = 0; i < 13; i++) { const pv = new THREE.Group(); pv.rotation.y = i * 2.4; crown.add(pv); add(new THREE.SphereGeometry(1, 16, 10), lm, 0, 0, 0.07, pv).scale.set(0.022, 0.006, 0.08); pv.userData.tilt = 0.45 + 0.4 * hash(i); leaves.push(pv); } }
const lampMat = mat(0x1d1d22, 0.35, 0.6), lamp = new THREE.Group(); lamp.position.set(-1.12, 0, -0.38); lamp.rotation.y = Math.PI - 0.35; scene.add(lamp);
const ELBOW = V(0.07, 0.31, -0.03), HEAD = V(-0.15, 0.42, 0.12);
add(new THREE.CylinderGeometry(0.07, 0.08, 0.02, 32), lampMat, 0, 0.01, 0, lamp);
rod(V(0, 0.02, 0), ELBOW, 0.008, lampMat, lamp); rod(ELBOW, HEAD, 0.008, lampMat, lamp);
const head = add(new THREE.ConeGeometry(0.06, 0.1, 32, 1, true), new THREE.MeshStandardMaterial({ color: 0x1d1d22, roughness: 0.35, metalness: 0.6, side: THREE.DoubleSide }), HEAD.x, HEAD.y, HEAD.z, lamp);
head.rotation.set(-0.35, 0, -0.65); lamp.traverse((o) => { o.castShadow = false; });
const bulbMat = new THREE.MeshBasicMaterial({ color: 0xffffff }), bulb = new THREE.Mesh(new THREE.SphereGeometry(0.016, 16, 12), bulbMat); bulb.position.set(0, -0.035, 0); head.add(bulb);

// the hero λ
function lambdaGeo() {
  const sh = (pts) => { const s = new THREE.Shape(); s.moveTo(...pts[0]); for (const p of pts.slice(1)) s.lineTo(...p); s.closePath(); return s; };
  const g = new THREE.ExtrudeGeometry([sh([[-0.06, 1], [0.2, 1], [0.92, 0], [0.66, 0]]), sh([[0.3, 0.58], [0.47, 0.47], [0.12, 0], [-0.12, 0]]), sh([[-0.24, 1], [0.1, 1], [0.1, 0.9], [-0.24, 0.9]])],
    { depth: 0.22, bevelEnabled: true, bevelThickness: 0.035, bevelSize: 0.028, bevelSegments: 3, curveSegments: 4 });
  g.translate(-0.34, 0.03, -0.11); return g;
}
const hero = new THREE.Group(); hero.position.set(-0.72, 0, 0.2); hero.rotation.y = 0.42; scene.add(hero);
add(lambdaGeo(), new THREE.MeshStandardMaterial({ color: ORANGE, roughness: 0.3, metalness: 0.05 }), 0, 0, 0, hero).scale.setScalar(0.24);

// Clawd, the host: on every frame, whatever the shot. He has his own little scene and camera, drawn in the bottom-right corner over the
// room (renderAt), beside the subtitles. Same character as clawdlib/clawd.py (block body, black eyes, 2 arm stubs, 4 legs, true orange
// 215,119,87, matte). He breathes, blinks, looks around and hops on P.clawdHop.
const HOST = { x: W - 176, y: 74, s: 156 };   // corner square, in pixels from the bottom-left
const hostScene = new THREE.Scene(), hostCam = new THREE.PerspectiveCamera(17, 1, 0.1, 10); hostCam.position.set(0.3, 0.3, 1.3); hostCam.lookAt(0, 0.1, 0);
hostScene.add(new THREE.HemisphereLight(0xfff1e0, 0x6a5040, 2.1)); { const l = new THREE.DirectionalLight(0xffe2c4, 2.6); l.position.set(-1, 1.6, 1.4); hostScene.add(l); }
const clawd = new THREE.Group(); hostScene.add(clawd);
const clawdBody = new THREE.Group(), clawdEyes = []; clawd.add(clawdBody);
{ const U = 0.02, or = mat(0xd77757, 0.85), bk = mat(0x0a0a0c, 0.35);
  add(rbox(12 * U, 8 * U, 8 * U, 0.006), or, 0, 6 * U, 0, clawdBody);
  for (const sx of [-1, 1]) { add(rbox(2.2 * U, 2 * U, 2 * U, 0.004), or, sx * 7.1 * U, 5 * U, 0, clawdBody); clawdEyes.push(add(boxG(1.05 * U, 2.1 * U, 0.3 * U), bk, sx * 3.4 * U, 7.2 * U, 4.05 * U, clawdBody)); }
  for (const lx of [-4.5, -2.5, 2.5, 4.5]) add(rbox(1.1 * U, 2.2 * U, 1.6 * U, 0.003), or, lx * U, 1.1 * U, 0, clawdBody); }

// ---------- lesson props (centre of the desk) ----------
const P0 = V(-0.2, 0, 0.14);
const ballG = new THREE.SphereGeometry(1, 32, 20), ball = (color, r) => { const m = add(ballG, mat(color, 0.3), 0, 0, 0); m.scale.setScalar(r); m.userData.r = r; return m; };
const fbox = block('f', 0.15, { h: 0.15, d: 0.15, color: 0x232329, ink: '#f1e7cf', size: 0.7, mono: false }); fbox.position.copy(P0); scene.add(fbox);
const inBalls = [TEAL, MUSTARD, CORAL].map((c) => ball(c, 0.02)), outBall = ball(0xf0c24b, 0.027); outBall.material.metalness = 0.4;
const bAdd = block('add', 0.16, { h: 0.08, color: ORANGE, ink: '#fff3e6' }); bAdd.position.set(P0.x - 0.02, 0, P0.z); scene.add(bAdd);
const bOne = block('1', 0.05, { color: MUSTARD, ink: '#2b2118' }); scene.add(bOne);
const bSucc = block('succ', 0.16, { h: 0.08, color: TEAL, ink: '#f4efe2' }); bSucc.position.copy(bAdd.position); scene.add(bSucc);
const cf = block('f', 0.1, { h: 0.1, d: 0.1, color: 0x232329, ink: '#f1e7cf', mono: false }), cg = block('g', 0.1, { h: 0.1, d: 0.1, color: 0x232329, ink: '#f1e7cf', mono: false });
cf.position.set(P0.x - 0.1, 0, P0.z); cg.position.set(P0.x + 0.12, 0, P0.z); scene.add(cf, cg);
const cBall = ball(TEAL, 0.02); const C_COL = [new THREE.Color(TEAL), new THREE.Color(MUSTARD), new THREE.Color(CORAL)];
const LX = [-0.1, 0.04, 0.18, 0.3], names = ['Athos', 'Porthos', 'Aramis', 'Nil'];
const cells = names.map((s, i) => { const b = block(s, i === 3 ? 0.07 : 0.115, i === 3 ? { color: 0x8d8a83, ink: '#f4efe2' } : {}); b.position.set(P0.x + LX[i], 0, P0.z - 0.03); scene.add(b); return b; });
const arrowMat = mat(0x2b2b30, 0.4, 0.5);
function arrow(a, b) { const g = new THREE.Group(); scene.add(g); const d = b.clone().sub(a), L = d.length(), tip = a.clone().addScaledVector(d, (L - 0.012) / L);
  rod(a, tip, 0.0035, arrowMat, g); const cone = add(new THREE.ConeGeometry(0.009, 0.016, 12), arrowMat, 0, 0, 0, g); cone.position.copy(tip); cone.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return g; }
const cellArrows = [0, 1, 2].map((i) => arrow(V(P0.x + LX[i] + cells[i].userData.w / 2 + 0.002, 0.03, P0.z - 0.03), V(P0.x + LX[i + 1] - cells[i + 1].userData.w / 2 - 0.002, 0.03, P0.z - 0.03)));
const dart = block("D'Artagnan", 0.15, { color: CORAL, ink: '#fbf3e6' }); scene.add(dart);
const DART_X = -0.27, DART_Z = 0.1;
const dartArrow = arrow(V(P0.x + DART_X + 0.078, 0.03, P0.z + DART_Z - 0.012), V(P0.x + LX[0] - 0.0595, 0.03, P0.z - 0.022));
const HY = { Any: [0, 0.5, 'any', ORANGE], AnyVal: [-0.15, 0.37, 'anyval', MUSTARD], AnyRef: [0.15, 0.37, 'anyref', TEAL],
  Int: [-0.255, 0.24, 'leaves', CREAM], Boolean: [-0.09, 0.24, 'leaves', CREAM], String: [0.08, 0.24, 'leaves', CREAM], List: [0.245, 0.24, 'leaves', CREAM], Nothing: [0, 0.0, 'nothing', 0x55535a] };
const hyB = {}; for (const [s, [x, y, key, c]] of Object.entries(HY)) {
  const b = block(s, s === 'Nothing' ? 0.3 : s === 'Boolean' ? 0.13 : 0.11, { color: c, ink: c === CREAM ? INK : '#f7f1e3', h: 0.055 }); b.position.set(P0.x + x, y, P0.z); scene.add(b);
  b.userData.key = key; b.userData.y0 = y; b.userData.i = Object.keys(hyB).length; hyB[s] = b; }
const EDGES = [['Any', 'AnyVal'], ['Any', 'AnyRef'], ['AnyVal', 'Int'], ['AnyVal', 'Boolean'], ['AnyRef', 'String'], ['AnyRef', 'List'], ['Int', 'Nothing'], ['Boolean', 'Nothing'], ['String', 'Nothing'], ['List', 'Nothing']];
const edgeMat = mat(0x3a3a40, 0.5, 0.3);
const edges = EDGES.map(([a, b]) => { const A = hyB[a], Bk = hyB[b]; const m = rod(V(A.position.x, A.userData.y0, P0.z), V(Bk.position.x, Bk.userData.y0 + 0.055, P0.z), 0.0025, edgeMat); m.userData.child = Bk; return m; });

// ---------- light ----------
const SUN_POS = DAY ? V(-2.3, 3.3, 3.0) : V(-3.2, 2.3, 1.4), SUN_AT = V(0.25, 0.4, -0.9);
const blinds = new THREE.Group(); blinds.position.copy(SUN_AT).lerp(SUN_POS, 0.72); blinds.lookAt(SUN_AT); scene.add(blinds);
for (let i = 0; i < (DAY ? 0 : 22); i++) { const s = new THREE.Mesh(boxG(3.4, 0.045, 0.01), mat(0xffffff)); s.position.y = (i - 10.5) * 0.095; s.castShadow = true; blinds.add(s); }
const sun = new THREE.DirectionalLight(DAY ? 0xffe3c2 : 0xffc285, DAY ? 2.7 : 4.6); sun.target.position.copy(SUN_AT); scene.add(sun, sun.target);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -2.6, right: 2.6, top: 2.6, bottom: -2.6, near: 0.5, far: 9 }); sun.shadow.bias = -0.0004;
const sky = new THREE.DirectionalLight(0x9db8ff, DAY ? 0.5 : 0.75); sky.target.position.set(0, 0.2, 0); scene.add(sky, sky.target);
sky.castShadow = true; sky.shadow.mapSize.set(1024, 1024); Object.assign(sky.shadow.camera, { left: -2.6, right: 2.6, top: 2.6, bottom: -2.6, near: 0.5, far: 10 }); sky.shadow.bias = -0.0006;
const glow = new THREE.PointLight(WHITE ? 0xfff1dc : 0x8fb4ff, WHITE ? 0.22 : 0.35, 3, 2); glow.position.set(PC.x, PC.y, PC.z + 0.5); scene.add(glow);
const winLight = new THREE.PointLight(0xffc890, 0.5, 2.5, 2); winLight.position.set(WX + 0.1, WY, WALL_Z + 0.4); scene.add(winLight);
const lampLight = new THREE.SpotLight(0xffb36b, 0, 3, 0.8, 0.6, 2); scene.add(lampLight, lampLight.target);
lampLight.castShadow = true; lampLight.shadow.mapSize.set(1024, 1024); lampLight.shadow.bias = -0.0005;
scene.add(new THREE.AmbientLight(0x30303a, 0.22));
if (DAY) {   // blurred (variance) shadows and a sky/floor fill, so no shadow is black or hard
  Object.assign(sun.shadow, { radius: 7, blurSamples: 16, bias: -0.0002 }); Object.assign(sky.shadow, { radius: 10, blurSamples: 16, bias: -0.0003 });
  Object.assign(lampLight.shadow, { radius: 5, blurSamples: 12 });
  scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x9a7858, 0.85));
}
const DUST = 300, dustPos = new Float32Array(DUST * 3), dustGeo = new THREE.BufferGeometry();
dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
scene.add(new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: new THREE.Color(1.6, 1.25, 0.9), size: 0.0028, transparent: true, opacity: 0.5, blending: THREE.AdditiveBlending, depthWrite: false })));

// ---------- pose the world at time t ----------
const lampOn = (t) => { const a = PT('lamp'); return t < a ? 0 : t < a + 0.12 ? (Math.floor(t * 60) % 2) * 0.6 : t < a + 0.2 ? 0.2 : smooth(seg(t, a + 0.2, a + 0.35)); };
function pose(t) {
  const on = lampOn(t); lampLight.intensity = 2.2 * on; bulbMat.color.setScalar(0.15 + 3 * on);
  for (let i = 0; i < leaves.length; i++) leaves[i].rotation.x = -leaves[i].userData.tilt - 0.03 * Math.sin(t * 1.1 + i);
  const mins = 16 * 60 + 40 + t / 60; minH.rotation.z = -(mins % 60) / 60 * Math.PI * 2; hourH.rotation.z = -(mins / 60 % 12) / 12 * Math.PI * 2;
  popScale(hero, t, PT('hero'), 1e9); const hk = seg(t, PT('heroHop'), PT('heroHop') + 0.6);
  hero.position.y = 0.07 * Math.sin(Math.PI * hk); hero.rotation.y = 0.42 + Math.PI * 2 * easeInOut(hk);
  const ck = seg(t, PT('clawdHop'), PT('clawdHop') + 0.5), breath = 1 + 0.012 * Math.sin(t * 2.2);
  clawd.rotation.y = 0.22 * Math.sin(t * 0.45); clawdBody.position.y = 0.045 * Math.sin(Math.PI * ck); clawdBody.scale.set(1 / Math.sqrt(breath), breath, 1 / Math.sqrt(breath));
  for (const e of clawdEyes) e.scale.y = (t + 0.7) % 3.7 > 3.58 ? 0.12 : 1;

  const bk = popScale(fbox, t, PT('box'), PT('box', 1));
  inBalls.forEach((b, i) => {
    const x0 = -0.34 + i * 0.05, a = PT('ballsIn') + i * 0.14, k = seg(t, a, a + 0.55), x = lerp(x0, -0.085, k * k);
    b.position.set(P0.x + x, b.userData.r, P0.z + 0.01); b.rotation.z = -(x - x0) / b.userData.r;
    const s = bk * (k > 0.93 ? 0 : 1); b.visible = s > 0.002; b.scale.setScalar(b.userData.r * Math.max(s, 1e-4));
  });
  { const a = PT('ballOut'), k = seg(t, a, a + 0.7), x = 0.09 + 0.26 * easeOut(k), r = outBall.userData.r;
    outBall.visible = t > a && t < PT('box', 1); outBall.position.set(P0.x + x, r + 0.03 * Math.abs(Math.sin(k * Math.PI * 2)) * (1 - k), P0.z + 0.01); outBall.rotation.z = -x / r; }

  popScale(bAdd, t, PT('add'), PT('add', 1)); popScale(bSucc, t, PT('succ'), PT('succ', 1));
  { popScale(bOne, t, PT('one'), PT('one', 1)); const k = seg(t, PT('oneIn'), PT('oneIn') + 0.4);
    bOne.position.set(P0.x + lerp(-0.25, -0.02, easeInOut(k)), 0.085 * k + Math.sin(Math.PI * k) * 0.09, P0.z);
    if (k > 0.85) bOne.scale.multiplyScalar(Math.max(1e-4, 1 - seg(k, 0.85, 1))); }
  bAdd.scale.y *= 1 - 0.14 * Math.exp(-((t - PT('oneIn') - 0.4) ** 2) / 0.004);
  popScale(cf, t, PT('comp'), PT('comp', 1)); popScale(cg, t, PT('comp') + 0.1, PT('comp', 1));
  { const a = PT('compRun'), kk = (u, v) => seg(t, a + u, a + v);
    const x = t < a + 0.5 ? lerp(-0.34, -0.15, easeInOut(kk(0, 0.5))) : t < a + 0.7 ? -0.1 : t < a + 1.2 ? lerp(-0.05, 0.07, easeInOut(kk(0.7, 1.2))) : t < a + 1.45 ? 0.12 : lerp(0.17, 0.36, easeOut(kk(1.45, 2.0)));
    const inside = (t > a + 0.5 && t < a + 0.7) || (t > a + 1.2 && t < a + 1.45);
    const s = popK(t, PT('comp') + 0.2, PT('comp', 1)) * (inside ? 0 : 1); cBall.visible = s > 0.002; cBall.scale.setScalar(0.02 * (t > a + 1.45 ? 1.35 : t > a + 0.7 ? 1.15 : 1) * Math.max(s, 1e-4));
    cBall.material.color.copy(C_COL[t > a + 1.45 ? 2 : t > a + 0.7 ? 1 : 0]); cBall.position.set(P0.x + x, cBall.scale.x, P0.z); cBall.rotation.z = -x / 0.02; }

  popScale(cells[3], t, PT('nil'), PT('nil', 1));
  for (let i = 0; i < 3; i++) { popScale(cells[i], t, PT('cells') + 0.14 * (3 - i), PT('nil', 1)); popScale(cellArrows[i], t, PT('cells') + 0.14 * (3 - i) + 0.1, PT('nil', 1)); }
  { const k = seg(t, PT('dart'), PT('dart') + 0.55); popScale(dart, t, PT('dart'), PT('dart', 1)); dart.scale.setScalar(t < PT('dart', 1) && t > PT('dart') ? 1 : dart.scale.x);
    dart.position.set(P0.x + lerp(-0.75, DART_X, easeOut(k)), 0, P0.z + DART_Z); popScale(dartArrow, t, PT('dart') + 0.55, PT('dart', 1)); }
  for (let i = 0; i < 4; i++) { const g = Math.exp(-(((t - PT('share') - i * 0.09) / 0.35) ** 2)); cells[i].position.y = 0.018 * g; cells[i].userData.material.emissive.setRGB(0.25 * g, 0.18 * g, 0.05 * g); }
  for (const b of Object.values(hyB)) { const k = b.userData.key, d = k === 'leaves' ? 0.07 * (b.userData.i - 3) : 0;
    popScale(b, t, PT(k) + d, PT(k, 1)); b.position.y = b.userData.y0 + (b.userData.y0 > 0 ? 0.003 * Math.sin(t * 1.3 + b.userData.i) : 0); }
  for (const e of edges) { const c = e.userData.child; const k = c.visible ? Math.min(1, c.scale.x) : 0; e.visible = k > 0.05; e.scale.set(1, Math.max(k, 1e-4), 1); }

  for (let i = 0; i < DUST; i++) {
    const a = hash(i) * 6.28, s = 0.15 + 0.2 * hash(i + 99), dir = hash(i + 5) < 0.33 ? -1 : 1;
    dustPos[i * 3] = -1.4 + 2.6 * hash(i + 1) + 0.03 * Math.sin(t * s + a);
    dustPos[i * 3 + 1] = 0.05 + 1.6 * hash(i + 2) + ((dir * t * 0.024 * (0.5 + hash(i + 3))) % 0.4);
    dustPos[i * 3 + 2] = -0.8 + 1.6 * hash(i + 4) + 0.03 * Math.cos(t * s * 0.8 + a);
  }
  dustGeo.attributes.position.needsUpdate = true;
}

// ---------- camera ----------
const camera = new THREE.PerspectiveCamera(38, W / H, 0.02, 30);
const heroAt = V(-0.72, 0.12, 0.2);
function framing(s) {   // -> [eye0, eye1, look0, look1, focusPoint, aperture]
  const { kind, v } = s, px = P0.x, pz = P0.z;
  switch (kind) {
    case 'room': return [V(1.25, 1.05, 3.1), V(0.7, 0.98, 2.75), V(-0.25, 0.85, -0.7), V(-0.15, 0.82, -0.7), V(0, 0.8, -0.5), 0.004];
    case 'wide': return [V(0.45 * v, 1.0, 3.0), V(0.2 * v, 0.95, 2.7), V(-0.05 * v, 0.8, -0.7), V(0, 0.78, -0.7), V(0, 0.7, -0.5), 0.004];
    case 'panel': {   // the display fills ~80 % of the frame at z = 1; (cx, cy) in canvas pixels picks the zoom target
      const z = s.z || 1, X = PC.x + ((s.cx ?? 1024) / 2048 - 0.5) * PW, Y = PC.y - ((s.cy ?? 576) / 1152 - 0.5) * PH, D = 1.96 / z, zf = PC.z + 0.012;
      return [V(X - 0.04 * v, Y - 0.03, zf + D * 1.03), V(X + 0.04 * v, Y - 0.04, zf + D * 0.97), V(X - 0.008 * v, Y - 0.072 / z, zf), V(X + 0.008 * v, Y - 0.072 / z, zf), V(X, Y, zf), 0.0012];
    }
    case 'props': return [V(px - 0.1 * v, 0.25, pz + 0.64), V(px + 0.08 * v, 0.22, pz + 0.54), V(px - 0.015 * v, 0.055, pz), V(px + 0.015 * v, 0.055, pz), V(px, 0.04, pz), 0.004];
    case 'tall': return [V(px - 0.1 * v, 0.31, pz + 1.22), V(px + 0.06 * v, 0.29, pz + 1.12), V(px, 0.25, pz), V(px, 0.24, pz), V(px, 0.24, pz), 0.004];
    case 'list': return [V(px - 0.1 * v, 0.27, pz + 0.76), V(px + 0.08 * v, 0.24, pz + 0.66), V(px - 0.01, 0.05, pz), V(px + 0.01, 0.05, pz), V(px, 0.04, pz), 0.004];
    case 'hero': return [V(-0.1, 0.62, 1.95), V(-0.42, 0.32, 1.3), V(-0.35, 0.8, -0.6), V(-0.58, 0.3, -0.3), heroAt, 0.005];
  }
}
const SHOT_F = SHOTS.map((s) => ({ ...s, f: framing(s) }));
const eye = V(0, 0, 0), look = V(0, 0, 0), right = V(0, 0, 0), up = V(0, 0, 0), c1 = V(0, 0, 0), c2 = V(0, 0, 0);
const curve = new THREE.CubicBezierCurve3(V(0, 0, 0), c1, c2, V(0, 0, 0));
// Shots follow each other with a smooth eased move (BLEND s) from where the last one ended, unless the shot says cut: true.
const BLEND = STAGE.blend ?? 0.9;
function camAt(s, t, eyeOut, lookOut) {
  const [e0, e1, l0, l1] = s.f, p = easeInOut(seg(t, s.a, s.b));
  curve.v0.copy(e0); curve.v3.copy(e1);
  const orb = s.kind === 'panel' ? 0.006 : 0.025;
  c1.copy(e0).lerp(e1, 1 / 3).add(V(0, 0.005, orb * s.v)); c2.copy(e0).lerp(e1, 2 / 3).add(V(0, 0.005, orb * s.v));
  curve.getPoint(p, eyeOut); lookOut.copy(l0).lerp(l1, p);
}
const pe = V(0, 0, 0), pl = V(0, 0, 0), pF = V(0, 0, 0);
function shoot(t, k, n) {
  let i = SHOT_F.length - 1; for (let j = 0; j < SHOT_F.length; j++) if (t >= SHOT_F[j].a && t < SHOT_F[j].b) { i = j; break; }
  const s = SHOT_F[i]; camAt(s, t, eye, look);
  let F0 = s.f[4], ap = s.f[5];
  const prev = SHOT_F[i - 1], dur = Math.min(BLEND, (s.b - s.a) * 0.6);
  if (prev && !s.cut && dur > 0.05 && t < s.a + dur) {   // ease out of the previous shot's last pose
    const w = easeInOut(seg(t, s.a, s.a + dur)); camAt(prev, prev.b, pe, pl);
    eye.lerpVectors(pe, eye, w); look.lerpVectors(pl, look, w); F0 = pF.lerpVectors(prev.f[4], s.f[4], w); ap = lerp(prev.f[5], ap, w);
  }
  camera.position.copy(eye); camera.up.set(0, 1, 0); camera.lookAt(look); camera.updateMatrixWorld(); camera.updateProjectionMatrix();
  if (n === 1) return;
  const F = eye.distanceTo(F0);
  const a = Math.sqrt(halton(k + 1, 2)) * ap, b = halton(k + 1, 3) * Math.PI * 2, lx = Math.cos(b) * a, ly = Math.sin(b) * a;
  right.setFromMatrixColumn(camera.matrixWorld, 0); up.setFromMatrixColumn(camera.matrixWorld, 1);
  camera.position.addScaledVector(right, lx).addScaledVector(up, ly); camera.updateMatrixWorld();
  const e = camera.projectionMatrix.elements, jx = halton(k + 1, 5) - 0.5, jy = halton(k + 1, 7) - 0.5;
  e[8] += -e[0] * lx / F + 2 * jx / W; e[9] += -e[5] * ly / F + 2 * jy / H;
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}
const LIGHT_JITTER = new URLSearchParams(location.search).get('lj') !== '0';   // &lj=0: fixed lights, shadow maps drawn once per frame (fast)
function jitterLights(k, n) {
  if (!LIGHT_JITTER) n = 1;
  const s = n > 1 ? 0.18 : 0;
  sun.position.set(SUN_POS.x + (halton(k + 1, 11) - 0.5) * s, SUN_POS.y + (halton(k + 1, 13) - 0.5) * s, SUN_POS.z + (halton(k + 1, 17) - 0.5) * s);
  const h1 = n > 1 ? halton(k + 1, 19) : 0.5, h2 = n > 1 ? halton(k + 1, 23) : 0.3, phi = h2 * Math.PI * 2, c = Math.sqrt(h1), r = Math.sqrt(1 - h1);
  sky.position.set(Math.cos(phi) * r * 4, c * 4 + 0.3, Math.sin(phi) * r * 4 + 1.0);
  bulb.getWorldPosition(lampLight.position); const j = n > 1 ? 0.025 : 0;
  lampLight.position.x += (halton(k + 1, 29) - 0.5) * j; lampLight.position.z += (halton(k + 1, 31) - 0.5) * j;
  lampLight.target.position.set(P0.x - 0.2, 0, P0.z);
}

// ---------- the wall display, drawn from t ----------
const FONTS = { sans: '"Segoe UI", sans-serif', mono: 'Consolas, "Cambria Math", monospace', math: '"Cambria Math", "Segoe UI", serif' };
const COL = WHITE
  ? { text: '#1b1e24', dim: '#6f7785', o: '#d8561c', teal: '#0c8577', mus: '#b0730f', coral: '#cf4560', green: '#2b9442', red: '#dc2f2f', blue: '#1c63c9', prompt: '#2b9442', punct: '#5b6270', out: '#9a5b00', grid: 'rgba(40,60,90,0.13)',
      codeBg: 'rgba(25,40,70,0.05)', codeLine: 'rgba(40,60,90,0.3)', box: 'rgba(25,40,70,0.045)' }
  : { text: '#f1e9da', dim: '#8a93a6', o: '#ff9a4d', teal: '#5fd1c4', mus: '#ffd36b', coral: '#ff7b6b', green: '#8fe07a', red: '#ff5a4f', blue: '#7db4ff', prompt: '#6fdc8c', punct: '#c9c2b4', out: '#ffd88a', grid: 'rgba(160,180,220,0.14)',
      codeBg: 'rgba(6,9,14,0.78)', codeLine: 'rgba(120,140,170,0.35)', box: 'rgba(255,255,255,0.06)' };
const col = (c) => COL[c] || c;
const KW = new Set('def val var if then else match case enum trait class extends type import new return object with'.split(' '));
function hlScala(s, base = COL.text) {
  const out = []; const re = /(\/\/.*$)|("(?:[^"\\]|\\.)*")|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(=>|<-|::|\?\?\?)|(\s+)|(.)/g; let m;
  while ((m = re.exec(s))) {
    const c = m[1] ? COL.dim : m[2] ? COL.green : m[3] ? COL.mus : m[4] ? (KW.has(m[4]) ? COL.o : m[4] === 'true' || m[4] === 'false' ? COL.mus : /^[A-Z]/.test(m[4]) ? COL.teal : base)
      : m[5] ? (m[5] === '???' ? COL.coral : COL.o) : m[6] ? base : COL.punct;
    out.push([m[0], c]);
  }
  return out;
}
function hlLam(s, base = COL.text) {
  const out = []; for (const ch of s) { const c = ch === 'λ' ? COL.o : ch === '.' ? COL.dim : '≡→⊢←⇒'.includes(ch) ? COL.teal : 'αβγΓ'.includes(ch) ? COL.mus : base;
    if (out.length && out[out.length - 1][1] === c) out[out.length - 1][0] += ch; else out.push([ch, c]); }
  return out;
}
function hlRepl(s) {
  if (s.startsWith('scala> ')) return [['scala> ', COL.prompt], ...hlScala(s.slice(7))];
  if (s.startsWith('-- ') || s.startsWith('error') || s.startsWith('  |')) return [[s, COL.red]];
  return hlScala(s, COL.out);
}
const spansOf = (it, s = it.text) => (it.hl === 'scala' ? hlScala(s, col(it.color || 'text')) : it.hl === 'lam' ? hlLam(s, col(it.color || 'text')) : it.hl === 'repl' ? hlRepl(s) : [[s, col(it.color || 'text')]]);
const fontOf = (it) => `${it.weight || (it.font === 'sans' ? 600 : 400)} ${it.size}px ${FONTS[it.font] || FONTS.sans}`;
const itemAlpha = (it, t) => { let a = 1; if (it.dim !== undefined && t > it.dim) a = lerp(1, 0.36, smooth(seg(t, it.dim, it.dim + 0.4))); if (it.out !== undefined) a *= 1 - smooth(seg(t, it.out, it.out + 0.3)); return a; };
function rrect(x, y, w, h, r) { pg.beginPath(); pg.roundRect(x, y, w, h, r); }
function drawMark(m, text, x0, y, size, t, after) {
  if (t < m.at || (m.kind === 'strike') !== after) return; let idx = -1; for (let i = 0; i <= m.n; i++) idx = text.indexOf(m.s, idx + 1); if (idx < 0) return;
  const px = x0 + pg.measureText(text.slice(0, idx)).width, w = pg.measureText(m.s).width, k = easeOut(seg(t, m.at, m.at + 0.28));
  const a = m.out !== undefined ? 1 - smooth(seg(t, m.out, m.out + 0.3)) : 1; if (a <= 0) return; const c = col(m.c);
  pg.save(); pg.globalAlpha *= a;
  if (m.kind === 'box') { const cx = px + w / 2, ww = (w + 18) * k; rrect(cx - ww / 2, y - size * 0.86, ww, size * 1.16, 10); pg.save(); pg.globalAlpha *= 0.2; pg.fillStyle = c; pg.fill(); pg.restore(); pg.strokeStyle = c; pg.lineWidth = 3.5; pg.stroke(); }
  else if (m.kind === 'under') { pg.strokeStyle = c; pg.lineWidth = 6; pg.lineCap = 'round'; pg.beginPath(); pg.moveTo(px, y + size * 0.2); pg.lineTo(px + w * k, y + size * 0.2); pg.stroke(); }
  else if (m.kind === 'strike') { pg.strokeStyle = c; pg.lineWidth = 7; pg.lineCap = 'round'; pg.beginPath(); pg.moveTo(px - 6, y - size * 0.3); pg.lineTo(px - 6 + (w + 12) * k, y - size * 0.3); pg.stroke(); }
  pg.restore();
}
function drawSpans(sp, x, y, nChars = Infinity) {
  for (const [s, c] of sp) { if (nChars <= 0) break; const u = s.slice(0, nChars); pg.fillStyle = c; pg.fillText(u, x, y); x += pg.measureText(u).width; nChars -= s.length; }
  return x;
}
const CPS = 24;
function drawT(it, t) {
  if (t < it.at) return; const a = itemAlpha(it, t); if (a <= 0) return;
  pg.save(); pg.globalAlpha *= a; pg.font = fontOf(it); pg.textBaseline = 'alphabetic'; pg.textAlign = 'left';
  const sp = spansOf(it), w = pg.measureText(it.text).width, x0 = it.align === 'center' ? it.x - w / 2 : it.align === 'right' ? it.x - w : it.x;
  for (const m of it.marks) drawMark(m, it.text, x0, it.y, it.size, t, false);
  if (it.type) { const n = Math.floor((t - it.at) * CPS); const xe = drawSpans(sp, x0, it.y, n); if (n < it.text.length + 8 && Math.floor(t * 2.5) % 2 === 0) { pg.fillStyle = COL.text; pg.fillRect(xe + 2, it.y - it.size * 0.78, it.size * 0.5, it.size * 0.95); } }
  else { const k = easeOut(seg(t, it.at, it.at + (it.dur ?? Math.min(0.9, 0.15 + 0.022 * it.text.length))));
    pg.save(); pg.beginPath(); pg.rect(x0 - 30, it.y - it.size * 1.3, (w + 60) * k, it.size * 1.9); pg.clip(); pg.globalAlpha *= Math.min(1, k * 3); drawSpans(sp, x0, it.y); pg.restore(); }
  for (const m of it.marks) drawMark(m, it.text, x0, it.y, it.size, t, true);
  pg.restore();
}
function drawC(it, t) {
  if (t < it.at) return; const a = itemAlpha(it, t); if (a <= 0) return;
  pg.save(); pg.globalAlpha *= a; pg.font = `${it.size}px ${FONTS.mono}`; pg.textBaseline = 'alphabetic'; pg.textAlign = 'left';
  const top = it.title ? 54 : 0, wMax = Math.max(it.w || 0, ...it.lines.map((l) => pg.measureText(l.s).width)) + 64, h = it.lines.length * it.lh + 34 + top;
  const kb = easeOut(seg(t, it.at, it.at + 0.3)), bx = it.x - 32, by = it.y - it.size - 18 - top;
  pg.save(); pg.globalAlpha *= kb; pg.fillStyle = COL.codeBg; rrect(bx, by, wMax, h, 16); pg.fill(); pg.strokeStyle = COL.codeLine; pg.lineWidth = 2; pg.stroke();
  if (it.title) { ['#ff5f57', '#febc2e', '#28c840'].forEach((c, i) => { pg.fillStyle = c; pg.beginPath(); pg.arc(bx + 30 + i * 30, by + 28, 8, 0, 7); pg.fill(); });
    pg.font = `600 26px ${FONTS.sans}`; pg.fillStyle = COL.dim; pg.fillText(it.title, bx + 128, by + 37); pg.font = `${it.size}px ${FONTS.mono}`; }
  pg.restore();
  it.lines.forEach((l, i) => {
    if (t < l.at) return; const y = it.y + i * it.lh, sp = l.kind === 'in' || l.kind === 'out' || l.kind === 'err' ? hlRepl(l.s) : hlScala(l.s);
    pg.save(); if (l.dim !== undefined && t > l.dim) pg.globalAlpha *= lerp(1, 0.4, smooth(seg(t, l.dim, l.dim + 0.4)));
    for (const m of l.marks) drawMark(m, l.s, it.x, y, it.size, t, false);
    if (l.kind === 'in') { const pre = l.s.startsWith('scala> ') ? 7 : 0, n = pre + Math.floor((t - l.at) * (l.cps || CPS)); const xe = drawSpans(sp, it.x, y, n);
      const last = !it.lines.some((o, j) => j > i && t >= o.at); if (last && Math.floor(t * 2.5) % 2 === 0) { pg.fillStyle = COL.text; pg.fillRect(xe + 2, y - it.size * 0.78, it.size * 0.52, it.size * 0.95); } }
    else { const k = l.kind === 'out' || l.kind === 'err' ? smooth(seg(t, l.at, l.at + 0.25)) : easeOut(seg(t, l.at, l.at + Math.min(0.8, 0.12 + 0.02 * l.s.length)));
      pg.save(); if (l.kind === 'out' || l.kind === 'err') pg.globalAlpha *= k; else { pg.beginPath(); pg.rect(it.x - 10, y - it.size * 1.2, (pg.measureText(l.s).width + 30) * k, it.size * 1.7); pg.clip(); }
      drawSpans(sp, it.x, y); pg.restore(); }
    for (const m of l.marks) drawMark(m, l.s, it.x, y, it.size, t, true);
    pg.restore();
  });
  pg.restore();
}
function drawR(it, t) {
  if (t < it.at) return; const a = itemAlpha(it, t); if (a <= 0) return; const k = Math.max(1e-3, backOut(seg(t, it.at, it.at + 0.35), 1.6));
  pg.save(); pg.globalAlpha *= a * Math.min(1, k * 2); pg.translate(it.x + it.w / 2, it.y + it.h / 2); pg.scale(k, k);
  pg.fillStyle = col(it.fill || COL.box); rrect(-it.w / 2, -it.h / 2, it.w, it.h, it.r ?? 18); pg.fill();
  if (it.lw !== 0) { pg.strokeStyle = col(it.c || 'dim'); pg.lineWidth = it.lw || 4; pg.stroke(); }
  if (it.label) { pg.font = `${it.weight || 600} ${it.size || 44}px ${FONTS[it.font || 'sans']}`; pg.textAlign = 'center'; pg.textBaseline = 'middle'; pg.fillStyle = col(it.ink || 'text'); pg.fillText(it.label, 0, 4); }
  pg.restore();
}
function drawL(it, t) {
  if (t < it.at) return; const a = itemAlpha(it, t); if (a <= 0) return; const k = easeOut(seg(t, it.at, it.at + it.dur));
  const m = it.to ? easeInOut(seg(t, it.toAt, it.toAt + (it.toDur ?? 1))) : 0, X1 = it.to ? lerp(it.x1, it.to[0], m) : it.x1, Y1 = it.to ? lerp(it.y1, it.to[1], m) : it.y1;   // to: the line slides to [x1, y1, x2, y2] at toAt
  const x2 = lerp(X1, it.to ? lerp(it.x2, it.to[2], m) : it.x2, k), y2 = lerp(Y1, it.to ? lerp(it.y2, it.to[3], m) : it.y2, k);
  pg.save(); pg.globalAlpha *= a; pg.strokeStyle = pg.fillStyle = col(it.c); pg.lineWidth = it.w; pg.lineCap = 'round';
  if (it.dash) pg.setLineDash(it.dash);
  pg.beginPath(); pg.moveTo(X1, Y1); pg.lineTo(x2, y2); pg.stroke();
  if (it.arrow && k > 0.6) { const ang = Math.atan2(it.y2 - it.y1, it.x2 - it.x1), s = it.w * 4.5; pg.setLineDash([]); pg.beginPath(); pg.moveTo(x2, y2); pg.lineTo(x2 - s * Math.cos(ang - 0.45), y2 - s * Math.sin(ang - 0.45)); pg.lineTo(x2 - s * Math.cos(ang + 0.45), y2 - s * Math.sin(ang + 0.45)); pg.closePath(); pg.fill(); }
  pg.restore();
}
function drawP(it, t) {   // filled polygon (a region of a plot): fades in
  if (t < it.at) return; const a = itemAlpha(it, t) * smooth(seg(t, it.at, it.at + (it.dur ?? 0.45))); if (a <= 0) return;
  pg.save(); pg.beginPath(); it.pts.forEach(([x, y], i) => (i ? pg.lineTo(x, y) : pg.moveTo(x, y))); pg.closePath();
  if (it.fill) { pg.globalAlpha = a * (it.fa ?? 0.2); pg.fillStyle = col(it.fill); pg.fill(); }
  if (it.c) { pg.globalAlpha = a; pg.strokeStyle = col(it.c); pg.lineWidth = it.w || 5; pg.lineJoin = 'round'; pg.stroke(); }
  pg.restore();
}
function drawD(it, t) {   // dot; path: [[at, x, y], ...] = it travels there (mv seconds each); ring: a halo that breathes
  if (t < it.at) return; const a = itemAlpha(it, t); if (a <= 0) return;
  let x = it.x, y = it.y; for (const [at, nx, ny] of it.path || []) { const k = easeInOut(seg(t, at, at + (it.mv ?? 0.7))); x = lerp(x, nx, k); y = lerp(y, ny, k); }
  const k = Math.max(1e-3, backOut(seg(t, it.at, it.at + 0.3), 2)), r = (it.r || 11) * k;
  pg.save(); pg.globalAlpha *= a; const c = col(it.c || 'o');
  if (it.ring) { pg.globalAlpha = a * 0.28; pg.fillStyle = c; pg.beginPath(); pg.arc(x, y, r * (2.1 + 0.25 * Math.sin((t - it.at) * 4)), 0, 7); pg.fill(); pg.globalAlpha = a; }
  pg.fillStyle = it.hollow ? col('bg') : c; pg.beginPath(); pg.arc(x, y, r, 0, 7); pg.fill();
  if (it.hollow) { pg.strokeStyle = c; pg.lineWidth = it.w || 3; pg.stroke(); }
  pg.restore();
}
const panelBg = canvas2d(2048, 1152); { const g = panelBg.getContext('2d'), gr = g.createLinearGradient(0, 0, 2048, 1152);
  gr.addColorStop(0, WHITE ? '#fdfdfb' : '#172030'); gr.addColorStop(1, WHITE ? '#f1f0ea' : '#0e121a'); g.fillStyle = gr; g.fillRect(0, 0, 2048, 1152);
  g.fillStyle = WHITE ? 'rgba(40,60,90,0.07)' : 'rgba(160,180,220,0.06)'; for (let x = 32; x < 2048; x += 64) for (let y = 32; y < 1152; y += 64) g.fillRect(x - 1.5, y - 1.5, 3, 3);
  const glyph = STAGE.glyph ?? 'λ';   // STAGE.glyph: the big faint sign in the corner of the display ('' = none)
  g.font = `700 900px ${FONTS.math}`; g.fillStyle = WHITE ? 'rgba(216,86,28,0.05)' : 'rgba(255,154,77,0.035)'; g.fillText(glyph, 1450, 1120);
  const vg = g.createRadialGradient(1024, 576, 300, 1024, 576, 1250); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, WHITE ? 'rgba(60,50,30,0.1)' : 'rgba(0,0,0,0.35)'); g.fillStyle = vg; g.fillRect(0, 0, 2048, 1152); }
COL.bg = WHITE ? '#f8f7f3' : '#131a26';
function drawPage(p, t) {
  if (p.title) { const k = easeOut(seg(t, p.at, p.at + 0.5)); pg.save(); pg.globalAlpha *= k; pg.textAlign = 'left';
    pg.fillStyle = COL.o; rrect(84, 70, 10, 64, 5); pg.fill(); pg.font = `700 60px ${FONTS.sans}`; pg.fillStyle = COL.text; pg.textBaseline = 'alphabetic'; pg.fillText(p.title, 116, 124);
    if (p.tag) { pg.font = `700 30px ${FONTS.sans}`; const w = pg.measureText(p.tag).width; pg.fillStyle = 'rgba(95,209,196,0.16)'; rrect(1964 - w - 44, 78, w + 44, 52, 26); pg.fill(); pg.strokeStyle = COL.teal; pg.lineWidth = 2.5; pg.stroke(); pg.fillStyle = COL.teal; pg.fillText(p.tag, 1964 - w - 22, 115); }
    pg.restore(); }
  for (const it of p.items) ({ T: drawT, C: drawC, R: drawR, L: drawL, P: drawP, D: drawD })[it.k](it, t);
}
function drawPanel(t) {
  pg.drawImage(panelBg, 0, 0);
  let i = -1; for (let j = 0; j < PAGES.length; j++) if (t >= PAGES[j].at) i = j;
  if (i >= 0) {
    const k = seg(t, PAGES[i].at, PAGES[i].at + 0.55);
    if (k < 1 && i > 0) { pg.save(); pg.globalAlpha = 1 - smooth(seg(k, 0, 0.6)); pg.translate(-80 * easeInOut(k), 0); drawPage(PAGES[i - 1], t); pg.restore(); }
    const k2 = seg(k, 0.25, 1); pg.save(); pg.globalAlpha = Math.max(1e-3, smooth(k2)); pg.translate(80 * (1 - easeOut(k2)), 0); drawPage(PAGES[i], t); pg.restore();
  }
  if (pgState.changed()) panelTex.needsUpdate = true;
}

// ---------- overlay: subtitles (wrapped, two lines at most) and the optional watermark ----------
const capCanvas = canvas2d(W, H), [cgx, capState] = tracked(capCanvas.getContext('2d'));
const capTex = new THREE.CanvasTexture(capCanvas); capTex.colorSpace = THREE.SRGBColorSpace;
const wrapCache = new Map();
function wrap(g, s, max) { if (wrapCache.has(s)) return wrapCache.get(s); const out = []; let cur = '';
  for (const w of s.split(' ')) { const nx = cur ? cur + ' ' + w : w; if (g.measureText(nx).width > max && cur) { out.push(cur); cur = w; } else cur = nx; }
  if (cur) out.push(cur); wrapCache.set(s, out); return out; }
function drawOverlay(t) {
  const g = cgx; g.clearRect(0, 0, W, H);
  for (const ch of CHUNKS) {
    const a = ch.at - 0.06, b = ch.end + 0.3; if (t < a || t > b) continue;
    const k = Math.min(seg(t, a, a + 0.12), 1 - seg(t, b - 0.12, b)); g.globalAlpha = k;
    g.font = '600 34px "Segoe UI", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const ls = wrap(g, ch.show, 1560), lh = 46, y0 = 1030 - (ls.length - 1) * lh, w = Math.max(...ls.map((l) => g.measureText(l).width));
    g.fillStyle = 'rgba(10,10,12,0.62)'; g.beginPath(); g.roundRect(W / 2 - w / 2 - 24, y0 - 30, w + 48, (ls.length - 1) * lh + 60, 12); g.fill();
    g.fillStyle = '#fbf4e6'; ls.forEach((l, i) => g.fillText(l, W / 2, y0 + i * lh + 2));
  }
  if (WM) {   // discreet: thin condensed white at 45 %, 2.2 % of the frame height, bottom-left, off the display and beside the subtitles
    g.globalAlpha = 0.45; g.font = '400 24px "Arial Narrow", "Roboto Condensed", "Segoe UI", sans-serif'; g.textAlign = 'left'; g.textBaseline = 'middle';
    g.fillStyle = '#ffffff'; g.fillText(WM, 28, 984, 124);
  }
  g.globalAlpha = 1; if (capState.changed()) capTex.needsUpdate = true;
}

// ---------- post ----------
const vert = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const addPass = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tex: { value: null }, w: { value: 1 } }, vertexShader: vert,
  fragmentShader: 'uniform sampler2D tex; uniform float w; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(tex, vUv).rgb * w, 1.0); }',
  blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, depthTest: false, depthWrite: false, transparent: true }));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.16, 0.4, WHITE ? 1.25 : 0.92);   // the whiteboard itself must not glow
const grade = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tex: { value: accum.texture }, cap: { value: capTex }, seed: { value: 0 }, exposure: { value: 1 } }, vertexShader: vert,
  fragmentShader: `uniform sampler2D tex, cap; uniform float seed, exposure; varying vec2 vUv;
    float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
    vec3 aces(vec3 x) { return clamp(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
    vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
    void main() {
      vec2 d = vUv - 0.5; float ca = dot(d, d) * 0.006;
      vec3 c = vec3(texture2D(tex, vUv + d * ca).r, texture2D(tex, vUv).g, texture2D(tex, vUv - d * ca).b) * exposure;
      c = aces(c);
      c *= mix(1.0, 0.66, smoothstep(0.35, 0.95, length(d * vec2(1.0, 0.8)) * 1.45));
      c = srgb(c);
      c += (h(vUv * 1000.0) - 0.5) * 0.025 * (1.0 - 0.55 * dot(c, vec3(0.33)));
      vec4 k = texture2D(cap, vUv); c = c * (1.0 - k.a) + k.rgb;
      gl_FragColor = vec4(c, 1.0); }`, depthTest: false, depthWrite: false }));

export function renderAt(t, n = 1) {
  drawPanel(t); drawOverlay(t);
  renderer.setRenderTarget(accum); renderer.setClearColor(0x000000, 1); renderer.clear();
  for (let k = 0; k < n; k++) {
    const ts = n === 1 ? t : t + ((k + 0.5) / n - 0.5) * SHUTTER;
    pose(ts); shoot(ts, k, n); jitterLights(k, n);
    if (!LIGHT_JITTER) { renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = k === 0; }
    renderer.setRenderTarget(rt); renderer.render(scene, camera);
    rt.viewport.set(HOST.x, HOST.y, HOST.s, HOST.s); rt.scissor.set(HOST.x, HOST.y, HOST.s, HOST.s); rt.scissorTest = true;   // Clawd, over the room
    renderer.setRenderTarget(rt); renderer.autoClear = false; renderer.clearDepth(); renderer.render(hostScene, hostCam); renderer.autoClear = true;
    rt.viewport.set(0, 0, W, H); rt.scissor.set(0, 0, W, H); rt.scissorTest = false;
    addPass.material.uniforms.tex.value = rt.texture; addPass.material.uniforms.w.value = 1 / n;
    renderer.setRenderTarget(accum); renderer.autoClear = false; addPass.render(renderer); renderer.autoClear = true;
  }
  bloom.render(renderer, accum, accum, 0, false);
  grade.material.uniforms.seed.value = (t * 30) % 97;
  grade.material.uniforms.exposure.value = 1.0 * smooth(seg(t, 0, 0.35)) * (1 - smooth(seg(t, total - 0.6, total)));
  renderer.setRenderTarget(null); grade.render(renderer);
}
window.renderAt = renderAt; window.total = total;
