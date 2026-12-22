"""Курсы валют (ЕЦБ через open.er-api.com): бесплатно, без ключа, обновляется раз в сутки."""
import requests

URL = "https://open.er-api.com/v6/latest/EUR"
SHOWN = ("USD", "GBP", "RUB")


def fetch(timeout=8):
    """-> ({валюта: курс за 1 EUR}, время обновления). Бросает исключение при сбое сети."""
    r = requests.get(URL, timeout=timeout)
    r.raise_for_status()
    d = r.json()
    if d.get("result") != "success":
        raise RuntimeError(str(d.get("error-type", "api")))
    rates = d["rates"]
    return {k: float(rates[k]) for k in SHOWN if k in rates}, d.get("time_last_update_utc", "")
