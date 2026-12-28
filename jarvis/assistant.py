"""Связывает всё: ключи -> мозг -> действия -> голос; режимы микрофона."""
import difflib
import re
import threading
import time

from .automation import Automator
from .brain import Brain
from .config import address_for, app_name, wake_list
from .router import Router
from .tools import Toolbox
from .voice import MicListener, Speaker, beep, looks_like_noise, record_utterance, wav_seconds

DEFAULT_VIDEO_URL = "https://youtu.be/Ky0Ssfqtz3I"
DEFAULT_TRIGGERS = ("груш", "ребус", "загадк", "головоломк")
OPEN_VIDEO = {"ru": "Открываю видео.", "en": "Opening the video.", "it": "Apro il video."}
BAD_VIDEO = {"ru": "Ссылка на видео не задана или некорректна. Проверьте настройки.",
             "en": "The video link is missing or invalid. Check the settings.",
             "it": "Il link al video manca o non è valido. Controlla le impostazioni."}
MAX_AUTO = 3600                 # предел времени «Сделаю сам», секунд (как у ползунка на вкладке)

FAIL = {"ru": "Не удалось получить ответ. Подробности в чате.", "en": "I could not get an answer. See the chat for details.",
        "it": "Non sono riuscito a ottenere una risposta. Dettagli nella chat."}
HEARD = {"ru": "услышал", "en": "heard", "it": "sentito"}
STT_PROMPT = "Джарвис. Jarvis."

AUTO_RX = re.compile(r"^\s*(?:сделаю\s+сам|сделай\s+сам(?:остоятельно)?|выполни\s+сам(?:остоятельно)?|"
                     r"возьми\s+управление|режим\s+автоматизации|do\s+it\s+yourself|take\s+control|"
                     r"fai\s+da\s+solo|faccio\s+da\s+solo|fai\s+tu|prendi\s+il\s+controllo|modalit[àa]\s+automatica)\b[\s,:.\-—]*(.*)$",
                     re.I | re.S)
CANCEL_RX = re.compile(r"\b(отмена|отмени|отменить|не надо|не нужно|cancel|never mind|annulla|lascia\s+stare|non\s+importa)\b", re.I)
STOP_RX = re.compile(r"^\W*(стоп|хватит|остановись|прекрати|stop|abort|ferma|fermati|basta|smettila)\b", re.I)
# весь ответ состоит только из «стоп» / «нет»: это отказ, а не задача и не время
REFUSE_RX = re.compile(r"^\W*(?:(?:стоп|хватит|остановись|прекрати|нет|stop|abort|no|nope|ferma|fermati|basta|smettila)\b\W*)+$", re.I)
NUM_WORDS = {"один": 1, "одну": 1, "одна": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
             "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "пятнадцать": 15, "двадцать": 20, "тридцать": 30,
             "сорок": 40, "пятьдесят": 50, "шестьдесят": 60, "девяносто": 90,
             "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
             "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
             "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8,
             "nove": 9, "dieci": 10, "quindici": 15, "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50,
             "sessanta": 60, "novanta": 90}
ASK_TASK = {"ru": "Что нужно сделать?", "en": "What should I do?", "it": "Cosa devo fare?"}
ASK_TIME = {"ru": "Сколько времени дать на задачу? Если не успею — остановлюсь.",
            "en": "How much time should I take? If I cannot finish in time, I will stop.",
            "it": "Quanto tempo mi concedi? Se non faccio in tempo, mi fermo."}
