"""script.json -> timeline.json (scene times, caption words, loudness for lips) and audio.wav (voice, synthesized music and effects)."""
import json, os, subprocess, sys, wave, re
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
from scipy.linalg import solve_toeplitz
SR = 44100; S = json.load(open('script.json', encoding='utf-8')); rng = np.random.default_rng(4)
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
sys.path.insert(0, 'voice'); from key import key
# ---------- who speaks: a line may start with [tag]; the same narrator plays every part ----------
# pace = target syllables per second; pitch < 1 lower and bigger, > 1 higher and smaller; trem = bleating; whisper = no vocal cords
CAST = {'': dict(pace=5.7), 'yell': dict(pace=5.7, gain=1.12, ref='ref_hot'), 'sleepy': dict(pace=3.4, gap=.5, ref='ref_slow'), 'whisper': dict(pace=4.8, whisper=1),
        'chair': dict(pace=5.6, pitch=.82, gain=1.1, ref='ref_hot'), 'sheep': dict(pace=5.7, pitch=1.2, trem=8.5, gain=1.08, ref='ref_hot'), 'pear': dict(pace=5.2, pitch=1.32), 'low': dict(pace=5.3, pitch=.78), 'gramps': dict(pace=5.6, pitch=.86, gain=1.08, ref='ref_hot'), 'mom': dict(pace=5.6, pitch=1.14, gain=1.06, ref='ref_hot'), 'high': dict(pace=5.8, pitch=1.3)}
SAY = {'PearMind': 'Пирмайнд', 'PearStudio': 'Пир Студио'}      # written in captions -> read aloud
def parse(line):
    m = re.match(r'\[(\w+)\]\s*', line); tag = m[1] if m else ''
    if tag not in CAST: sys.exit(f'Unknown voice tag [{tag}], use one of: ' + ', '.join(k for k in CAST if k))
    return tag, line[m.end():] if m else line
def spoken(line):
    t = parse(line)[1].replace('*', '')
    for a, b in SAY.items(): t = t.replace(a, b)
    return t
# Voice: Qwen3-TTS takes in voice/takes, made once here and committed, so the workflow uses exactly the voice that was checked.
sample = lambda line: CAST[parse(line)[0]].get('ref', 'ref')
LINES = [(spoken(l), sample(l)) for s in S['scenes'] for l in s['lines']]
todo = [q for q in dict.fromkeys(LINES) if not os.path.exists(f'voice/takes/{key(*q)}.flac')]
if todo:
    if not os.path.exists('voice/venv/bin/python'): sys.exit('No voice takes for: ' + ' | '.join(t for t, _ in todo) + '\nRun: sh voice/setup.sh && python3 sound.py, then commit voice/takes')
    subprocess.run(['voice/venv/bin/python', 'voice/make.py'], input=json.dumps(todo).encode(), check=True)
keep = {key(*q) for q in LINES}
for f in os.listdir('voice/takes'):
    if f.split('.')[0] not in keep: os.remove('voice/takes/' + f)
# Swearing is spoken in full, captions hide the middle letters
BAD = re.compile(r'^(?:на|по|о|за|вы|у|от|до|пере|при|про|раз|рас|ни|с|съ|об|объ|въ|изъ|разъ|отъ|подъ|долбо)?(?:ху[йяеёиюл]|пизд|бля(?:д|т|$)|[её]б(?:а|о|у|и|л|н|т|ш|$)|сук(?:а|и|у)(?![а-яё]))', re.I)
def mask(w):
    m = re.match(r'(\W*)([\w-]+)(.*)', w, re.S)
    if not m or not BAD.match(m[2]): return w
    c = m[2]; return m[1] + (c[0] + '•' * (len(c) - 2) + c[-1] if len(c) > 2 else c) + m[3]
def pcm(f, af=None):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, *(['-af', af] if af else []), '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<i2') / 32768.
def whisperize(x, p=36, N=1024, H=256):
    """keep the shape of the mouth, replace the vocal cords with breath"""
    x = np.append(x[0], x[1:] - .93 * x[:-1]); w = np.hanning(N); y = np.zeros(len(x) + N); n = rng.standard_normal(len(x) + N)
    for i in range(0, len(x) - N, H):
        f = x[i:i + N] * w; r = np.correlate(f, f, 'full')[N - 1:N + p]; e = r[0]
        if e < 1e-5: continue
        r[0] *= 1.0005; a = solve_toeplitz(r[:p], r[1:p + 1]); g = np.sqrt(max(1e-12, r[0] - a @ r[1:p + 1]) / N * 2.7); y[i:i + N] += lfilter([g], np.append(1, -a), n[i:i + N]) * w * .5
    return filt(y[:len(x)], 250, 'high')
