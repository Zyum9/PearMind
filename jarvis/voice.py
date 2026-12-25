"""Голос: запись с микрофона (sounddevice) и озвучка (edge-tts / SAPI Windows)."""
import asyncio
import collections
import inspect
import io
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
import unicodedata
import wave
from pathlib import Path

from . import langs

RATE = 16000
VOICES_RU, VOICES_IT, VOICES_EN = (list(langs.LANGUAGES[c]["voices"]) for c in ("ru", "it", "en"))
STR = {
    "edge_down": {"ru": "Голос Edge недоступен (сеть/сервис) — говорю офлайн-голосом Windows. Проверю позже.",
                  "en": "Edge voice unavailable (network/service) - using the offline Windows voice. Will retry later.",
                  "it": "Voce Edge non disponibile (rete/servizio): uso la voce offline di Windows. Riproverò più tardi."},
    "no_offline": {"ru": "В Windows нет офлайн-голоса для этого языка ({lang}), поэтому ответ виден только в чате. "
                         "Добавить голос: Параметры, Время и язык, Речь.",
                   "en": "Windows has no offline voice for this language ({lang}), so the reply is only in the chat. "
                         "To add one: Settings, Time & language, Speech.",
                   "it": "Windows non ha una voce offline per questa lingua ({lang}), quindi la risposta è solo nella chat. "
                         "Per aggiungerla: Impostazioni, Data/ora e lingua, Riconoscimento vocale."},
    "no_sound": {"ru": "микрофон перестал передавать звук, проверьте подключение",
                 "en": "the microphone stopped sending sound, check that it is connected",
                 "it": "il microfono non invia più audio, controlla che sia collegato"},
}
_cfg = None         # настройки последнего Speaker: язык сообщений для функций записи, у которых своих настроек нет


def tr(key, **kw):
    text = langs.pick("voice." + key, STR[key], (_cfg.data if _cfg else {}).get("ui_lang", "ru"))
    for k, v in kw.items():
        text = text.replace("{" + k + "}", str(v))
    return text


NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NO_VOICE = 3        # код выхода SAPI_SCRIPT: голоса этого языка в Windows нет
# сначала голос нужной страны, потом любой того же языка; кантонский (zh-HK) вместо китайского не годится
SAPI_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "$($env:JARVIS_LANG)*" -and $_.VoiceInfo.Culture.Name -ne 'zh-HK' } |
  Sort-Object { $_.VoiceInfo.Culture.Name -ne $env:JARVIS_LOCALE } | Select-Object -First 1
