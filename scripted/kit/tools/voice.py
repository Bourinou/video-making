# The narration: one ElevenLabs take per SECTION (whole paragraphs, so the intonation never resets mid-thought),
# with character timestamps -> word timings -> chunk timings, laid on one timeline.
# Run from the video's folder:  python ../../kit/tools/voice.py v1 [--dry] [--edge]
#   reads  script_<v>.json   [{sec, chunks: [{id, say, show?}]}]  (a chunk = one or more WHOLE sentences: it is one subtitle)
#          voice.json        {lang, voice_id, model, settings, edge_voice, edge_rate, pronounce}
#   writes sound/takes_<v>[_edge]/<sec>.mp3 + .json (cached by text: an unchanged section is never re-billed),
#          sound/voice_<v>.wav, timeline_<v>.json, timeline_<v>.js
# --dry: count the characters that would be billed. --edge: free provisional voice (edge-tts) to build the visuals first;
#        the real takes later replace it with the same timeline format, and every cue re-syncs by itself.
# The API key comes from the ELEVENLABS_API_KEY environment variable or the .env at the project root (ELEVENLABS_API_KEY=...); it is never printed.
# pronounce: {"y": "i grec"} replaces a whole word in what is SAID (never in what is shown); timings map back to the
# original word, so cues still use the written word: W('c3', 'y').
import base64, hashlib, json, os, re, subprocess, sys, time, urllib.request, urllib.error

V = sys.argv[1]; DRY = '--dry' in sys.argv; EDGE = '--edge' in sys.argv
CFG = json.load(open('voice.json', encoding='utf-8'))
SETTINGS = CFG.get('settings', {'stability': 0.55, 'similarity_boost': 0.8, 'style': 0.0, 'use_speaker_boost': True, 'speed': 1.0})
LEAD, SECGAP, TAIL = 1.2, 3.0, 2.5   # silence before the first section, between sections (chapter cards), after the last
script = json.load(open(f'script_{V}.json', encoding='utf-8'))
TK = f'sound/takes_{V}' + ('_edge' if EDGE else ''); os.makedirs(TK, exist_ok=True)
PRON = {k.lower(): v for k, v in CFG.get('pronounce', {}).items()}

for s in script:
    for c in s['chunks']:
        if not re.search(r'[.!?…:]["»)]?\s*$', c['say']): sys.exit(f"chunk {c['id']} does not end a sentence: cut chunks only at sentence ends")

def key():
    if os.environ.get('ELEVENLABS_API_KEY'): return os.environ['ELEVENLABS_API_KEY'].strip()
    env = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '.env')      # the project root
    if os.path.exists(env):
        for line in open(env, encoding='utf-8'):
            if line.startswith('ELEVENLABS_API_KEY='): return line.split('=', 1)[1].strip()
    return ''

TOK = re.compile(r'\S+')
def is_word(w): return any(x.isalnum() for x in w)
def core(w): return re.sub(r"^[^\w']+|[^\w']+$", '', w).lower()
def spoken(text):   # -> (text to say, for each written word: how many spoken words it became)
    out, n = [], []
    for w in TOK.findall(text):
        rep = PRON.get(core(w))
        if rep:
            pre, post = re.match(r"^[^\w']*", w).group(0), re.search(r"[^\w']*$", w).group(0); w2 = pre + rep + post
        else: w2 = w
        out.append(w2)
        if is_word(w): n.append(sum(1 for x in TOK.findall(w2) if is_word(x)))
    return ' '.join(out), n

def tts(text, prev, nxt):
    body = json.dumps({'text': text, 'model_id': CFG.get('model', 'eleven_multilingual_v2'), 'voice_settings': SETTINGS,
                       'previous_text': prev, 'next_text': nxt, **({'language_code': CFG['lang']} if CFG.get('lang') and 'turbo' in CFG.get('model', '') else {})}).encode()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{CFG['voice_id']}/with-timestamps?output_format=mp3_44100_192"
    for attempt in range(4):
        req = urllib.request.Request(url, body, {'xi-api-key': key(), 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors='replace')[:300]
            if e.code == 429 and attempt < 3: time.sleep(5 * (attempt + 1)); continue   # rate limit: nothing was billed
            sys.exit(f'HTTP {e.code}: {msg}')
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:   # network hiccup: wait and retry
            if attempt < 3: print('  network error, retrying:', e); time.sleep(10 * (attempt + 1)); continue
            raise

def words_of(al):
    ch, st, en = al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']
    out, cur = [], None
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if cur: out.append(cur); cur = None
        elif cur: cur[0] += c; cur[2] = b
        else: cur = [c, a, b]
    if cur: out.append(cur)
    return [w for w in out if is_word(w[0])]

def dur(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).decode().strip())

secs = []
for s in script:
    text = ' '.join(c['say'].strip() for c in s['chunks']); say, counts = spoken(text)
    h = hashlib.sha1((say + json.dumps(SETTINGS, sort_keys=True) + CFG['voice_id' if not EDGE else 'edge_voice']).encode()).hexdigest()[:10]
    secs.append({'sec': s['sec'], 'chunks': s['chunks'], 'say': say, 'counts': counts, 'base': f"{TK}/{s['sec']}_{h}"})

