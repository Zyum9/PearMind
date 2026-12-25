"""Связывает всё: ключи -> мозг -> действия -> голос; режимы микрофона."""
import difflib
import re
import threading
import time
import unicodedata

from . import phrases
from . import providers as P
from .automation import Automator
from .brain import Brain
from .config import address_for, app_name, wake_list
from .langs import LANGUAGES, pick
from .notes import Note
from .router import Router
from .tools import Toolbox
from .voice import MicListener, Speaker, beep, looks_like_noise, record_utterance, wav_seconds

DEFAULT_VIDEO_URL = "https://youtu.be/Ky0Ssfqtz3I"
DEFAULT_TRIGGERS = ("груш", "ребус", "загадк", "головоломк")
MAX_AUTO = 3600                 # предел времени «Сделаю сам», секунд (как у ползунка на вкладке)
TALK_WAIT = 8                   # столько секунд ждём речь после кнопки «Говорить» или одного слова активации

STR = {
    "open_video": {"ru": "Открываю видео.", "en": "Opening the video.", "it": "Apro il video."},
    "bad_video": {"ru": "Ссылка на видео не задана или некорректна. Проверьте настройки.",
                  "en": "The video link is missing or invalid. Check the settings.",
                  "it": "Il link al video manca o non è valido. Controlla le impostazioni."},
    "fail": {"ru": "Не удалось получить ответ. Подробности в чате.", "en": "I couldn't get an answer. The details are in the chat.",
             "it": "Non sono riuscito a ottenere una risposta. Dettagli nella chat."},
    "heard": {"ru": "услышал", "en": "heard", "it": "sentito"},
    "sec": {"ru": "с", "en": "s", "it": "s"},
    "mic": {"ru": "Микрофон: {e}", "en": "Microphone: {e}", "it": "Microfono: {e}"},
    "ask_task": {"ru": "Что нужно сделать?", "en": "What should I do?", "it": "Cosa devo fare?"},
    "ask_time": {"ru": "Сколько времени дать на задачу? Если не успею — остановлюсь.",
                 "en": "How much time should I take? If I can't finish in time, I'll stop.",
                 "it": "Quanto tempo mi concedi? Se non faccio in tempo, mi fermo."},
    # «Сделаю сам»; {a} — обращение, его может не быть
    "done": {"ru": "Готово, {a}. {t}", "en": "Done, {a}. {t}", "it": "Fatto, {a}. {t}"},
    "timeout": {"ru": "Не успел за {s} с, останавливаюсь, {a}.", "en": "I ran out of time after {s} s, so I'm stopping, {a}.",
                "it": "Tempo scaduto dopo {s} s, mi fermo, {a}."},
    "stuck": {"ru": "Не вижу прогресса, останавливаюсь. {t}", "en": "I'm not getting anywhere, so I'm stopping. {t}",
              "it": "Non vedo progressi, mi fermo. {t}"},
    "stopped": {"ru": "Остановился, {a}.", "en": "Stopped, {a}.", "it": "Fermato, {a}."},
    "limit": {"ru": "Слишком много шагов, останавливаюсь.", "en": "Too many steps, stopping.", "it": "Troppi passaggi, mi fermo."},
    "error": {"ru": "Не получилось: {t}", "en": "That didn't work: {t}", "it": "Non ci sono riuscito: {t}"},
    "off": {"ru": "Режим «Сделаю сам» выключен в настройках.", "en": "Do-it-myself mode is turned off in settings.",
            "it": "La modalità «Fai da solo» è disattivata nelle impostazioni."},
    "busy": {"ru": "Я уже выполняю задачу. Скажите «стоп», чтобы остановить.", "en": "I'm already working on a task. Say stop to abort.",
             "it": "Sto già lavorando a un compito. Di' «stop» per fermarmi."},
    "cancel": {"ru": "Хорошо, отменяю.", "en": "Okay, cancelled.", "it": "Va bene, annullo."},
    "start": {"ru": "Приступаю, {a}. Время: {s} с. Esc или «стоп» остановит меня.",
              "en": "On it, {a}. Time limit {s} s. Press Esc or say stop to halt me.",
              "it": "Mi metto al lavoro, {a}. Tempo: {s} s. Esc o «stop» mi ferma."},
}
# начало служебных фраз: по ним дополнения (routines) не дают назвать свою команду «стоп» или «отмена»
STOP_RX, CANCEL_RX, AUTO_RX = (re.compile(rf"{head}(?:{words})(?!{phrases.W})", re.I) for head, words in (
    (r"\W*", phrases.words("STOP")), (rf"(?<!{phrases.W})", phrases.words("CANCEL")), (r"\s*", phrases.words("AUTO"))))
