"""Напоминания: понимает время словами на трёх языках, переживает перезапуск, сон и перевод часов.

Время хранится по местным часам («в 9» остаётся девятью часами и после перехода на летнее время), а «через 20 минут»
считается по настоящим секундам. Повтор — отдельная запись: когда она срабатывает, рядом появляется разовая копия,
поэтому «отложить» и «готово» не сбивают расписание.
"""
import calendar
import datetime as dt
import os
import re
import sys
import threading
import time

from . import Base

REPEATS = ("daily", "weekdays", "weekly")
MAX_ITEMS, MAX_TEXT, MAX_YEARS = 500, 300, 10
AWAY = 60                   # опоздание при запуске, после которого это уже «пока меня не было»
NAP = 15                    # дольше не спим: после сна компьютера или перевода часов ожидание было бы неверным


# ---------- время ----------
def _shift(d, seconds=0.0):
    """Сдвиг на настоящие секунды; заодно несуществующее время (02:30 в ночь перевода часов) становится настоящим."""
    u = d.astimezone(dt.timezone.utc) + dt.timedelta(seconds=seconds)
    return u.astimezone(d.tzinfo) if d.tzinfo else u.astimezone().replace(tzinfo=None)


def _months(day, n):
    y, m = divmod(day.year * 12 + day.month - 1 + n, 12)
    return day.replace(year=y, month=m + 1, day=min(day.day, calendar.monthrange(y, m + 1)[1]))


def _at(day, h, m, now):
    return _shift(dt.datetime.combine(day, dt.time(h, m), now.tzinfo))


def next_at(at, repeat, now, clock=None):
    """Следующий раз строго позже at и now. clock — (час, минута) по расписанию: само at могло сдвинуться при переводе часов."""
    h, m = clock or (at.hour, at.minute)
    day = max(at.date() + dt.timedelta(days=1), now.date())
    for _ in range(15):
        if (repeat == "daily" or repeat == "weekdays" and day.weekday() < 5 or repeat == "weekly" and day.weekday() == at.weekday()):
            d = _at(day, h, m, now)
            if d.timestamp() > now.timestamp():
                return d
        day += dt.timedelta(days=1)
    raise ValueError(repeat)


# ---------- числа словами ----------
def _numbers():
    out = {}
    ru = "один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
    en = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    it = "uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove".split()
    for words in (ru, en, it):
        out.update({w: i for i, w in enumerate(words, 1)})
    for n, r, e, i in ((20, "двадцать", "twenty", "venti"), (30, "тридцать", "thirty", "trenta"), (40, "сорок", "forty", "quaranta"), (50, "пятьдесят", "fifty", "cinquanta")):
        out.update({r: n, e: n, i: n})
        for k in range(1, 10):
            out[f"{r} {ru[k - 1]}"] = out[f"{e} {en[k - 1]}"] = out[f"{e}-{en[k - 1]}"] = n + k
            out[(i[:-1] if k in (1, 8) else i) + it[k - 1]] = n + k
        out[i + "tré"] = n + 3
    out.update({"одну": 1, "одна": 1, "две": 2, "двадцать одну": 21, "двадцать две": 22, "тридцать две": 32, "un": 1, "una": 1, "un'": 1, "a": 1, "an": 1,
                "пару": 2, "a couple of": 2, "a couple": 2, "un paio di": 2, "un paio d'": 2})
    return out


NUM = _numbers()


def _alt(words):
    return "|".join(sorted(map(re.escape, words), key=len, reverse=True))


def _n(s):
    return NUM[s] if s in NUM else float(s.replace(",", "."))


HOURS = _alt(w for w, n in NUM.items() if n <= 23 and w not in ("a", "an", "un", "un'", "una", "uno", "один", "одну", "одна") and not w.startswith(("пар", "a c", "un p")))
MINS = _alt(w for w, n in NUM.items() if 10 <= n <= 59)

# ---------- «через …» ----------
UNITS = (("s", r"секунд[уы]?|сек|seconds?|secs?|second[oi]"), ("m", r"минут(?:[уы]|ок|ку)?|мин|minutes?|mins?|minut[oi]"),
         ("h", r"час(?:а|ов|ик)?|ч|hours?|hrs?|h|or[ae]"), ("d", r"день|дн(?:я|ей)|сутки|суток|days?|giorn[oi]"),
         ("w", r"недел[юи]|недель|weeks?|settiman[ae]"), ("M", r"месяц(?:а|ев)?|months?|mes[ei]"), ("y", r"год(?:а)?|лет|years?|ann[oi]"))
UNIT = "|".join(f"(?P<{k}>{v})" for k, v in UNITS)
SPECIAL = (("полчас(?:а|ика)", 1800), (r"полтора\s+часа", 5400), (r"полторы\s+минуты", 90), (r"четверть\s+часа", 900), (r"half\s+an?\s+hour|half\s+hour", 1800),
           (r"an?\s+hour\s+and\s+a\s+half", 5400), (r"(?:a\s+)?quarter\s+of\s+an\s+hour", 900), (r"mezz'?\s?ora|mezza\s+ora", 1800), (r"(?:tre\s+quarti)\s+d'ora", 2700), (r"un\s+quarto\s+d'ora", 900))
SPECIAL = [(re.compile(rf"(?:{p})\b"), n) for p, n in SPECIAL]
PART_RX = re.compile(rf"(?:(?P<n>\d{{1,4}}(?:[.,]\d+)?|\b(?:{_alt(NUM)}))(?P<half>\s+(?:с\s+половиной|and\s+a\s+half))?\s*)?(?:{UNIT})\b(?P<tail>\s+(?:с\s+половиной|and\s+a\s+half|e\s+mezz[ao])\b)?")
JOIN = re.compile(r"\s*(?:,\s*|\b(?:и|and|e)\s+|\s)\s*")
SECS = {"s": 1, "m": 60, "h": 3600}


def _duration(s, i):
    """Длительность с места i -> (конец, секунды, дни, месяцы) или None."""
    sec = days = months = 0
    end, first = None, True
    while True:
        at = i
        if not first:
            j = JOIN.match(s, i)
            if not j:
                break
            at = j.end()
        for rx, n in SPECIAL if first else ():
            if m := rx.match(s, at):
                sec += n
                break
        else:
            m = PART_RX.match(s, at)
            if not m or not first and not m["n"]:
                break
            n = (_n(m["n"]) if m["n"] else 1) + (.5 if m["half"] or m["tail"] else 0)
            u = next(k for k, _ in UNITS if m[k])
            if u in SECS:
                sec += n * SECS[u]
            elif u in "dw":
                x = n * (7 if u == "w" else 1)
                days, sec = days + int(x), sec + (x % 1) * 86400
            elif n != int(n):
                return None
            else:
                months += int(n) * (12 if u == "y" else 1)
        i = end = m.end()
        first = False
    if end is None or not (sec or days or months) or days > 3660 or months > 120 or sec > 3660 * 86400:
        return None
    return end, sec, days, months


# ---------- слова времени ----------
WD = (("понедельник", "понедельника", "понедельникам", "monday", "mon", "lunedi"), ("вторник", "вторника", "вторникам", "tuesday", "tue", "martedi"),
      ("среду", "среды", "средам", "среда", "wednesday", "wed", "mercoledi"), ("четверг", "четверга", "четвергам", "thursday", "thu", "giovedi"),
      ("пятницу", "пятницы", "пятницам", "пятница", "friday", "fri", "venerdi"), ("субботу", "субботы", "субботам", "суббота", "saturday", "sabato"),
      ("воскресенье", "воскресенья", "воскресеньям", "sunday", "domenica"))
