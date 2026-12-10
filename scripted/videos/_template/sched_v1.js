// Template — every cue is a word of the voice (timeline_v1.js, made by kit/tools/voice.py from script_v1.json).
// Copy this folder to videos/<name>/, write script_v1.json, voice it (--edge first), then lay the pages out here.
import { TL } from './timeline_v1.js';
import { kit, T, Lm, M, L, R, Code, ex, page, chapter, autoShots, sfxFrom } from '../../kit/common.js';
const { C, E, W, SEC, total, CHUNKS } = kit(TL);   // C(id)/E(id): chunk start/end; W(id, word, nth): when that word is said
export { total, CHUNKS };

export const PAGES = [
  page(0, null, [   // title card
    T(0.3, 1024, 470, 'λ', { align: 'center', size: 260, font: 'math', color: 'o' }),
    T(0.7, 1024, 640, 'Pure functions', { align: 'center', size: 96, weight: 700 }),
    T(1.1, 1024, 740, 'in two minutes', { align: 'center', size: 46, color: 'dim' }),
    R(C('a2'), 524, 830, 1000, 100, 'every result was really run', { c: 'teal', ink: 'teal', size: 40, fill: 'rgba(95,209,196,0.08)' }),
  ]),
  chapter(SEC.pure, '1', 'Pure functions', 'same input, same output'),
  page(C('p1'), 'What is pure?', [
    T(W('p1', 'same'), 150, 300, 'same input  →  same output', { size: 60, weight: 700, marks: [M('same output', W('p1', 'output'), { c: 'green' })] }),
    T(W('p1', 'changes'), 150, 400, 'no side effects', { size: 60, weight: 700, color: 'teal' }),
    Code(150, 520, [['def double(x: Int): Int = x * 2', W('p2', 'double'), 'code', [M('x * 2', W('p2', '21'), { c: 'teal' })]],
      ...ex('double(21)', 'val res0: Int = 42', W('p2', '21') + 0.3, W('p2', '42'))]),
    T(W('p3', 'global'), 1150, 560, 'var counter = 0', { font: 'mono', hl: 'scala', size: 44, marks: [M('var counter', W('p3', 'not'), { c: 'red', kind: 'strike' })] }),
    T(W('p3', 'outside'), 1150, 650, 'depends on the outside', { size: 40, color: 'coral' }),
  ]),
  page(C('o1'), 'Recap', [
    T(C('o1') + 0.2, 150, 320, '✓  same input, same output', { size: 56 }),
    T(W('o1', 'effects'), 150, 420, '✓  no side effects', { size: 56 }),
  ]),
];

// props on the desk (stage.js): keys with a start time, or [start, end]; a missing key keeps the prop hidden
export const P = { hero: 0.5, lamp: 1.3, heroHop: W('o1', 'next') };

// one shot per page by default (smooth moves between them); specials: [kind, start, end, side, {z, cx, cy, cut}]
export const SHOTS = autoShots(PAGES, [
  ['room', 0, SEC.pure - 2.95],
  ['panel', W('p2', 'double') - 0.3, E('p2') + 0.3, 1, { z: 1.3, cx: 600, cy: 640 }],
  ['hero', C('o1') + 0.3, total],
], total);

export const STAGE = { pcLines: ['Scala 3', 'scala> _'] };   // text on the retro PC's screen; blend: seconds of camera move between shots
export const sfxList = () => sfxFrom(PAGES, P);
