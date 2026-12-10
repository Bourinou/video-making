// Shared schedule toolkit: word-timed cues from a timeline, and the little language of the wall display.
const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9'-]/g, '');
export function kit(TL) {
  const CH = Object.fromEntries(TL.chunks.map((c) => [c.id, c]));
  const C = (id) => CH[id].at, E = (id) => CH[id].end;
  function W(id, w, nth = 0) {   // start of the nth word of chunk id that equals (or ends with 'w) w
    const want = norm(w); let k = 0;
    for (const [txt, a] of CH[id].words) { const n = norm(txt); if (n === want || n.endsWith("'" + want)) { if (k++ === nth) return a; } }
    throw new Error(`word "${w}" not in ${id}: ${CH[id].words.map((x) => x[0]).join('|')}`);
  }
  const SEC = Object.fromEntries(TL.sections.map((s) => [s.sec, s.at]));
  return { CH, C, E, W, SEC, total: TL.total, CHUNKS: TL.chunks };
}
// display items (canvas 2048 x 1152). Text: T; mark on a substring: M; line/arrow: L; rounded box: R; code/REPL block: Code
export const T = (at, x, y, text, o = {}) => ({ k: 'T', at, x, y, text, size: 52, font: 'sans', ...o, marks: o.marks || [] });
export const Lm = (at, x, y, text, o = {}) => T(at, x, y, text, { font: 'math', hl: 'lam', size: 58, ...o });   // a λ-term
export const M = (s, at, o = {}) => ({ s, at, n: 0, kind: 'box', c: 'o', ...o });
export const L = (at, x1, y1, x2, y2, o = {}) => ({ k: 'L', at, x1, y1, x2, y2, c: 'dim', w: 4, dur: 0.35, ...o });
export const R = (at, x, y, w, h, label, o = {}) => ({ k: 'R', at, x, y, w, h, label, ...o });
// filled polygon (pts in display pixels): { fill, fa: fill opacity, c: outline, w, dim, out }. Dot: { r, c, ring, hollow, path: [[at, x, y], ...], mv }
export const Poly = (at, pts, o = {}) => ({ k: 'P', at, pts, ...o });
export const D = (at, x, y, o = {}) => ({ k: 'D', at, x, y, ...o });
// A 2D plot: G = graph({ x, y, w, h, xmax, ymax }) (the box on the display, the largest values shown; xmin/ymin default 0).
//   G.p(X, Y) -> display pixels. G.axes(at, { xt, yt, xl, yl, gx, gy }) labelled ticks, axis names, grid lines. G.line(at, a, b, c, o): the line aX + bY = c
//   across the box. G.seg(at, X1, Y1, X2, Y2, o). G.poly(at, [[X, Y], ...], o). G.dot(at, X, Y, o) (o.path in plot units). G.text(at, X, Y, s, o) (o.dx, o.dy pixels).
export function graph({ x, y, w, h, xmax, ymax, xmin = 0, ymin = 0 }) {
  const p = (X, Y) => [x + (X - xmin) / (xmax - xmin) * w, y + h - (Y - ymin) / (ymax - ymin) * h];
  const ends = (a, b, c) => {   // where aX + bY = c crosses the box
    const pts = [];
    if (b) for (const X of [xmin, xmax]) { const Y = (c - a * X) / b; if (Y >= ymin - 1e-9 && Y <= ymax + 1e-9) pts.push([X, Y]); }
    if (a) for (const Y of [ymin, ymax]) { const X = (c - b * Y) / a; if (X > xmin + 1e-9 && X < xmax - 1e-9) pts.push([X, Y]); }
    pts.sort((u, v) => u[0] - v[0] || u[1] - v[1]); return [pts[0], pts[pts.length - 1]];
  };
  const G = { p, ends,
    seg: (at, X1, Y1, X2, Y2, o = {}) => L(at, ...p(X1, Y1), ...p(X2, Y2), { c: 'text', w: 4, dur: 0.6, ...o }),
    line: (at, a, b, c, o = {}) => { const [u, v] = ends(a, b, c); const it = G.seg(at, ...u, ...v, o);
      if (o.to !== undefined) { const [u2, v2] = ends(a, b, o.to); it.to = [...p(...u2), ...p(...v2)]; } return it; },
    poly: (at, pts, o = {}) => Poly(at, pts.map(([X, Y]) => p(X, Y)), o),
    dot: (at, X, Y, o = {}) => D(at, ...p(X, Y), { ...o, path: (o.path || []).map(([t, PX, PY]) => [t, ...p(PX, PY)]) }),
    text: (at, X, Y, s, o = {}) => { const [px, py] = p(X, Y); return T(at, px + (o.dx || 0), py + (o.dy || 0), s, { size: 34, ...o }); },
    axes: (at, { xt = [], yt = [], xl = 'x', yl = 'y', gx = [], gy = [], size = 30 } = {}) => {   // xt/yt: labelled ticks; gx/gy: grid lines
      const [ox, oy] = p(xmin, ymin), out = [];
      for (const X of gx) out.push(L(at, p(X, 0)[0], oy, p(X, 0)[0], y, { c: 'grid', w: 2, dur: 0.5 })); for (const Y of gy) out.push(L(at, ox, p(0, Y)[1], x + w, p(0, Y)[1], { c: 'grid', w: 2, dur: 0.5 }));
      out.push(L(at, ox, oy, x + w + 44, oy, { c: 'text', w: 4, arrow: true, dur: 0.5 }), L(at, ox, oy, ox, y - 44, { c: 'text', w: 4, arrow: true, dur: 0.5 }));
      for (const X of xt) { const px = p(X, 0)[0]; out.push(L(at, px, oy - 8, px, oy + 8, { c: 'text', w: 3, dur: 0.2 }), T(at, px, oy + 44, String(X).replace('.', ','), { size, align: 'center', color: 'dim' })); }
      for (const Y of yt) { const py = p(0, Y)[1]; out.push(L(at, ox - 8, py, ox + 8, py, { c: 'text', w: 3, dur: 0.2 }), T(at, ox - 22, py + size * 0.35, String(Y).replace('.', ','), { size, align: 'right', color: 'dim' })); }
      if (xl) out.push(T(at, x + w + 56, oy + 12, xl, { size: 40, font: 'math' })); if (yl) out.push(T(at, ox - 12, y - 58, yl, { size: 40, font: 'math' }));
      return out;
    } };
  return G;
}
// lines: [text, at, kind?, marks?, dim?]; kind 'code' (default), 'in' (typed REPL input), 'out', 'err'
export const Code = (x, y, lines, o = {}) => {
  const ls = lines.map(([s, at, kind, marks, dim]) => ({ s, at, kind: kind || o.kind || 'code', marks: marks || [], dim }));
  ls.forEach((l, i) => { if (l.kind !== 'in') return; const nx = ls.slice(i + 1).find((x) => x.kind !== 'in');   // type fast enough to finish before the output shows
    if (nx) l.cps = Math.max(24, (l.s.length - 7) / Math.max(0.3, nx.at - l.at - 0.25)); });
  return { k: 'C', x, y, lines: ls, size: 42, lh: 60, ...o, at: o.at ?? Math.min(...ls.map((l) => l.at)) - 0.2 };
};
// a REPL exchange: input typed at a, its output shown when the typing is done (+ pause)
export const ex = (input, out, a, outAt) => [['scala> ' + input, a, 'in'], ...(Array.isArray(out) ? out : [out]).map((o, i) => [o, (outAt ?? a + input.length / 24 + 0.35) + i * 0.12, 'out'])];
const clampAt = (it, at) => { if (it.at < at + 0.05) it.at = at + 0.05; for (const m of it.marks || []) if (m.at < at + 0.05) m.at = at + 0.05;
  for (const l of it.lines || []) { if (l.at < at + 0.05) l.at = at + 0.05; for (const m of l.marks) if (m.at < at + 0.05) m.at = at + 0.05; } return it; };