WDAY = {w: i for i, ws in enumerate(WD) for w in ws}
WDAY.update({w[:-1] + "ì": i for w, i in list(WDAY.items()) if w.endswith("edi") or w == "venerdi"})
WDS = {"mondays": 0, "tuesdays": 1, "wednesdays": 2, "thursdays": 3, "fridays": 4, "saturdays": 5, "sundays": 6}
D = _alt(WDAY)
MONTHS = (("января", "january", "jan", "gennaio"), ("февраля", "february", "feb", "febbraio"), ("марта", "march", "mar", "marzo"), ("апреля", "april", "apr", "aprile"),
          ("мая", "may", "maggio"), ("июня", "june", "jun", "giugno"), ("июля", "july", "jul", "luglio"), ("августа", "august", "aug", "agosto"),
          ("сентября", "september", "sept", "sep", "settembre"), ("октября", "october", "oct", "ottobre"), ("ноября", "november", "nov", "novembre"), ("декабря", "december", "dec", "dicembre"))
MONTH = {w: i for i, ws in enumerate(MONTHS, 1) for w in ws}
MO = _alt(MONTH)

PARTS = {"morn": r"утра|утром|(?:in\s+the\s+)morning|a\.?m\b\.?|(?:di|della)\s+mattina|del\s+mattino", "day": r"дня|днем|in\s+the\s+afternoon|(?:del|di)\s+pomeriggio",
         "pm": r"p\.?m\b\.?", "eve": r"вечера|вечером|in\s+the\s+evening|(?:di|della)\s+sera", "night": r"ночи|ночью|at\s+night|(?:di|della)\s+notte"}
P = "(?:\\s*(?:" + "|".join(f"(?P<{k}>{v})" for k, v in PARTS.items()) + r")(?!\w))"
AFTER = {"morn": "утром|morning|mattina", "day": "днем|afternoon|pomeriggio", "eve": "вечером|evening|sera", "night": "ночью|night|notte"}
Q = r"(?:\s+(?:" + "|".join(f"(?P<{k}>{v})" for k, v in AFTER.items()) + r")(?!\w))?"
B, E = r"(?<![\w.:/-])", r"(?!\w)"
# «в 5 раз», «at 9 percent», «в 9-10»: число после предлога, но не время
NOT_TIME = rf"(?!\s*(?:%|°|[-–/]\s*\d|[.,:]\d|\d)|\s*-?(?:го|м|й|ой|ом|th|st|nd|rd)\b|\s+(?:{MO})\b|\s+(?:процент|раз|км\b|кг\b|градус|числ|год|лет\b|дн|недел|месяц|минут|мин\b|секунд|метр|percent|per\s|times\b|degree|km\b|kg\b|miles?\b|minut|min\b|second|day|week|month|volt[ae]\b|gradi\b|giorn|settiman|mes[ei]\b))"
PRE = r"(?:в|во|к|ко|at|by|@|alle(?:\s+ore)?|all'|ore|per\s+le|dalle)"


def _rx(p):
    return re.compile(p)


T_COLON = _rx(rf"(?<![\d.:/,])(?:(?<!\w)(?:{PRE}|на)\s*)?(?P<h>\d{{1,2}}):(?P<m>\d{{2}})(?![\d:]){P}?")
T_PRE = _rx(rf"{B}{PRE}\s*(?P<h>\d{{1,2}}|(?:{HOURS})\b)(?:[.](?P<m>\d{{2}})(?![\d.])|\s+(?P<mw>{MINS})\b(?!\s+(?:минут|minut)))?"
            rf"(?P<unit>\s*(?:час(?:а|ов)?\b|ч\b|o'clock\b|h\b))?(?:\s+(?P<mu>\d{{1,2}})\s+минут[уы]?\b)?"
            rf"(?:\s+e\s+(?P<ih>mezz[ao]|un\s+quarto|\d{{1,2}}|(?:{MINS}))\b|\s+meno\s+(?P<im>un\s+quarto|\d{{1,2}}|(?:{MINS}))\b)?(?:{P}|{NOT_TIME})")
T_PART = _rx(rf"{B}(?:(?:на|for|by)\s+)?(?P<h>\d{{1,2}}|(?:{HOURS})\b)(?:[.](?P<m>\d{{2}}))?(?P<unit>\s*(?:час(?:а|ов)\b|o'clock\b))?{P}")
T_CLOCK = _rx(rf"{B}(?:(?:на|for)\s+)?(?P<h>\d{{1,2}}|(?:{HOURS})\b)\s+(?:часов|часа|o'clock)\b(?:\s+(?P<mu>\d{{1,2}})\s+минут[уы]?\b)?")
T_ONE = _rx(rf"{B}(?:(?<!раз )(?<!раза )(?<!км )(?<!\d )в\s+час|all'\s?una(?:\s+e\s+(?P<ih>mezz[ao]|un\s+quarto|\d{{1,2}}|(?:{MINS}))\b)?){E}{P}?")
T_HALF_RU = _rx(rf"{B}(?:в\s+)?(?:половин[еу]|пол)\s?(?P<o>первого|второго|третьего|четвертого|пятого|шестого|седьмого|восьмого|девятого|десятого|одиннадцатого|двенадцатого)\b{P}?")
T_TO_RU = _rx(rf"{B}без\s+(?P<q>четверти|пяти|десяти|пятнадцати|двадцати\s+пяти|двадцати|\d{{1,2}})(?:\s+минут)?\s+(?P<h>\d{{1,2}}|час|(?:{HOURS}))\b{P}?")
T_PAST_EN = _rx(rf"{B}(?:at\s+)?(?P<q>half|(?:a\s+)?quarter|\d{{1,2}}|(?:{MINS})|five)\s+(?P<w>past|to)\s+(?P<h>\d{{1,2}}|one|(?:{HOURS}))\b(?:{P}|{NOT_TIME})")
T_NOON = _rx(rf"{B}(?:(?:в|к|at|by|a|per)\s+)?(?:(?P<noon>полдень|полудню|noon|midday|mezzogiorno)|(?P<mid>полночь|полуночи|midnight|mezzanotte))(?:\s+e\s+(?P<ih>mezz[ao]|un\s+quarto))?{E}")
ORD = "первого второго третьего четвертого пятого шестого седьмого восьмого девятого десятого одиннадцатого двенадцатого".split()
GEN = {"четверти": 15, "пяти": 5, "десяти": 10, "пятнадцати": 15, "двадцати": 20, "двадцати пяти": 25}

R_WORDS = (("weekdays", rf"каждый\s+(?:будний|рабочий)\s+день|(?:по|в)\s+будн(?:ям|и)(?:\s+дням)?|по\s+рабочим\s+дням|с\s+понедельника\s+по\s+пятницу|(?:every|each)\s+(?:week\s?day|working\s+day|work\s?day)|(?:on\s+)?weekdays|(?:from\s+)?monday\s+(?:to|through)\s+friday|(?:ogni|nei|tutti\s+i)\s+giorn[oi]\s+(?:ferial[ei]|lavorativ[oi])|dal\s+luned[iì]\s+al\s+venerd[iì]"),
           ("daily", rf"(?:каждый\s+день|ежедневно|(?:every|each)\s+day|everyday|daily(?=\s+(?:at|in)\b|[\s,.]*$|\s+\d)|ogni\s+giorno|tutti\s+i\s+giorni)|(?:кажд(?:ое|ый|ую)|every|each|ogni|tutte\s+le)\s+(?:(?P<morn>утро|morning|mattin[ae])|(?P<day>afternoon|pomeriggio)|(?P<eve>вечер|evening|ser[ae])|(?P<night>ночь|night|nott[ei]))"),
           ("weekly", rf"(?:кажд(?:ый|ую|ое)|every|each|ogni|tutt[ie]\s+(?:i|le))\s+(?P<wd>{D})|по\s+(?P<wd2>{D})|(?:on\s+)?(?P<wds>{_alt(WDS)})|(?:каждую\s+неделю|еженедельно|раз\s+в\s+неделю|every\s+week|each\s+week|once\s+a\s+week|weekly(?=\s+(?:on|at)\b|[\s,.]*$)|ogni\s+settimana|una\s+volta\s+(?:a|alla)\s+settimana)(?:,?\s+(?:по|в|во|on|di|il)?\s*(?P<wd3>{D}))?"))