def say(line):
    """voice samples and word start times (seconds; None when Whisper heard another number of words)"""
    tag, _ = parse(line); c = CAST[tag]; text = spoken(line); f = f'voice/takes/{key(text, sample(line))}.flac'; q = json.load(open(f[:-5] + '.json', encoding='utf-8'))['words']; ws = [t for _, t in q] if len(q) == len(text.split()) else None
    x = pcm(f); on = np.where(np.abs(x) > .012)[0]; a, b = max(0, on[0] - 900), min(len(x), on[-1] + 3000); x = x[a:b].copy(); ws = ws and [max(0, t - a / SR) for t in ws]
    # long pauses inside a phrase are what makes a voice sleepy: shorten them
    env = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same')); q8 = env < .02 * max(.3, env.max() / .3); gap = int(c.get('gap', .13) * SR); keep_ = np.ones(len(x), bool); i = 0
    while i < len(x):
        if q8[i]:
            j = i
            while j < len(x) and q8[j]: j += 1
            if j - i > gap: keep_[i + gap // 2:j - (gap - gap // 2)] = False
            i = j
        else: i += 1
    new = np.cumsum(keep_) / SR; ws = ws and [float(new[min(len(new) - 1, int(t * SR))]) for t in ws]; edge = np.where(np.diff(keep_.astype(int)) == -1)[0]; x = x[keep_]; k = 200
    for e in edge: m = int(new[e] * SR); x[max(0, m - k):m] *= np.linspace(1, 0, k)[-len(x[max(0, m - k):m]):] if m else 1; x[m:m + k] *= np.linspace(0, 1, k)[:len(x[m:m + k])]
    pace = len(re.findall('[аеёиоуыэюя]', text.lower())) / (len(x) / SR); tempo = float(np.clip(c['pace'] / pace if pace < c['pace'] else min(1, (c['pace'] + .9) / pace), .85, 1.32)); pitch = c.get('pitch', 1)      # slow lines are pulled up, quick ones stay quick: an even pace is dull too
    if abs(tempo - 1) > .02 or pitch != 1:
        os.makedirs('build', exist_ok=True)
        with wave.open('build/line.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        x = pcm('build/line.wav', f'rubberband=tempo={tempo:.4f}:pitch={pitch}:formant={"shifted" if pitch != 1 else "preserved"}:pitchq=quality').copy(); ws = ws and [t / tempo for t in ws]
    if c.get('trem'): u = np.arange(len(x)) / SR; x *= 1 - .34 * (.5 + .5 * np.sin(2 * np.pi * c['trem'] * u)) * np.minimum(1, u / .2)
    if c.get('whisper'): y = whisperize(x); x = y / (np.abs(y).max() + 1e-9) * .8 + .06 * x
    x = filt(x, 75, 'high'); x += .35 * filt(x, 170, 'low', 1) + .22 * filt(x, 3500, 'high', 1)      # warmth and clarity
    x /= np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)) + 1e-9; x = np.tanh(x * .19 * 1.9) / 1.9 * 1.25 * c.get('gain', 1) * (.72 if c.get('whisper') else 1); k = 300; x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
    print(f'{tag or "narrator":9} pace {pace:.1f} -> {pace * tempo:.1f} syl/s, {len(x) / SR:.1f} s | {text}'); return x, ws
os.makedirs('build', exist_ok=True)
at = 0.; tl = []; voice = []; n = 0
for i, s in enumerate(S['scenes']):
    t = s.get('lead', .1); words = []
    for line in s['lines']:
        x, at_w = say(line); n += 1; d = len(x) / SR; voice.append((at + t, x))
        ws = []; on = False
        for w in parse(line)[1].split():
            a = on or w.startswith('*'); on = a and not re.search(r'\*\W*$', w[1:] if w.startswith('*') else w); ws.append([mask(w.replace('*', '')), a])
        cost = [len(w) + 1.5 + (3 if re.search(r'[.,?!:]$', w) else 0) for w, _ in ws]; cost[-1] -= 3; c = 0
        for j, ((w, a), k) in enumerate(zip(ws, cost)): words.append({'w': w, 'hot': a, 't': round(t + (min(at_w[j], d) if at_w and j else 0 if at_w else d * c / sum(cost)), 3), 'line': n}); c += k
        t += d + s.get('pause', .12)
    dur = round((t - s.get('pause', .12) + s['tail']) * 30) / 30; tl.append({'id': s['id'], 'start': round(at, 4), 'dur': dur, 'words': words}); at += dur