AUTO_TEXT = {
    "ru": {"done": "Готово, {a}. {t}", "timeout": "Не успел за {s} с, останавливаюсь, {a}.",
           "stuck": "Не вижу прогресса, останавливаюсь. {t}", "stopped": "Остановился, {a}.",
           "limit": "Слишком много шагов, останавливаюсь.", "error": "Не получилось: {t}",
           "off": "Режим «Сделаю сам» выключен в настройках.", "busy": "Я уже выполняю задачу. Скажите «стоп», чтобы остановить.",
           "cancel": "Хорошо, отменяю.", "start": "Приступаю, {a}. Время: {s} с. Esc или «стоп» остановит меня."},
    "en": {"done": "Done, {a}. {t}", "timeout": "Out of time after {s} s, stopping, {a}.",
           "stuck": "No progress, stopping. {t}", "stopped": "Stopped, {a}.",
           "limit": "Too many steps, stopping.", "error": "That failed: {t}",
           "off": "Do-it-myself mode is turned off in settings.", "busy": "I am already working on a task. Say stop to abort.",
           "cancel": "Okay, cancelled.", "start": "On it, {a}. Time limit {s} s. Press Esc or say stop to halt me."},
    "it": {"done": "Fatto, {a}. {t}", "timeout": "Tempo scaduto dopo {s} s, mi fermo, {a}.",
           "stuck": "Non vedo progressi, mi fermo. {t}", "stopped": "Fermato, {a}.",
           "limit": "Troppi passaggi, mi fermo.", "error": "Non ci sono riuscito: {t}",
           "off": "La modalità «Fai da solo» è disattivata nelle impostazioni.",
           "busy": "Sto già lavorando a un compito. Di' «stop» per fermarmi.",
           "cancel": "Va bene, annullo.", "start": "Mi metto al lavoro, {a}. Tempo: {s} s. Esc o «stop» mi ferma."}}


# устойчивые выражения заменяются на «число + единица» до разбора; «½» значит «с половиной»
PHRASES = [(re.compile(rx), to) for rx, to in (
    (r"\b(?:полминуты|half a minute|mezzo minuto)\b", " 30 sec "),
    (r"\b(?:полчаса|half an hour|mezz['’ ]ora|mezza ora)\b", " 30 min "),
    (r"\b(?:три четверти часа|three quarters of an hour|tre quarti d['’ ]ora)\b", " 45 min "),
    (r"\b(?:четверть часа|(?:a )?quarter (?:of an )?hour|(?:un )?quarto d['’ ]ora)\b", " 15 min "),
    (r"\b(?:пару|пара|a couple(?: of)?|un paio di)\b", " 2 "),
    (r"\b(?:полтора|полторы)\b", " 1 ½ "),
    (r"\b(?:с половиной|and a half|e mezzo|e mezza)\b", " ½ "),
)]
SINGLE_UNITS = ("минута", "минуту", "минутку", "час", "часик", "minute", "hour", "minuto", "ora")   # без числа = одна
JOINERS = ("и", "and", "e")
RANGE_WORDS = ("-", "–", "—", "или", "or", "o")


def _unit(token):
    """Сколько секунд в единице времени; None, если это не единица."""
    if token in ("с", "s") or token.startswith(("сек", "sec")):
        return 1
    if token == "m" or token.startswith(("мин", "min")):
        return 60
    if token in ("h", "ora", "ore") or token.startswith(("час", "hour")):
        return 3600
    return None


def _number(tokens, i):
    """Число с позиции i («35», «тридцать пять») -> (значение или None, следующая позиция)."""
    if i >= len(tokens):
        return None, i
    if tokens[i][0].isdigit():
        return float(tokens[i]), i + 1
    n = NUM_WORDS.get(tokens[i])
    if n is None:
        return None, i
    if n >= 20 and i + 1 < len(tokens) and NUM_WORDS.get(tokens[i + 1], 10) < 10:
        return n + NUM_WORDS[tokens[i + 1]], i + 2
    return n, i + 1


def _timed(tokens, i):
    """Пара «число + единица» с позиции i -> (секунды, размер единицы, следующая позиция) или None."""
    n, j = _number(tokens, i)
    if n is None:
        # «минута», «an hour»; итальянское «ora» само по себе значит «сейчас», поэтому только «un'ora»
        if tokens[i] not in SINGLE_UNITS or (tokens[i] == "ora" and (i == 0 or tokens[i - 1] != "un")):
            return None
        n, j = 1, i
    if j < len(tokens) and tokens[j] == "½":
        n, j = n + 0.5, j + 1
    size = _unit(tokens[j]) if j < len(tokens) else None
    if size is None:
        return None
    total, j = n * size, j + 1
    if j < len(tokens) and tokens[j] == "½":
        total, j = total + size / 2, j + 1
    return total, size, j