todo = [x for x in secs if not os.path.exists(x['base'] + '.json')]
for x in secs:
    if len(x['say']) > 9000: sys.exit(f"section {x['sec']} is {len(x['say'])} characters: split it (one take is at most ~9000)")
if DRY: print(len(todo), 'section takes to generate,', sum(len(x['say']) for x in todo), 'characters'); sys.exit()
if EDGE:
    import asyncio, edge_tts
    async def etake(x):
        words = []; com = edge_tts.Communicate(x['say'], CFG.get('edge_voice', 'en-US-AndrewNeural'), rate=CFG.get('edge_rate', '+0%'), boundary='WordBoundary')
        with open(x['base'] + '.mp3', 'wb') as f:
            async for ch in com.stream():
                if ch['type'] == 'audio': f.write(ch['data'])
                elif ch['type'] == 'WordBoundary': words.append([ch['text'], ch['offset'] / 1e7, (ch['offset'] + ch['duration']) / 1e7])
        json.dump({'say': x['say'], 'words': words}, open(x['base'] + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
    for x in todo: asyncio.run(etake(x)); print('take', x['sec'], flush=True)
else:
    if todo and not key(): sys.exit('ELEVENLABS_API_KEY is not set (environment or the root .env)')
    for i, x in enumerate(secs):
        if x not in todo: continue
        r = tts(x['say'], secs[i - 1]['say'][-400:] if i else '', secs[i + 1]['say'][:400] if i + 1 < len(secs) else '')
        open(x['base'] + '.mp3', 'wb').write(base64.b64decode(r['audio_base64']))
        json.dump({'say': x['say'], 'words': words_of(r['alignment'])}, open(x['base'] + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
        print('take', x['sec'], flush=True)

t = LEAD; tl = {'voice': CFG.get('edge_voice') if EDGE else CFG['voice_id'], 'lang': CFG.get('lang', 'en'), 'sections': [], 'chunks': []}; parts = []
for si, x in enumerate(secs):
    if si: t += SECGAP
    tl['sections'].append({'sec': x['sec'], 'at': round(t, 3)})
    words = json.load(open(x['base'] + '.json', encoding='utf-8'))['words']
    written = [w for c in x['chunks'] for w in TOK.findall(c['say']) if is_word(w)]
    merged, k = [], 0   # spoken words -> the written words they came from
    if len(words) == sum(x['counts']):
        for w, n in zip(written, x['counts']): merged.append([w, words[k][1], words[k + n - 1][2]]); k += n
    else:   # the engine split words its own way (edge-tts with numbers, symbols): align by text, interpolate the rest
        print(f"  {x['sec']}: {len(words)} timed words for {sum(x['counts'])} written ones, aligned by text")
        import difflib, unicodedata
        nm = lambda w: ''.join(ch for ch in unicodedata.normalize('NFD', w.lower()) if ch.isalnum())
        sp = [w for c in x['chunks'] for w in TOK.findall(spoken(c['say'])[0]) if is_word(w)]   # written words, as said
        sm = difflib.SequenceMatcher(None, [nm(w) for w in sp], [nm(w[0]) for w in words], autojunk=False)
        tsp = [None] * len(sp)
        for a, b, n in sm.get_matching_blocks():
            for j in range(n): tsp[a + j] = (words[b + j][1], words[b + j][2])
        for i in range(len(sp)):   # unmatched: share the gap between the matched neighbours
            if tsp[i]: continue
            j = i
            while j < len(sp) and not tsp[j]: j += 1
            a0 = tsp[i - 1][1] if i else words[0][1]; a1 = tsp[j][0] if j < len(sp) else words[-1][2]
            for q in range(i, j): tsp[q] = (a0 + (a1 - a0) * (q - i) / (j - i), a0 + (a1 - a0) * (q - i + 0.9) / (j - i))
        for w, n in zip(written, x['counts']): merged.append([w, tsp[k][0], tsp[k + n - 1][1]]); k += n
    parts.append((x['base'] + '.mp3', t)); start, k = t, 0
    for c in x['chunks']:
        n = sum(1 for w in TOK.findall(c['say']) if is_word(w)); ws = merged[k:k + n]; k += n
        tl['chunks'].append({'id': c['id'], 'sec': x['sec'], 'show': c.get('show', c['say']), 'at': round(start + ws[0][1], 3), 'end': round(start + ws[-1][2], 3),
                             'words': [[w, round(start + a, 3), round(start + b, 3)] for w, a, b in ws]})
    t = start + (merged[-1][2] if merged else dur(x['base'] + '.mp3'))
tl['total'] = round(t + TAIL, 2)
ins, fl = [], []
for i, (p, at) in enumerate(parts):
    ins += ['-i', p]; fl.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=mono,adelay={int(at*1000)}:all=1[a{i}]')
fl.append(''.join(f'[a{i}]' for i in range(len(parts))) + f'amix=inputs={len(parts)}:normalize=0:dropout_transition=0,apad,atrim=0:{tl["total"]}[out]')
subprocess.run(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(fl), '-map', '[out]', '-ar', '48000', f'sound/voice_{V}.wav'], check=True)
json.dump(tl, open(f'timeline_{V}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(f'timeline_{V}.js', 'w', encoding='utf-8').write('export const TL = ' + json.dumps(tl, ensure_ascii=False) + ';\n')
print(V, 'total', tl['total'], 's')
for s in tl['sections']: print(' ', s['sec'], s['at'])