ENDINGS = ("done", "timeout", "stuck", "stopped", "limit", "error")


def fill(text, address="", **kw):
    """Подстановки. Без обращения исчезает и запятая рядом с ним, в том числе «、» и «，»."""
    if not address:
        text = re.sub(r"\s*[,、，،]\s*\{a\}|\{a\}\s*[,、，،]\s*|\s*\{a\}", "", text)
    kw = dict(kw, a=address)                # за один проход: скобки внутри подставленного текста — не подстановка
    return re.sub(r"\{(\w+)\}", lambda m: str(kw.get(m[1], m[0])), text).strip()


def parse_duration(text, langs=phrases.BUILTIN):
    """'две с половиной минуты' / '30 секунд' / '1.5 мин' / 'полчаса' -> секунды (10..3600) или None."""
    sec = phrases.parse_seconds(text, langs)
    return None if sec is None else max(10, min(MAX_AUTO, int(sec)))


def _fold(text):
    """Буквы для сравнения и место каждой в исходной строке. Латинские диакритики убираем (Pérez = Perez),
    знаки остальных письменностей оставляем: без них слово на хинди станет другим."""
    out, at = [], []
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFKC", ch).casefold():
            if unicodedata.combining(c) and out and out[-1].isascii():
                continue
            base = unicodedata.normalize("NFD", c)[0]
            out.append("е" if c == "ё" else base if base.isascii() else c)
            at.append(i)
    return "".join(out), at


def find_wake(text, words):
    """Ищет слово активации (с допуском на неточное распознавание).
    Возвращает команду без этого слова или None, если слова нет."""
    text = unicodedata.normalize("NFC", text)
    low, at = _fold(text)
    rx = rf"[\w{phrases.MARKS}]+"
    toks = [(m.start(), m.end(), m[0]) for m in re.finditer(rx, low)]
    best = None
    for w in words:
        parts = re.findall(rx, _fold(unicodedata.normalize("NFC", w))[0])
        name = "".join(parts)
        if not name:
            continue
        if phrases.is_wide(name) and len(name) > 1:         # слова не разделены пробелами: ищем подстроку
            k = low.find(name)
            hit = (k, k + len(name)) if k >= 0 else None
        else:
            hit = None
            for i in range(len(toks)):
                for n in sorted({1, 2, len(parts)}):                # «pear mind» -> «pearmind»: распознавание делит и склеивает слова
                    if i + n > len(toks):
                        continue
                    said = "".join(t[2] for t in toks[i:i + n])
                    need = 1 if len(name) <= 5 else .84 if n == len(parts) else .9
                    if said == name or need < 1 and not (n > len(parts) and name in (t[2] for t in toks[i:i + n])) and difflib.SequenceMatcher(None, said, name).ratio() >= need:
                        hit = (toks[i][0], toks[i + n - 1][1])
                        if said == name:
                            break
                if hit:
                    break
        if hit and (best is None or hit[0] < best[0] or hit[0] == best[0] and hit[1] > best[1]):
            best = hit
    if best is None:
        return None
    rest = text[:at[best[0]]] + " " + text[at[best[1] - 1] + 1:]
    return re.sub(r"\s+", " ", rest).strip(" ,.!?-—:;、。，！？：…")


def has_words(text):
    """«да», «60», «开灯» — уже ответ, а «…» — нет."""
    return any(ch.isalnum() for ch in text)