export const page = (at, title, items, o = {}) => ({ at, title, items: items.map((it) => clampAt(it, at)), ...o });   // nothing shows before its page
export const S = (kind, a, b, v = 1, o = {}) => ({ kind, a, b, v, ...o });
// consecutive shots: [[kind, startTime, v?, opts?], ...] -> each ends where the next starts
export const cuts = (list, end) => list.map(([kind, a, v = 1, o = {}], i) => S(kind, a, i + 1 < list.length ? list[i + 1][1] : end, v, o));

export function sfxFrom(PAGES, P, extra = []) {
  const fx = [], add = (file, at, gain = -8, why = '', trim) => { if (at < 1e8) fx.push({ file: `sound/sfx/${file}.wav`, at: +at.toFixed(3), gain_db: gain, why, ...(trim ? { trim } : {}) }); };
  const p = (k, i = 0) => (P[k] === undefined ? 1e9 : Array.isArray(P[k]) ? P[k][i] : i ? 1e9 : P[k]);
  add('switch', p('lamp'), -8, 'lamp on'); add('pop', p('hero'), -8, 'lambda lands'); add('hop', p('heroHop'), -10, 'lambda hops'); add('hop', p('clawdHop'), -10, 'Clawd hops');
  for (const k of ['box', 'add', 'one', 'succ', 'comp', 'nil', 'dart', 'any', 'anyval', 'anyref', 'leaves', 'nothing']) add('pop', p(k), -10, k);
  for (let i = 0; i < 3; i++) add('pop', p('cells') + 0.14 * (3 - i), -12, 'list cell');
  for (let i = 0; i < 3; i++) add('roll', p('ballsIn') + i * 0.14, -13, 'ball rolls in');
  add('whoosh', p('ballOut'), -13, 'ball out'); add('ding', p('ballOut') + 0.45, -13, 'result');
  add('hop', p('oneIn'), -11, '1 goes into add'); add('ding', p('succ'), -12, 'succ');
  add('whoosh', p('compRun'), -14, 'through f'); add('whoosh', p('compRun') + 1.2, -14, 'through g'); add('ding', p('compRun') + 2.4, -13, 'g (f x)');
  add('whoosh', p('dart'), -13, "D'Artagnan slides in"); add('ding', p('share'), -13, 'shared tail');
  for (const pg of PAGES.slice(1)) add('whoosh', pg.at, -20, 'page');
  for (const pg of PAGES) for (const it of pg.items) {
    for (const m of it.marks || []) add(m.c === 'red' || m.kind === 'strike' ? 'buzz' : m.c === 'green' ? 'ding' : 'hop', m.at, m.c === 'green' ? -15 : -19, 'mark');
    if (it.k === 'C') for (const l of it.lines) {
      if (l.kind === 'in') add('keys', l.at, -15, 'typing', +((l.s.length - 7) / 24).toFixed(2));
      if (l.kind === 'err') add('buzz', l.at, -15, 'compile error');
      for (const m of l.marks) add(m.c === 'red' ? 'buzz' : m.c === 'green' ? 'ding' : 'hop', m.at, m.c === 'green' ? -15 : -19, 'mark');
    }
    if (it.k === 'R') add('pop', it.at, -17, 'box');
    if (it.k === 'D') for (const [at] of it.path || []) add('hop', at, -15, 'dot moves');
  }
  for (const e of extra) add(...e);
  return fx.sort((a, b) => a.at - b.at);
}

