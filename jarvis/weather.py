"""Погода Open-Meteo: поиск города, прогноз, разбор ответа. Ключ не нужен; бесплатно только для некоммерческого
использования, рядом с данными обязательна ссылка на источник (open-meteo.com/en/terms и /en/licence).
Время часов и дней — местное время города, время получения — секунды эпохи."""
import datetime as dt
import math

import requests

GEO = "https://geocoding-api.open-meteo.com/v1/search"
API = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 8
GEO_LANGS = ("en", "de", "fr", "es", "it", "pt", "ru", "tr", "hi")
WET = {"drizzle": "rain", "rain": "rain", "ice": "rain", "snow": "snow", "storm": "storm"}
FRESH_NOW = 5400        # дольше замер «сейчас» не живёт: берём час из прогноза


def _get(url, params):
    r = requests.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    d = r.json()
    if not isinstance(d, dict) or d.get("error"):
        raise ValueError("open-meteo: " + str(d.get("reason", "") if isinstance(d, dict) else "")[:120])
    return d


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _word(v):
    return " ".join(str(v or "").split())[:80]


def search(name, lang="en", count=6):
    """-> [{id, name, region, lat, lon}], самые крупные первыми (порядок сервиса)."""
    d = _get(GEO, dict(name=name, count=count, language=lang if lang in GEO_LANGS else "en", format="json"))
    out = []
    for x in d.get("results") or []:
        lat, lon = _num(x.get("latitude")), _num(x.get("longitude"))
        if lat is None or lon is None or not isinstance(x.get("id"), int) or not _word(x.get("name")):
            continue
        region = ", ".join(dict.fromkeys(w for w in (_word(x.get("admin1")), _word(x.get("country"))) if w and w != _word(x["name"])))
        out.append(dict(id=x["id"], name=_word(x["name"]), region=region, lat=lat, lon=lon))
    return out


def forecast(lat, lon):
    return parse(_get(API, dict(
        latitude=round(lat, 4), longitude=round(lon, 4), timezone="auto", forecast_days=7,
        current="temperature_2m,weather_code,rain,showers,snowfall", hourly="temperature_2m,weather_code",
        daily="weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_sum")))


def parse(d):
    """Ответ сервиса -> короткая запись, которую и храним. Неполные часы и дни пропускаем."""
    off, cur, h, day = int(d["utc_offset_seconds"]), d["current"], d["hourly"], d["daily"]

    def epoch(s):
        try:
            return int((dt.datetime.fromisoformat(s) - dt.datetime(1970, 1, 1)).total_seconds()) - off
        except (TypeError, ValueError):
            return None
    hours = [[t, float(v), int(c)] for t, v, c in zip(h["time"], h["temperature_2m"], h["weather_code"])
             if _num(v) is not None and _num(c) is not None and dt.datetime.fromisoformat(t)]
    days = []
    for t, c, hi, lo, rise, down, wet in zip(*(day[k] for k in ("time", "weather_code", "temperature_2m_max", "temperature_2m_min", "sunrise", "sunset", "precipitation_sum"))):
        if None in (_num(c), _num(hi), _num(lo)):
            continue
        dt.date.fromisoformat(t)
        rise, down = epoch(rise), epoch(down)
        if rise is None or down is None or not 0 < down - rise < 86400 or rise < 1e9:      # полярный день или ночь
            rise = down = None
        days.append(dict(date=t, code=int(c), hi=float(hi), lo=float(lo), rise=rise, set=down, sum=_num(wet) or 0.0))
    if not hours or not days:
        raise ValueError("open-meteo: пустой прогноз")
    temp, code = _num(cur.get("temperature_2m")), _num(cur.get("weather_code"))
    now = None if None in (temp, code) else dict(temp=temp, code=int(code), rain=(_num(cur.get("rain")) or 0.0) + (_num(cur.get("showers")) or 0.0), snow=_num(cur.get("snowfall")) or 0.0)
    return dict(off=off, now=now, hours=hours, days=days)


def sky(code):
    if code <= 1:
        return "clear"
    if code <= 3:
        return "partly" if code == 2 else "cloudy"
    if code in (45, 48):
        return "fog"
    if code in (56, 57, 66, 67):
        return "ice"
    if 51 <= code <= 55:
        return "drizzle"
    if 71 <= code <= 77 or code in (85, 86):
        return "snow"
    if code >= 95:
        return "storm"
    return "rain" if 61 <= code <= 82 else "cloudy"


def wet(code):
    """rain, snow, storm или None."""
    return WET.get(sky(code))


def clock(data, now):
    """Местное время города."""
    return dt.datetime(1970, 1, 1) + dt.timedelta(seconds=now + data["off"])


def ahead(data, now):
    """Часы позже текущего: [(datetime, температура, код)]."""
    at = clock(data, now)
    return [(t, v, c) for t, v, c in ((dt.datetime.fromisoformat(t), v, c) for t, v, c in data["hours"]) if t > at]


def current(data, now):
    """Погода сейчас: свежий замер, иначе час из прогноза; None, если прогноз до этого часа не дотянулся."""
    if data["now"] and 0 <= now - data["at"] < FRESH_NOW:
        return data["now"]
    key = clock(data, now).strftime("%Y-%m-%dT%H:00")
    for t, v, c in data["hours"]:
        if t == key:
            kind = wet(c)
            return dict(temp=v, code=c, rain=1.0 if kind in ("rain", "storm") else 0.0, snow=1.0 if kind == "snow" else 0.0)
    return None


def day(data, date):
    return next((d for d in data["days"] if d["date"] == date.isoformat()), None)