def parse_duration(text):
    """'две минуты' / '1 минута 30 секунд' / 'четверть часа' / 'минута тридцать' -> секунды (10..3600) или None."""
    t = text.lower().replace(",", ".")
    for rx, to in PHRASES:
        t = rx.sub(to, t)
    tokens = re.findall(r"\d+(?:\.\d+)?|½|[a-zа-яё]+|[-–—]", t)
    i = 0
    while i + 2 < len(tokens):          # диапазон «2-3 минуты», «две или три»: берём меньшее, это безопаснее
        if tokens[i + 1] in RANGE_WORDS and _number(tokens, i)[0] is not None and _number(tokens, i + 2)[0] is not None:
            del tokens[i + 1:_number(tokens, i + 2)[1]]
        i += 1
    tokens = [x for x in tokens if x not in ("-", "–", "—")]

    def clamp(sec):
        return max(10, min(MAX_AUTO, int(sec)))

    for i in range(len(tokens)):
        found = _timed(tokens, i)
        if not found:
            continue
        total, size, j = found
        while size > 1 and j < len(tokens):      # продолжение: часы -> минуты -> секунды, строго по убыванию
            k = j + 1 if tokens[j] in JOINERS else j
            if k >= len(tokens):
                break
            more = _timed(tokens, k)
            if more and more[1] < size:
                total, size, j = total + more[0], more[1], more[2]
                continue
            n, after = _number(tokens, k)
            if not more and n is not None and after == len(tokens):   # «минута тридцать», «час двадцать»
                total += n * size / 60
            break
        return clamp(total)
    for i in range(len(tokens)):                  # единицы нет: до десяти считаем минутами, больше — секундами
        n, _ = _number(tokens, i)
        if n is not None:
            return clamp(n * 60 if n <= 10 else n)
    return None


def find_wake(text, words, thr=0.75):
    """Ищет слово активации (с допуском на неточное распознавание).
    Возвращает команду без этого слова или None, если слова нет."""
    wn = [re.sub(r"\W", "", w.lower().replace("ё", "е")) for w in words]
    wn = [w for w in wn if w]
    toks = [(m.start(), m.end(), m.group(0).lower().replace("ё", "е")) for m in re.finditer(r"\w+", text)]
    for i, (s, e, tok) in enumerate(toks):
        cands = [(s, e, tok, thr)]
        if i + 1 < len(toks) and len(tok) >= 3 and len(toks[i + 1][2]) >= 3:
            # «pear mind» -> «pearmind»: распознавание часто делит слово; для пары требуем почти точное совпадение
            cands.append((s, toks[i + 1][1], tok + toks[i + 1][2], 0.9))
        for cs, ce, ct, th in cands:
            for w in wn:
                if ct == w or difflib.SequenceMatcher(None, ct, w).ratio() >= th:
                    rest = re.sub(r"\s+", " ", text[:cs] + " " + text[ce:])
                    return rest.strip(" ,.!?-—:;")
    return None