R_WORDS = [(k, _rx(rf"{B}(?:{p}){E}{Q if k == 'weekly' else ''}")) for k, p in R_WORDS]
# повторы, которых у нас нет: пусть ответит модель, а не поставится разовое напоминание
OTHER_REPEAT = _rx(rf"{B}(?:кажд\w+\s+(?:\d|втор\w+|треть\w+|месяц|год|час|минут|полчаса|выходн|квартал|{_alt(w for w in NUM if len(w) > 2)})|раз\s+в\s+|по\s+выходным|ежемесячно|ежегодно|ежечасно|"
                   rf"(?:every|each)\s+(?:\d|other|second|month|year|hour|minute|weekend|half|quarter|{_alt(w for w in NUM if len(w) > 2)})|(?:once|twice)\s+a\s|on\s+weekends|monthly\b|yearly\b|hourly\b|"
                   rf"ogni\s+(?:\d|mese|anno|ora|minuto|mezz|weekend|fine|altro|due|tre|quattro|cinque|dieci|quindici)|tutti\s+(?:i\s+mesi|gli\s+anni|i\s+weekend)|tutte\s+le\s+ore|una\s+volta\s+al)")
MORE_DAYS = _rx(rf"\s*(?:,|и|and|e|&|\+)\s*(?:on\s+|по\s+|в\s+|il\s+)?(?:{D}|{_alt(WDS)}){E}")
# день назван, но не точно: угадывать нельзя
VAGUE = _rx(rf"{B}(?:на\s+(?:следующей|этой|той)\s+неделе|в\s+(?:следующем|этом|конце|начале)\b|на\s+выходных|в\s+выходные|(?:{_alt(ORD)}|двадцать\s+\w+го|тридцать?\s*\w*го)\s+(?:числа|{MO})|вчера|позавчера|"
            rf"next\s+(?:week|month|year|weekend)|(?:this|on\s+the|at\s+the)\s+weekend|(?:end|beginning)\s+of\s+the\s+(?:day|week|month|year)|yesterday|(?:la\s+)?(?:settimana|prossima\s+settimana)\s+prossima|la\s+prossima\s+settimana|(?:il\s+)?mese\s+prossimo|"
            rf"(?:nel|il|questo)\s+(?:weekend|fine\s+settimana)|fine\s+(?:mese|settimana)|ieri){E}")
NEXT_WEEK = _rx(rf"{B}(?:на\s+следующей\s+неделе|next\s+week|la\s+settimana\s+prossima|la\s+prossima\s+settimana|della\s+(?:settimana\s+prossima|prossima\s+settimana)){E}")
START = r"(?:(?:начиная\s+)?со?\s+|(?:starting|beginning|from)(?:\s+(?:on|from))?\s+|a\s+partire\s+da(?:l|lla)?\s+)"
D_WORD = _rx(rf"{B}{START}?(?:(?P<d2>послезавтра|(?:the\s+)?day\s+after\s+tomorrow|dopodomani)|(?P<d1>завтра|tomorrow|domani)|(?P<d1m>domattina)|(?P<d0>сегодня|today|oggi)|(?P<ton>tonight|stasera)|(?P<tonm>stamattina|this\s+morning)|(?P<tonn>stanotte)|(?P<tona>this\s+afternoon)|(?P<tone>this\s+evening)){E}(?!'){Q}")
D_DAY = _rx(rf"{B}(?P<pre>{START}|(?:в|во|on)\s+)?(?P<adj>эт(?:от|у|о)|следующ(?:ий|ую|ее)|ближайш(?:ий|ую|ее)|this|next|(?:il\s+)?prossim[oa]|quest[oa])?\s*(?P<wd>{D}){E}(?P<post>\s+prossim[oa])?{Q}")
D_DM = _rx(rf"{B}{START}?(?:on\s+)?(?:the\s+|il\s+|l')?(?P<d>\d{{1,2}}|primo)(?:-?(?:го|е|st|nd|rd|th)|[º°])?\s+(?:of\s+)?(?P<mo>{MO}){E}(?:,?\s+(?P<y>\d{{4}})(?:\s*(?:года|г\.?))?(?![\d:]))?{Q}")
D_MD = _rx(rf"{B}{START}?(?:on\s+)?(?P<mo>{MO})\s+(?:the\s+)?(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?![\w:]|\.\d)(?:,?\s+(?P<y>\d{{4}})(?![\d:]))?{Q}")
D_ISO = _rx(r"(?<!\d)(?P<y>\d{4})-(?P<m2>\d{2})-(?P<d>\d{2})(?!\d)t?")
D_NUM = _rx(r"(?<![\d.:/,])(?P<d>\d{1,2})(?:\.(?P<m2>\d{2})(?:\.(?P<y>\d{4}|\d{2}))?|/(?P<m3>\d{1,2})(?:/(?P<y3>\d{4}|\d{2}))?)(?![\d:/]|\.\d)")
D_OF = _rx(rf"{B}(?:(?P<d>\d{{1,2}})(?:-?го)?\s+числа|(?P<dg>\d{{1,2}})-го|on\s+the\s+(?P<de>\d{{1,2}})(?:st|nd|rd|th)|il\s+(?:giorno\s+)?(?P<di>\d{{1,2}})){E}{Q}")
D_PART = _rx(rf"{B}(?:(?P<morn>утром|in\s+the\s+morning|di\s+mattina)|(?P<day>днем|in\s+the\s+afternoon|nel\s+pomeriggio)|(?P<eve>вечером|in\s+the\s+evening|di\s+sera)|(?P<night>ночью|at\s+night|di\s+notte)){E}")
IN = _rx(rf"{B}(?:через|спустя|in|within|tra|fra)\s+")
FROM_NOW = _rx(r"\s+from\s+now\b")
ABOUT = _rx(r"(?:^|\s)(?:на|для|к|про|о|об|за|с|со|от|до|for|about|of|until|till|before|by|from|the|per|di|del|della|su|entro|fino\s+a|da)\s*$")
LINK = _rx(r"(?:^|(?<=\s))(?:на|for|on|per|di|il|в)\s+$")

# «в 9 и в 21», «в субботу и воскресенье»: одной записью это не поставить, пусть модель сделает несколько
SEVERAL = _rx(r"\s*(?:и|или|and|or|ed?|o|&)\s+(?:(?:в|во|on|il)\s+)?")
MORE_TIMES = _rx(r"\s*(?:и|или|and|or|&)\s+\d{1,2}(?=\s*[.!?]*$)")
# «за 10 минут до встречи в 15:00», «10 minutes before 5pm»: названо время события, а не напоминания
_U = "|".join(v for _, v in UNITS)
BEFORE = _rx(rf"{B}за\s+(?:[\w,.]+\s+){{0,3}}?(?:{_U}|полчаса)\s+до(?!\w)|(?<!\w)(?:{_U})\s+(?:before|prima)(?!\w)")
# «через минут пять»: число после слова, иначе вышла бы одна минута
TURNED = _rx(rf"{B}(?:через|спустя)\s+(?:секунд|минут|часа|часов|дня|дней|недели|недель|месяца|месяцев)\s+(?:\d|(?:{_alt(NUM)})(?!\w))")

