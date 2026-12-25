"""Таймер сосредоточенной работы: пять косточек гаснут за сессию и загораются на отдых.

Время ведёт программа, страница только показывает. Отсчёт идёт по часам компьютера, но их перевод замечаем по
monotonic (в Windows он считает и сон), поэтому сессия не удлиняется и не обрывается, когда меняют время.
"""
import math
import re
import sys
import threading
import time
from datetime import date, datetime, timedelta

from ..core import Refused, _bool, _num
from . import Base

LO, HI, REST_HI = 5, 180, 60
LATE = 90                   # опоздали с переключением больше чем на столько секунд — компьютер спал
STALE = 12 * 3600           # пауза, забытая на полдня, после запуска не возвращается
KEEP = 60                   # столько дней хранится в focus.json

ONES = {"один": 1, "одну": 1, "одна": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6, "семь": 7, "восемь": 8, "девять": 9,
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
        "uno": 1, "una": 1, "un": 1, "due": 2, "tre": 3, "tré": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9}
TEENS = {"десять": 10, "пятнадцать": 15, "ten": 10, "fifteen": 15, "dieci": 10, "quindici": 15}
TENS = {"двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90,
        "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
        "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50, "sessanta": 60, "settanta": 70, "ottanta": 80, "novanta": 90}
JOINED = {t[:-1] + o if o[0] in "uo" else t + o: a + b for t, a in list(TENS.items())[-8:] for o, b in list(ONES.items())[-12:]}     # venticinque, trentuno
SPECIAL = {"полчаса": 30, "час": 60, "полтора часа": 90, "half an hour": 30, "an hour": 60, "one hour": 60, "an hour and a half": 90,
           "mezz'ora": 30, "mezzora": 30, "mezza ora": 30, "un'ora": 60, "un ora": 60, "un'ora e mezza": 90}
UNIT_MIN, UNIT_HOUR = r"(?:минут[уы]?|мин|minutes?|mins?|minut[oi])", r"(?:час(?:а|ов)?|hours?|or[ae])"

# Только фраза целиком: «фокус на проекте» или «how long is left on the lease» должны уйти модели
START_RX = re.compile(
    r"(?:(?:начни|начать|начнём|начнем|запусти|включи|поставь|давай)\s+)?(?:сессию\s+)?фокус(?:а|ировку)?\s+(?:на\s+)?(?P<ru>.+)|"
    r"(?:(?:please\s+)?(?:start|begin|set)\s+)?(?:an?\s+)?focus(?:\s+(?:session|timer))?\s+(?:for\s+|of\s+)?(?P<en>.+)|"
    r"(?:start|begin|set)\s+(?:an?\s+)?(?P<en2>.+?)[\s-]+focus\s+(?:session|timer)|"
    r"(?:(?:avvia|inizia|attiva)\s+)?(?:la\s+|una\s+sessione\s+di\s+)?concentrazione\s+(?:di\s+|per\s+)?(?P<it>.+)")
LEFT_RX = re.compile(
    r"сколько\s+(?:ещё\s+|еще\s+)?(?:времени\s+|минут\s+)?осталось(?:\s+(?:времени|минут|до\s+(?:отдыха|перерыва|конца(?:\s+(?:сессии|отдыха|перерыва))?)))?|"
    r"how\s+(?:long|much\s+time|many\s+minutes)(?:\s+is|\s+are|\s+do\s+i\s+have)?\s+left|how\s+much\s+longer|"
    r"quanto(?:\s+tempo)?\s+(?:manca|resta|rimane)(?:\s+(?:alla\s+(?:fine|pausa)))?|quanti\s+minuti\s+(?:mancano|restano)")
PAUSE_RX = re.compile(r"пауза|pause|pausa")
RESUME_RX = re.compile(r"(?:продолжи(?:ть|м)?|возобнови)\s+(?:фокус|сессию)|(?:resume|continue)\s+(?:the\s+)?(?:focus|session)(?:\s+session)?|"
                       r"(?:riprendi|continua)\s+(?:la\s+)?(?:concentrazione|sessione)")
STOP_RX = re.compile(r"(?:останови|заверши|закончи|прекрати)\s+(?:фокус|сессию)|(?:stop|end|finish)\s+(?:the\s+)?focus(?:\s+(?:session|timer))?|"
                     r"(?:ferma|termina|interrompi)\s+la\s+concentrazione")


def minutes_of(text):
    """«25 минут», «двадцать пять минут», «mezz'ora» -> минуты; всё остальное -> None."""
    s = re.sub(r"[\s\-]+", " ", text.lower().replace("’", "'")).strip()
    if s in SPECIAL:
        return SPECIAL[s]
    m = re.fullmatch(rf"(.+?) ?(?:(?P<m>{UNIT_MIN})|(?P<h>{UNIT_HOUR}))", s)
    if not m:
        return None
    n = m[1]
    if re.fullmatch(r"\d{1,4}", n):
        n = int(n)
    else:
        w = n.split(" ")
        if len(w) == 2 and w[0] in TENS and w[1] in ONES:
            n = TENS[w[0]] + ONES[w[1]]
        else:
            n = next((d[n] for d in (ONES, TEENS, TENS, JOINED) if n in d), None)
    return None if n is None else n * (60 if m["h"] else 1)


def form(lang, n):
    """Форма слова после числа: one, few или many. На странице то же делает Intl.PluralRules."""
    d, h = n % 10, n % 100
    if lang in ("ru", "uk"):
        return "one" if d == 1 and h != 11 else "few" if 2 <= d <= 4 and not 12 <= h <= 14 else "many"
    if lang == "pl":
        return "one" if n == 1 else "few" if 2 <= d <= 4 and not 12 <= h <= 14 else "many"
    if lang == "cs":
        return "one" if n == 1 else "few" if 2 <= n <= 4 else "many"
    if lang == "ro":
        return "one" if n == 1 else "few" if n == 0 or 1 <= h <= 19 else "many"
    if lang in ("ja", "ko", "zh"):
        return "many"
    return "one" if n == 1 or n == 0 and lang in ("fr", "pt", "hi") else "many"


def rest_for(minutes):
    return 5 if minutes <= 30 else 10 if minutes <= 60 else 15


def _real(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class Feature(Base):
    id = "focus"
    TOOLS = {
        "start_focus": '{"type":"start_focus","minutes":25,"rest":5,"task":""}      start a focus session of 5-180 minutes followed by 1-60 minutes of rest; rest and task are optional; replaces a running session',
        "focus_status": '{"type":"focus_status"}                                how much of the focus session or rest is left, and focused time today',
        "stop_focus": '{"type":"stop_focus"}                                  finish the focus session or rest now',
    }
    PRIVATE = ("task",)
    SETTINGS = {"focus.minutes": (25, _num(LO, HI)), "focus.rest": (5, _num(1, REST_HI)), "focus.quiet": (False, _bool)}
    STR = {
        "min_one": {"ru": "{n} минута", "en": "{n} minute", "it": "{n} minuto"},
        "min_few": {"ru": "{n} минуты", "en": "{n} minutes", "it": "{n} minuti"},
        "min_many": {"ru": "{n} минут", "en": "{n} minutes", "it": "{n} minuti"},
        "left_one": {"ru": "Осталась {n} минута.", "en": "{n} minute left.", "it": "Manca {n} minuto."},
        "left_few": {"ru": "Осталось {n} минуты.", "en": "{n} minutes left.", "it": "Mancano {n} minuti."},
        "left_many": {"ru": "Осталось {n} минут.", "en": "{n} minutes left.", "it": "Mancano {n} minuti."},
        "left_less": {"ru": "Осталось меньше минуты.", "en": "Less than a minute left.", "it": "Manca meno di un minuto."},
        "started": {"ru": "Начали. Работа: {focus}, потом отдых: {rest}.", "en": "Started: {focus} of focus, then {rest} of rest.",
                    "it": "Si comincia: {focus} di concentrazione, poi {rest} di pausa."},
        "resting": {"ru": "Сейчас отдых. {left}", "en": "This is the break. {left}", "it": "Adesso c'è la pausa. {left}"},
        "paused": {"ru": "Пауза. {left}", "en": "Paused. {left}", "it": "In pausa. {left}"},
        "resumed": {"ru": "Продолжаем. {left}", "en": "Back to it. {left}", "it": "Si riprende. {left}"},
        "stopped": {"ru": "Сессия закончена.", "en": "Session finished.", "it": "Sessione chiusa."},
        "today": {"ru": "Сегодня в работе: {t}.", "en": "Focused today: {t}.", "it": "Concentrazione di oggi: {t}."},
        "task": {"ru": "Дело: {task}.", "en": "Working on: {task}.", "it": "Attività: {task}."},
        "to_rest": {"ru": "Время вышло. Теперь отдых: {rest}.", "en": "Time is up. Now rest: {rest}.", "it": "Tempo scaduto. Ora pausa: {rest}."},
        "rest_over": {"ru": "Отдых закончился. Можно начинать снова.", "en": "The break is over. Start again when you are ready.",
                      "it": "La pausa è finita. Si può ricominciare."},
        "away": {"ru": "Сессия закончилась, пока компьютер спал.", "en": "The session ended while the computer was asleep.",
                 "it": "La sessione è finita mentre il computer era in sospensione."},
        "range": {"ru": "Сессия длится от 5 до 180 минут, отдых от 1 до 60.", "en": "A session lasts 5 to 180 minutes, a break 1 to 60.",
                  "it": "Una sessione dura da 5 a 180 minuti, una pausa da 1 a 60."},
        "idle": {"ru": "Сейчас сессия не идёт.", "en": "No session is running.", "it": "Nessuna sessione in corso."},
    }

    def __init__(self, core):
        super().__init__(core)
        self.wall, self.mono = time.time, time.monotonic      # тесты подставляют свои часы
        self.stopping, self.wake, self.sent = False, threading.Event(), None
        self.anchor = (self.wall(), self.mono())
        self.s, self.days = None, {}
        self._restore(self.load({}))

    # ---------- время ----------
    def _now(self):
        """Время с поправкой: если часы перевели, сдвигаем вместе с ними начало и конец сессии."""
        wall, mono = self.wall(), self.mono()
        drift = (wall - self.anchor[0]) - (mono - self.anchor[1])
        if abs(drift) > 2:
            self.anchor = (wall, mono)
            if self.s and self.s["paused"] is None:
                self.s["start"] += drift
                self.s["end"] += drift
                self._store()
        return wall

    def _left(self, now):
        s = self.s
        return max(0.0, s["paused"] if s["paused"] is not None else min(s["end"] - now, s["total"]))

    # ---------- хранение ----------
    def _restore(self, data):
        data = data if isinstance(data, dict) else {}
        days, s, now = data.get("days"), data.get("session"), self._now()
        for k, v in days.items() if isinstance(days, dict) else ():
            try:
                self.days[date.fromisoformat(k).isoformat()] = min(86400.0, max(0.0, float(v)))
            except (TypeError, ValueError):
                pass
        if not isinstance(s, dict) or s.get("phase") not in ("focus", "rest") or not all(_real(s.get(k)) for k in ("start", "end", "total", "rest", "focus")):
            return
        paused = s.get("paused")
        if not 0 < s["total"] <= HI * 60 or not LO * 60 <= s["focus"] <= HI * 60 or not 1 <= s["rest"] <= REST_HI or not (paused is None or _real(paused) and 0 < paused <= s["total"]):
            return
        if paused is not None and abs(now - s["start"]) > STALE:
            return
        s = dict(phase=s["phase"], start=s["start"], end=s["end"], total=s["total"], focus=s["focus"], rest=int(s["rest"]), paused=paused,
                 task=self._task(s.get("task")))
        if paused is None:
            if not 0 <= s["end"] - s["start"] <= s["total"] + 1:
                return
            if s["start"] > now:            # пока программа была закрыта, часы перевели назад
                s.update(start=now, end=now + s["end"] - s["start"])
        self.s = s

    def _store(self):
        with self.lock:
            old = (datetime.fromtimestamp(self.wall()).date() - timedelta(days=KEEP)).isoformat()
            self.days = {k: v for k, v in self.days.items() if k >= old}
            try:
                self.save(dict(session=self.s, days={k: round(v, 1) for k, v in self.days.items()}))
            except OSError as e:            # диск занят или полон: таймер всё равно идёт
                print("focus:", e, file=sys.stderr)

    @staticmethod
    def _spread(days, start, end):
        """Раскладывает отрезок по местным суткам: сессия через полночь попадает в оба дня."""
        while end - start > .001:
            d = datetime.fromtimestamp(start).date()
            stop = min(end, datetime.combine(d + timedelta(days=1), datetime.min.time()).timestamp())
            days[d.isoformat()] = days.get(d.isoformat(), 0) + stop - start
            start = stop

    def _credit(self, now):
        s = self.s
        if s and s["phase"] == "focus" and s["paused"] is None:
            until = max(s["start"], min(now, s["end"]))
            self._spread(self.days, s["start"], until)
            s["start"] = until

    # ---------- ход сессии ----------
    def _advance(self, now):
        """Переключает закончившееся. Возвращает, что сказать: None, 'to_rest', 'rest_over' или 'away'."""
        said = None
        while self.s and self.s["paused"] is None and now >= self.s["end"]:
            s, end = self.s, self.s["end"]
            if s["phase"] == "focus":
                self._credit(now)
                self.s = dict(s, phase="rest", start=end, end=end + s["rest"] * 60, total=s["rest"] * 60)
                said = "away" if now - end > LATE else "to_rest"
            else:
                self.s = None
                said = said or "rest_over"
        if said:
            self._store()
        return said

    def tick(self, quiet=False):
        """Один шаг часов. Отправка на страницу — после замка: ядро берёт замки в обратном порядке."""
        with self.lock:
            now = self._now()
            said, s = self._advance(now), self.s
            left = self._left(now) if s else 0
            key = (s and (s["phase"], s["paused"] is None, math.ceil(left / 60), left < 60, round(left / s["total"] * 100)),
                   datetime.fromtimestamp(now).date())
        if key != self.sent:
            self.sent = key
            self.push()
        if said and not quiet:
            self._announce(said, left)

    def _announce(self, said, left):
        text = self.tr(said, **({"rest": self.words(left)} if said == "to_rest" else {}))
        if said == "away" and left:
            text += " " + self.tr("to_rest", rest=self.words(left))
        self.core.notice(text)
        self.core.window.attention()
        self.core.assistant.speaker.say(text)          # выключенную озвучку проверяет сам Speaker

    def _hush(self):
        """Во время работы микрофон «слушать всегда» не слушает; кнопка «Говорить» и начатый разговор работают."""
        with self.lock:
            on = bool(self.s and self.s["phase"] == "focus" and self.s["paused"] is None)
        a = self.core.assistant
        mic = a.listener if on and self.get("quiet") else None
        if mic is None:
            return False
        now = time.time()
        if now > a.open_until + (20 if self.core.mode in ("listening", "transcribing", "thinking") else 0):
            mic.mute(1.0)
        return True

    def _loop(self):
        first = True
        while not self.stopping:
            try:
                self.tick(quiet=first)          # то, что закончилось до запуска, уже не новость
                first, hush = False, self._hush()
            except Exception as e:
                print("focus:", type(e).__name__, e, file=sys.stderr)
                hush = False
            self.wake.wait(.4 if hush else 1 if self.s else 20)
            self.wake.clear()

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self.stopping = True
        self.wake.set()
        if self.s:
            self._store()

    def _changed(self):
        self._store()
        self.sent = None
        self.wake.set()

    # ---------- действия ----------
    @staticmethod
    def _task(v):
        return " ".join(v.split())[:120] if isinstance(v, str) else ""

    def _whole(self, v, lo, hi):
        try:
            n = None if isinstance(v, bool) else float(str(v).strip().replace(",", "."))
        except ValueError:
            n = None
        if n is None or not math.isfinite(n) or not lo <= round(n) <= hi:
            raise Refused(self.tr("range"))
        return round(n)

    def begin(self, minutes, rest=None, task=""):
        minutes = self._whole(minutes, LO, HI)
        rest = rest_for(minutes) if rest in (None, "") else self._whole(rest, 1, REST_HI)
        with self.lock:
            now = self._now()
            self._advance(now)
            self._credit(now)
            self.s = dict(phase="focus", start=now, end=now + minutes * 60, total=minutes * 60, focus=minutes * 60, rest=rest, paused=None, task=self._task(task))
            self._changed()
        self.push()
        return self.tr("started", focus=self.words(minutes * 60), rest=self.words(rest * 60))

    def halt(self, on):
        """Пауза и продолжение. False — менять нечего."""
        with self.lock:
            now = self._now()
            self._advance(now)
            s = self.s
            if not s or (s["paused"] is not None) == on:
                return False
            if on:
                left = self._left(now)
                self._credit(now)
                s.update(paused=max(1.0, left), start=now)
            else:
                s.update(start=now, end=now + s["paused"], paused=None)
            self._changed()
        self.push()
        return True

    def finish(self):
        with self.lock:
            now = self._now()
            self._advance(now)
            had = self.s is not None
            self._credit(now)
            self.s = None
            self._changed()
        self.push()
        return had

    def do_start(self, minutes=25, rest=None, task=""):
        self.begin(minutes, rest, task)

    def do_pause(self):
        self.halt(True)

    def do_resume(self):
        self.halt(False)

    def do_finish(self):
        self.finish()

    def do_skip(self):
        """Из работы — сразу к отдыху, из отдыха — к следующей такой же сессии."""
        with self.lock:
            now = self._now()
            self._advance(now)
            s = self.s
            if not s:
                return
            if s["phase"] == "focus":
                self._credit(now)
                self.s = dict(s, phase="rest", start=now, end=now + s["rest"] * 60, total=s["rest"] * 60, paused=None)
            else:
                self.s = dict(s, phase="focus", start=now, end=now + s["focus"], total=s["focus"], paused=None)
            self._changed()
        self.push()

    # ---------- слова ----------
    def words(self, sec):
        n = max(1, math.ceil(sec / 60 - .001))
        return self.tr("min_" + form(self.lang, n), n=n)

    def today(self):
        """Сколько наработано сегодня, целыми минутами вниз."""
        n = int(self.snapshot()["week"][-1]["s"] // 60)
        return self.tr("today", t=self.tr("min_" + form(self.lang, n), n=n))

    def status(self):
        with self.lock:
            now = self._now()
            s = self.s and dict(self.s)
            left = self._left(now) if s else 0
        if not s:
            return self.tr("idle") + " " + self.today()
        n = math.ceil(left / 60)
        text = self.tr("left_less") if left < 60 else self.tr("left_" + form(self.lang, n), n=n)
        if s["paused"] is not None:
            return self.tr("paused", left=text)
        return self.tr("resting", left=text) if s["phase"] == "rest" else text

    def snapshot(self):
        with self.lock:
            now, s, days = self._now(), self.s, dict(self.days)
            if s and s["phase"] == "focus" and s["paused"] is None:
                self._spread(days, s["start"], max(s["start"], min(now, s["end"])))
            left = self._left(now) if s else 0
            session = s and dict(phase=s["phase"], paused=s["paused"] is not None, left=round(left, 1), total=s["total"], rest=s["rest"],
                                 end=now + left, task=s["task"])
        d = datetime.fromtimestamp(now).date()
        week = [(d - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
        return dict(session=session, week=[dict(day=k, s=round(days.get(k, 0))) for k in week])

    # ---------- фразы и действия модели ----------
    def match(self, text):
        s = re.sub(r"\s+", " ", text.strip().lower()).strip(" .!…")
        ask = s.rstrip(" ?")
        with self.lock:
            now = self._now()
            live = self.s is not None and (self.s["paused"] is not None or now < self.s["end"])
            paused = live and self.s["paused"] is not None
        if live:
            if LEFT_RX.fullmatch(ask):
                self.say(self.status())
                return True
            if not paused and PAUSE_RX.fullmatch(s) and self.halt(True):
                self.say(self.status())
                return True
            if paused and RESUME_RX.fullmatch(s) and self.halt(False):
                self.say(self.tr("resumed", left=self.status()))
                return True
            if STOP_RX.fullmatch(s) and self.finish():
                self.say(self.tr("stopped") + " " + self.today())
                return True
        m = START_RX.fullmatch(s)
        n = minutes_of(next(x for x in m.groups() if x)) if m else None
        if n is None:
            return False
        try:
            self.say(self.begin(n, self.get("rest") if n == self.get("minutes") else None))
        except Refused as e:
            self.say(str(e))
        return True

    def tool_start_focus(self, a):
        n = a.get("minutes")
        n = self.get("minutes") if n in (None, "") else n
        try:
            return self.ok(self.begin(n, a.get("rest"), a.get("task")))
        except Refused as e:
            return self.fail(str(e))

    def tool_focus_status(self, a):
        with self.lock:
            task = self.s["task"] if self.s else ""
            live = self.s is not None
        return self.ok(" ".join([self.status()] + ([self.tr("task", task=task)] if task else []) + ([self.today()] if live else [])))

    def tool_stop_focus(self, a):
        return self.ok(self.tr("stopped") + " " + self.today()) if self.finish() else self.fail(self.tr("idle"))
