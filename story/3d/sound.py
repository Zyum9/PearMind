"""script.json -> timeline.json (scene times, caption words) and audio.wav (voice, synthesized music and effects)."""
import json, os, subprocess, sys, wave, re
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; S = json.load(open('script.json', encoding='utf-8')); rng = np.random.default_rng(4)
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
sys.path.insert(0, 'voice'); from key import key
# Voice: Qwen3-TTS takes in voice/takes, made once here and committed, so the workflow uses exactly the voice that was checked.
clean = lambda l: l.replace('*', '')
LINES = [clean(l) for s in S['scenes'] for l in s['lines']]; PIPER = os.environ.get('VOICE') == 'piper'
if not PIPER:
    todo = [l for l in dict.fromkeys(LINES) if not os.path.exists(f'voice/takes/{key(l)}.flac')]
    if todo:
        if not os.path.exists('voice/venv/bin/python'): sys.exit('No voice takes for: ' + ' | '.join(todo) + '\nRun: sh voice/setup.sh && python3 sound.py, then commit voice/takes')
        subprocess.run(['voice/venv/bin/python', 'voice/make.py'], input=json.dumps(todo).encode(), check=True)
    keep = {key(l) for l in LINES}
    for f in os.listdir('voice/takes'):
        if f.split('.')[0] not in keep: os.remove('voice/takes/' + f)
# Swearing is spoken in full, captions hide the middle letters
BAD = re.compile(r'^(?:на|по|о|за|вы|у|от|до|пере|при|про|раз|рас|ни|съ|объ|въ|изъ|разъ|отъ|подъ|долбо)?(?:ху[йяеёию]|пизд|бля(?:д|т|$)|[её]б(?:а|о|у|и|л|н|т|ш|$))', re.I)
def mask(w):
    m = re.match(r'(\W*)([\w-]+)(.*)', w, re.S)
    if not m or not BAD.match(m[2]): return w
    c = m[2]; return m[1] + (c[0] + '•' * (len(c) - 2) + c[-1] if len(c) > 2 else c) + m[3]
def say(text, n):
    """voice samples, and word start times (seconds) when Whisper heard the same number of words"""
    f = f'build/v{n}.wav' if PIPER else f'voice/takes/{key(text)}.flac'; ws = None
    if PIPER: subprocess.run([sys.executable, '-m', 'piper', '-m', S['voice'], '--length-scale', str(S.get('speed', 1)), '-f', f], input=text.encode(), check=True, stderr=subprocess.DEVNULL)
    else:
        q = json.load(open(f[:-5] + '.json', encoding='utf-8'))['words']
        if len(q) == len(text.split()): ws = [t for _, t in q]
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ar', str(SR), '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<i2') / 32768.; on = np.where(np.abs(x) > .012)[0]; cut = max(0, on[0] - 900); x = x[cut:on[-1] + 3000].copy()
    x = filt(x, 75, 'high'); x += .35 * filt(x, 170, 'low', 1) + .22 * filt(x, 3500, 'high', 1)      # warmth and clarity
    x /= np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)) + 1e-9; x = np.tanh(x * .19 * 1.9) / 1.9 * 1.25; k = 300; x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); return x, ws and [max(0, t - cut / SR) for t in ws]
os.makedirs('build', exist_ok=True)
at = 0.; tl = []; voice = []; n = 0
for i, s in enumerate(S['scenes']):
    t = s.get('lead', .12 if i == 0 else .28); words = []
    for line in s['lines']:
        x, at_w = say(clean(line), n); n += 1; d = len(x) / SR; voice.append((at + t, x))
        ws = []; on = False
        for w in line.split():
            a = on or w.startswith('*'); on = a and not re.search(r'\*\W*$', w[1:] if w.startswith('*') else w); ws.append([mask(clean(w)), a])
        cost = [len(w) + 1.5 + (3 if re.search(r'[.,?!:]$', w) else 0) for w, _ in ws]; cost[-1] -= 3; c = 0
        for j, ((w, a), k) in enumerate(zip(ws, cost)): words.append({'w': w, 'hot': a, 't': round(t + (min(at_w[j], d) if at_w and j else 0 if at_w else d * c / sum(cost)), 3), 'line': n}); c += k
        t += d + .22
    dur = round((t - .22 + s['tail']) * 30) / 30; tl.append({'id': s['id'], 'start': round(at, 4), 'dur': dur, 'words': words}); at += dur
json.dump({'number': S['number'], 'title': S['title'], 'total': at, 'scenes': tl}, open('timeline.json', 'w'), ensure_ascii=False, indent=1)
N = int(at * SR); T = N + SR * 4; vo = np.zeros(T); mu = np.zeros((2, T)); fx = np.zeros((2, T))
def put(b, t, x, g=1., pan=0.):
    i = int(t * SR); x = x[:max(0, T - i)]
    if b.ndim == 1: b[i:i + len(x)] += x * g
    else: b[0, i:i + len(x)] += x * g * np.cos((pan + 1) * np.pi / 4) * 1.41; b[1, i:i + len(x)] += x * g * np.sin((pan + 1) * np.pi / 4) * 1.41