# «в 9 вечера, что завтра экзамен»: после «что» — уже содержание, его дни и часы ничего не назначают
CLAUSE = _rx(r"(?<!\w)(?:что|that|che)(?!\w)")
SPOKEN_DAY = _rx(rf"{B}(?:(?:двадцать|тридцать)\s+(?:перв|втор|четверт|пят|шест|седьм|восьм|девят)ого|двадцать\s+третьего|(?:twenty|thirty)[\s-]+(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)){E}")


def _part(m):
    g = m.groupdict()
    return next((k for k in ("morn", "day", "pm", "eve", "night") if g.get(k)), None)


def _low(text):
    """Та же строка для поиска: длина не меняется, поэтому найденные места верны и для исходного текста."""
    return "".join({"ё": "е", "’": "'", "‘": "'", "`": "'"}.get(c, " " if c.isspace() else c) for c in (x.lower() if len(x.lower()) == 1 else x for x in text))


def _times(s):
    out = []

    def add(m, h, mi, fixed=False, exact=False):
        if any(m.start() < x["e"] and x["s"] < m.end() for x in out):
            return
        if 0 <= h <= 24 and 0 <= mi <= 59 and not (h == 24 and mi):
            out.append(dict(s=m.start(), e=m.end(), h=int(h), m=int(mi), part=_part(m), fixed=fixed or h > 12 or h == 0, exact=exact))

    def extra(v):
        return 0 if not v else 30 if v.startswith("mezz") else 15 if "quarto" in v else int(_n(v))
    for m in T_NOON.finditer(s):
        add(m, 12 if m["noon"] else 24, 0 if m["mid"] else extra(m["ih"]), True)
    for m in T_HALF_RU.finditer(s):
        add(m, ORD.index(m["o"]) or 12, 30)
    for m in T_TO_RU.finditer(s):
        q = " ".join(m["q"].split())
        h = 1 if m["h"] == "час" else int(_n(m["h"]))
        add(m, (h - 1) or 12, 60 - int(GEN.get(q) or _n(q)))
    for m in T_PAST_EN.finditer(s):
        q = 30 if m["q"] == "half" else 15 if "quarter" in m["q"] else int(_n(m["q"]))
        h = int(_n(m["h"]))
        add(m, h if m["w"] == "past" else (h - 1) or 12, q if m["w"] == "past" else 60 - q)
    for m in T_COLON.finditer(s):
        add(m, int(m["h"]), int(m["m"]), m["h"][0] == "0", True)
    for m in T_ONE.finditer(s):
        add(m, 1, extra(m["ih"]))
    for m in T_PRE.finditer(s):
        h, mi = int(_n(m["h"])), int(m["m"] or m["mu"] or (_n(m["mw"]) if m["mw"] else 0))
        if m["im"]:
            h, mi = (h - 1) or 12, 60 - extra(m["im"])
        add(m, h, mi or extra(m["ih"]), m["h"][0] == "0", bool(m["m"]))
    for m in T_PART.finditer(s):
        if m["day"] == "дня" and not m["unit"] and not m[0].startswith("на "):
            continue                        # «3 дня» — это срок, а не три часа дня
        add(m, int(_n(m["h"])), int(m["m"] or 0))
    for m in T_CLOCK.finditer(s):
        add(m, int(_n(m["h"])), int(m["mu"] or 0))
    return sorted(out, key=lambda x: x["s"])


def _date(y, m, d):
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def _dates(s, now, busy):
    """Названные дни и признак несуществующей даты. roll — на сколько сдвинуть, если время уже прошло."""
    out, today, bad = [], now.date(), False

    def add(m, day, strong=True, roll=None, part=None, word=""):
        if not any(m.start() < x["e"] and x["s"] < m.end() for x in out + busy):
            out.append(dict(s=m.start(), e=m.end(), day=day, strong=strong, roll=roll, part=part or _part(m), word=word))

    def yearly(m, d, mo, y, strong=True):
        nonlocal bad
        if y:
            day = _date(y + 2000 if y < 100 else y, mo, d)
        else:                               # 29 февраля может ждать до восьми лет
            day = next((x for x in (_date(today.year + k, mo, d) for k in range(9)) if x and x >= today), None)
        if day:
            add(m, day, strong, None if y else "year")
        elif strong:
            bad = True
    for m in D_ISO.finditer(s):
        yearly(m, int(m["d"]), int(m["m2"]), int(m["y"]))
    for rx in (D_DM, D_MD):
        for m in rx.finditer(s):
            yearly(m, 1 if m["d"] == "primo" else int(m["d"]), MONTH[m["mo"]], int(m["y"] or 0))
    for m in D_NUM.finditer(s):
        d, mo = int(m["d"]), int(m["m2"] or m["m3"])
        if m["m3"] and mo > 12 >= d:        # 12/28 — американская запись
            d, mo = mo, d
        yearly(m, d, mo, int(m["y"] or m["y3"] or 0), bool(m["y"] or m["y3"]) or 1 <= mo <= 12 and 29 <= d <= 31)     # 31.04 не бывает
    for m in D_WORD.finditer(s):
        g = next(k for k in ("d2", "d1", "d1m", "d0", "ton", "tonm", "tonn", "tona", "tone") if m[k])
        add(m, today + dt.timedelta(days={"d2": 2, "d1": 1, "d1m": 1}.get(g, 0)), word="today" if g in ("d0", "ton", "tonm", "tonn", "tona", "tone") else "",
            part={"d1m": "morn", "ton": "tonight", "tonm": "morn", "tonn": "night", "tona": "day", "tone": "eve"}.get(g))
    after = NEXT_WEEK.search(s)
    for m in D_DAY.finditer(s):
        if len(m["wd"]) == 3 and not m["pre"]:
            continue                        # mon, wed, fri без on — слишком короткие слова
        ahead = (WDAY[m["wd"]] - today.weekday()) % 7
        nxt = (m["adj"] or "").startswith(("следующ", "next"))
        if nxt or after:                    # «следующая пятница» — пятница следующей календарной недели
            ahead = 7 - today.weekday() + WDAY[m["wd"]]
        add(m, today + dt.timedelta(days=ahead), bool(m["pre"] or m["adj"] or m["post"]), None if nxt or after else "week", word="wd")
    for m in D_OF.finditer(s):
        d = int(m["d"] or m["dg"] or m["de"] or m["di"])
        if 1 <= d <= 31:                    # 31-е бывает не в каждом месяце
            first = today.replace(day=1)
            day = next(x for x in (_date(*_months(first, k).timetuple()[:2], d) for k in range(4)) if x and x >= today)
            add(m, day, not m["di"], "month")
    return sorted(out, key=lambda x: x["s"]), bad


def _hour(h, part):
    """Час с учётом «утра/вечера/ночи». 24 — полночь в конце дня."""
    if part is None or h > 12 or h == 0:
        return h
    if h == 12:
        return {"morn": 0, "day": 12, "pm": 12}.get(part, 24)
    if part == "morn" or part == "night" and h <= 5 or part == "tonight" and h <= 4 or part == "day" and h >= 10:
        return h
    return h + 12