// Shots: one per page by default (chapter cards get a wide shot, long pages a slow push-in for the second half),
// then special shots (props, zooms, hero) cut into that base.
export function autoShots(PAGES, specials, total) {
  let base = PAGES.map((p, i) => ({ kind: p.chap ? 'wide' : 'panel', a: i ? p.at - 0.15 : 0, b: i + 1 < PAGES.length ? PAGES[i + 1].at - 0.15 : total, v: i % 2 ? -1 : 1 }));
  base = base.flatMap((s) => (s.kind === 'panel' && s.b - s.a > 22 ? [{ ...s, b: (s.a + s.b) / 2 }, { ...s, a: (s.a + s.b) / 2, v: -s.v, z: 1.12 }] : [s]));
  for (const [kind, a, b, v = 1, o = {}] of specials) {
    const out = []; let A = a, B = b;
    for (const s of base) {
      if (s.b <= A || s.a >= B) { out.push(s); continue; }
      if (A - s.a >= 0.8) out.push({ ...s, b: A }); else if (s.a < A) A = s.a;
      if (s.b - B >= 0.8) out.push({ ...s, a: B }); else if (s.b > B) B = s.b;
    }
    out.push({ kind, a: A, b: B, v, ...o }); base = out.sort((x, y) => x.a - y.a);
  }
  return base;
}
export const chapter = (sec, num, title, sub, subAt) => { const at = sec - 2.8; return page(at, null, [
  T(at + 0.15, 1024, 500, num, { align: 'center', size: 170, weight: 800, color: 'o' }),
  T(at + 0.4, 1024, 650, title, { align: 'center', size: 92, weight: 700 }),
  ...(sub ? [T(subAt ?? at + 0.7, 1024, 750, sub, { align: 'center', size: 46, color: 'dim' })] : [])], { chap: true }); };
