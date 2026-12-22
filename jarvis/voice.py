"""Голос: запись с микрофона (sounddevice) и озвучка (edge-tts / SAPI Windows)."""
import asyncio
import collections
import io
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
import wave

RATE = 16000
VOICES_RU = ["ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural"]
VOICES_IT = ["it-IT-DiegoNeural", "it-IT-IsabellaNeural", "it-IT-ElsaNeural"]
VOICES_EN = ["en-GB-RyanNeural", "en-GB-ThomasNeural", "en-GB-SoniaNeural",
             "en-US-GuyNeural", "en-US-AndrewNeural", "en-US-AriaNeural"]

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SAPI_SCRIPT = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$lang = $env:JARVIS_LANG
$v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "$lang*" } | Select-Object -First 1
if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }
$s.Rate = [int]$env:JARVIS_RATE
$s.Volume = [int]$env:JARVIS_VOL
$s.Speak($env:JARVIS_TEXT)
"""
HALLUCINATIONS = ("субтитры", "продолжение следует", "подписывайтесь", "dimatorzok",
                  "thanks for watching", "thank you for watching", "спасибо за просмотр")


_IT_WORDS = {"il", "lo", "gli", "che", "non", "per", "con", "sono", "come", "grazie", "signore", "prego", "ciao", "fatto",
             "aperto", "della", "delle", "dei", "nel", "nella", "questo", "questa", "più", "anche", "perché", "cosa", "sì"}


def looks_italian(text):
    low = text.lower()
    if re.search(r"[àèéìòù]", low):
        return True
    return sum(1 for w in re.findall(r"[a-zàèéìòù]+", low) if w in _IT_WORDS) >= 2


def is_cyrillic(text):
    cyr = len(re.findall(r"[А-Яа-яЁё]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return cyr >= lat


def clean_for_speech(text):
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`#>~|]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_chunks(text, limit=220, first_min=10, min_len=40):
    """Делит ответ на фразы: первая (если не слишком короткая) уходит в озвучку сразу,
    пока готовятся следующие."""
    sentences = []
    for p in re.split(r"(?<=[.!?…])\s+", text.strip()):
        while len(p) > limit:
            cut = max(p.rfind(", ", 0, limit), p.rfind(" ", 0, limit))
            if cut <= 0:
                cut = limit
            sentences.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
        if p:
            sentences.append(p)
    chunks, cur = [], ""
    for sent in sentences:
        cur = (cur + " " + sent).strip()
        if len(cur) >= (first_min if not chunks else min_len):
            chunks.append(cur)
            cur = ""
    if cur:
        if chunks:
            chunks[-1] += " " + cur
        else:
            chunks.append(cur)
    return chunks


def looks_like_noise(text):
    low = text.lower()
    return len(text) < 80 and any(h in low for h in HALLUCINATIONS)


BLOCK_S = 0.05


def to_wav(audio, normalize=True):
    """int16-массив -> WAV (bytes). Тихие записи усиливаются: распознавание речи точнее."""
    import numpy as np
    a = audio.astype("int16")
    if normalize and a.size:
        peak = int(np.abs(a).max())
        if 200 < peak < 12000:
            a = np.clip(a.astype("float32") * min(8.0, 12000.0 / peak), -32768, 32767).astype("int16")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(a.tobytes())
    return buf.getvalue()


def wav_seconds(wav):
    return max(0.0, (len(wav) - 44) / (RATE * 2.0))


def beep():
    """Короткий сигнал «услышал» — мгновенная обратная связь без сети."""
    try:
        import numpy as np
        import sounddevice as sd
        sr = 22050
        t = np.linspace(0, 0.07, int(sr * 0.07), False)
        env = np.minimum(1.0, np.minimum(t / 0.008, (0.07 - t) / 0.02))
        tone = np.concatenate([np.sin(2 * np.pi * 880 * t) * env, np.sin(2 * np.pi * 1320 * t) * env])
        sd.play((tone * 0.28 * 32767).astype("int16"), sr)
    except Exception:
        pass


class Segmenter:
    """Режет поток блоков с микрофона на фразы. Уровень шума комнаты — «тихая» часть последних 2 секунд,
    поэтому постоянный гул не принимается за речь; перед началом речи захватывается 0.6 с «до»,
    чтобы не терялось начало слова."""

    def __init__(self, min_thr=220.0, end_silence=0.7, max_seconds=15.0):
        self.min_thr, self.end_silence, self.max_seconds = float(min_thr), float(end_silence), max_seconds
        self.floor = 0.0
        self.recent = collections.deque(maxlen=40)
        self.preroll = collections.deque(maxlen=12)
        self.reset()

    def reset(self):
        self.frames, self.started = [], False
        self.silence, self.voiced, self.hot = 0.0, 0, 0
        self.preroll.clear()

    def feed(self, block):
        """-> ('voice', None) начало речи | ('utterance', audio) фраза готова | ('noise', None) короткий шум | (None, None)"""
        import numpy as np
        rms = float(np.sqrt(np.mean(block.astype(np.float32) ** 2)))
        LEVEL["mic"] = min(1.0, rms / 6000.0)              # нормированный уровень для анимации сферы
        self.recent.append(rms)
        self.floor = sorted(self.recent)[len(self.recent) // 10]
        thr = max(self.floor * 2.8, self.min_thr)
        if not self.started:
            self.preroll.append(block)
            if rms > thr:
                self.hot += 1
                if self.hot >= 2:
                    self.started, self.frames = True, list(self.preroll)
                    self.voiced, self.silence = self.hot, 0.0
                    return "voice", None
            else:
                self.hot = 0
            return None, None
        self.frames.append(block)
        if rms > thr * 0.6:
            self.voiced += 1
            self.silence = 0.0
        else:
            self.silence += BLOCK_S
        if self.silence >= self.end_silence or len(self.frames) * BLOCK_S > self.max_seconds:
            frames, voiced = self.frames, self.voiced
            self.reset()
            if voiced >= 5:
                return "utterance", np.concatenate(frames)
            return "noise", None
        return None, None


def record_utterance(stop_event=None, wait_timeout=None, max_seconds=15, min_thr=220.0, end_silence=0.7):
    """Одна фраза с микрофона (для кнопки «Говорить»). Возвращает WAV (bytes) или None."""
    import sounddevice as sd

    q = queue.Queue()
    seg = Segmenter(min_thr, end_silence, max_seconds)
    t0 = time.time()
    with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=int(RATE * BLOCK_S),
                        callback=lambda indata, frames, t, status: q.put(indata.copy())):
        while True:
            if stop_event is not None and stop_event.is_set():
                return None
            try:
                block = q.get(timeout=0.2)
            except queue.Empty:
                block = None
            if block is None:
                if wait_timeout and not seg.started and time.time() - t0 > wait_timeout:
                    return None
                continue
            ev, audio = seg.feed(block)
            if ev == "utterance":
                return to_wav(audio)
            if wait_timeout and not seg.started and time.time() - t0 > wait_timeout:
                return None


LEVEL = {"mic": 0.0}      # последний уровень микрофона (0..1), читает анимация


class MicListener:
    """Постоянное прослушивание: один открытый поток, адаптивный порог. Пока фраза распознаётся,
    микрофон продолжает слушать. Во время озвучки Jarvis микрофон «глушится»."""

    def __init__(self, get_cfg, is_muted, on_utterance, on_state=None, on_error=None):
        self.get_cfg, self.is_muted, self.on_utterance = get_cfg, is_muted, on_utterance
        self.on_state = on_state or (lambda s: None)
        self.on_error = on_error or (lambda e: None)
        self.stop_evt = threading.Event()
        self.work = queue.Queue()
        self.mute_until = 0.0

    def start(self):
        threading.Thread(target=self._capture, daemon=True).start()
        threading.Thread(target=self._worker, daemon=True).start()

    def stop(self):
        self.stop_evt.set()

    def mute(self, seconds):
        self.mute_until = max(self.mute_until, time.time() + seconds)

    def _worker(self):
        while not self.stop_evt.is_set():
            try:
                wav = self.work.get(timeout=0.3)
            except queue.Empty:
                continue
            while self.work.qsize() > 1:        # накопилась очередь — берём самую свежую фразу
                wav = self.work.get_nowait()
            try:
                self.on_utterance(wav)
            except Exception as e:
                self.on_error(e)

    def _capture(self):
        import sounddevice as sd
        q = queue.Queue(maxsize=400)

        def cb(indata, frames, t, status):
            try:
                q.put_nowait(indata.copy())
            except queue.Full:
                pass
        min_thr, end_sil = self.get_cfg()
        seg = Segmenter(min_thr, end_sil)
        try:
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=int(RATE * BLOCK_S), callback=cb):
                while not self.stop_evt.is_set():
                    try:
                        block = q.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if self.is_muted():
                        self.mute_until = max(self.mute_until, time.time() + 0.5)   # хвост после озвучки
                    if time.time() < self.mute_until:
                        seg.reset()
                        continue
                    seg.min_thr, seg.end_silence = self.get_cfg()
                    ev, audio = seg.feed(block)
                    if ev == "voice":
                        self.on_state("voice")
                    elif ev == "utterance":
                        self.on_state("processing")
                        self.work.put(to_wav(audio))
                    elif ev == "noise":
                        self.on_state("idle")
        except Exception as e:
            self.stop_evt.set()          # поток микрофона не открылся/оборвался
            self.on_error(e)



class Speaker:
    """Озвучка. Edge (онлайн) с быстрым переходом на офлайн-голос Windows, если сеть/сервис недоступны."""

    def __init__(self, cfg, notify=None):
        self.cfg = cfg
        self.notify = notify or (lambda m: None)
        self.q = queue.Queue()
        self.proc = None
        self.busy = False
        self.cancel = threading.Event()
        self.edge_ok = None      # None — ещё не знаем, True — работает, False — недоступен
        self._warned = False
        threading.Thread(target=self._loop, daemon=True).start()
        threading.Thread(target=self._probe_loop, daemon=True).start()

    def say(self, text):
        self.q.put(text)

    def is_busy(self):
        return self.busy or not self.q.empty()

    def stop(self):
        self.cancel.set()
        try:
            while True:
                self.q.get_nowait()
        except queue.Empty:
            pass
        p = self.proc
        if p and p.poll() is None:
            p.kill()

    def _loop(self):
        while True:
            text = self.q.get()
            self.busy = True
            self.cancel.clear()
            try:
                self._speak(text)
            except Exception as e:
                print("tts error:", e)
            finally:
                self.busy = False

    def _lang_ru(self):
        return self.cfg.data.get("ui_lang", "ru") == "ru"

    def _pick_lang(self, text):
        """Язык озвучки: кириллица -> ru; латиница -> it (ответы итальянские или текст похож на итальянский) | en."""
        if is_cyrillic(text):
            return "ru"
        c = self.cfg.data
        rl = c.get("reply_lang", "auto")
        if rl == "it":
            return "it"
        if rl == "auto":
            if looks_italian(text):
                return "it"
            english = re.search(r"\b(the|and|you|your|is|are|hello|hi|there|this|that|with|for|what|how|can|will|have|not|sure|opening|done)\b",
                                text.lower())
            if c.get("ui_lang") == "it" and not english:
                return "it"
        return "en"

    def _mark_edge_down(self, err):
        self.edge_ok = False
        print("edge-tts недоступен:", err)
        if not self._warned:
            self._warned = True
            self.notify({"ru": "Голос Edge недоступен (сеть/сервис) — говорю офлайн-голосом Windows. Проверю позже.",
                         "it": "Voce Edge non disponibile (rete/servizio): uso la voce offline di Windows. Riproverò più tardi."}
                        .get(self.cfg.data.get("ui_lang", "ru"),
                             "Edge voice unavailable (network/service) - using the offline Windows voice. Will retry later."))

    def _probe_loop(self):
        """Фоновая проверка Edge: быстро узнаём, работает ли он, чтобы не ждать таймаутов при ответе."""
        while True:
            if self.cfg.data["tts"].get("engine") == "edge" and self.edge_ok is not True:
                try:
                    import edge_tts
                    path = self._edge_file(edge_tts, "Проверка.", self.cfg.data["tts"]["voice_ru"], {}, timeout=6)
                    os.remove(path)
                    self.edge_ok = True
                except Exception as e:
                    self._mark_edge_down(e)
            time.sleep(120)

    def _speak(self, text):
        t = self.cfg.data["tts"]
        text = clean_for_speech(text)
        if not t.get("enabled", True) or not text:
            return
        lang = self._pick_lang(text)
        voice = {"ru": t["voice_ru"], "it": t.get("voice_it", "it-IT-DiegoNeural")}.get(lang, t["voice_en"])
        rest = text
        if t.get("engine", "edge") == "edge" and self.edge_ok is not False:
            rest = self._speak_edge(text, voice, t)
        if rest and not self.cancel.is_set():
            self._offline(rest, lang, t)

    def _play(self, path):
        """Играет mp3 встроенным в Windows MCI (дополнительные программы не нужны)."""
        import ctypes
        mci = ctypes.windll.winmm.mciSendStringW
        alias = "jarvis_tts"
        mci(f"close {alias}", None, 0, 0)
        err = mci(f'open "{path}" type mpegvideo alias {alias}', None, 0, 0)
        if err:
            raise RuntimeError(f"MCI: не удалось открыть звук (код {err})")
        try:
            # без «wait»: команда stop из другого потока до MCI не доходит, и «Замолчать» не прерывало фразу
            buf = ctypes.create_unicode_buffer(32)

            def ask(what):                       # числа, а не «playing»: слова MCI переводит на язык Windows
                return int(buf.value) if not mci(f"status {alias} {what}", buf, 32, 0) and buf.value.isdigit() else None
            mci(f"set {alias} time format milliseconds", None, 0, 0)
            length = ask("length") or 0
            err = mci(f"play {alias}", None, 0, 0)
            if err or not length:
                raise RuntimeError(f"MCI: звук не воспроизводится (код {err})")
            limit = time.time() + length / 1000 + 2.0        # запас на случай, если позиция «застрянет»
            while not self.cancel.is_set() and time.time() < limit:
                pos = ask("position")
                if pos is None or pos >= length:
                    break
                time.sleep(0.03)
        finally:
            mci(f"close {alias}", None, 0, 0)

    def _edge_file(self, edge_tts, text, voice, t, timeout=8):
        kw = {}
        if int(t.get("rate", 0)):
            kw["rate"] = f"{int(t['rate']):+d}%"
        if int(t.get("pitch", 0)):
            kw["pitch"] = f"{int(t['pitch']):+d}Hz"
        if int(t.get("volume", 100)) != 100:
            kw["volume"] = f"{int(t['volume']) - 100:+d}%"
        attempts = [kw, {}] if kw else [{}]
        fd, path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        last = None
        for params in attempts:
            try:
                asyncio.run(asyncio.wait_for(edge_tts.Communicate(text, voice, **params).save(path), timeout))
                if os.path.getsize(path) > 0:
                    return path
                last = RuntimeError("пустой звук")
            except asyncio.TimeoutError:
                last = TimeoutError("edge-tts: таймаут")
                break          # при таймауте повторять бессмысленно
            except Exception as e:
                last = e
                if "No audio" not in str(e):
                    break      # повтор без настроек имеет смысл только для «No audio»
        try:
            os.remove(path)
        except OSError:
            pass
        raise last

    def _speak_edge(self, text, voice, t):
        """Говорит фразами (первая начинается сразу). Возвращает нераспетую часть при сбое, иначе None."""
        try:
            import edge_tts
        except ImportError as e:
            self._mark_edge_down(e)
            return text
        chunks = split_chunks(text)
        files = queue.Queue()

        def produce():
            for i, ch in enumerate(chunks):
                if self.cancel.is_set():
                    break
                try:
                    files.put(("ok", i, self._edge_file(edge_tts, ch, voice, t)))
                except Exception as e:
                    files.put(("err", i, e))
                    return
            files.put(("end", len(chunks), None))

        threading.Thread(target=produce, daemon=True).start()
        while True:
            kind, i, val = files.get()
            if kind == "end":
                self.edge_ok = True
                return None
            if kind == "err":
                if self.cancel.is_set():
                    return None
                self._mark_edge_down(val)
                return " ".join(chunks[i:])
            try:
                if not self.cancel.is_set():
                    self._play(val)
            finally:
                try:
                    os.remove(val)
                except OSError:
                    pass

    def _offline(self, text, cyr, t):      # cyr: код языка "ru" | "it" | "en"
        """Офлайн-голос Windows (SAPI) через PowerShell; для русского нужен русский голос в Windows."""
        env = dict(os.environ, JARVIS_TEXT=text, JARVIS_LANG=cyr,
                   JARVIS_RATE=str(max(-10, min(10, int(t["rate"] / 5)))),
                   JARVIS_VOL=str(max(0, min(100, int(t["volume"])))))
        self.proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", SAPI_SCRIPT],
            env=env, creationflags=NO_WINDOW)
        self.proc.wait()