if (-not $v) { exit 3 }
$s.SelectVoice($v.VoiceInfo.Name)
$s.Rate = [int]$env:JARVIS_RATE
$s.Volume = [int]$env:JARVIS_VOL
$s.Speak($env:JARVIS_TEXT)
"""


def detect_language(text, prefer="en"):
    """Язык готового ответа; prefer — код или несколько по важности, если сам текст ничего не говорит."""
    return langs.detect(text, prefer)


def voice_for(lang, tts):
    """Голос Edge для языка: из настроек, а если поле пустое — голос языка по умолчанию."""
    return str(tts.get("voice_" + lang) or "").strip() or langs.LANGUAGES[lang]["voices"][0]


def clean_for_speech(text):
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`#>~|]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


_ENDS, _QUOTES = "。！？؟।", "」』”’）»"
# после обычной точки нужен пробел («3.5», «app.exe»), после 。！？؟। его не ставят; закрывающая кавычка остаётся с фразой
_SPLIT_RX = re.compile(rf"(?<=[.!?…])\s+|(?<=[{_ENDS}])(?![{_ENDS}{_QUOTES}])\s*|(?<=[{_ENDS}][{_QUOTES}])\s*")


def _join(a, b):
    return a + ("" if not a or a[-1] in "。！？」』）" else " ") + b


def _size(text):
    """Длина на слух: иероглиф звучит примерно как две буквы."""
    return sum(2 if ord(ch) >= 0x2E80 else 1 for ch in text)


def split_chunks(text, limit=220, first_min=10, min_len=40):
    """Делит ответ на фразы: первая (если не слишком короткая) уходит в озвучку сразу,
    пока готовятся следующие."""
    sentences = []
    for p in _SPLIT_RX.split(text.strip()):
        while len(p) > limit:
            cut = max(p.rfind(mark, 0, limit) for mark in (", ", " ", "，", "、"))
            if cut <= 0:
                cut = limit - 1
            sentences.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
        if p.strip():
            sentences.append(p.strip())
    chunks, cur = [], ""
    for sent in sentences:
        cur = _join(cur, sent)
        if _size(cur) >= (first_min if not chunks else min_len):
            chunks.append(cur)
            cur = ""
    if cur:
        if chunks:
            chunks[-1] = _join(chunks[-1], cur)
        else:
            chunks.append(cur)
    return chunks


def speakable(text):
    return any(ch.isalnum() for ch in text)


# что Whisper «слышит» в тишине (титры из его обучающих данных), без пробелов и знаков. Сравнивается вся фраза целиком,
# чтобы не терять просьбы вроде «включи субтитры»
_NOISE = (
    r"редакторсубтитров[а-я]{0,24}(?:корректор[а-я]{0,24})?", r"субтитры(?:сделал|создавал|делал|подогнал|создал|предоставил)\w{0,24}", r"dimatorzok",
    r"субтитры(?:создан[ыо]?)?сообществомamaraorg", r"продолжениеследует", r"спасибозапросмотр", r"благодарюзапросмотр",
    r"подписывайтесь(?:на(?:мой|наш)?канал)?", r"ставьтелайки(?:и?подписывайтесь(?:на(?:мой|наш)?канал)?)?",
    r"дякую(?:ю)?(?:вам)?заперегляд", r"дякуємозаперегляд", r"субтитри(?:створені|зроблені|створив|зробив)\w{0,32}", r"продовженняслідує",
    r"підписуйтесь(?:на(?:мій|наш)?канал)?",
    r"(?:thanks|thankyou)(?:somuch|verymuch)?forwatching(?:thisvideo|thevideo|myvideo)?", r"(?:please)?subscribetomychannel",
    r"(?:dontforgetto|please)(?:likeand)?subscribe", r"subtitlesbytheamaraorgcommunity", r"transcriptionbycastingwords",
    r"sottotitolicreatidallacomunitàamaraorg", r"sottotitolierevisioneacuradi\w{1,24}", r"grazieper(?:aver(?:e)?guardato|lavisione)(?:ilvideo|questovideo)?",
    r"iscrivetevialcanale", r"napisystworzoneprzezspołecznośćamaraorg", r"dziękuj[ęe](?:my)?zao(?:glądanie|bejrzenie)(?:filmu)?",
    r"untertitel(?:der)?amaraorgcommunity", r"untertitelung(?:des|im)?(?:auftragdes)?(?:zdf|ard|swr|ndr|wdr|br)\w{0,20}",
    r"untertitel(?:im)?(?:auftrag)?(?:des)?zdf\w{0,20}", r"untertitelvonstephaniegeiges", r"(?:vielen|besten)?dank(?:e)?fürs?(?:das)?zuschauen",
    r"soustitres(?:réalisés|faits)(?:par(?:a)?|para)lacommunautédamaraorg", r"soustitragesociétéradiocanada", r"soustitrageststf?\d*",
    r"mercidavoirregardé(?:cettevidéo|lavidéo)?", r"abonnezvous(?:àlachaîne)?",
    r"subtítulos(?:realizados|creados)?porlacomunidaddeamaraorg", r"(?:muchas)?graciaspor(?:verelvideo|verelvídeo|ver|vernos)", r"suscríbete(?:alcanal)?",
    r"legendas(?:feitas)?pelacomunidade(?:de)?amaraorg", r"(?:muito)?obrigad[oa]por(?:assistir|assistirem|assistiraovídeo)", r"inscrevasenocanal",
    r"ondertitel(?:s|ing)ingedienddoordeamaraorggemeenschap", r"bedanktvoorhetkijken", r"tvgelderland\d*",
    r"altyazımk", r"izlediğiniziçinteşekkür(?:ler|ederim|ederiz)", r"abone(?:olmayı)?(?:unutmayın)?olun",
    r"titulkyvytvořiljohnyx", r"děkuji?(?:eme)?(?:vám)?zasledování", r"wwwhradeckesluzbycz",
    r"undertexter(?:från|av)amaraorggemenskapen", r"undertexterstinahedin\w{0,24}", r"textningstinahedin\w{0,24}", r"tackföratt(?:ni|du)(?:har)?(?:tittat|tittade|tittar)",
    r"(?:vă)?mulțumesc(?:pentru)?vizionare", r"(?:să)?vămulțumi(?:m|ți)pentruvizionare", r"mulțumi(?:m|esc)pentruvizionare", r"subtitrarearealizată\w{0,24}",
    r"(?:最後まで)?ご(?:視聴|清聴|覧)(?:いただき)?ありがとうございま(?:した|す)", r"チャンネル登録(?:を)?(?:よろしく)?お願い(?:いた)?します", r"字幕視聴ありがとうございました",
    r"(?:오늘도)?(?:영상을?)?시청해주셔서감사합니다", r"(?:mbc|kbs|sbs)뉴스\w{2,8}입니다", r"구독과좋아요(?:부탁드립니다)?", r"한글자막by\w{1,12}",
    r"(?:谢谢|感谢)(?:大家)?(?:的)?(?:观看|收看)", r"謝謝(?:大家)?(?:的)?(?:觀看|收看)", r"請不吝點贊訂閱轉發打賞支持明鏡與點點欄目", r"请不吝点赞订阅转发打赏支持明镜与点点栏目",
    r"字幕(?:由)?amaraorg社[区區]提供", r"字幕(?:志愿者|by)\w{1,10}",
    r"(?:वीडियो)?देखने(?:के|केलिए)(?:लिए)?(?:आपका)?धन्यवाद", r"सब्सक्राइबकरें",
)
_NOISE_RX = re.compile("(?:" + "|".join(_NOISE) + ")+")


def looks_like_noise(text):
    text = unicodedata.normalize("NFC", str(text)).replace("İ", "i").lower().replace("ё", "е")
    return bool(_NOISE_RX.fullmatch("".join(ch for ch in text if unicodedata.category(ch)[0] in "LMN")))


BLOCK_S = 0.05
STREAM_DEAD_S = 5.0      # столько секунд без единого блока — микрофон отключён (тишина тоже приходит блоками)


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


_stale = False          # прошлый раз микрофон не открылся или пропал


def _sounddevice():
    """PortAudio запоминает устройства при запуске: после сбоя перечитываем список, иначе вернувшийся микрофон не найти."""
    global _stale
    import sounddevice as sd
    if _stale:
        _stale = False
        for step in ("stop", "_terminate", "_initialize"):      # stop: поток своего сигнала после перезапуска недействителен
            try:
                getattr(sd, step)()
            except Exception as e:
                print("sounddevice:", step, e)
    return sd


def _next_block(q, quiet):
    """-> (блок или None, сколько секунд подряд блоков нет). Считаем ожидание, а не часы: сон ПК — не поломка."""
    try:
        return q.get(timeout=0.2), 0.0
    except queue.Empty:
        quiet += 0.2
        if quiet >= STREAM_DEAD_S:
            raise RuntimeError(tr("no_sound")) from None
        return None, quiet


def record_utterance(stop_event=None, wait_timeout=None, max_seconds=15, min_thr=220.0, end_silence=0.7, is_muted=None):
    """Одна фраза с микрофона (для кнопки «Говорить»). Возвращает WAV (bytes) или None.
    is_muted() — помощник сейчас говорит: его голос не записываем, время ожидания начинаем заново."""
    global _stale
    sd = _sounddevice()
    q = queue.Queue()
    seg = Segmenter(min_thr, end_silence, max_seconds)
    t0, quiet, tail = time.time(), 0.0, 0.0
    try:
        with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=int(RATE * BLOCK_S),
                            callback=lambda indata, frames, t, status: q.put(indata.copy())):
            while True:
                if stop_event is not None and stop_event.is_set():
                    return None
                block, quiet = _next_block(q, quiet)
                now = time.time()
                if is_muted is not None and is_muted():
                    tail = now + 0.25           # звук ещё доигрывает в колонках
                if now < tail:
                    seg.reset()
                    LEVEL["mic"], t0 = 0.0, now
                    continue
                if block is not None:
                    ev, audio = seg.feed(block)
                    if ev == "utterance":
                        return to_wav(audio)
                if wait_timeout and not seg.started and now - t0 > wait_timeout:
                    return None
    except Exception:
        _stale = True
        raise
    finally:
        LEVEL["mic"] = 0.0


LEVEL = {"mic": 0.0, "out": 0.0}      # громкость микрофона и собственной речи (0..1), читает анимация


class OutputMeter:
    """Громкость звука, который сейчас идёт в динамики (измеритель Windows Core Audio): по ней кружок «говорит»."""

    def __init__(self):
        self.ptr, self.top, self.failed = None, .05, False

    @staticmethod
    def _call(ptr, index, *args):
        """Вызов метода COM-объекта по номеру в таблице."""
        import ctypes
        table = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        proto = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *(type(a) if isinstance(a, ctypes._SimpleCData)
                                                                    else ctypes.c_void_p for a in args))
        return proto(table[index])(ptr, *args)

    def open(self):
        """Берёт текущее устройство вывода: его могли сменить (наушники), поэтому открываем перед каждой репликой."""
        self.close()
        self.failed, self.top = True, .05
        try:
            import ctypes
            import uuid

            def guid(s):
                return ctypes.create_string_buffer(uuid.UUID(s).bytes_le, 16)
            ole = ctypes.WinDLL("ole32")
            ole.CoInitializeEx(None, 2)
            enum, dev, meter = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
            if ole.CoCreateInstance(guid("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 23,
                                    guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), ctypes.byref(enum)):
                return
            try:
                if self._call(enum, 4, ctypes.c_int(0), ctypes.c_int(1), ctypes.byref(dev)) or not dev:
                    return
                try:
                    if self._call(dev, 3, guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), ctypes.c_int(23), None,
                                  ctypes.byref(meter)) or not meter:
                        return
                    self.ptr, self.failed = meter, False
                finally:
                    self._call(dev, 2)
            finally:
                self._call(enum, 2)
        except Exception as e:
            print("output meter:", e)

    def read(self):
        """0..1 относительно недавнего максимума или None, если измерить нельзя."""
        if self.ptr is None:
            return None
        import ctypes
        v = ctypes.c_float()
        try:
            if self._call(self.ptr, 3, ctypes.byref(v)):
                self.close()
                return None
        except OSError:
            self.ptr = None
            return None
        self.top = max(v.value, self.top * .995, .05)        # тихий и громкий голос двигают кружок одинаково
        return min(1.0, v.value / self.top) ** 1.3

    def close(self):
        ptr, self.ptr = self.ptr, None
        if ptr is not None:
            try:
                self._call(ptr, 2)
            except OSError:
                pass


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
        self.recording = False          # человек уже начал фразу
        try:                            # старые обработчики принимают только запись
            args = inspect.signature(on_utterance).parameters.values()
            self._with_start = any(a.name == "started" or a.kind is a.VAR_KEYWORD for a in args)
        except (TypeError, ValueError):
            self._with_start = False

    def start(self):
        threading.Thread(target=self._capture, daemon=True).start()
        threading.Thread(target=self._worker, daemon=True).start()

    def stop(self):
        self.stop_evt.set()

    def mute(self, seconds, force=False):
        """Не слушать seconds секунд (свой сигнал «услышал»). Уже начатую фразу не обрываем, если не просят force.
        -> True, если микрофон заглушён."""
        if self.recording and not force:
            return False
        self.mute_until = max(self.mute_until, time.time() + seconds)
        return True

    def _worker(self):
        while not self.stop_evt.is_set():
            try:
                wav, started = self.work.get(timeout=0.3)
            except queue.Empty:
                continue
            while self.work.qsize() > 1:        # накопилась очередь — берём самую свежую фразу
                wav, started = self.work.get_nowait()
            try:
                if self._with_start:
                    self.on_utterance(wav, started=started)
                else:
                    self.on_utterance(wav)
            except Exception as e:
                self.on_error(e)

    def _capture(self):
        global _stale
        q = queue.Queue(maxsize=400)

        def cb(indata, frames, t, status):
            try:
                q.put_nowait(indata.copy())
            except queue.Full:
                pass
        min_thr, end_sil = self.get_cfg()
        seg, quiet, started = Segmenter(min_thr, end_sil), 0.0, 0.0
        try:
            sd = _sounddevice()
            with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=int(RATE * BLOCK_S), callback=cb):
                while not self.stop_evt.is_set():
                    block, quiet = _next_block(q, quiet)
                    if block is None:
                        continue
                    if self.is_muted():
                        self.mute_until = max(self.mute_until, time.time() + 0.5)   # хвост после озвучки
                    if time.time() < self.mute_until:
                        if seg.started:             # фразу перебил ответ помощника
                            self.on_state("idle")
                        seg.reset()
                        self.recording, LEVEL["mic"] = False, 0.0
                        continue
                    seg.min_thr, seg.end_silence = self.get_cfg()
                    ev, audio = seg.feed(block)
                    self.recording = seg.started
                    if ev == "voice":
                        started = time.time() - 2 * BLOCK_S      # начало речи замечаем со второго громкого блока
                        self.on_state("voice")
                    elif ev == "utterance":
                        self.on_state("processing")
                        self.work.put((to_wav(audio), started))
                    elif ev == "noise":
                        self.on_state("idle")
        except Exception as e:
            _stale = True
            self.stop_evt.set()          # поток микрофона не открылся/оборвался
            self.on_error(e)
        finally:
            self.recording, LEVEL["mic"] = False, 0.0


TMP_PREFIX = "pearmind-tts-"
EDGE_WAIT_S = 20.0       # дольше одну фразу не ждём: зависший DNS таймаутом самого запроса не прерывается
_NET_ERRORS = {"ClientError", "WebSocketError", "ConnectionClosedBeforeAudio", "IncompleteAudio", "SkewAdjustmentError"}


def is_network_error(e):
    """Виновата сеть или сервис (а не фраза и не имя голоса). Классы aiohttp и edge-tts сверяем по имени: набор зависит от версии."""
    if isinstance(e, (FileNotFoundError, PermissionError)):
        return False                # временный файл, а не сеть
    return isinstance(e, (OSError, TimeoutError, asyncio.TimeoutError)) or any(c.__name__ in _NET_ERRORS for c in type(e).__mro__)


def _drop(path):
    """Удаляет временный звук; MCI и антивирус отпускают файл не сразу."""
    for _ in range(10):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.05)


def _sweep():
    """Убирает звук, оставшийся после аварийного выхода. Свежие файлы могут принадлежать второй копии программы."""
    for f in Path(tempfile.gettempdir()).glob(TMP_PREFIX + "*.mp3"):
        try:
            if time.time() - f.stat().st_mtime > 3600:
                f.unlink()
        except OSError:
            pass


class Cancelled(Exception):
    pass


class Speaker:
    """Озвучка. Edge (онлайн) с быстрым переходом на офлайн-голос Windows, если сеть/сервис недоступны.

    У каждой фразы номер поколения. «Замолчать» увеличивает его, и всё начатое раньше (синтез, проигрывание, процесс Windows)
    видит, что устарело, а фраза, сказанная сразу после остановки, звучит."""

    def __init__(self, cfg, notify=None):
        global _cfg
        self.cfg = _cfg = cfg
        self.notify = notify or (lambda m: None)
        self.q = queue.Queue()
        self.lock = threading.Lock()
        self.gen = self.now = 0  # последнее поколение и поколение фразы, которая звучит
        self.lang = None         # язык задан явно (проба голоса)
        self.proc = None
        self.meter = OutputMeter()
        self.edge_ok = None      # None — ещё не знаем, True — работает, False — недоступен
        self.mp3_retry = 0.0     # Windows не играет mp3 (нет кодеков): до этого времени Edge не беспокоим
        self._warned = False
        self._no_voice = set()   # языки, о которых уже сказали, что офлайн-голоса нет
        threading.Thread(target=self._loop, daemon=True).start()
        threading.Thread(target=self._probe_loop, daemon=True).start()

    def say(self, text, lang=None):
        """lang — язык текста, если он точно известен; иначе определяем сами."""
        self.q.put((self.gen, text, lang))

    def is_busy(self):
        return self.q.unfinished_tasks > 0      # считает и ту фразу, что уже взята из очереди

    def stop(self):
        with self.lock:
            self.gen += 1
        try:
            while True:
                self.q.get_nowait()
                self.q.task_done()
        except queue.Empty:
            pass
        self._kill(self.proc)

    @staticmethod
    def _kill(p):
        if p and p.poll() is None:
            try:
                p.kill()
            except OSError:
                pass

    def _stopped(self):
        return self.now != self.gen

    def _loop(self):
        while True:
            self.now, text, self.lang = self.q.get()
            try:
                if not self._stopped():
                    self._speak(text)
            except Exception as e:
                print("tts error:", e)
            finally:
                LEVEL["out"] = 0.0
                self.lang = None
                self.q.task_done()

    def _pick_lang(self, text):
        """Язык озвучки: заданный язык ответов, если его алфавит есть в тексте, иначе решает сам текст."""
        if self.lang in langs.LANGUAGES:
            return self.lang
        c = self.cfg.data
        rl, prefer = c.get("reply_lang", "auto"), (c.get("reply_lang", "auto"), c.get("ui_lang", "ru"))
        return rl if langs.fits(text, rl) else detect_language(text, prefer)

    def _mark_edge_down(self, err):
        self.edge_ok = False
        print("edge-tts недоступен:", err)
        if not self._warned:
            self._warned = True
            self.notify(tr("edge_down"))

    def _probe(self):
        """Фоновая проверка Edge: быстро узнаём, работает ли он, чтобы не ждать таймаутов при ответе.
        Речь выключена или выбран офлайн-голос — в сеть не ходим. -> True, если проверяли."""
        t = self.cfg.data["tts"]
        if not t.get("enabled", True) or t.get("engine", "edge") != "edge" or self.edge_ok is True:
            return False
        try:
            import edge_tts
            _drop(self._edge_file(edge_tts, "OK", voice_for("en", {}), {}, timeout=6))
            self.edge_ok = True
        except Exception as e:
            if isinstance(e, ImportError) or is_network_error(e):
                self._mark_edge_down(e)
        return True

    def _probe_loop(self):
        _sweep()
        while True:
            time.sleep(120 if self._probe() else 5)

    def _speak(self, text):
        t = self.cfg.data["tts"]
        text = clean_for_speech(text)
        if not t.get("enabled", True) or not speakable(text):
            return
        lang = self._pick_lang(text)
        rest = text
        if t.get("engine", "edge") == "edge" and self.edge_ok is not False and time.monotonic() >= self.mp3_retry:
            rest = self._speak_edge(text, lang, t)
        if rest and not self._stopped():
            self._offline(rest, lang, t)

    @staticmethod
    def _mci():
        import ctypes
        return ctypes.windll.winmm.mciSendStringW

    def _measure(self):
        LEVEL["out"] = round(self.meter.read() or 0.0, 3)

    def _quiet(self):
        self.meter.close()
        LEVEL["out"] = 0.0

    def _play(self, path):
        """Играет mp3 встроенным в Windows MCI (дополнительные программы не нужны)."""
        import ctypes
        mci = self._mci()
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
            if self._stopped():
                return
            err = mci(f"play {alias}", None, 0, 0)
            if err or not length:
                raise RuntimeError(f"MCI: звук не воспроизводится (код {err})")
            self.meter.open()
            limit = time.time() + length / 1000 + 2.0        # запас на случай, если позиция «застрянет»
            while not self._stopped() and time.time() < limit:
                pos = ask("position")
                if pos is None or pos >= length:
                    break
                self._measure()
                time.sleep(0.03)
        finally:
            self._quiet()
            mci(f"close {alias}", None, 0, 0)

    def _edge_file(self, edge_tts, text, voice, t, timeout=8, spare="", stopped=lambda: False):
        """Синтез одной фразы в файл. spare — голос по умолчанию на случай, если выбранного не существует."""
        kw = {}
        if int(t.get("rate", 0)):
            kw["rate"] = f"{int(t['rate']):+d}%"
        if int(t.get("pitch", 0)):
            kw["pitch"] = f"{int(t['pitch']):+d}Hz"
        if int(t.get("volume", 100)) != 100:
            kw["volume"] = f"{int(t['volume']) - 100:+d}%"
        attempts = [(voice, kw)] + ([(voice, {})] if kw else []) + ([(spare, {})] if spare and spare != voice else [])
        fd, path = tempfile.mkstemp(prefix=TMP_PREFIX, suffix=".mp3")
        os.close(fd)

        async def save(name, params):
            task = asyncio.ensure_future(edge_tts.Communicate(text, name, **params).save(path))
            end = time.monotonic() + timeout
            try:
                while not (await asyncio.wait({task}, timeout=0.1))[0]:
                    if stopped():
                        raise Cancelled
                    if time.monotonic() > end:
                        raise TimeoutError("edge-tts: таймаут")
                task.result()
            finally:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)     # файл закрыт, его можно удалить
        last = None
        for name, params in attempts:
            try:
                asyncio.run(save(name, params))
                if os.path.getsize(path) > 0:
                    return path
                last = RuntimeError("пустой звук")
            except Exception as e:
                last = e
                if isinstance(e, Cancelled) or is_network_error(e):
                    break           # повтор имеет смысл, только если не понравились настройки или голос
        _drop(path)
        raise last

    def _speak_edge(self, text, lang, t):
        """Говорит фразами (первая начинается сразу). Возвращает нераспетую часть при сбое, иначе None."""
        try:
            import edge_tts
        except ImportError as e:
            self._mark_edge_down(e)
            return text
        chunks = [c for c in split_chunks(text) if speakable(c)]
        voice, spare, mine = voice_for(lang, t), voice_for(lang, {}), self.now
        files, over = queue.Queue(), threading.Event()       # over — слушать больше некому: готовое сразу удаляем
        gate = threading.Lock()

        def stale():
            return over.is_set() or mine != self.gen

        def produce():
            for i, ch in enumerate(chunks):
                if stale():
                    return
                try:
                    kind, val = "ok", self._edge_file(edge_tts, ch, voice, t, spare=spare, stopped=stale)
                except Exception as e:
                    kind, val = "down" if is_network_error(e) else "skip", e
                with gate:
                    if not over.is_set():
                        files.put((kind, i, val))
                        val = None
                if kind == "ok" and val:
                    _drop(val)
                if kind == "down":
                    return
            files.put(("end", len(chunks), None))

        threading.Thread(target=produce, daemon=True).start()
        done, since = 0, time.monotonic()
        try:
            while not self._stopped():
                try:
                    kind, i, val = files.get(timeout=0.05)
                except queue.Empty:
                    if time.monotonic() - since < EDGE_WAIT_S:
                        continue
                    kind, i, val = "down", done, TimeoutError("edge-tts: нет ответа")
                if kind == "end":
                    self.edge_ok = True
                    return None
                if kind == "down":
                    self._mark_edge_down(val)
                    return " ".join(chunks[i:])
                if kind == "skip":          # эту фразу Edge произнести не смог, остальные скажет
                    print("edge-tts пропустил фразу:", val)
                    self._offline(chunks[i], lang, t)
                else:
                    try:
                        self._play(val)
                    except Exception as e:  # MCI не играет mp3 (Windows N без кодеков): договорит офлайн-голос
                        print("tts play:", e)
                        self.mp3_retry = time.monotonic() + 120
                        return " ".join(chunks[i:])
                    finally:
                        _drop(val)
                done, since = i + 1, time.monotonic()
            return None
        finally:
            with gate:
                over.set()
            while not files.empty():
                kind, _i, val = files.get_nowait()
                if kind == "ok":
                    _drop(val)

    def _offline(self, text, lang, t):
        """Офлайн-голос Windows (SAPI) через PowerShell; голос этого языка должен быть установлен в Windows."""
        env = dict(os.environ, JARVIS_TEXT=text[:20000], JARVIS_LANG=lang + "-", JARVIS_LOCALE=voice_for(lang, {})[:5],
                   JARVIS_RATE=str(max(-10, min(10, int(t.get("rate", 0) / 5)))),
                   JARVIS_VOL=str(max(0, min(100, int(t.get("volume", 100))))))
        p = self.proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", SAPI_SCRIPT],
            env=env, creationflags=NO_WINDOW)
        # с запасом даже для самой медленной речи; зависший процесс иначе держал бы микрофон выключенным до перезапуска
        end = time.monotonic() + 30 + _size(text) / 4 * (2 if lang in ("ja", "zh", "ko") else 1)
        try:
            self.meter.open()
            while True:
                if self._stopped():         # в том числе если «Замолчать» нажали, пока процесс запускался
                    self._kill(p)
                    return
                if time.monotonic() > end:
                    self._kill(p)
                    print("sapi: таймаут")
                    return
                try:
                    code = p.wait(timeout=0.05)
                    break
                except subprocess.TimeoutExpired:
                    self._measure()
        finally:
            self._quiet()
            self.proc = None
        if code == NO_VOICE:
            if lang not in self._no_voice:      # говорим один раз, но каждый раз проверяем: голос могли установить
                self._no_voice.add(lang)
                self.notify(tr("no_offline", lang=langs.LANGUAGES[lang]["name"]))
        elif code:
            print("sapi: код", code)
