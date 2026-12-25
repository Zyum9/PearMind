"""Сводка дня: одна-две фразы, температура по часам и три следующих дня.

Город выбирает человек, местоположение не определяется. Без города запросов нет. Прогноз живёт 30 минут,
последний ответ хранится в briefing.json и служит без сети, с указанием возраста.
"""
import datetime as dt
import json
import math
import re
import threading
import time

import requests

from .. import weather as W
from . import Base

KEEP, RETRY = 1800, 300
NET = (requests.RequestException, ValueError, KeyError, TypeError)


# ---------- числа словами ----------
ONES = {
    "ru": "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split(),
    "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(),
    "it": "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove".split(),
}
TENS = {
    "ru": "двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split(),
    "en": "twenty thirty forty fifty sixty seventy eighty ninety".split(),
    "it": "venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split(),
}
HUNDRED = {"ru": "сто", "en": "one hundred", "it": "cento"}


def words(n, lang):
    """0…199 словами; для остальных языков — цифры, их верно прочтёт голос."""
    if lang not in ONES or not 0 <= n < 200:
        return str(n)
    if n >= 100:
        rest = words(n - 100, lang) if n > 100 else ""
        return HUNDRED[lang] + (rest and {"en": " and ", "it": "", "ru": " "}[lang] + rest)
    if n < 20:
        return ONES[lang][n]
    ten, one = TENS[lang][n // 10 - 2], n % 10
    if not one:
        return ten
    if lang == "it":                        # ventuno, ventotto, ventitré
        return (ten[:-1] if one in (1, 8) else ten) + ("tré" if one == 3 else ONES[lang][one])
    return ten + ("-" if lang == "en" else " ") + ONES[lang][one]


def spoken(n, lang):
    """Температура словами: «минус четыре», «плюс пять», “five degrees”."""
    if lang not in ONES:
        return f"{'−' if n < 0 else ''}{abs(n)}°"
    w = words(abs(n), lang)
    if n < 0:
        return {"ru": "минус ", "en": "minus ", "it": "meno "}[lang] + w
    if lang == "ru":
        return "плюс " + w if n else w
    if lang == "en":
        return w + (" degree" if n == 1 else " degrees")
    return "un grado" if n == 1 else w + " gradi"


def plural(n, lang):
    """one, few или many. Где формы две, few и many переводятся одинаково."""
    if n == 1:
        return "one"
    if lang in ("ru", "uk", "pl"):
        return "few" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "many"
    if lang == "cs":
        return "few" if n < 5 else "many"
    if lang == "ro":
        return "few" if n % 100 < 20 else "many"
    return "many"


def tidy(s, lang):
    if lang == "it":                        # dalle 1:00 -> dall’1:00
        s = re.sub(r"\b(l|d?all)e (?=1:)", r"\1’", s)
    return s[:1].upper() + s[1:]


def rnd(x):
    return math.floor(x + .5)


def hm(t):
    return f"{t.hour}:{t.minute:02d}"


def _units(v):
    if v not in ("c", "f"):
        raise ValueError("недопустимое значение")
    return v


def _bool(v):
    if not isinstance(v, bool):
        raise ValueError("нужно да или нет")
    return v


# ---------- фразы, которые понимаем без модели ----------
# Только целиком: «какая погода в Риме» или «что на сегодня приготовить» должны уйти к модели.
DAY = re.compile("|".join((
    r"(а )?(ну )?как (там |сегодня )?мой день( сегодня)?", r"как(ой|ая) у меня (сегодня )?(день|программа)( сегодня)?", r"что (там )?(у меня )?на сегодня( у меня)?", r"что у меня сегодня",
    r"какие (у меня )?планы на сегодня", r"(дай |расскажи )?сводк[ау]( дня| на сегодня| на день)?", r"расскажи (мне )?(про|о) мо(й|ём|ем) д(ень|не)",
    r"(what s|what is|how s|how is) my day( today)?( look| looking)?( like)?( today)?", r"what does my day look like( today)?", r"how does my day look( today)?",
    r"what (do i have|have i got) (on )?(for )?today", r"what s on (for )?today", r"(my |give me my |give me the |the )?(daily|day|morning) briefing", r"brief me( on my day)?",
    r"com( e|e)? (è |e )?la mia giornata( oggi)?", r"come si presenta la (mia )?giornata", r"(che )?(cosa )?ho in programma (per )?oggi", r"(che )?cosa ho (da fare )?oggi", r"che (programmi|impegni) ho (per )?oggi")))
_RU_NOW, _EN_NOW, _IT_NOW = "сейчас|сегодня|на сегодня|на улице|за окном|там", "today|now|right now|outside|like", "oggi|adesso|ora|fuori|di oggi"
SKY = re.compile("|".join((
    rf"(а )?(какая|как|что с) ?({_RU_NOW})? ?погод(а|ой)( ({_RU_NOW}))*", rf"(скажи )?погода( ({_RU_NOW}))?", r"какой (сегодня )?прогноз( погоды)?( на сегодня)?",
    rf"(what s|what is|how s|how is) the weather( ({_EN_NOW}))*", rf"what will the weather be( like)? today", rf"(the )?weather( ({_EN_NOW}))?", r"(what s the )?weather forecast( for today)?",
    rf"che tempo (fa|c è|farà)( ({_IT_NOW}))?", rf"com ?(e )?è il tempo( ({_IT_NOW}))?", rf"(il )?meteo( ({_IT_NOW}))?", r"(le )?previsioni( del tempo| meteo)?( (di|per) oggi)?")))
NEXT = re.compile("|".join((
    r"(а )?какая (будет )?(завтра )?погода (будет )?(на )?завтра", r"(а )?какая (будет )?завтра (будет )?погода", r"(скажи )?погода (на )?завтра", r"какой прогноз (погоды )?на завтра",
    r"(what s|what is|how s|how is) the weather( like)? (for )?tomorrow", r"what will the weather be( like)? tomorrow", r"(the )?weather (forecast )?(for )?tomorrow",
    r"che tempo (fa|farà) domani", r"com ?(e )?(è|sarà) il tempo domani", r"(il )?meteo (di |per )?domani", r"(le )?previsioni (del tempo |meteo )?(di |per )domani")))
WEEK = "monday tuesday wednesday thursday friday saturday sunday".split()


def _sky(ru, en, it):
    return {"ru": ru, "en": en, "it": it}


class Feature(Base):
    id = "briefing"
    SETTINGS = {"briefing.units": ("c", _units), "briefing.hello": (False, _bool)}
    TOOLS = {
        "weather": '{"type":"weather","city":"Rome","day":"tomorrow"}      weather forecast for up to 6 days ahead; day: today, tomorrow, a weekday in English or YYYY-MM-DD; leave city empty for the user\'s own city',
        "day_briefing": '{"type":"day_briefing"}                               the user\'s day in two sentences: weather and reminders',
    }
    # Каждая строка — законченная фраза: в другом языке порядок слов может быть любым.
    STR = {
        "now_clear": _sky("{t}, ясно.", "{t} and clear.", "{t}, sereno."),
        "now_partly": _sky("{t}, местами облака.", "{t}, some cloud.", "{t}, qualche nuvola."),
        "now_cloudy": _sky("{t}, облачно.", "{t} and cloudy.", "{t}, nuvoloso."),
        "now_fog": _sky("{t}, туман.", "{t} and foggy.", "{t}, nebbia."),
        "now_drizzle": _sky("{t}, моросит.", "{t}, drizzling.", "{t}, pioviggina."),
        "now_rain": _sky("{t}, идёт дождь.", "{t}, raining.", "{t}, piove."),
        "now_ice": _sky("{t}, ледяной дождь.", "{t}, freezing rain.", "{t}, pioggia gelata."),
        "now_snow": _sky("{t}, идёт снег.", "{t}, snowing.", "{t}, nevica."),
        "now_storm": _sky("{t}, гроза.", "{t}, thunderstorm.", "{t}, temporale."),
        "end_rain": _sky("{t}, дождь закончится к {time}.", "{t}, rain until {time}.", "{t}, la pioggia smette verso le {time}."),
        "end_snow": _sky("{t}, снег закончится к {time}.", "{t}, snow until {time}.", "{t}, la neve smette verso le {time}."),
        "end_storm": _sky("{t}, гроза закончится к {time}.", "{t}, thunderstorms until {time}.", "{t}, il temporale passa verso le {time}."),
        "rain_soon": _sky("{t}, скоро дождь.", "{t}, rain soon.", "{t}, tra poco pioggia."),
        "rain_from": _sky("{t}, дождь с {time}.", "{t}, rain from {time}.", "{t}, pioggia dalle {time}."),
        "rain_morning": _sky("{t}, утром дождь.", "{t}, rain in the morning.", "{t}, pioggia in mattinata."),
        "rain_afternoon": _sky("{t}, днём дождь.", "{t}, rain in the afternoon.", "{t}, pioggia nel pomeriggio."),
        "rain_evening": _sky("{t}, к вечеру дождь.", "{t}, rain by evening.", "{t}, pioggia in serata."),
        "rain_night": _sky("{t}, ночью дождь.", "{t}, rain overnight.", "{t}, pioggia nella notte."),
        "snow_soon": _sky("{t}, скоро снег.", "{t}, snow soon.", "{t}, tra poco neve."),
        "snow_from": _sky("{t}, снег с {time}.", "{t}, snow from {time}.", "{t}, neve dalle {time}."),
        "snow_morning": _sky("{t}, утром снег.", "{t}, snow in the morning.", "{t}, neve in mattinata."),
        "snow_afternoon": _sky("{t}, днём снег.", "{t}, snow in the afternoon.", "{t}, neve nel pomeriggio."),
        "snow_evening": _sky("{t}, к вечеру снег.", "{t}, snow by evening.", "{t}, neve in serata."),
        "snow_night": _sky("{t}, ночью снег.", "{t}, snow overnight.", "{t}, neve nella notte."),
        "storm_soon": _sky("{t}, скоро гроза.", "{t}, a thunderstorm soon.", "{t}, tra poco un temporale."),
        "storm_from": _sky("{t}, гроза с {time}.", "{t}, thunderstorms from {time}.", "{t}, temporali dalle {time}."),
        "storm_morning": _sky("{t}, утром гроза.", "{t}, thunderstorms in the morning.", "{t}, temporali in mattinata."),
        "storm_afternoon": _sky("{t}, днём гроза.", "{t}, thunderstorms in the afternoon.", "{t}, temporali nel pomeriggio."),
        "storm_evening": _sky("{t}, к вечеру гроза.", "{t}, thunderstorms by evening.", "{t}, temporali in serata."),
        "storm_night": _sky("{t}, ночью гроза.", "{t}, thunderstorms overnight.", "{t}, temporali nella notte."),
        "sky_clear": _sky("ясно", "clear", "sereno"), "sky_partly": _sky("местами облака", "some cloud", "qualche nuvola"),
        "sky_cloudy": _sky("облачно", "cloudy", "nuvoloso"), "sky_fog": _sky("туман", "fog", "nebbia"),
        "sky_drizzle": _sky("морось", "drizzle", "pioviggine"), "sky_rain": _sky("дождь", "rain", "pioggia"),
        "sky_ice": _sky("ледяной дождь", "freezing rain", "pioggia gelata"), "sky_snow": _sky("снег", "snow", "neve"),
        "sky_storm": _sky("гроза", "thunderstorms", "temporali"),
        "mark_rain": _sky("дождь с {time}", "rain from {time}", "pioggia dalle {time}"), "mark_snow": _sky("снег с {time}", "snow from {time}", "neve dalle {time}"),
        "mark_storm": _sky("гроза с {time}", "thunderstorms from {time}", "temporali dalle {time}"),
        "tomorrow": _sky("Завтра: {sky}. Максимум {hi}, минимум {lo}.", "Tomorrow: {sky}. High {hi}, low {lo}.", "Domani: {sky}. Massima {hi}, minima {lo}."),
        "range": _sky("Сегодня максимум {hi}, минимум {lo}.", "Today’s high {hi}, low {lo}.", "Oggi massima {hi}, minima {lo}."),
        "rem_none": _sky("Напоминаний на сегодня нет.", "No reminders for today.", "Nessun promemoria per oggi."),
        "rem_one": _sky("Одно напоминание, в {time}.", "One reminder, at {time}.", "Un promemoria, alle {time}."),
        "rem_few": _sky("{n} напоминания, первое в {time}.", "{n} reminders, the first at {time}.", "{n} promemoria, il primo alle {time}."),
        "rem_many": _sky("{n} напоминаний, первое в {time}.", "{n} reminders, the first at {time}.", "{n} promemoria, il primo alle {time}."),
        "rem_lots": _sky("Напоминаний сегодня: {n}, первое в {time}.", "Reminders today: {n}, the first at {time}.", "Promemoria di oggi: {n}, il primo alle {time}."),
        "shopping": _sky("В списке покупок строк: {n}.", "Lines on the shopping list: {n}.", "Righe nella lista della spesa: {n}."),
        "old": _sky("Это прогноз от {time}, новый получить не удалось.", "That is the forecast from {time}; I couldn’t get a newer one.", "Sono le previsioni delle {time}: non riesco ad averne di più recenti."),
        "no_net": _sky("Не удалось узнать погоду. Проверьте интернет.", "I couldn’t get the weather. Check the internet connection.", "Non riesco a sapere che tempo fa. Controlla la connessione."),
        "no_city": _sky("Город не выбран. Его можно указать на странице «Мой день».", "No city is chosen. You can set it on the My day page.", "Nessuna città scelta. Puoi indicarla nella pagina La mia giornata."),
        "not_found": _sky("Такой город не нашёлся.", "I couldn’t find that city.", "Non ho trovato questa città."),
        "bad_day": _sky("Прогноз есть только на семь дней, начиная с сегодняшнего.", "The forecast covers seven days, starting today.", "Le previsioni coprono sette giorni, a partire da oggi."),
        "again": _sky("Найдите город ещё раз.", "Search for the city again.", "Cerca di nuovo la città."),
        "empty": _sky("Пока рассказать нечего: город не выбран.", "Nothing to tell yet: no city is chosen.", "Ancora niente da dire: nessuna città scelta."),
    }

    def __init__(self, core):
        super().__init__(core)
        self.net, self.halt = threading.Lock(), threading.Event()
        self.found, self.others, self.failed, self.tried, self.busy, self.sent, self.times = {}, {}, False, 0.0, False, None, None
        st = self.load({})
        self.st = st if isinstance(st, dict) else {}
        try:                                # файл могли править руками: негодное просто не берём
            c = self.st.get("city")
            if c:
                self.st["city"] = dict(id=int(c["id"]), name=str(c["name"])[:80], region=str(c.get("region", ""))[:170], lat=float(c["lat"]), lon=float(c["lon"]))
                if self.st.get("data"):
                    self._weather(self.st["data"], time.time())
        except (LookupError, TypeError, ValueError, AttributeError, OverflowError):
            self.st.pop("data", None)
            if not isinstance(self.st.get("city"), dict) or not {"id", "name", "region", "lat", "lon"} <= set(self.st["city"]):
                self.st.pop("city", None)

    # ---------- прогноз ----------
    @staticmethod
    def _fresh(data, now):
        return bool(data) and 0 <= now - data["at"] < KEEP      # отрицательный возраст: часы перевели назад

    def refresh(self, force=False):
        """True, если прогноз свежий. Одновременно идёт не больше одного запроса; после сбоя — пауза."""
        with self.net:
            city, now = self.st.get("city"), time.time()
            if not city:
                return False
            if self._fresh(self.st.get("data"), now):
                return True
            if not force and 0 <= now - self.tried < RETRY:
                return False
            self.tried, data = now, None
            try:
                data = dict(W.forecast(city["lat"], city["lon"]), at=time.time())
            except NET as e:
                print("briefing:", type(e).__name__)
            with self.lock:
                if self.st.get("city") is not city:             # пока ждали ответ, выбрали другой город
                    return False
                self.failed = data is None
                if data:
                    self.st["data"] = data
                    self._keep()
            return bool(data)

    def _keep(self):
        try:
            self.save(self.st)
        except OSError as e:
            print("briefing:", e)

    def _tick(self):
        """Сеть и рассылка вне self.lock: push берёт общий замок программы."""
        self.refresh()
        self._ask_reminders()
        shot = json.dumps(self.snapshot(), sort_keys=True)
        if shot != self.sent:
            self.sent = shot
            self.push()

    def start(self):
        while not self.halt.is_set():
            try:
                self._tick()
            except Exception as e:
                print("briefing:", type(e).__name__, e)
            self.halt.wait(20)

    def stop(self):
        self.halt.set()

    # ---------- фразы ----------
    def deg(self, c):
        return rnd(c * 9 / 5 + 32 if self.get("units") == "f" else c)

    def phrase(self, key, **kw):
        return tidy(self.tr(key, **kw), self.lang)

    def _weather(self, data, now):
        """Фраза о погоде: сейчас и главное, что изменится до шести утра."""
        cur = W.current(data, now)
        if not cur:
            return ""
        t, at, kind = spoken(self.deg(cur["temp"]), self.lang), W.clock(data, now), W.wet(cur["code"])
        limit = at.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(hours=30 if at.hour >= 6 else 24)
        rest = [(h, W.wet(c)) for h, _t, c in W.ahead(data, now) if h <= limit]
        if kind:
            dry = next((a[0] for a, b in zip(rest, rest[1:]) if not a[1] and not b[1]), None)     # один сухой час ещё не конец дождя
            if dry:
                return self.phrase("end_" + kind, t=t, time=hm(dry))
        else:
            for h, k in rest:
                if k:
                    part = lambda x: ("night", "morning", "afternoon", "evening")[x.hour // 6]
                    when = "soon" if (h - at).total_seconds() <= 3600 else "from" if part(h) == part(at) and h.date() == at.date() else part(h)
                    return self.phrase(f"{k}_{when}", t=t, time=hm(h))
        return self.phrase("now_" + W.sky(cur["code"]), t=t)

    def _ask_reminders(self):
        """Обновить список напоминаний. Только не из snapshot: там уже взят общий замок программы, а здесь нужен замок
        соседа, который сам мог ждать общий, — оба замерли бы навсегда. Поэтому снимок берёт готовый список."""
        f = getattr(self.core, "features", {}).get("reminders")
        try:
            self.times = [t for t in map(moment, f.upcoming(50) or []) if t] if f else None
        except Exception as e:              # чужая ошибка не должна оставить без погоды
            print("briefing, reminders:", type(e).__name__, e)
            self.times = None

    def _reminders(self, now):
        """Сколько напоминаний осталось сегодня. Пусто, если узнать не у кого."""
        if self.times is None:
            return ""
        today = dt.datetime.fromtimestamp(now).date()
        times = [t for t in self.times if t.date() == today and t.timestamp() >= now - 60]
        n = len(times)
        if not n:
            return self.phrase("rem_none")
        key = "rem_lots" if n > 20 else "rem_" + plural(n, self.lang)
        return self.phrase(key, n=str(n) if n > 20 else words(n, self.lang), time=hm(min(times)))

    def _shopping(self):
        """Только для голоса и модели: на странице сам список лежит ниже."""
        try:
            f = self.core.features.get("notebook")
            n = sum(not x.get("done") for l in f.snapshot()["lists"] if l["id"] == "shopping" for x in l["items"]) if f else 0
        except Exception as e:
            print("briefing, notebook:", type(e).__name__)
            n = 0
        return self.phrase("shopping", n=n) if n else ""

    def sentences(self, now=None):
        now = now or time.time()
        data = self.st.get("data")
        return [s for s in (self._weather(data, now) if data else "", self._reminders(now)) if s]

    def _old(self, now):
        data = self.st.get("data")
        if not data or self._fresh(data, now):
            return ""
        return self.phrase("old", time=dt.datetime.fromtimestamp(data["at"]).strftime("%d.%m, %H:%M" if now - data["at"] > 43200 else "%H:%M"))

    # ---------- страница ----------
    def snapshot(self):
        now, data, city = time.time(), self.st.get("data"), self.st.get("city")
        out = dict(lang=self.lang, units=self.get("units"), city=city and dict(name=city["name"], region=city["region"]), text=self.sentences(now),
                   at=data["at"] if data else None, failed=self.failed, busy=self.busy, line=None, days=[], current=None)
        if data:
            at, cur = W.clock(data, now), W.current(data, now)
            today = W.day(data, at.date()) or {}
            if cur:
                out["current"] = dict(cur, sunrise=today.get("rise"), sunset=today.get("set"))
            out["line"] = self._line(data, at, cur)
            for i in (1, 2, 3):
                d = W.day(data, at.date() + dt.timedelta(days=i))
                if d:
                    out["days"].append(dict(date=d["date"], sky=self.tr("sky_" + W.sky(d["code"])), lo=self.deg(d["lo"]), hi=self.deg(d["hi"])))
        return out

    def _line(self, data, at, cur):
        hours = [(dt.datetime.fromisoformat(t), v, c) for t, v, c in data["hours"] if t.startswith(at.date().isoformat())]
        if len(hours) < 2 or not cur:
            return None
        x = lambda t: round(t.hour + t.minute / 60, 2)
        here = [x(at), cur["temp"]]
        pts = sorted([[x(t), v] for t, v, _c in hours if abs(x(t) - here[0]) > .5] + [here])      # соседний час убираем, иначе у «сейчас» зубец
        spells = []
        for t, _v, c in hours:
            if W.wet(c):
                if spells and spells[-1][1] == t.hour:
                    spells[-1][1] = t.hour + 1
                else:
                    spells.append([t.hour, t.hour + 1])
        start = None
        if not W.wet(cur["code"]):
            start = next((dict(h=t.hour, text=tidy(self.tr("mark_" + W.wet(c), time=hm(t)), self.lang)) for t, _v, c in hours if t > at and W.wet(c)), None)
        lo, hi = min(pts, key=lambda p: p[1]), max(pts, key=lambda p: p[1])
        show = lambda p: dict(h=p[0], t=p[1], n=self.deg(p[1]))
        return dict(points=pts, now=show(here), lo=show(lo), hi=show(hi), start=start, wet=spells)

    def do_search(self, q=""):
        from ..core import Refused
        q = " ".join(q.split())[:80] if isinstance(q, str) else ""
        if len(q) < 2:
            return dict(list=[])
        try:
            found = W.search(q, self.lang)
        except NET:
            raise Refused(self.tr("no_net"))
        self.found = {c["id"]: c for c in found}
        return dict(list=[dict(id=c["id"], name=c["name"], region=c["region"]) for c in found])

    def do_choose(self, id=0):
        from ..core import Refused
        city = self.found.get(id) if isinstance(id, int) else None
        if not city:
            raise Refused(self.tr("again"))
        with self.lock:
            if (self.st.get("city") or {}).get("id") != city["id"]:
                self.st.pop("data", None)
            self.st["city"], self.failed, self.busy = dict(city), False, True
            self._keep()
        self.push()
        self.core.bg(self._load_now)

    def do_retry(self):
        if self.st.get("city") and not self.busy:
            self.busy = True
            self.push()
            self.core.bg(self._load_now)

    def _load_now(self):
        try:
            self.refresh(force=True)
        finally:
            self.busy = False
            self.push()

    def do_forget(self):
        with self.lock:
            self.st.pop("city", None)
            self.st.pop("data", None)
            self.failed = False
            self._keep()
        self.push()

    def do_look(self):
        """Сменились язык, единицы или напоминания: пересказать заново, без сети."""
        self._ask_reminders()
        self.push()

    # ---------- голос и модель ----------
    def _known(self, text):
        low = re.sub(r"[^\w]+", " ", text.lower()).strip()
        name = re.sub(r"[^\w]+", " ", self.core.name.lower()).strip()
        if name and low.startswith(name + " "):
            low = low[len(name) + 1:]
        low = re.sub(r" (пожалуйста|please|per favore|per piacere)$", "", low)
        return "day" if DAY.fullmatch(low) else "next" if NEXT.fullmatch(low) else "now" if SKY.fullmatch(low) else None

    def match(self, text):
        kind = self._known(text)
        if not kind or kind != "day" and not self.st.get("city"):
            return False
        if self.st.get("city"):
            self.refresh()
        said = self.day_text() if kind == "day" else self._forecast_text(1 if kind == "next" else 0)
        if not said:
            return False
        self.say(said)
        return True

    def _forecast_text(self, ahead):
        now, data = time.time(), self.st.get("data")
        d = data and W.day(data, W.clock(data, now).date() + dt.timedelta(days=ahead))
        if not d:
            return self.tr("no_net")
        kw = dict(hi=spoken(self.deg(d["hi"]), self.lang), lo=spoken(self.deg(d["lo"]), self.lang))
        said = [self.phrase("tomorrow", sky=self.tr("sky_" + W.sky(d["code"])), **kw)] if ahead else [self._weather(data, now), self.phrase("range", **kw)]
        return " ".join(s for s in said + [self._old(now)] if s)

    def day_text(self):
        """Сводка для голоса; пустая строка, если рассказывать нечего."""
        self._ask_reminders()
        now = time.time()
        return " ".join(s for s in self.sentences(now) + [self._shopping(), self._old(now)] if s)

    def online(self):
        return ["weather"] if self.st.get("city") else []

    def hello(self):
        """Сводка к первому приветствию дня, если это включено. Второй раз за день — пустая строка."""
        today = dt.date.today().isoformat()
        with self.lock:
            if not self.get("hello") or self.st.get("hello") == today:
                return ""
        self.refresh()
        said = self.day_text()
        with self.lock:
            if not said or self.st.get("hello") == today:
                return ""
            self.st["hello"] = today
            self._keep()
        return said

    def tool_day_briefing(self, a):
        self.refresh()
        return self.ok(self.day_text() or self.tr("empty"))

    def tool_weather(self, a):
        name = " ".join(str(a.get("city") or "").split())[:80]
        own = self.st.get("city")
        if not name and not own:
            return self.fail(self.tr("no_city"))
        now = time.time()
        if own and name.lower() in ("", own["name"].lower()):
            self.refresh()
            place, data = own, self.st.get("data")
        else:
            place, data = self.others.get(name.lower(), (None, None))
            if not self._fresh(data, now):
                try:
                    found = W.search(name, self.lang, 1)
                    if not found:
                        return self.fail(self.tr("not_found"))
                    place = found[0]
                    data = dict(W.forecast(place["lat"], place["lon"]), at=time.time())
                except NET:
                    return self.fail(self.tr("no_net"))
                if len(self.others) >= 20:
                    self.others.clear()
                self.others[name.lower()] = (place, data)
        if not data:
            return self.fail(self.tr("no_net"))
        at = W.clock(data, now)
        date = pick_day(a.get("day"), at.date())
        d = date and W.day(data, date)
        if not d:
            return self.fail(self.tr("bad_day"))
        u = "°F" if self.get("units") == "f" else "°C"
        sky = lambda c: self.STR["sky_" + W.sky(c)]["en"]
        out = [f"{place['name']}, {place['region']}, {date:%A} {date.isoformat()}: {sky(d['code'])}, low {self.deg(d['lo'])}{u}, high {self.deg(d['hi'])}{u}, precipitation {d['sum']:.1f} mm."]
        if date == at.date():
            cur = W.current(data, now)
            if cur:
                out.append(f"Now ({hm(at)} local time): {self.deg(cur['temp'])}{u}, {sky(cur['code'])}.")
        hours = [f"{t[11:16]} {self.deg(v)}{u} {sky(c)}" for t, v, c in data["hours"] if t.startswith(date.isoformat()) and int(t[11:13]) % 3 == 0]
        out.append("By hour: " + "; ".join(hours) + ".")
        if not self._fresh(data, now):
            out.append(f"This forecast is {int((now - data['at']) / 60)} minutes old, there is no newer one.")
        return self.ok(" ".join(out))


def moment(x):
    """Время напоминания из записи другого дополнения: datetime, секунды эпохи или ISO, под любым из обычных имён."""
    v = next((x[k] for k in ("at", "due", "next", "when", "time", "ts") if x.get(k)), None) if isinstance(x, dict) else x
    try:
        if isinstance(v, (str, dt.datetime)):
            t = dt.datetime.fromisoformat(v) if isinstance(v, str) else v
            return t.astimezone().replace(tzinfo=None) if t.tzinfo else t
        return dt.datetime.fromtimestamp(v) if v and not isinstance(v, bool) else None
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def pick_day(v, today):
    """today, tomorrow, день недели, YYYY-MM-DD или число дней вперёд -> дата."""
    s = str(v if v is not None else "").strip().lower()
    if s in ("", "today", "now", "0"):
        return today
    if s == "tomorrow":
        return today + dt.timedelta(days=1)
    if s in WEEK:
        return today + dt.timedelta(days=(WEEK.index(s) - today.weekday()) % 7)
    if s.isascii() and s.isdigit() and len(s) == 1:
        return today + dt.timedelta(days=int(s))
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None