for t, x in voice: put(vo, t, x)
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
        'wonder': ([[34, 53, 58, 65], [36, 55, 60, 64], [41, 57, 60, 65]], [0, 1, 2, 2.5, 3], .8, 1.), 'warm': ([[41, 57, 60, 65], [36, 55, 60, 67], [38, 57, 62, 65], [34, 58, 62, 65]], [0, .5, 1, 1.5, 2, 3], .95, 1.05), 'end': ([[34, 58, 62, 65], [41, 57, 60, 69]], [0, 1, 2], .9, 1.)}
beat = 60 / 84; ci = 0
for s, q in zip(S['scenes'], tl):
    ch, fig, pv, dv = MOOD[s['music']]; t = 0
    while t < q['dur'] - .3:
        c = ch[ci % len(ch)]; ci += 1; L = min(4 * beat, q['dur'] - t); L = q['dur'] - t if q['dur'] - t - L < 1.2 else L
        put(mu, q['start'] + t, pad(c, L), .16 * dv); u = np.arange(int(SR * L)) / SR; put(mu, q['start'] + t, np.sin(2 * np.pi * hz(c[0]) * u) * np.minimum(1, u / .1) * np.minimum(1, (L - u) / .15), .12)
        tones = c[1:] + [c[2] + 12, c[1] + 12, c[3] + 12]
        for j, b in enumerate(fig):
            if b * beat < L: put(mu, q['start'] + t + b * beat + rng.uniform(0, .012), piano(tones[(j * 2 + ci) % len(tones)] + (12 if s['music'] in ('wonder', 'warm', 'end') and j % 2 else 0)), .15 * pv * rng.uniform(.75, 1), [-.35, .3, 0][j % 3])
        t += L
noise = lambda d: rng.standard_normal(int(SR * d))
def sfx(name, d):
    if name == 'whoosh': u = np.linspace(0, 1, int(SR * .7)); return filt(noise(.7), [300, 2600], 'band')[:len(u)] * np.sin(np.pi * u) ** 2 * .22
    if name == 'sweep': u = np.linspace(0, 1, int(SR * 1.6)); return filt(noise(1.6), [180, 1500], 'band')[:len(u)] * np.sin(np.pi * u ** .7) ** 2 * .25
    if name == 'hit': u = np.arange(int(SR * 1.4)) / SR; return np.sin(2 * np.pi * (38 * u + 28 * (1 - np.exp(-9 * u)) / 9 * 2)) * np.exp(-3.2 * u) * .5
    if name == 'chime': return sum(np.pad(piano(m, 2.2), (int(SR * .09 * i), 0))[:int(SR * 2.2)] for i, m in enumerate([86, 89, 93])) * .09
    if name == 'wind': x = filt(noise(d), [250, 900], 'band'); u = np.arange(len(x)) / SR; return x * (.55 + .45 * np.sin(2 * np.pi * .31 * u)) * np.minimum(1, u / .5) * np.minimum(1, (d - u) / .5) * .10
    if name == 'steps':
        x = np.zeros(int(SR * d))
        for k in np.arange(.15, d - .15, 1 / 1.7): w = filt(noise(.12), [500, 2600], 'band') * np.exp(-np.arange(int(SR * .12)) / SR * 45); i = int(k * SR); w = w[:len(x) - i]; x[i:i + len(w)] += w * .16
        return x
    if name == 'splash':
        u = np.arange(int(SR * .9)) / SR; x = filt(noise(.9), [700, 5200], 'band')[:len(u)] * (np.exp(-u * 7) + .4 * np.exp(-((u - .25) / .08) ** 2)) * np.minimum(1, u / .012) * .16
        for k in (.18, .3, .46, .6): v = np.arange(int(SR * .06)) / SR; i = int(k * SR); x[i:i + len(v)] += np.sin(2 * np.pi * (500 * v + 5000 * v * v)) * np.sin(np.pi * v / .06) * .07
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
for s, q in zip(S['scenes'], tl):
    for t, name in s.get('sfx', []): x = sfx(name, q['dur'] - t); put(fx, q['start'] + t, x, 1, rng.uniform(-.3, .3))
u = np.arange(int(SR * 2.4)) / SR; ir = [filt(rng.standard_normal(len(u)) * np.exp(-u * 2.6), 5200, 'low') for _ in range(2)]; ir = [x / np.sqrt(np.sum(x ** 2)) for x in ir]
wet = lambda b, g: np.stack([b[c] + g * fftconvolve(b[c], ir[c])[:T] for c in (0, 1)])
env = np.abs(vo); k = int(SR * .18); env = np.convolve(env, np.ones(k) / k, 'same'); duck = 1 - .5 * np.clip(env / .05, 0, 1)
v2 = np.stack([vo + .05 * fftconvolve(vo, ir[c])[:T] for c in (0, 1)])
m = v2 + wet(mu, .55) * duck * .85 + wet(fx, .35) * .9; m = m[:, :N]; k = int(SR * .9); m[:, -k:] *= np.linspace(1, 0, k) ** .7; m[:, :200] *= np.linspace(0, 1, 200)
m = np.tanh(m / np.max(np.abs(m)) * 1.25); m *= .93 / np.max(np.abs(m))
with wave.open('build/mix.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m.T * 32767).astype('<i2').tobytes())
subprocess.run('ffmpeg -y -loglevel error -i build/mix.wav -af loudnorm=I=-14:TP=-1.2:LRA=9 -ar 44100 audio.wav', shell=True, check=True)
print('seconds', round(at, 2)); [print(q['id'], q['start'], q['dur']) for q in tl]