class Assistant:
    def __init__(self, cfg, emit, confirm):
        self.cfg, self.emit = cfg, emit
        self.router = Router(cfg)
        self.speaker = Speaker(cfg, notify=lambda m: emit(("tool", Note("· " + m, step="note", text=m))))
        self.tools = Toolbox(cfg, confirm, stopped=lambda: self.brain.stopped())
        self.brain = Brain(cfg, self.router, self.tools, self.speaker.say, emit)
        self.brain.on_cancel = self._idle_status
        # свои инструменты: иначе действия из чата во время задачи шли бы по правилам «Сделаю сам»
        self.automator = Automator(cfg, self.router, Toolbox(cfg, confirm, stopped=lambda: self.automator.stop_evt.is_set()), emit)
        self.auto_running = False
        self.auto_state = None        # ("task"|"time", задача, время вопроса): ждём ответ пользователя
        self._auto_lock = threading.Lock()
        self.listener = None          # MicListener, когда включено «слушать всегда»
        self.open_until = 0.0         # до этого времени слово активации не нужно (диалог продолжается)
        self._talk = None             # метка ожидания речи после кнопки «Говорить» при «слушать всегда»
        self._voice = False           # микрофон сейчас пишет фразу
        self._rec_lock = threading.Lock()
        self.features = {}
        self.rec_stop = threading.Event()   # повторное нажатие «Говорить» отменяет запись

    @property
    def features(self):
        return self._features

    @features.setter
    def features(self, value):
        """Действия дополнений нужны и в чате, и в «Сделаю сам»."""
        self._features = self.tools.features = self.automator.tools.features = value

    def _lang(self):
        return self.cfg.data.get("ui_lang", "ru")

    def _tr(self, key, **kw):
        return fill(pick("assistant." + key, STR[key], self._lang()), address_for(self.cfg.data), **kw)

    def _langs(self):
        return phrases.langs_of(self.cfg.data)

    def _is_stop(self, text, strict=False):
        return phrases.is_stop(text, self._langs(), wake_list(self.cfg.data), strict)

    def _mic_cfg(self):
        c = self.cfg.data
        s = max(1, min(10, int(c.get("mic_sensitivity", 6))))
        return 600.0 * (0.82 ** (s - 1)), float(c.get("mic_end_silence", 0.7))

    def _idle_status(self):
        self.emit(("status", "thinking" if self.brain.busy() else "waiting_wake" if self.listener else "ready"))

    # ----- текст -----
    def ask(self, text):
        threading.Thread(target=self._ask, args=(text,), daemon=True).start()

    def _say(self, text):
        self.emit(("assistant", text))
        self.speaker.say(text)

    def _handle_auto(self, text):
        """Режим «Сделаю сам»: запрос времени, остановка. True, если сообщение обработано здесь."""
        if self.auto_running:
            if self._is_stop(text):
                self.automator.stop()
            else:
                self._say(self._tr("busy"))
            return True
        st = self.auto_state
        if st and time.time() - st[2] > 60:
            st = self.auto_state = None
        if st:
            if phrases.is_cancel(text, self._langs(), wake_list(self.cfg.data)):
                self.auto_state = None
                self._say(self._tr("cancel"))
                return True
            if st[0] == "task":
                self.auto_state = ("time", text.strip(), time.time())
                self._say(self._tr("ask_time"))
                return True
            self.auto_state = None
            secs = parse_duration(text, self._langs()) or int(self.cfg.data.get("auto_default_seconds", 60))
            self.start_auto(st[1], secs)
            return True
        task = phrases.auto_task(text, self._langs())
        if task is None:
            return False
        if not self.cfg.data.get("allow_auto", True):
            self._say(self._tr("off"))
            return True
        self.auto_state = ("time" if task else "task", task, time.time())
        self._say(self._tr("ask_time" if task else "ask_task"))
        return True

    def start_auto(self, task, seconds):
        """Запускает задачу (из чата/голоса или с вкладки «Автоматизация»)."""
        if not self.cfg.data.get("allow_auto", True):
            self._say(self._tr("off"))
            return
        with self._auto_lock:
            free, self.auto_running = not self.auto_running, True
            if free:
                self.automator.stop_evt.clear()     # здесь, а не в потоке: «стоп» могут сказать ещё во время вступления
        if not free:
            self._say(self._tr("busy"))
            return
        seconds = max(10, min(MAX_AUTO, int(seconds)))
        self._say(self._tr("start", s=seconds))
        threading.Thread(target=self._auto_thread, args=(task, seconds), daemon=True).start()

    def stop_auto(self):
        self.auto_state = None
        self.automator.stop()

    def _auto_thread(self, task, seconds):
        status, text, stop, shown = "stopped", "", self.automator.stop_evt, False
        try:
            self._wait_speech_done(15, stop)
            if not stop.is_set():
                shown = True
                self.emit(("auto_start", {"task": task, "seconds": seconds}))   # окно сворачивается, чтобы не мешать
                if not stop.wait(0.8):
                    status, text = self.automator.run(task, seconds)
        except Exception as e:
            status, text = "error", str(e)
        finally:
            self.auto_running = False
            if shown:
                self.emit(("auto_end", ""))
        self._say(self._tr(status if status in ENDINGS else "error", s=seconds, t=text))
        self._idle_status()

    def _handle_features(self, text):
        """Фразы дополнений: раньше видео и модели, чтобы «напомни про грушу» не открыло видео."""
        for f in self.features.values():
            try:
                if f.match(text):
                    return True
            except Exception as e:
                self.emit(("error", e))
                return True
        return False

    def _handle_hush(self, text):
        """«Стоп», пока помощник говорит: замолчать, а не спрашивать модель."""
        if not (self.speaker.is_busy() and self._is_stop(text, strict=True)):
            return False
        self.speaker.stop()
        return True

    def _handle_pear(self, text):
        """Если в запросе есть слово-признак (груша, ребус, загадка...) — открыть видео. True, если обработано."""
        triggers = self.cfg.data.get("video_triggers") or DEFAULT_TRIGGERS
        if not any(phrases.starts_word(text, t) for t in triggers if t):
            return False
        url = str(self.cfg.data.get("pear_video_url", "")).strip() or DEFAULT_VIDEO_URL
        if not url.startswith("https://"):
            self._say(self._tr("bad_video"))
            return True
        import webbrowser
        webbrowser.open(url)
        self._say(self._tr("open_video"))
        return True

    def _ask(self, text):
        self.emit(("user", text))
        if self.auto_state and time.time() - self.auto_state[2] > 60:
            self.auto_state = None
        # во время «Сделаю сам» слово «груша» в ответе на вопрос не должно уводить на видео
        waiting = self.auto_running or self.auto_state
        if not waiting and self.brain.busy() and self._is_stop(text, strict=True):
            self.brain.cancel()
            self.speaker.stop()
            return
        token = self.brain.begin()          # с этого места «Стоп» отменяет запрос
        try:
            if not waiting and (self._handle_features(text) or self._handle_hush(text) or self._handle_pear(text)) or self._handle_auto(text):
                return
            self.emit(("status", "thinking"))
            if not self.brain.alive(token):     # остановили за миг до этого: статус уже вернули, а мы его перебили
                self._idle_status()
                return
            self.brain.handle(text, token)
        except Exception as e:
            if self.brain.alive(token):     # ошибка отменённого запроса никому не нужна
                self.emit(("error", e))
                self.speaker.say(self._tr("fail"))
        finally:
            # отменённый статус не трогает (это сделал cancel), а при других запросах обычный статус вернёт последний
            if self.brain.end(token) and not self.brain.busy():
                self._idle_status()

    # ----- распознавание -----
    def _transcribe(self, wav):
        self.emit(("status", "transcribing"))
        chosen = self.cfg.data.get("stt_language", "auto")
        lang = chosen if chosen in LANGUAGES else None      # «авто»: язык определяет распознавание, интерфейс — только подсказка
        prompt = f"{app_name(self.cfg.data)}." if wav_seconds(wav) < 3.0 else None    # подсказка нужна для коротких фраз
        t0 = time.time()
        text = self.router.transcribe(wav, lang, prompt, hint=self._lang())
        self.last_stt = time.time() - t0
        if not text or looks_like_noise(text):
            return ""
        return text

    def _recognise(self, wav):
        """Текст фразы; None — пока распознавали, нажали «Стоп»."""
        token = self.brain.begin()
        try:
            text = self._transcribe(wav)
        except Exception:
            if self.brain.end(token):
                raise
            return None
        return text if self.brain.end(token) else None

    def _mic_error(self, e):
        self.emit(("error", P.ProviderError(self._tr("mic", e=e), code="mic")))

    # ----- кнопка «Говорить» -----
    def listen_once(self):
        threading.Thread(target=self._listen_once, daemon=True).start()

    def _listen_once(self):
        if self.listener:           # «слушать всегда» включено: следующая фраза — без слова активации
            self.speaker.stop()
            if self._talk:          # второе нажатие: передумал
                self._talk, self.open_until = None, 0.0
                self._idle_status()
                return
            self._beep()
            self._await_speech()
            return
        if not self._rec_lock.acquire(blocking=False):
            return
        try:
            self.speaker.stop()
            self.rec_stop.clear()
            self.emit(("status", "listening"))
            thr, end = self._mic_cfg()
            try:
                wav = record_utterance(stop_event=self.rec_stop, wait_timeout=TALK_WAIT, min_thr=thr, end_silence=end,
                                       is_muted=self.speaker.is_busy)
            except Exception as e:
                self._mic_error(e)
                wav = None
            text = self._recognise(wav) if wav and not self.rec_stop.is_set() else ""
            if text is None:
                return              # статус вернула сама отмена
            if text and not self.rec_stop.is_set():
                self._ask(text)
            else:
                self._idle_status()
        except Exception as e:
            self.emit(("error", e))
            self._idle_status()
        finally:
            self._rec_lock.release()

    def _beep(self):
        """Сигнал «услышал». Если человек уже говорит дальше, молчим: сигнал попал бы в запись."""
        if self._voice or getattr(self.listener, "recording", False):
            return
        beep()
        if self.listener:
            self.listener.mute(0.4)

    def _await_speech(self):
        """Ждём фразу без слова активации. Промолчали — возвращаем обычный статус."""
        self._talk = me = object()
        self.open_until = time.time() + TALK_WAIT
        self.emit(("status", "listening"))
        timer = threading.Timer(TALK_WAIT, self._speech_timeout, (me,))
        timer.daemon = True
        timer.start()

    def _speech_timeout(self, me):
        if self._talk is me:
            self._talk = None
            if not self._voice:     # фразу уже начали: статус изменится, когда она закончится
                self._idle_status()

    # ----- «слушать всегда» -----
    def set_always_listen(self, on):
        if on and self.listener is None:
            self.listener = MicListener(self._mic_cfg, self.speaker.is_busy,
                                        lambda wav, started=None: self._on_utterance(wav, started, detach=True),
                                        self._on_mic_state, self._on_mic_error)
            self.listener.start()
            self.emit(("status", "waiting_wake"))
        elif not on and self.listener is not None:
            self.listener.stop()
            self.listener = self._talk = None
            self._voice = False
            self.emit(("status", "ready"))

    def _on_mic_state(self, s):
        self._voice = s == "voice"
        rest = "listening" if self._talk else "thinking" if self.brain.busy() else "waiting_wake"        # был просто шум: продолжаем ждать, чего ждали
        self.emit(("status", {"voice": "listening", "processing": "transcribing"}.get(s, rest)))

    def _on_mic_error(self, e):
        self._mic_error(e)
        if self.listener is not None and self.listener.stop_evt.is_set():
            self.listener = self._talk = None
            self._voice = False
            self.emit(("mic_off", ""))
            self.emit(("status", "ready"))

    def _wait_speech_done(self, limit=60, stop=None):
        end = time.time() + limit
        while self.speaker.is_busy() and time.time() < end and not (stop and stop.is_set()):
            time.sleep(0.05)

    def _on_utterance(self, wav, started=None, detach=False):
        """Вызывается в рабочем потоке MicListener, пока микрофон продолжает слушать. started — когда человек начал говорить."""
        c = self.cfg.data
        in_time = (started or time.time()) < self.open_until        # до распознавания: оно может занять больше, чем осталось
        self._talk = None
        try:
            text = self._recognise(wav)
        except Exception as e:
            self.emit(("error", e))
            self._idle_status()
            return
        if text is None:
            return
        if not text:
            self._idle_status()
            return
        self.emit(("tool", Note(f"· {self._tr('heard')}: «{text}» ({getattr(self, 'last_stt', 0):.1f} {self._tr('sec')})",
                                step="heard", text=text)))
        if self.auto_running and self._is_stop(text, strict=True):      # «стоп» срабатывает и без слова активации
            self.automator.stop()
            return
        if self.brain.busy() and self._is_stop(text, strict=True):
            self.brain.cancel()
            self.speaker.stop()
            return
        cmd = find_wake(text, wake_list(c))
        if cmd is None:
            if not (in_time and has_words(text)):
                self._idle_status()
                return
            cmd = text.strip()              # идёт диалог: слово активации не требуется
        if c.get("wake_beep", True):
            self._beep()
        if not has_words(cmd):              # сказали только «Джарвис»: ждём команду
            self._await_speech()
            return
        self.open_until = 0.0               # пока отвечаем, посторонняя речь — не продолжение разговора
        if detach:                          # поток микрофона свободен и услышит «стоп»
            threading.Thread(target=self._converse, args=(cmd,), daemon=True).start()
        else:
            self._converse(cmd)

    def _converse(self, cmd):
        self._ask(cmd)
        self._wait_speech_done(900)
        if not self.brain.busy():
            self.open_until = time.time() + float(self.cfg.data.get("followup_seconds", 10))
            self._idle_status()

    def shutdown(self):
        self.set_always_listen(False)
        self.speaker.stop()