def parse_when(text, now):
    """(когда, повтор, остальной текст). Нет точного времени или оно непонятно — (None, None, text).

    Время без уточнений берётся ближайшее: «в 6» днём — это вечер. Прошедшее время возвращается, только если человек
    назвал его прямо («сегодня в 9 утра» в полдень), решает вызывающий."""
    s, none = _low(text), (None, None, text)

    def near(a, b):
        return not s[min(a["e"], b["e"]):max(a["s"], b["s"])].strip(" ,") or bool(re.fullmatch(r"[\s,]*(?:на|в|on|for|di|il|per|starting)\s+", s[min(a["e"], b["e"]):max(a["s"], b["s"])]))

    def finish(when, repeat, *spans):
        spans = sorted((x["s"], x["e"]) for x in spans if x)
        rest, at = [], 0
        for a, b in spans:
            head = text[at:a]
            if m := LINK.search(_low(head)):    # «напоминание на завтра»: предлог уходит вместе со словом
                head = head[:m.start()]
            rest.append(head)
            at = b
        rest = " ".join(" ".join(rest + [text[at:]]).split())
        rest = re.sub(r"\s+([,.;:])", r"\1", rest).strip(" ,.;:-–—")
        if when.year > now.year + MAX_YEARS:
            return none
        return when, repeat, rest

    # повтор
    rep = None
    for kind, rx in R_WORDS:
        if m := rx.search(s):
            g = m.groupdict()
            w = g.get("wd") or g.get("wd2") or g.get("wd3")
            rep = dict(s=m.start(), e=m.end(), kind=kind, part=_part(m), wd=WDAY[w] if w else WDS.get(g.get("wds")))
            if kind == "weekly" and rep["wd"] is not None and MORE_DAYS.match(s, m.end()):
                return none
            break
    if not rep and OTHER_REPEAT.search(s) or BEFORE.search(s) or TURNED.search(s) or SPOKEN_DAY.search(s):
        return none

    # «через …»
    rel = None
    for m in IN.finditer(s):
        if d := _duration(s, m.end()):
            rel = dict(s=m.start(), e=d[0], sec=d[1], days=d[2], months=d[3])
            break
    if not rel and (m := FROM_NOW.search(s)):
        for i in [0] + [x.end() for x in re.finditer(r"\s", s[:m.start()])]:
            if (d := _duration(s, i)) and d[0] == m.start():
                rel = dict(s=i, e=m.end(), sec=d[1], days=d[2], months=d[3])
                break
    busy = [x for x in (rep, rel) if x]
    times = [t for t in _times(s) if not any(t["s"] < x["e"] and x["s"] < t["e"] for x in busy)]
    said = CLAUSE.search(s)
    cut = said.start() if said and any(t["e"] <= said.start() for t in times) else len(s)
    times = [t for t in times if t["s"] < cut]
    exact = rel and (rel["sec"] or not times)
    if exact and (not times or rel["s"] < times[0]["s"]):
        if rep:
            return none
        d = now if not (rel["days"] or rel["months"]) else _shift(dt.datetime.combine(_months(now.date(), rel["months"]) + dt.timedelta(days=rel["days"]), now.time(), now.tzinfo))
        return finish(_shift(d, rel["sec"]), None, rel)
    if exact:
        rel = None                          # «в 9 сварить рис за 20 минут»: главное — первое
    if not times:
        return none

    # день: рядом со временем важнее, чем отдельно
    dates, bad = _dates(s[:cut], now, busy + times)
    if bad or any(SEVERAL.fullmatch(s[a["e"]:b["s"]]) for xs in (times, dates) for a, b in zip(xs, xs[1:])) or any(MORE_TIMES.match(s, t["e"]) for t in times):
        return none
    if rel:
        day = _months(now.date(), rel["months"]) + dt.timedelta(days=rel["days"])
        dates.insert(0, dict(rel, day=day, strong=True, roll=None, part=None, word=""))
    days = dates + ([rep] if rep else [])
    t = next((t for t in times if any(d["e"] <= t["s"] and near(d, t) for d in days)), None) or next((t for t in times if any(near(t, d) for d in days)), times[0])
    date = next((d for d in dates if near(d, t)), None) or (rep and next((d for d in dates if near(d, rep)), None))
    if not date and not rep:
        edge = [d for d in dates if d["strong"] or not s[:d["s"]].strip() or not s[d["e"]:].strip(" .,")]
        date = next((d for d in edge if not ABOUT.search(s[:d["s"]])), None)
    week = NEXT_WEEK.search(s)
    if week and not (date and date["word"] == "wd"):
        return none
    if (v := VAGUE.search(s)) and not (week and v.start() < week.end() and week.start() < v.end()):
        return none
    alone = next((dict(s=m.start(), e=m.end(), part=_part(m)) for m in D_PART.finditer(s)
                  if not t["part"] and any(near(dict(s=m.start(), e=m.end()), x) for x in (t, date, rep) if x and not (m.start() < x["e"] and x["s"] < m.end()))), None)
    part = t["part"] or (date and date["part"]) or (rep and rep["part"]) or (alone and alone["part"])
    h, fixed, today = _hour(t["h"], part), t["fixed"] or part is not None, now.date()
    spans = [t, date, rep, alone, dict(s=week.start(), e=week.end()) if week else None]
    if not fixed and h <= 4 and not t["exact"] and (rep or date and date["word"] != "today"):
        h, fixed = h + 12, True             # «завтра в 3» без уточнения — это день, а не ночь

    def put(day):
        return _at(day + dt.timedelta(days=h // 24), h % 24, t["m"], now)

    past = lambda d: d.timestamp() <= now.timestamp()
    if rep:
        if date:
            day = date["day"]
        elif rep["wd"] is not None:
            day = today + dt.timedelta(days=(rep["wd"] - today.weekday()) % 7)
        else:
            day = today
        if rep["wd"] is not None:
            day += dt.timedelta(days=(rep["wd"] - day.weekday()) % 7)
        while past(put(day)) or rep["kind"] == "weekdays" and put(day).weekday() > 4:
            day += dt.timedelta(days=7 if rep["kind"] == "weekly" else 1)
        return finish(put(day), rep["kind"], *spans)
    if not date or date["word"] == "today":
        d = put(today)
        if past(d) and not fixed and h < 12 and not past(_at(today, h + 12, t["m"], now)):
            d = _at(today, h + 12, t["m"], now)
        elif past(d) and (not date or h <= 5 and part in ("night", "tonight")):
            d = put(today + dt.timedelta(days=1))
        return finish(d, None, *spans)
    d = put(date["day"])
    if past(d) and date["roll"]:            # день сегодняшний, а время прошло: следующий такой же
        x = date["day"]
        if date["roll"] == "week":
            d = put(x + dt.timedelta(days=7))
        elif date["roll"] == "year":
            d = put(next(y for y in (_date(x.year + k, x.month, x.day) for k in range(1, 9)) if y))
        else:
            d = put(next(y for y in (_date(*_months(x.replace(day=1), k).timetuple()[:2], x.day) for k in range(1, 4)) if y))
    return finish(d, None, *spans)


# ---------- фразы ----------
ASK = _rx(r"^(?P<pre>.*?)(?<!\w)(?:(?:можешь\s+|сможешь\s+)?напомни(?:те|шь|ть)?(?:\s+мне|\s+нам)?|(?:поставь|создай|добавь|сделай|запиши|установи)(?:\s+мне)?\s+напоминание|"
          r"remind\s+(?:me|us)|(?:set|add|create|make)(?:\s+me)?(?:\s+up)?\s+a\s+reminder|ricorda(?:mi|melo|ci|rmi)|(?:crea|imposta|aggiungi|metti)(?:mi)?\s+un\s+promemoria)(?!\w)(?P<rest>.*)$")
POLITE = _rx(r"^(?:[\s,.!]|пожалуйста|слушай|а|и|ну|так|эй|окей|ок|please|hey|ok|okay|and|so|can\s+you|could\s+you|would\s+you|will\s+you|per\s+favore|ehi|allora|e|puoi|potresti|mi)*$")
QUESTION = _rx(r"^[\s,:]*(?:как(?!\s+следует)|кто|где|когда|почему|зачем|как(?:ой|ая|ое|ие)|сколько|что\s+(?:такое|за|было|значит|ты|мы|я)|what|who|how|when|where|why|which|cosa|che\s+cosa|chi|come|quando|dove|perch[eé]|qual[ei]?|quant[oiae])(?!\w)")
LEAD = _rx(r"^(?:[\s,.:;—–-]|(?:о\s+том|про\s+то|to|that|about|for|di|che|del|della|per|d'|что|чтобы|чтоб|о|об|про|please|пожалуйста)(?=[\s,'])\s*|d')+")
TAIL = _rx(r"[\s,]+(?:пожалуйста|please|per\s+favore)[\s.!]*$")
DAY = r"(?:\s+(?:(?:на|for|per|di)\s+)?(?P<{0}t>сегодня|today|oggi)|\s+(?:(?:на|for|per|di)\s+)?(?P<{0}n>завтра|tomorrow|domani))?"
PLANS = [_rx(r"^\W*(?:" + p + r")\W*$") for p in (
    r"(?:а\s+)?(?:что|чего)\s+(?:у\s+меня\s+)?(?:там\s+)?(?:запланировано|в\s+планах|по\s+плану)" + DAY.format("a") + r"(?:\s+у\s+меня)?|(?:(?:покажи|прочитай|назови|перечисли)\s+)?(?:какие\s+(?:у\s+меня\s+)?(?:есть\s+)?|мои\s+|все\s+(?:мои\s+)?)?напоминания" + DAY.format("b"),
    r"what(?:'s|\s+is)\s+(?:planned|on\s+my\s+schedule)(?:\s+for\s+me)?" + DAY.format("a") + r"|what\s+(?:do\s+i\s+have|have\s+i\s+got)\s+(?:planned|scheduled)" + DAY.format("b") + r"|(?:show|list|read)(?:\s+me)?\s+(?:all\s+)?(?:my|the)\s+reminders" + DAY.format("c") + r"|what\s+(?:are\s+my\s+reminders|reminders\s+do\s+i\s+have)" + DAY.format("d"),
    r"(?:che\s+)?cosa\s+(?:ho|c'\s?e|c'\s?è)\s+in\s+programma" + DAY.format("a") + r"|(?:mostra(?:mi)?|leggi(?:mi)?|elenca(?:mi)?)\s+i\s+(?:miei\s+)?promemoria" + DAY.format("b") + r"|(?:quali|che)\s+promemoria\s+ho" + DAY.format("c"))]


def subject(rest):
    """«о том, что надо позвонить» -> «надо позвонить»."""
    rest = rest[LEAD.match(_low(rest)).end():] if LEAD.match(_low(rest)) else rest
    m = TAIL.search(_low(rest))
    return (rest[:m.start()] if m else rest).strip(" ,.;:-–—!")


class Feature(Base):
    id = "reminders"
    PRIVATE = ("text",)
    TOOLS = {
        "add_reminder": '{"type":"add_reminder","text":"call mum","at":"2027-01-15T09:00","repeat":"none"}   remind the user later; at = local date and time, never in the past; repeat: none | daily | weekdays | weekly; ask the user if the time is unknown',
        "list_reminders": '{"type":"list_reminders"}                             list reminders with their ids',
        "delete_reminder": '{"type":"delete_reminder","id":"..."}                 delete a reminder by id from list_reminders',
    }
    STR = {
        "today": {"ru": "сегодня", "en": "today", "it": "oggi"},
        "tomorrow": {"ru": "завтра", "en": "tomorrow", "it": "domani"},
        "date": {"ru": "{wd}, {d} {m}", "en": "{wd}, {d} {m}", "it": "{wd} {d} {m}"},
        "date_year": {"ru": "{wd}, {d} {m} {y} года", "en": "{wd}, {d} {m} {y}", "it": "{wd} {d} {m} {y}"},
        "at": {"ru": "{day} в {t}", "en": "{day} at {t}", "it": "{day} alle {t}"},
        "on": {"ru": "в понедельник|во вторник|в среду|в четверг|в пятницу|в субботу|в воскресенье", "en": "on Monday|on Tuesday|on Wednesday|on Thursday|on Friday|on Saturday|on Sunday",
               "it": "lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica"},
        "months": {"ru": "января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря", "en": "January|February|March|April|May|June|July|August|September|October|November|December",
                   "it": "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"},
        "daily": {"ru": "каждый день", "en": "every day", "it": "ogni giorno"},
        "weekdays": {"ru": "по будням", "en": "every weekday", "it": "nei giorni feriali"},
        "weekly": {"ru": "по понедельникам|по вторникам|по средам|по четвергам|по пятницам|по субботам|по воскресеньям", "en": "every Monday|every Tuesday|every Wednesday|every Thursday|every Friday|every Saturday|every Sunday",
                   "it": "ogni lunedì|ogni martedì|ogni mercoledì|ogni giovedì|ogni venerdì|ogni sabato|ogni domenica"},
        "first": {"ru": "{every}, первый раз {day}", "en": "{every}, first {day}", "it": "{every}, la prima volta {day}"},
        "added": {"ru": "Хорошо, напомню {when}: {text}.", "en": "All right, I will remind you {when}: {text}.", "it": "Va bene, te lo ricordo {when}: {text}."},
        "past": {"ru": "Это время уже прошло. Назовите другое.", "en": "That time has already passed. Please give another one.", "it": "Quell’ora è già passata. Indicane un’altra."},
        "unclear": {"ru": "Не понял, когда напомнить. Нужны день и время, например «завтра в 9».", "en": "I did not catch when. Give a day and a time, for example “tomorrow at 9”.", "it": "Non ho capito quando. Servono giorno e ora, per esempio «domani alle 9»."},
        "no_text": {"ru": "Напишите, о чём напомнить.", "en": "Write what to remind you about.", "it": "Scrivi che cosa devo ricordarti."},
        "full": {"ru": "В списке уже 500 напоминаний. Удалите лишние.", "en": "The list already holds 500 reminders. Delete some first.", "it": "L’elenco contiene già 500 promemoria. Eliminane qualcuno."},
        "gone": {"ru": "Этого напоминания уже нет.", "en": "That reminder is no longer there.", "it": "Quel promemoria non c’è più."},
        "disk": {"ru": "Не удалось сохранить напоминание на диск.", "en": "The reminder could not be saved to disk.", "it": "Non è stato possibile salvare il promemoria su disco."},
        "fired": {"ru": "Напоминание: {text}", "en": "Reminder: {text}", "it": "Promemoria: {text}"},
        "fired_late": {"ru": "Напоминание, {when}: {text}", "en": "Reminder, {when}: {text}", "it": "Promemoria, {when}: {text}"},
        "nothing": {"ru": "Ничего не запланировано.", "en": "Nothing is planned.", "it": "Non c’è nulla in programma."},
        "nothing_today": {"ru": "На сегодня ничего не запланировано.", "en": "Nothing is planned for today.", "it": "Per oggi non c’è nulla in programma."},
        "nothing_tomorrow": {"ru": "На завтра ничего не запланировано.", "en": "Nothing is planned for tomorrow.", "it": "Per domani non c’è nulla in programma."},
        "line": {"ru": "{when}: {text}.", "en": "{when}: {text}.", "it": "{when}: {text}."},
        "more": {"ru": "Остальное на странице «Мой день».", "en": "The rest is on the My day page.", "it": "Il resto è nella pagina «La mia giornata»."},
    }

    def __init__(self, core):
        super().__init__(core)
        self.clock = time.time
        self.wake, self.over, self.thread = threading.Event(), threading.Event(), None
        self.undo, self.sig = {}, None
        self.items = self._read_file()

    # ---------- записи ----------
    def _read_file(self):
        data = self.load([])
        return [x for x in map(self._clean, data if isinstance(data, list) else []) if x][:MAX_ITEMS]

    @staticmethod
    def _clean(x):
        """Файл мог править человек: непонятную запись пропускаем, остальные живут."""
        try:
            at = dt.datetime.fromisoformat(x["at"])
            text, rep, last = x["text"], x.get("repeat"), x.get("last")
            if at.tzinfo or not isinstance(text, str) or not text.strip() or rep not in (None, *REPEATS):
                raise ValueError("запись")
            h, m = map(int, x["time"].split(":")) if rep else (at.hour, at.minute)
            dt.time(h, m)
            at.timestamp()
            return dict(id=str(x["id"])[:32], text=text.strip()[:MAX_TEXT], at=at.isoformat(timespec="seconds"), fold=1 if x.get("fold") == 1 else 0, repeat=rep, time=f"{h}:{m:02}",
                        due=x.get("due") is True and not rep, seen=x.get("seen") is True, missed=x.get("missed") is True,
                        origin=x["origin"] if isinstance(x.get("origin"), str) else None, last=last if isinstance(last, (int, float)) and not isinstance(last, bool) else None)
        except (KeyError, TypeError, ValueError, AttributeError, OSError, OverflowError) as e:
            print("reminders: запись пропущена:", type(e).__name__, file=sys.stderr)
            return None

    @staticmethod
    def _new(text, at, repeat=None, origin=None):
        return dict(id=os.urandom(4).hex(), text=text, at=at.isoformat(timespec="seconds"), fold=at.fold, repeat=repeat, time=f"{at.hour}:{at.minute:02}",
                    due=False, seen=False, missed=False, origin=origin, last=None)

    @staticmethod
    def _when(x):
        return dt.datetime.fromisoformat(x["at"]).replace(fold=x["fold"])

    def _ts(self, x):
        return self._when(x).timestamp()

    def now(self):
        return dt.datetime.fromtimestamp(self.clock())

    def _keep(self, items, must=True):
        """Сначала диск, потом память: если запись не удалась, человек узнает об этом сразу."""
        items = sorted(items, key=self._ts)
        try:
            if self.save(items) is False:   # файл занят с самого запуска: в нём могут быть напоминания, которых мы не видели
                raise OSError("файл занят")
        except OSError as e:
            if must:
                self._refuse("disk")
            print("reminders:", type(e).__name__, file=sys.stderr)
        self.items = items
        self.sig = self._sig()
        self.push()
        self.wake.set()

    def _sig(self):
        return [self._ts(x) for x in self.items]

    def _refuse(self, key):
        from ..core import Refused
        raise Refused(self.tr(key))

    def _find(self, id):
        x = next((x for x in self.items if x["id"] == id), None)
        return x or self._refuse("gone")

    def _step(self, x, now):
        """Повтор переходит к следующему разу."""
        n = next_at(self._when(x), x["repeat"], now, tuple(map(int, x["time"].split(":"))))
        return dict(x, at=n.isoformat(timespec="seconds"), fold=n.fold)

    def add(self, text, at, repeat=None):
        with self.lock:
            if len(self.items) >= MAX_ITEMS:
                self._refuse("full")
            x = self._new(text[:MAX_TEXT], at, repeat)
            self._keep(self.items + [x])
        return x

    # ---------- слова ----------
    def _time(self, d):
        return f"{d.hour % 12 or 12}:{d.minute:02} {'AM' if d.hour < 12 else 'PM'}" if self.lang == "en" else f"{d.hour}:{d.minute:02}"

    def _day(self, d):
        n = (d.date() - self.now().date()).days
        if n in (0, 1):
            return self.tr("tomorrow" if n else "today")
        return self.tr("date" if d.year == self.now().year else "date_year", wd=self.tr("on").split("|")[d.weekday()], d=d.day, m=self.tr("months").split("|")[d.month - 1], y=d.year)

    def words(self, d, repeat=None):
        """«завтра в 9:00», «по будням в 8:00, первый раз завтра»."""
        day = self._day(d) if not repeat else self.tr(repeat) if repeat != "weekly" else self.tr("weekly").split("|")[d.weekday()]
        s = self.tr("at", day=day, t=self._time(d))
        if self.lang == "it":
            s = s.replace("alle 1:", "all’1:")
        return self.tr("first", every=s, day=self._day(d)) if repeat else s

    def upcoming(self, limit=5):
        """Ближайшие напоминания для сводки: [{id, text, at: datetime, repeat, when: «завтра в 9:00»}]."""
        rows = [x for x in self.items if not x["due"]][:max(0, int(limit))]
        return [dict(id=x["id"], text=x["text"], at=self._when(x), repeat=x["repeat"], when=self.words(self._when(x))) for x in rows]

    # ---------- команды страницы ----------
    def _read(self, text, when):
        """Поле «когда» и поле «что»: время можно написать и прямо в тексте."""
        text, when = (" ".join(v.split())[:n] if isinstance(v, str) else "" for v, n in ((text, 1000), (when, 200)))
        now = self.now()
        if not when:
            d, rep, rest = parse_when(text, now)
            return d, rep, (subject(rest) if d else text)
        d, rep, rest = parse_when(when, now)
        if not d:                           # в поле времени «завтра 9» и просто «9» понятны без предлога
            d, rep, rest = parse_when(re.sub(r"(?<![\d.:/])(\d{1,2})$", r"at \1", when), now)
        return (None, None, text) if d and rest else (d, rep, text)

    def do_parse(self, text="", when=""):
        d, rep, _ = self._read(text, when)
        if not d:
            return dict(ok=False)
        if d.timestamp() <= self.clock():
            return dict(ok=False, past=True)
        return dict(ok=True, when=self.words(d, rep))

    def do_add(self, text="", when=""):
        d, rep, what = self._read(text, when)
        if not d:
            self._refuse("unclear" if what or when else "no_text")
        if d.timestamp() <= self.clock():
            self._refuse("past")
        if not what:
            self._refuse("no_text")
        x = self.add(what, d, rep)
        return dict(id=x["id"], when=self.words(d, rep))

    def _swap(self, x, new):
        """Меняет запись на новые и помнит прежнюю: «вернуть» восстанавливает всё, как было."""
        key = os.urandom(4).hex()
        self._keep([y for y in self.items if y["id"] != x["id"]] + new)
        self.undo[key] = (x, [n["id"] for n in new])
        while len(self.undo) > 20:
            self.undo.pop(next(iter(self.undo)))
        return dict(undo=key)

    def do_done(self, id=""):
        with self.lock:
            x = self._find(id)
            return self._swap(x, [self._step(x, self.now())] if x["repeat"] else [])

    def do_delete(self, id=""):
        with self.lock:
            return self._swap(self._find(id), [])

    def do_snooze(self, id="", by=""):
        if by not in ("10m", "1h", "tomorrow"):
            raise ValueError("неизвестный срок")
        with self.lock:
            x, now = self._find(id), self.now()
            at = max(self._when(x), now, key=dt.datetime.timestamp)
            if by == "tomorrow":
                h, m = self._when(x).hour, self._when(x).minute
                at = _at(at.date() + dt.timedelta(days=1), h, m, now)
            else:
                at = _shift(at, 600 if by == "10m" else 3600)
            one = self._new(x["text"], at, origin=x["id"] if x["repeat"] else x["origin"])
            return dict(self._swap(x, [one] + ([self._step(x, now)] if x["repeat"] else [])), when=self.words(at))

    def do_undo(self, key=""):
        with self.lock:
            x, new = self.undo.pop(key, None) or self._refuse("gone")
            self._keep([y for y in self.items if y["id"] not in (x["id"], *new)] + [x])

    def do_seen(self, ids=()):
        """Страница показала сообщение: второй раз не показываем, даже после перезапуска."""
        with self.lock:
            if isinstance(ids, list) and any(x["id"] in ids and not x["seen"] for x in self.items):
                self._keep([dict(x, seen=True) if x["id"] in ids else x for x in self.items], must=False)

    def snapshot(self):
        # без замка: ядро просит снимок, держа свой замок, а мы под своим шлём события. Список целиком заменяется, а не правится
        return dict(blocked=self.blocked, items=[dict(id=x["id"], text=x["text"], at=self._ts(x), repeat=x["repeat"], due=x["due"], seen=x["seen"], missed=x["missed"]) for x in self.items])

    # ---------- разговор ----------
    def match(self, text):
        s = _low(text)
        for rx in PLANS:
            if m := rx.match(s):
                named = {k[1:] for k, v in m.groupdict().items() if v}
                self._plans("today" if "t" in named else "tomorrow" if "n" in named else None)
                return True
        m = ASK.match(s)
        if not m or QUESTION.match(m["rest"]):      # «напомни, как зовут…» — вопрос, а не напоминание
            return False
        head, rest, now = text[:m.end("pre")], text[m.start("rest"):], self.now()
        if not POLITE.match(m["pre"]):      # «завтра в 9 напомни позвонить»: перед глаголом может стоять только время
            if not any(d and POLITE.match(_low(left)) for d, _, left in (parse_when(head, now), parse_when(head + " 12:00", now))):
                return False
            rest = head + " " + rest
        d, rep, left = parse_when(rest, now)
        what = subject(left).rstrip(" ?") if d else ""
        if not what:
            return False                    # нет времени или дела: переспросит модель
        if d.timestamp() <= self.clock():
            self.say(self.tr("past"))
            return True
        from ..core import Refused
        try:
            self.add(what, d, rep)
        except Refused as e:
            self.say(str(e))
            return True
        self.say(self.tr("added", when=self.words(d, rep), text=what))
        return True

    def _plans(self, day):
        rows = self.upcoming(MAX_ITEMS)
        if day:
            want = self.now().date() + dt.timedelta(days=day == "tomorrow")
            rows = [x for x in rows if x["at"].date() == want]
        if not rows:
            return self.say(self.tr("nothing_" + day if day else "nothing"))
        lines = [self.tr("line", when=x["when"][:1].upper() + x["when"][1:], text=x["text"].rstrip(".")) for x in rows[:5]]
        self.say("\n".join(lines + ([self.tr("more")] if len(rows) > 5 else [])))

    # ---------- действия модели ----------
    def tool_add_reminder(self, a):
        text, at, rep = a.get("text"), a.get("at"), a.get("repeat") or None
        rep = None if rep == "none" else rep
        if not isinstance(text, str) or not text.strip():
            return self.fail("text is empty")
        if rep not in (None, *REPEATS):
            return self.fail("repeat must be none, daily, weekdays or weekly")
        if not isinstance(at, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d)?", at.strip()):
            return self.fail("at must be a local date and time like 2027-01-15T09:00, without a time zone")
        try:
            d, now = _shift(dt.datetime.fromisoformat(at.strip())), self.now()
        except (ValueError, OSError, OverflowError):
            return self.fail("no such date: " + at[:40])
        if d.timestamp() <= now.timestamp():
            return self.fail(f"this time is in the past, now it is {now:%Y-%m-%dT%H:%M}")
        if d.year > now.year + MAX_YEARS:
            return self.fail("too far in the future")
        if rep == "weekdays" and d.weekday() > 4:
            d = next_at(d, rep, now)
        from ..core import Refused
        try:
            x = self.add(" ".join(text.split()), d, rep)
        except Refused as e:
            return self.fail(e)
        return self.ok(f"saved, id={x['id']}, {self.words(d, rep)}")

    def tool_list_reminders(self, a):
        rows = [f"id={x['id']} | {x['at'][:16]} | repeat={x['repeat'] or 'none'}{' | already fired, not done' if x['due'] else ''} | {x['text'][:100]}" for x in self.items]
        return self.ok("\n".join(rows[:30] + ([f"and {len(rows) - 30} more"] if len(rows) > 30 else [])) or "no reminders")

    def tool_delete_reminder(self, a):
        from ..core import Refused
        try:
            self.do_delete(a.get("id"))
        except Refused:
            return self.fail("no reminder with this id, call list_reminders first")
        return self.ok("deleted")

    # ---------- часы ----------
    def start(self):
        with self.lock:
            if self.thread:
                return
            self.thread = threading.Thread(target=self._loop, name="reminders", daemon=True)
        try:
            self.tick(first=True)
        finally:
            self.thread.start()

    def stop(self):
        self.over.set()
        self.wake.set()

    def _loop(self):
        while not self.over.is_set():
            self.wake.clear()
            try:
                self.tick(first=self._reopen())
            except Exception as e:          # одна ошибка не должна остановить все напоминания
                print("reminders:", type(e).__name__, e, file=sys.stderr)
            with self.lock:
                left = min((self._ts(x) for x in self.items if not x["due"]), default=float("inf")) - self.clock()
            self.wake.wait(max(.05, min(NAP, left)))

    def _reopen(self):
        """Файл был занят при запуске: пробуем снова. Пока он занят, добавлять нельзя, поэтому терять при этом нечего."""
        if not self.blocked:
            return False
        with self.lock:                     # иначе новая запись успела бы лечь поверх непрочитанных
            items = self._read_file()
            if self.blocked:
                return False
            self.items = items
        self.push()
        return True

    def tick(self, first=False):
        """Один проход: что подошло, то сработало. first — запуск программы."""
        with self.lock:
            now, stamp, items, fired = self.now(), self.clock(), [], []
            for x in self.items:
                if x["repeat"] and x["last"] and x["last"] > stamp + 60:
                    # часы шли вперёд, и их вернули: повтор не должен ждать до того ошибочного дня
                    at = self._when(x)
                    base = at.replace(year=now.year, month=now.month, day=now.day) - dt.timedelta(days=(now.weekday() - at.weekday()) % 7 or 7)
                    soon = self._step(dict(x, at=base.isoformat(), last=None), now)
                    if self._ts(self._step(soon, now)) < self._ts(x):
                        x = soon
                if x["due"] or self._ts(x) > stamp:
                    items.append(x)
                    continue
                one = dict(x) if not x["repeat"] else self._new(x["text"], self._when(x), origin=x["id"])
                one.update(due=True, seen=False, missed=first and stamp - self._ts(x) > AWAY)
                fired.append(one)
                items.append(one)
                if x["repeat"]:
                    items.append(dict(self._step(x, now), last=stamp))
            if not fired and [self._ts(x) for x in items] == self.sig:
                return
            # от каждого повтора в списке остаётся одно несделанное напоминание, а не по одному за каждый день
            newest = {x["origin"]: x["id"] for x in sorted(fired, key=self._ts) if x["origin"]}
            fired = [x for x in fired if newest.get(x["origin"], x["id"]) == x["id"]]
            self._keep([x for x in items if newest.get(x["origin"], x["id"]) == x["id"]], must=False)
        fresh = [x for x in fired if not x["missed"]]
        if fresh:
            self._ring(fresh, stamp)

    def _ring(self, rows, stamp):
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass
        try:
            self.core.window.attention()
        finally:
            for x in rows:
                late = stamp - self._ts(x) > 300        # компьютер спал: говорим, на какое время это было
                self.core.assistant.speaker.say(self.tr("fired_late" if late else "fired", text=x["text"], when=self.words(self._when(x))))