N = int(at * SR); T = N + SR * 4; vo = np.zeros(T); mu = np.zeros((2, T)); fx = np.zeros((2, T))
def put(b, t, x, g=1., pan=0.):
    i = int(t * SR); x = x[:max(0, T - i)]
    if b.ndim == 1: b[i:i + len(x)] += x * g
    else: b[0, i:i + len(x)] += x * g * np.cos((pan + 1) * np.pi / 4) * 1.41; b[1, i:i + len(x)] += x * g * np.sin((pan + 1) * np.pi / 4) * 1.41
for t, x in voice: put(vo, t, x)
# lips: loudness of the voice in every frame, 0..1
h = SR // 30; A = np.array([np.sqrt(np.mean(vo[max(0, i * h - h // 2):i * h + h] ** 2)) for i in range(int(at * 30) + 2)]); A = np.clip(A / (np.percentile(A[A > .01], 92) + 1e-9), 0, 1) ** .8
for q in tl: k = round(q['start'] * 30); q['amp'] = [round(float(v), 2) for v in A[k:k + round(q['dur'] * 30) + 1]]
json.dump({'number': S['number'], 'title': S['title'], 'total': at, 'scenes': tl}, open('timeline.json', 'w'), ensure_ascii=False, indent=1)
# ---------- music ----------
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def piano(m, d=2.6, v=1.):
    u = np.arange(int(SR * d)) / SR; f = hz(m); x = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * u + k) * np.exp(-u * (1.1 + .75 * k) * (f / 260) ** .35) / k ** 1.7 for k in range(1, 8)); return x * np.minimum(1, u / .006) * np.minimum(1, (d - u) / .2) * v
def pad(ms, d):
    u = np.arange(int(SR * (d + 1.2))) / SR; x = np.zeros(len(u))
    for m in ms:
        for c in (-.07, .0, .06): f = hz(m + c); x += sum(np.sin(2 * np.pi * f * k * u + c * 50 + m) / k ** 1.9 for k in range(1, 7))
    return x * np.minimum(1, u / .9) * np.minimum(1, (d + 1.2 - u) / 1.2) * (1 + .12 * np.sin(2 * np.pi * .35 * u)) / len(ms) / 3
# mood: chords (midi), piano figure in beats, volumes. Key: D minor -> F major
MOOD = {'tense': ([[38, 50, 57, 62], [34, 50, 58, 62]], [0, 1.5, 2, 3.5], .6, .9), 'play': ([[38, 57, 62, 65], [43, 58, 62, 67], [36, 55, 60, 64]], [0, .5, 1, 1.5, 2, 2.5, 3, 3.5], .8, .5), 'sad': ([[34, 53, 58, 62], [41, 53, 57, 60], [38, 53, 57, 62]], [0, 2, 3], .75, .9),
        'wonder': ([[34, 53, 58, 65], [36, 55, 60, 64], [41, 57, 60, 65]], [0, 1, 2, 2.5, 3], .8, 1.), 'warm': ([[41, 57, 60, 65], [36, 55, 60, 67], [38, 57, 62, 65], [34, 58, 62, 65]], [0, .5, 1, 1.5, 2, 3], .95, 1.05), 'end': ([[34, 58, 62, 65], [41, 57, 60, 69]], [0, 1, 2], .9, 1.),
        'sleepy': ([[41, 57, 60, 65], [34, 58, 62, 65]], [0, 1, 2, 3], .8, .8)}