class Assistant:
    def __init__(self, cfg, emit, confirm):
        self.cfg, self.emit = cfg, emit
        self.router = Router(cfg)
        self.speaker = Speaker(cfg, notify=lambda m: emit(("tool", "· " + m)))
        self.tools = Toolbox(cfg, confirm)
        self.brain = Brain(cfg, self.router, self.tools, self.speaker.say, emit)
        self.automator = Automator(cfg, self.router, self.tools, emit)
        self.auto_running = False
        self.auto_state = None        # ("task"|"time", задача, время вопроса): ждём ответ пользователя
        self.listener = None          # MicListener, когда включено «слушать всегда»
        self.open_until = 0.0         # до этого времени слово активации не нужно (диалог продолжается)
        self._rec_lock = threading.Lock()

    def _lang(self):
        return self.cfg.data.get("ui_lang", "ru")

    def _mic_cfg(self):
        c = self.cfg.data
        s = max(1, min(10, int(c.get("mic_sensitivity", 6))))
        return 600.0 * (0.82 ** (s - 1)), float(c.get("mic_end_silence", 0.7))

    def _idle_status(self):
        self.emit(("status", "waiting_wake" if self.listener else "ready"))

    # ----- текст -----
    def ask(self, text):
        threading.Thread(target=self._ask, args=(text,), daemon=True).start()

    def _say(self, text):
        self.emit(("assistant", text))
        self.speaker.say(text)

    def _handle_auto(self, text):
        """Режим «Сделаю сам»: запрос времени, остановка. True, если сообщение обработано здесь."""
        lang = self._lang()
        tx = AUTO_TEXT.get(lang, AUTO_TEXT["en"])
        if self.auto_running:
            if STOP_RX.match(text):
                self.automator.stop()
            else:
                self._say(tx["busy"])
            return True
        st = self.auto_state
        if st and time.time() - st[2] > 60:
            st = self.auto_state = None
        if st:
            # на вопрос о времени фраза, начинающаяся со «стоп», без времени — тоже отказ
            refused = REFUSE_RX.match(text) or (
                st[0] == "time" and STOP_RX.match(text) and parse_duration(text) is None)
            if refused or (CANCEL_RX.search(text) and len(text) < 40):
                self.auto_state = None
                self._say(tx["cancel"])
                return True
            if st[0] == "task":
                self.auto_state = ("time", text.strip(), time.time())
                self._say(ASK_TIME.get(lang, ASK_TIME["en"]))
                return True
            self.auto_state = None
            secs = parse_duration(text) or int(self.cfg.data.get("auto_default_seconds", 60))
            self.start_auto(st[1], secs)
            return True
        m = AUTO_RX.match(text)
        if not m:
            return False
        if not self.cfg.data.get("allow_auto", True):
            self._say(tx["off"])
            return True
        task = m.group(1).strip()
        if task:
            self.auto_state = ("time", task, time.time())
            self._say(ASK_TIME.get(lang, ASK_TIME["en"]))
        else:
            self.auto_state = ("task", "", time.time())
            self._say(ASK_TASK.get(lang, ASK_TASK["en"]))
        return True

    def start_auto(self, task, seconds):
        """Запускает задачу (из чата/голоса или с вкладки «Автоматизация»)."""
        tx = AUTO_TEXT.get(self._lang(), AUTO_TEXT["en"])
        if not self.cfg.data.get("allow_auto", True):
            self._say(tx["off"])
            return
        if self.auto_running:
            self._say(tx["busy"])
            return
        self.auto_state = None      # запуск с вкладки закрывает незаданный до конца вопрос из чата
        self.auto_running = True
        seconds = max(10, min(MAX_AUTO, int(seconds)))
        self._say(tx["start"].format(a=address_for(self.cfg.data), s=seconds))
        threading.Thread(target=self._auto_thread, args=(task, seconds), daemon=True).start()

    def stop_auto(self):
        """Кнопки «Стоп» и «Замолчать»: останавливают задачу и снимают ожидающий вопрос о ней."""
        self.auto_state = None
        self.automator.stop()

    def _auto_thread(self, task, seconds):
        tx = AUTO_TEXT.get(self._lang(), AUTO_TEXT["en"])
        status, text = "error", ""
        try:
            self._wait_speech_done(15)
            self.emit(("auto_start", ""))        # окно Jarvis сворачивается, чтобы не мешать
            time.sleep(0.8)
            status, text = self.automator.run(task, seconds)
        except Exception as e:
            status, text = "error", str(e)
        finally:
            self.auto_running = False
            self.emit(("auto_end", ""))
        msg = tx.get(status, tx["error"]).format(a=address_for(self.cfg.data), s=seconds, t=text).strip()
        self._say(msg)
        self.emit(("status", "waiting_wake" if self.listener else "ready"))

    def _handle_pear(self, text):
        """Если в запросе есть слово-признак (груша, ребус, загадка...) — открыть видео. True, если обработано."""
        low = text.lower()
        triggers = self.cfg.data.get("video_triggers") or DEFAULT_TRIGGERS
        if not any(t and t.lower() in low for t in triggers):
            return False
        url = str(self.cfg.data.get("pear_video_url", "")).strip() or DEFAULT_VIDEO_URL
        if not url.startswith("https://"):
            self._say(BAD_VIDEO.get(self._lang(), BAD_VIDEO["en"]))
            return True
        import webbrowser
        webbrowser.open(url)
        self._say(OPEN_VIDEO.get(self._lang(), OPEN_VIDEO["en"]))
        return True

    def _ask(self, text):
        self.emit(("user", text))
        # во время «Сделаю сам» слово «груша» в ответе на вопрос не должно уводить на видео
        waiting = self.auto_running or self.auto_state
        if not waiting and self._handle_pear(text):
            self._idle_status()
            return
        if self._handle_auto(text):
            self._idle_status()
            return
        self.emit(("status", "thinking"))
        try:
            self.brain.handle(text)
        except Exception as e:
            self.emit(("error", str(e)))
            self.speaker.say(FAIL.get(self._lang(), FAIL["en"]))
        finally:
            self._idle_status()

    # ----- распознавание -----
    def _transcribe(self, wav):
        self.emit(("status", "transcribing"))
        lang = self.cfg.data.get("stt_language", "auto")
        if lang == "auto":
            lang = self._lang()                 # подсказка языка заметно повышает точность
        prompt = f"{app_name(self.cfg.data)}." if wav_seconds(wav) < 3.0 else None    # подсказка нужна для коротких фраз
        t0 = time.time()
        text = self.router.transcribe(wav, lang, prompt)
        self.last_stt = time.time() - t0
        if not text or looks_like_noise(text):
            return ""
        return text

    # ----- кнопка «Говорить» -----
    def listen_once(self):
        threading.Thread(target=self._listen_once, daemon=True).start()

    def _listen_once(self):
        if self.listener:           # «слушать всегда» включено: следующая фраза — без слова активации
            self.speaker.stop()
            self.open_until = time.time() + 8
            beep()
            self.listener.mute(0.4)
            self.emit(("status", "listening"))
            return
        if not self._rec_lock.acquire(blocking=False):
            return
        try:
            self.speaker.stop()
            self.emit(("status", "listening"))
            thr, end = self._mic_cfg()
            wav = record_utterance(wait_timeout=8, min_thr=thr, end_silence=end)
            if not wav:
                self.emit(("status", "ready"))
                return
            text = self._transcribe(wav)
            if text:
                self._ask(text)
            else:
                self.emit(("status", "ready"))
        except Exception as e:
            self.emit(("error", str(e)))
            self.emit(("status", "ready"))
        finally:
            self._rec_lock.release()

    # ----- «слушать всегда» -----
    def set_always_listen(self, on):
        if on and self.listener is None:
            self.listener = MicListener(self._mic_cfg, self.speaker.is_busy, self._on_utterance,
                                        self._on_mic_state, self._on_mic_error)
            self.listener.start()
            self.emit(("status", "waiting_wake"))
        elif not on and self.listener is not None:
            self.listener.stop()
            self.listener = None
            self.emit(("status", "ready"))

    def _on_mic_state(self, s):
        self.emit(("status", {"voice": "listening", "processing": "transcribing"}.get(s, "waiting_wake")))

    def _on_mic_error(self, e):
        self.emit(("error", {"ru": "Микрофон", "it": "Microfono"}.get(self._lang(), "Microphone") + f": {e}"))
        if self.listener is not None and self.listener.stop_evt.is_set():
            self.listener = None
            self.emit(("mic_off", ""))
            self.emit(("status", "ready"))

    def _wait_speech_done(self, limit=60):
        end = time.time() + limit
        while self.speaker.is_busy() and time.time() < end:
            time.sleep(0.15)

    def _on_utterance(self, wav):
        """Вызывается в рабочем потоке MicListener, пока микрофон продолжает слушать."""
        c = self.cfg.data
        try:
            text = self._transcribe(wav)
        except Exception as e:
            self.emit(("error", str(e)))
            self._idle_status()
            return
        if not text:
            self._idle_status()
            return
        self.emit(("tool", f"· {HEARD.get(self._lang(), 'heard')}: «{text}» ({getattr(self, 'last_stt', 0):.1f} с)"))
        cmd = find_wake(text, wake_list(c))
        if cmd is None:
            if time.time() < self.open_until and len(text.strip()) >= 3:
                cmd = text.strip()          # идёт диалог: слово активации не требуется
            else:
                self._idle_status()
                return
        if c.get("wake_beep", True):
            beep()
            if self.listener:
                self.listener.mute(0.4)
        if len(cmd) < 3:                     # сказали только «Джарвис»: ждём команду
            self.open_until = time.time() + 8
            self.emit(("status", "listening"))
            return
        self._ask(cmd)
        self._wait_speech_done()
        self.open_until = time.time() + float(c.get("followup_seconds", 10))
        self._idle_status()

    def shutdown(self):
        self.set_always_listen(False)
        self.speaker.stop()
