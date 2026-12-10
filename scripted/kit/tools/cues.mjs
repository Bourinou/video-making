// Run from the video's folder: node ../../kit/tools/cues.mjs v1
// -> sound/sfx_cues.json (every effect the schedule implies) + sound/cues_<v>.json (voice + ducked music + SFX bus) for mix.py
import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const v = process.argv[2] || 'v1';
const { sfxList, total } = await import(pathToFileURL(path.resolve(`sched_${v}.js`)).href);
fs.writeFileSync('sound/sfx_cues.json', JSON.stringify(sfxList(), null, 1));
fs.writeFileSync(`sound/cues_${v}.json`, JSON.stringify({
  length: total, target_lufs: -14,
  voice: { file: `sound/voice_${v}.wav`, at: 0, gain_db: 0 },
  music: { file: 'sound/music.wav', gain_db: -13, duck: true, fade_out: 3.0 },
  sfx: [{ file: `sound/sfx_bus_${v}.wav`, at: 0, gain_db: -5, why: 'all effects (tools/audio.py bus)' }],
}, null, 1));
console.log(v, 'cues:', sfxList().length, 'effects, length', total);