beat = 60 / 84; ci = 0
for s, q in zip(S['scenes'], tl):
    if s['music'] not in MOOD: continue
    ch, fig, pv, dv = MOOD[s['music']]; t = 0
    while t < q['dur'] - .3:
        c = ch[ci % len(ch)]; ci += 1; L = min(4 * beat, q['dur'] - t); L = q['dur'] - t if q['dur'] - t - L < 1.2 else L
        put(mu, q['start'] + t, pad(c, L), .16 * dv); u = np.arange(int(SR * L)) / SR; put(mu, q['start'] + t, np.sin(2 * np.pi * hz(c[0]) * u) * np.minimum(1, u / .1) * np.minimum(1, (L - u) / .15), .12)
        tones = c[1:] + [c[2] + 12, c[1] + 12, c[3] + 12]
        for j, b in enumerate(fig):
            if b * beat < L: put(mu, q['start'] + t + b * beat + rng.uniform(0, .012), piano(tones[(j * 2 + ci) % len(tones)] + (12 if s['music'] in ('wonder', 'warm', 'end', 'sleepy') and j % 2 else 0)), .15 * pv * rng.uniform(.75, 1), [-.35, .3, 0][j % 3])
        t += L
# rhythmic moods share one grid for the whole episode, so the beat never stumbles at a cut: groove (sly), chase (fast), bright (PearMind)
noise = lambda d: rng.standard_normal(int(SR * d))
env = lambda d, k: np.exp(-np.arange(int(SR * d)) / SR * k)
kick = lambda: np.sin(2 * np.pi * np.cumsum(46 + 95 * env(.24, 32)) / SR) * env(.24, 13)
snap = lambda: filt(noise(.12), [1100, 4200], 'band')[:int(SR * .12)] * env(.12, 34) * .8
hat = lambda k=60: filt(noise(.06), 7500, 'high') * env(.06, k) * .35
def pluck(m, d=.26, k=11): u = np.arange(int(SR * d)) / SR; f = hz(m); return sum(np.sin(2 * np.pi * f * j * u) / j ** 1.35 * np.exp(-u * k * (.6 + .4 * j)) for j in range(1, 8)) * np.minimum(1, u / .003) * np.minimum(1, (d - u) / .03)
def bell(m, d=.9): u = np.arange(int(SR * d)) / SR; f = hz(m); return (np.sin(2 * np.pi * f * u) * np.exp(-u * 6) + .45 * np.sin(2 * np.pi * f * 3.01 * u) * np.exp(-u * 13) + .2 * np.sin(2 * np.pi * f * 5.4 * u) * np.exp(-u * 20)) * np.minimum(1, (d - u) / .1)
BPM = S.get('bpm', 116); e8 = 30 / BPM; ROOT = [38, 38, 41, 36]; LICK = [0, None, 7, None, 10, 9, 7, None, 12, None, 10, 7, None, 5, 7, None]; RUN = [0, 0, 3, 0, 5, 0, 6, 7]
for k in range(int(at / e8) + 1):
    t = k * e8; s, q = next(((s, q) for s, q in zip(S['scenes'], tl) if q['start'] - .02 <= t < q['start'] + q['dur'] - .02), (None, None))
    if not s or s['music'] not in ('groove', 'chase', 'bright'): continue
    m, b, r0 = s['music'], k % 8, ROOT[(k // 8) % 4]
    if b in (0, 4) or (m == 'chase' and b in (3, 6)): put(mu, t, kick(), .5)
    if b in (2, 6): put(mu, t, snap(), .5, .1)
    put(mu, t, hat(45 if b % 2 else 80), .55 if b % 2 else .32, .25)
    if m == 'chase': put(mu, t + e8 / 2, hat(90), .25, -.25); put(mu, t, pluck(r0 + RUN[b]), .3); put(mu, t, pluck(r0 + 24 + (0 if b % 2 else 3), .12, 26), .12, .3 if b % 2 else -.3)
    if m == 'groove': n8 = LICK[k % 16]; put(mu, t, pluck(r0 + (0 if b in (0, 1, 4) else 12), .22), .34) if b in (0, 3, 4, 6) else None; put(mu, t, pluck(r0 + 24 + n8, .16, 20), .17, [-.3, .3][k % 2]) if n8 is not None else None
    if m == 'bright': put(mu, t, pluck([41, 41, 46, 48][(k // 8) % 4] + (12 if b % 2 else 0), .2), .28); put(mu, t, bell([77, 81, 84, 89, 84, 81, 84, 81][b], .5), .05, [-.35, .35][k % 2])
# ---------- effects ----------
def sfx(name, d):
    if name == 'whoosh': u = np.linspace(0, 1, int(SR * .7)); return filt(noise(.7), [300, 2600], 'band')[:len(u)] * np.sin(np.pi * u) ** 2 * .22
    if name == 'sweep': u = np.linspace(0, 1, int(SR * 1.6)); return filt(noise(1.6), [180, 1500], 'band')[:len(u)] * np.sin(np.pi * u ** .7) ** 2 * .25
    if name == 'hit': u = np.arange(int(SR * 1.4)) / SR; return np.sin(2 * np.pi * (38 * u + 28 * (1 - np.exp(-9 * u)) / 9 * 2)) * np.exp(-3.2 * u) * .5
    if name == 'chime': return sum(np.pad(piano(m, 2.2), (int(SR * .09 * i), 0))[:int(SR * 2.2)] for i, m in enumerate([86, 89, 93])) * .09
    if name == 'logo':      # PearMind's four notes, the same in every episode
        x = np.zeros(int(SR * 1.7))
        for a, m in ((0, 77), (.11, 84), (.22, 81), (.36, 89)): w = bell(m); i = int(SR * a); x[i:i + len(w)] += w[:len(x) - i]
        return x * .17
    if name == 'pops':      # many small windows closing, faster and faster
        x = np.zeros(int(SR * 1.6)); v = np.arange(int(SR * .045)) / SR
        for j in range(22): i = int(SR * 1.3 * (j / 22) ** .8); x[i:i + len(v)] += np.sin(2 * np.pi * (320 + 26 * j + 9000 * v) * v) * np.sin(np.pi * v / .045) * .13
        return x
    if name == 'boing': u = np.arange(int(SR * .55)) / SR; return np.sin(2 * np.pi * np.cumsum(170 + 190 * u + 60 * np.sin(2 * np.pi * 17 * u) * np.exp(-4 * u)) / SR) * np.exp(-6 * u) * .2
    if name == 'squeak': u = np.arange(int(SR * .32)) / SR; return filt(np.sign(np.sin(2 * np.pi * np.cumsum(620 + 500 * u + 90 * np.sin(2 * np.pi * 31 * u)) / SR)), [700, 4200], 'band') * np.sin(np.pi * u / .32) ** .7 * .055
    if name == 'baa':
        u = np.arange(int(SR * .95)) / SR; f = 300 * (1 + .05 * np.sin(2 * np.pi * 9 * u)) * (1 - .12 * u); src = sum(np.sin(2 * np.pi * np.cumsum(f) / SR * j) / j for j in range(1, 16)); y = filt(src, [650, 1250], 'band') * 1.1 + filt(src, [1900, 2800], 'band') * .7
        return y * (1 - .55 * (.5 + .5 * np.sin(2 * np.pi * 9 * u))) * np.minimum(1, u / .05) * np.minimum(1, (.95 - u) / .25) * .12
    if name == 'snore':
        x = np.zeros(int(SR * d)); u = np.arange(len(x)) / SR; g = np.clip(np.sin(2 * np.pi * .42 * u), 0, 1) ** 1.5; return filt(noise(d)[:len(x)], [120, 900], 'band') * g * (.55 + .45 * np.sign(np.sin(2 * np.pi * 27 * u))) * .16
    if name == 'wind': x = filt(noise(d), [250, 900], 'band'); u = np.arange(len(x)) / SR; return x * (.55 + .45 * np.sin(2 * np.pi * .31 * u)) * np.minimum(1, u / .5) * np.minimum(1, (d - u) / .5) * .10
    if name == 'steps':
        x = np.zeros(int(SR * d))
        for k in np.arange(.15, d - .15, 1 / 1.7): w = filt(noise(.12), [500, 2600], 'band') * np.exp(-np.arange(int(SR * .12)) / SR * 45); i = int(k * SR); w = w[:len(x) - i]; x[i:i + len(w)] += w * .16
        return x
    if name == 'splash':
        u = np.arange(int(SR * .9)) / SR; x = filt(noise(.9), [700, 5200], 'band')[:len(u)] * (np.exp(-u * 7) + .4 * np.exp(-((u - .25) / .08) ** 2)) * np.minimum(1, u / .012) * .16
        for k in (.18, .3, .46, .6): v = np.arange(int(SR * .06)) / SR; i = int(k * SR); x[i:i + len(v)] += np.sin(2 * np.pi * (500 * v + 5000 * v * v)) * np.sin(np.pi * v / .06) * .07
        return x
    if name == 'sneeze':    # a short breath in, then a wet burst
        x = np.zeros(int(SR * .75)); a = np.arange(int(SR * .22)) / SR; x[:len(a)] += filt(noise(.22), [500, 1600], 'band')[:len(a)] * (a / .22) ** 2 * .1; u = np.arange(int(SR * .45)) / SR; i = int(SR * .24); x[i:i + len(u)] += filt(noise(.45), [900, 6500], 'band')[:len(u)] * np.exp(-u * 11) * np.minimum(1, u / .004) * .42 + np.sin(2 * np.pi * np.cumsum(520 - 520 * u) / SR) * np.exp(-u * 14) * .09
        return x
    if name == 'knock':
        x = np.zeros(int(SR * 1.0))
        for k in (.02, .24, .46): v = np.arange(int(SR * .16)) / SR; i = int(k * SR); x[i:i + len(v)] += (np.sin(2 * np.pi * 150 * v) + .5 * np.sin(2 * np.pi * 410 * v)) * np.exp(-v * 38) * .42
        return x
    if name == 'gallop':
        x = np.zeros(int(SR * d))
        for k in np.arange(.02, d - .2, .36):
            for o, g in ((0, 1), (.11, .7)): v = np.arange(int(SR * .12)) / SR; i = int((k + o) * SR); w = np.sin(2 * np.pi * (95 * v - 180 * v * v)) * np.exp(-v * 40) * .22 * g; w = w[:max(0, len(x) - i)]; x[i:i + len(w)] += w
        return x
    if name == 'skid':
        u = np.arange(int(SR * .7)) / SR; return (filt(noise(.7), [900, 3800], 'band')[:len(u)] * .12 + np.sin(2 * np.pi * (900 * u - 320 * u * u)) * .03) * np.minimum(1, u / .02) * np.exp(-u * 4)
    if name == 'rain':
        x = filt(noise(d), [1200, 7000], 'band'); u = np.arange(len(x)) / SR; return x * np.minimum(1, u / .3) * np.minimum(1, (d - u) / .3) * .035
    if name == 'birds':
        x = np.zeros(int(SR * d))
        for k in np.arange(.3, d - .4, .75):
            for j in range(rng.integers(2, 5)): u = np.arange(int(SR * .07)) / SR; i = int((k + j * .1 + rng.uniform(0, .05)) * SR); w = np.sin(2 * np.pi * (rng.uniform(3000, 3900) * u + 9000 * u * u)) * np.sin(np.pi * u / .07) ** 2 * .035; w = w[:max(0, len(x) - i)]; x[i:i + len(w)] += w
        return x
    sys.exit('Unknown sound effect: ' + name)
for s, q in zip(S['scenes'], tl):
    for t, name in s.get('sfx', []): t = min(t, max(0, q['dur'] - .4)); x = sfx(name, q['dur'] - t); put(fx, q['start'] + t, x, 1, rng.uniform(-.3, .3))
u = np.arange(int(SR * 2.4)) / SR; ir = [filt(rng.standard_normal(len(u)) * np.exp(-u * 2.6), 5200, 'low') for _ in range(2)]; ir = [x / np.sqrt(np.sum(x ** 2)) for x in ir]
wet = lambda b, g: np.stack([b[c] + g * fftconvolve(b[c], ir[c])[:T] for c in (0, 1)])
lv = np.abs(vo); k = int(SR * .18); lv = np.convolve(lv, np.ones(k) / k, 'same'); duck = 1 - .5 * np.clip(lv / .05, 0, 1)
v2 = np.stack([vo + .04 * fftconvolve(vo, ir[c])[:T] for c in (0, 1)])
m = v2 + wet(mu, .3) * duck * .85 + wet(fx, .3) * .9; m = m[:, :N]; k = int(SR * .5); m[:, -k:] *= np.linspace(1, 0, k) ** .7; m[:, :200] *= np.linspace(0, 1, 200)
m = np.tanh(m / np.max(np.abs(m)) * 1.25); m *= .93 / np.max(np.abs(m))
with wave.open('build/mix.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m.T * 32767).astype('<i2').tobytes())
subprocess.run('ffmpeg -y -loglevel error -i build/mix.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 44100 audio.wav', shell=True, check=True)
print('seconds', round(at, 2)); [print(q['id'], q['start'], q['dur']) for q in tl]
