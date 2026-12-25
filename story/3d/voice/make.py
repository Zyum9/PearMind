"""stdin: JSON-список фраз. Для каждой пишет takes/<ключ>.flac и .json (что услышал Whisper, время слов).
Каждую фразу читает до 4 раз и оставляет самый разборчивый дубль."""
import json, os, re, sys, time, difflib
import numpy as np, torch, soundfile as sf, librosa
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel
from key import key
H = os.path.dirname(os.path.abspath(__file__)); todo = json.load(sys.stdin)
norm = lambda s: re.sub(r'[^а-яa-z0-9]', '', s.lower().replace('ё', 'е'))
asr = WhisperModel('small', device='cpu', compute_type='int8')
tts = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16)
ref = tts.create_voice_clone_prompt(ref_audio=f'{H}/ref.wav', ref_text=open(f'{H}/ref.txt', encoding='utf-8').read())
for text in todo:
    best = None; t0 = time.time()
    for take in range(4):
        torch.manual_seed(7 + take)
        w, sr = tts.generate_voice_clone(text=text, language='Russian', voice_clone_prompt=ref, max_new_tokens=400)
        x = np.asarray(w[0], dtype=np.float32); d = len(x) / sr
        seg = list(asr.transcribe(librosa.resample(x, orig_sr=sr, target_sr=16000), language='ru', word_timestamps=True)[0])
        heard = ' '.join(s.text.strip() for s in seg); score = difflib.SequenceMatcher(None, norm(text), norm(heard)).ratio()
        if d > 2.5 + len(text) * .13: score -= .3      # затянул или замолчал
        if best is None or score > best[0]: best = (score, x, sr, heard, [[v.word.strip(), round(float(v.start), 3)] for s in seg for v in s.words])
        if score >= .93: break
    score, x, sr, heard, words = best; f = f'{H}/takes/{key(text)}'
    sf.write(f + '.flac', x, sr); json.dump({'text': text, 'heard': heard, 'score': round(score, 3), 'words': words}, open(f + '.json', 'w'), ensure_ascii=False)
    print(f'{score:.2f} дублей {take + 1}, {len(x) / sr:.1f} с, {time.time() - t0:.0f} с работы | {text} | {heard}', flush=True)
