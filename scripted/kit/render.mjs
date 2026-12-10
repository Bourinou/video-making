// Renders a scripted video frame by frame in headless Chrome and pipes each frame's raw pixels straight into ffmpeg.
// Nothing plays in real time, so a heavy frame is never dropped: frame 120 is always exactly renderAt(120 / fps).
// Run from anywhere; paths for --out/--audio are relative to the current folder (tools/build.sh runs it from the video's folder).
//
//   node kit/render.mjs --name=<video> --v=v1 --stills=0.5,2.5,4.5 [--n=8] [--out=stills]
//   add --wm to either: writes the WATERMARK name of the root .env on every frame (asked for every video)
//   node kit/render.mjs --name=<video> --v=v1 --video [--from=0 --to=6] [--fps=30] [--n=32] [--lj=0] [--crf=16] [--audio=sound/mix_v1.wav] [--out=out/v1.mp4]
//
// --n = sub-frames per frame (motion blur + lens blur + anti-aliasing): 8 = stills to check, 32 = final.
// --lj=0 = fixed lights (no soft-shadow jitter, shadow maps drawn once per frame): ~10 % faster, looks the same on this stage.
// Chrome: CHROME_PATH (environment or root .env), else an installed Chrome, else the one puppeteer downloaded.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer';

const args = Object.fromEntries(process.argv.slice(2).map((a) => { const [k, v] = a.replace(/^--/, '').split('='); return [k, v ?? true]; }));
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');   // scripted/: serves kit/ and videos/
const envFile = path.join(ROOT, '..', '.env');   // personal settings of the project root; a variable already set in the shell wins
if (fs.existsSync(envFile)) for (const l of fs.readFileSync(envFile, 'utf8').split(/\r?\n/)) { const m = l.match(/^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$/); if (m && m[2] && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^(["'])(.*)\1$/, '$2'); }
const CHROME = process.env.CHROME_PATH || [`${process.env.PROGRAMFILES}/Google/Chrome/Application/chrome.exe`, `${process.env['PROGRAMFILES(X86)']}/Google/Chrome/Application/chrome.exe`,
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find((p) => fs.existsSync(p));
const WM = args.wm ? (typeof args.wm === 'string' ? args.wm : process.env.WATERMARK || '') : '';
if (args.wm && !WM) { console.log('--wm: WATERMARK is not set in the root .env'); process.exit(1); }
if (!args.name) { console.log('missing --name=<video folder in videos/>'); process.exit(1); }
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.css': 'text/css', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.glb': 'model/gltf-binary', '.hdr': 'application/octet-stream' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
// --video: the page sends each frame's raw pixels over a WebSocket (no PNG to encode and decode: ~2x faster, same pixels).
// `ws` comes with puppeteer; without it, or with --png, frames go as PNG like the stills.
let frameDone = null, RAW = false;
if (args.video && !args.png) try { const { WebSocketServer } = await import('ws');
  new WebSocketServer({ server, perMessageDeflate: false, maxPayload: 64 << 20 }).on('connection', (s) => s.on('message', (d) => frameDone?.(d))); RAW = true; } catch { console.log('no ws module: frames go as PNG'); }
const port = server.address().port;

const angle = process.platform === 'darwin' ? ['--use-angle=metal'] : process.platform === 'win32' ? ['--use-angle=d3d11'] : [];
const browser = await puppeteer.launch({ headless: true, executablePath: CHROME || undefined,
  args: ['--hide-scrollbars', '--force-color-profile=srgb', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--run-all-compositor-stages-before-draw', ...angle] });
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
page.on('console', (m) => { if (['error', 'warning', 'warn'].includes(m.type())) console.log('[page]', m.type(), m.text()); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('response', (r) => { if (r.status() >= 400) console.log('[missing]', r.url()); });
await page.goto(`http://127.0.0.1:${port}/kit/index.html?render=1&name=${encodeURIComponent(args.name)}&v=${args.v || 'v1'}${args.lj ? `&lj=${args.lj}` : ''}${WM ? `&wm=${encodeURIComponent(WM)}` : ''}`, { waitUntil: 'load' });
await page.waitForFunction('window.__ready === true', { timeout: 120000 });

const gpu = await page.evaluate(() => { const gl = document.createElement('canvas').getContext('webgl2'); const x = gl && gl.getExtension('WEBGL_debug_renderer_info'); return x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : 'unknown'; });
console.log('GPU:', gpu, /swiftshader|llvmpipe|software/i.test(gpu) ? '<- software rendering: it works, but slowly. Use --n=4 for previews.' : '');

const total = await page.evaluate('window.total');
const N = +(args.n || 8);
const grab = async (t) => Buffer.from(await page.evaluate((tt, n) => { window.renderAt(tt, n); return document.getElementById('stage').toDataURL('image/png').split(',')[1]; }, t, N), 'base64');

if (RAW) await page.evaluate(() => new Promise((ok, no) => { const s = window.__ws = new WebSocket(`ws://${location.host}/`); s.onopen = ok; s.onerror = no; }));
const grabRaw = (t) => new Promise((resolve, reject) => { frameDone = resolve;
  page.evaluate((tt, n) => { window.renderAt(tt, n); const c = document.getElementById('stage'), gl = c.getContext('webgl2'), px = (window.__px ||= new Uint8Array(c.width * c.height * 4));
    gl.readPixels(0, 0, c.width, c.height, gl.RGBA, gl.UNSIGNED_BYTE, px); window.__ws.send(px); }, t, N).catch(reject); });

if (args.stills) {
  const out = args.out || 'stills'; fs.mkdirSync(out, { recursive: true });
  for (const s of String(args.stills).split(',')) { const t = parseFloat(s), t0 = Date.now(); const f = `${out}/t${t.toFixed(3).padStart(7, '0')}.png`; fs.writeFileSync(f, await grab(t)); console.log('still ->', f, `${((Date.now() - t0) / 1000).toFixed(1)} s`); }
} else if (args.video) {
  const fps = +(args.fps || 30), from = +(args.from || 0), to = +(args.to || total), n = Math.round((to - from) * fps);
  const outFile = args.out || 'out/final.mp4'; fs.mkdirSync(path.dirname(outFile) || '.', { recursive: true });
  const audio = args.audio ? ['-ss', String(from), '-i', String(args.audio)] : [];
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', ...(RAW ? ['-f', 'rawvideo', '-pixel_format', 'rgba', '-video_size', '1920x1080'] : ['-f', 'image2pipe', '-c:v', 'png']), '-framerate', String(fps), '-i', '-', ...audio, ...(RAW ? ['-vf', 'vflip'] : []),
    '-map', '0:v', ...(args.audio ? ['-map', '1:a', '-c:a', 'aac', '-b:a', '256k', '-shortest'] : []),
    '-c:v', 'libx264', '-preset', String(args.preset || 'slow'), '-crf', String(args.crf || 16), '-pix_fmt', 'yuv420p', ...(String(args.crf) === '0' ? [] : ['-profile:v', 'high']),
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', outFile], { stdio: ['pipe', 'inherit', 'inherit'] });
  let fed = false; ff.on('close', (c) => { if (!fed) { console.log('ffmpeg stopped early, code', c); process.exit(1); } }); ff.stdin.on('error', () => {});
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const buf = await (RAW ? grabRaw : grab)(from + i / fps);
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 30 === 0 && i) { const s = (Date.now() - t0) / 1000; console.log(`frame ${i}/${n}  ${s.toFixed(0)} s, about ${((n - i) * s / i).toFixed(0)} s left`); }
  }
  fed = true; ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  console.log('video ->', outFile, `${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
} else console.log('Nothing to do. Use --stills=1,2,3 or --video');
// Chrome can take 30-40 s to shut down after a long render: give it 8 s, then end it.
server.closeAllConnections?.(); server.close();
await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 8000))]);
try { browser.process()?.kill('SIGKILL'); } catch {}
process.exit(0);
