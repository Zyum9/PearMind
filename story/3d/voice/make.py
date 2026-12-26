"""stdin: JSON-список пар [фраза, образец голоса]. Для каждой пишет takes/<ключ>.flac и .json (что услышал Whisper, время слов).
Каждую фразу читает TAKES раз за один проход и оставляет самый живой дубль из разборчивых: темп, размах интонации, перепады громкости."""
import json, os, re, sys, time, difflib
import numpy as np, torch, soundfile as sf, librosa
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel
from key import key
H = os.path.dirname(os.path.abspath(__file__)); todo = json.load(sys.stdin); TAKES = int(os.environ.get('TAKES', 3)); GROUP = 2
norm = lambda s: re.sub(r'(пир|пер|пёр|pear|peer|per) ?(майнд|mind)', 'пирмайнд', re.sub(r'[^а-яa-z0-9 ]', '', s.lower().replace('ё', 'е')).replace('блять', 'блядь')).replace(' ', '')
syl = lambda s: len(re.findall('[аеёиоуыэюя]', s.lower()))
def live(x, sr, text):
    x, _ = librosa.effects.trim(x, top_db=35); d = len(x) / sr; f0 = librosa.pyin(x, fmin=60, fmax=500, sr=sr, frame_length=2048, hop_length=480)[0]; f = f0[~np.isnan(f0)]
    if len(f) < 6: return 0, dict(pace=syl(text) / d, pitch=0, swing=0)
    st = 12 * np.log2(f / np.median(f)); e = 20 * np.log10(librosa.feature.rms(y=x, hop_length=480)[0] + 1e-5); top = np.percentile(e, 95); m = dict(pace=syl(text) / d, pitch=float(np.median(f)), swing=float(np.percentile(st, 95) - np.percentile(st, 5)))
    return min(m['pace'], 6.5) + min(m['swing'], 20) * .22 + float(e[e > top - 40].std()) * .15 - float((e < top - 30).mean()) * 4 - max(0, abs(m['pitch'] - 145) - 50) * .05, m
asr = WhisperModel('small', device='cpu', compute_type='int8')
tts = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16)
REF = {r: tts.create_voice_clone_prompt(ref_audio=f'{H}/{r}.wav', ref_text=open(f'{H}/{r}.txt', encoding='utf-8').read()) for r in {r for _, r in todo}}
todo.sort(key=lambda q: (q[1], len(q[0]))); os.makedirs(f'{H}/takes', exist_ok=True)          # фразы похожей длины считаются вместе
for g in range(0, len(todo), GROUP):
    part = [tuple(q) for q in todo[g:g + GROUP]]; best = {}; t0 = time.time()
    for turn in range(3):
        left = [t for t in part if best.get(t, (0, 0))[0] < .9]
        if not left: break
        torch.manual_seed(7 + turn * 10); batch = [q for q in left for _ in range(TAKES)]
        w, sr = tts.generate_voice_clone(text=[t for t, _ in batch], language=['Russian'] * len(batch), voice_clone_prompt=[p for _, r in batch for p in REF[r]], max_new_tokens=int(12.5 * (2.5 + max(len(t) for t, _ in left) * .13)), temperature=1.0, subtalker_temperature=1.0)
        for q, x in zip(batch, w):
            text = q[0]
            x = np.asarray(x, dtype=np.float32); seg = list(asr.transcribe(librosa.resample(x, orig_sr=sr, target_sr=16000), language='ru', word_timestamps=True, initial_prompt='Пирмайнд, блядь, сука, хули.')[0]); heard = ' '.join(s.text.strip() for s in seg); clear = difflib.SequenceMatcher(None, norm(text), norm(heard)).ratio()
            if len(x) / sr > 2.5 + len(text) * .13: clear -= .3      # затянул или замолчал
            sc, m = live(x, sr, text); rank = (min(clear, .93), sc) if clear < .93 else (.93, sc)
            if q not in best or rank > best[q][1]: best[q] = (clear, rank, x, heard, [[v.word.strip(), round(float(v.start), 3)] for s in seg for v in s.words], m)
    for q in part:
        text, r = q; clear, rank, x, heard, words, m = best[q]; f = f'{H}/takes/{key(text, r)}'; sf.write(f + '.flac', x, sr); json.dump({'text': text, 'heard': heard, 'score': round(clear, 3), 'live': {k: round(v, 2) for k, v in m.items()}, 'words': words}, open(f + '.json', 'w'), ensure_ascii=False)
        print(f"{clear:.2f} темп {m['pace']:.1f} размах {m['swing']:.0f} высота {m['pitch']:.0f}, {len(x) / sr:.1f} с | {text} | {heard}", flush=True)
    print(f'   {time.time() - t0:.0f} с на {len(part)}', flush=True)
