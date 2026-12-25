"""Ядро без окна: всё, что умеет программа, собрано здесь. Интерфейс только показывает состояние и вызывает команды.

Страница подключается к событиям (subscribe), первым приходит полный снимок состояния, дальше — изменения.
Команды интерфейса — методы do_*; настройки меняются через do_set и проверяются по таблице SETTINGS.
"""
import hashlib
import inspect
import json
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from . import easter, features, integrity, langs, localstt, runtime, selfcheck, sysinfo, voice
from . import local as L
from . import providers as P
from . import theme_assets as TA
from . import themes as TH
from .assistant import MAX_AUTO, Assistant
from .config import CONFIG_PATH, DEFAULT_NAME, LOG_PATH, Config, address_for, app_name, clean, clean_text
from .i18n import T
from .personas import PERSONAS

PKG = Path(__file__).resolve().parent
ROOT_DIR = PKG.parent
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
STARTUP = Path(os.environ.get("APPDATA") or Path.home()) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
AUTOSTART, AUTOSTART_OLD = STARTUP / "PearMind.lnk", STARTUP / "Jarvis.lnk"

LINKS = {
    "telegram": "https://t.me/PearStudioNews", "patreon": "https://www.patreon.com/cw/PearStudio",
    "developer": "https://t.me/Zyum9", "gemini": "https://aistudio.google.com/apikey",
    "groq": "https://console.groq.com/keys", "mistral": "https://console.mistral.ai/api-keys",
    "ollama": "https://ollama.com/download", "models": "https://ollama.com/library",
}
SHAPES = ("auto", "pear", "sphere", "core")
OLD_SHAPES = {"arc": "core", "ring": "core", "scope": "core", "globe": "sphere", "eclipse": "sphere"}
BLOCKS = ("orb", "controls", "sys", "cores", "support")
TABS = ("chat", "myday", "templates", "auto", "tools", "history", "keys", "voice", "style", "system")
LOCKED = ("chat", "system")       # эти страницы нельзя скрыть: иначе вернуть остальные было бы негде
CONFIRM_SECONDS = 180
ASK_LIMIT = 8000
MIC_WAITS = (3, 10, 30, 60, 120)  # паузы перед новыми попытками открыть микрофон, секунд


class Refused(Exception):
    """Команда не выполнена; текст показывается пользователю."""


# ---------- проверка настроек ----------
def _bool(v):
    if not isinstance(v, bool):
        raise ValueError("нужно да или нет")
    return v


def _one(*allowed):
    def check(v):
        if v not in allowed:
            raise ValueError("недопустимое значение")
        return v
    return check


def _num(lo, hi, whole=True):
    def check(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("нужно число")
        v = max(lo, min(hi, v))
        return int(round(v)) if whole else round(float(v), 2)
    return check


def _text(limit, rx=None):
    def check(v):
        if not isinstance(v, str):
            raise ValueError("нужен текст")
        v = clean_text(v).strip()[:limit]
        if rx and not re.fullmatch(rx, v):
            raise ValueError("недопустимые символы")
        return v
    return check


def _words(v):
    items = v.split(",") if isinstance(v, str) else v if isinstance(v, list) else None
    if items is None:
        raise ValueError("нужен список слов")
    return [w for w in dict.fromkeys(clean_text(str(x)).strip().lower()[:40] for x in items) if w][:20]


def _order(allowed):
    def check(v):
        if not isinstance(v, list) or any(x not in allowed for x in v):
            raise ValueError("неизвестный элемент")
        return list(dict.fromkeys(v))
    return check


LANGS = langs.CODES
VOICE = _text(80, r"[A-Za-z0-9\-]*")
SETTINGS = {
    "ui_lang": _one(*LANGS), "ui_theme": _one(*TH.THEME_ORDER, "birthday"), "ui_orb": _one(*SHAPES),
    "ui_motion": _one("auto", "off"), "ui_seen": _text(20), "app_name": _text(24),
    "reply_lang": _one("auto", *LANGS), "address": _text(40), "persona": _one(*PERSONAS), "custom_persona": _text(4000),
    "style.humor": _num(0, 100), "style.verbosity": _one("short", "normal", "detailed"),
    "tts.enabled": _bool, "tts.engine": _one("edge", "espeak"), **{f"tts.voice_{c}": VOICE for c in LANGS},
    "tts.rate": _num(-50, 50), "tts.pitch": _num(-50, 50), "tts.volume": _num(10, 100), "tts.hello": _bool,
    "stt_language": _one("auto", *LANGS), "always_listen": _bool, "wake_words": _words, "mic_sensitivity": _num(1, 10),
    "mic_end_silence": _num(.3, 1.5, whole=False), "wake_beep": _bool, "followup_seconds": _num(0, 60),
    "allow_auto": _bool, "allow_screen": _bool, "confirm_screen": _bool, "confirm_commands": _one("risky", "always"),
    "strategy": _one("fast", "balance", "priority"), "auto_cursor": _one("off", "fast", "normal", "slow"),
    "auto_default_seconds": _num(10, MAX_AUTO), "local_mode": _bool, "local_stt": _bool,
    "local_chat_model": _text(120), "local_vision_model": _text(120),
    "ui_left": _order(BLOCKS), "ui_left_hidden": _order(BLOCKS), "ui_tabs": _order(TABS), "ui_tabs_hidden": _order(TABS),
}


class NoWindow:
    """Заглушка: программа без окна (тесты) или окно ещё не создано."""

    def minimize(self): pass
    def restore(self): pass
    def front(self): pass
    def attention(self): pass
    def look(self, title, bg, fg, dark): pass
    def ask(self, title, text): return False
    def unask(self, title): pass


def shape_of(value):
    value = OLD_SHAPES.get(value, value)
    return value if value in SHAPES else "auto"


def frozen(msg):
    """Снимок сообщения: пока поток его отправляет, исходные словари могут измениться.
    Половинки символов и NaN убираются: одно такое сообщение навсегда обрывало поток событий."""
    try:
        text = json.dumps(msg, ensure_ascii=False, allow_nan=False)
        text.encode("utf-8")
    except (TypeError, ValueError):
        text = json.dumps(clean(msg), ensure_ascii=False, default=lambda x: clean_text(str(x)))
    return json.loads(text)


def said_by(x, name):
    """Явный признак (code, ok) у исключения, словаря или строки с подробностями (Note)."""
    if isinstance(x, dict):
        return x.get(name)
    data = getattr(x, "data", None)
    return getattr(x, name, None) if not isinstance(data, dict) or name not in data else data[name]


def question_parts(text):
    """«Заголовок / что именно / Разрешить?» -> части для окна вопроса; если текст устроен иначе — пусто."""
    title, sep, rest = text.partition("\n\n")
    if not sep:
        return {}
    body, sep, last = rest.rpartition("\n\n")
    if not sep or not last.rstrip().endswith("?"):
        body, last = rest, ""
    return dict(title=title.strip(), command=body.strip("\n"), question=last.strip())


def mask(key):
    return key[:4] + "…" + key[-4:] if len(key) > 10 else "•••"


class Core:
    def __init__(self, cfg=None, window=None):
        self.cfg = cfg or Config()
        self.window = window or NoWindow()
        self.lock = threading.RLock()
        self.clients, self.chat, self.next_id = [], [], 1
        self.mode, self.auto, self.by = "ready", None, None
        self.key_res, self.timers, self.confirms = {}, [], {}
        self.asks, self.alarms = {}, {}     # тексты открытых вопросов и потоки таймеров по номерам
        self.build_stop, self.seen = threading.Event(), False       # seen: страница уже хоть раз открывалась
        self.mic_fails, self.mic_since, self.mic_next = 0, 0.0, None
        self.told, self.teller = queue.Queue(), None
        self.build = dict(busy=False, log=[], result=None)
        self.local = dict(busy=False, text="", pct=None, warn=False)
        self.rates, self.report, self.stats = None, None, dict(cpu=0, ram=0)
        self.greeted = False
        self.theme = TH.effective_theme(self.cfg.data.get("ui_theme", "green"))
        self.local_lock = threading.Lock()
        self.stopping = threading.Event()
        P.NAME_HINT = self.name
        self.assistant = Assistant(self.cfg, self.on_event, self.confirm)
        self.features = features.load_all(self)
        self.settings = dict(SETTINGS, **{k: check for f in self.features.values() for k, (_d, check) in f.SETTINGS.items()})
        self.assistant.features = self.assistant.tools.features = self.assistant.automator.tools.features = self.features

    # ---------- общее ----------
    @property
    def d(self):
        return self.cfg.data

    @property
    def name(self):
        return app_name(self.d)

    @property
    def lang(self):
        return self.d.get("ui_lang", "ru")

    def tr(self, key, lang=None, **kw):
        table = {c: t[key] for c, t in T.items() if key in t}
        if "en" not in table:
            return key
        try:
            s = langs.pick("core." + key, table, lang or self.lang).replace("{name}", self.name)
            return s.format(**kw) if kw else s
        except (AttributeError, KeyError, IndexError, ValueError):      # ошибка в файле перевода
            s = table["en"].replace("{name}", self.name)
            return s.format(**kw) if kw else s

    def bg(self, fn, *args):
        def run():
            try:
                fn(*args)
            except Exception as e:
                print("background:", type(e).__name__, e, file=sys.stderr)
                self.notice(self.tr("local_err", err=self.safe(e)), warn=True)
        threading.Thread(target=run, daemon=True).start()

    def safe(self, text, limit=300):
        """Текст ошибки без ключей: их нельзя показывать даже случайно."""
        text = str(text)
        for e in self.d["keys"]:
            if len(e.get("key", "")) > 8:
                text = text.replace(e["key"], "***")
        return text[:limit]

    # ---------- события для страницы ----------
    def subscribe(self):
        q = queue.Queue(maxsize=2000)
        with self.lock:
            q.put(frozen(dict(type="state", state=self.snapshot())))
            self.clients.append(q)
            self.seen = True
        return q

    def unsubscribe(self, q):
        with self.lock:
            if q in self.clients:
                self.clients.remove(q)

    def send(self, type_, **data):
        with self.lock:
            msg = frozen(dict(data, type=type_))
            for q in list(self.clients):
                try:
                    q.put_nowait(msg)
                except queue.Full:          # страница не читает: отключаем, она переподключится и возьмёт снимок заново
                    self.clients.remove(q)
                    with q.mutex:
                        q.queue.clear()
                    q.put_nowait(None)

    def notice(self, text, warn=False):
        self.send("notice", text=text, warn=warn)

    def add(self, kind, text, **data):
        with self.lock:
            item = dict(id=self.next_id, kind=kind, text=str(text), ts=time.time(), data=data)
            self.next_id += 1
            self.chat.append(item)
            del self.chat[:-500]
            self.send("chat", item=item)
        self._tell(item)
        return item

    def _tell(self, item, wait=.25):
        """Дополнения узнают о новой строке по порядку в своём потоке. Обычно это мгновенно и мы дожидаемся;
        медленное или зависшее дополнение разговор не держит."""
        with self.lock:
            if self.teller is None:
                self.teller = threading.Thread(target=self._teller, daemon=True)
                self.teller.start()
            late, ev = not self.told.empty(), threading.Event()
            self.told.put((item, ev))
        if threading.current_thread() is not self.teller and not late:
            ev.wait(wait)

    def _teller(self):
        while True:
            item, ev = self.told.get()
            for f in list(self.features.values()) if item else ():
                try:
                    f.on_chat(item)
                except Exception as e:
                    print(f"feature {f.id}:", e, file=sys.stderr)
            ev.set()

    def on_event(self, event):
        """События помощника приходят из рабочих потоков."""
        kind, payload = event
        if kind == "status":
            self.mode = payload
            if payload not in ("listening",):
                voice.LEVEL["mic"] = 0.0
            self.send("mode", mode=payload)
        elif kind == "auto_start":
            info = payload if isinstance(payload, dict) else {}
            self.auto = dict(task=info.get("task", ""), until=time.time() + int(info.get("seconds", 60)))
            self.send("auto", auto=self.auto)
            self.window.minimize()
        elif kind == "auto_end":
            self.auto = None
            self.send("auto", auto=None)
            self.window.restore()
        elif kind == "mic_off":             # сбой микрофона — не решение человека: настройка остаётся, пробуем ещё раз
            now = time.time()
            self.mic_fails = self.mic_fails + 1 if now - self.mic_since < 60 else 1
            self.mic_next = now + MIC_WAITS[min(self.mic_fails, len(MIC_WAITS)) - 1]
        elif kind == "tool":
            self._step(payload)
        elif kind == "assistant":
            by, self.by = self.by, None
            self.add("assistant", payload, **({"by": by} if by else {}))
        elif kind == "error":
            code = self.error_code(payload)
            if code == "mic" and self.mic_fails and time.time() - self.mic_since < 60:
                return                      # о сбое микрофона уже сказали, повторные попытки не засоряют разговор
            text = payload.get("text", "") if isinstance(payload, dict) else payload
            self.add("error", self.safe(text, 2000), code=code)
        else:
            self.add(kind, payload)

    def _step(self, note):
        data = getattr(note, "data", None) or {}
        step = data.get("step")
        if step == "start":
            self.add("step", str(note), action=data.get("action", {}), state="run")
        elif step == "end":
            raw = data.get("result", "")
            result = str(raw)
            ok = next((v for v in (said_by(data, "ok"), said_by(raw, "ok")) if isinstance(v, bool)), None)
            code = next((v for v in (said_by(data, "code"), said_by(raw, "code")) if isinstance(v, str) and v), "")
            bad = not ok if ok is not None else bool(code) or self.failed(result)
            with self.lock:
                item = next((x for x in reversed(self.chat) if x["kind"] == "step" and x["data"].get("state") == "run"), None)
                if item:
                    item["data"].update(state="fail" if bad else "ok", result=self.safe(result, 3000), **({"code": code} if code else {}))
                    self.send("chat_update", item=item)
        elif step == "model":
            self.by = dict(name=data.get("by", ""), seconds=data.get("seconds"))
        elif step == "heard":
            self.add("heard", data.get("text", ""))
        else:
            self.add("note", data.get("text") or str(note))

    @staticmethod
    def failed(result):
        ok, code = said_by(result, "ok"), said_by(result, "code")
        if isinstance(ok, bool):
            return not ok
        if isinstance(code, str) and code:
            return True
        low = str(result).lower()
        return low.startswith(("ошибка", "отказ", "пользователь отклонил", "запрещено", "неизвестн", "программа не найдена",
                               "окно не найдено", "разрешены только", "не указано", "пустая команда", "доступ к экрану",
                               "команда не завершилась"))

    @staticmethod
    def error_code(text):
        code = said_by(text, "code")
        if isinstance(code, str) and code:  # у HTTPError здесь число: оно ничего не говорит странице
            return code
        low = str(text.get("text", "") if isinstance(text, dict) else text).lower()
        if low.startswith(("микрофон", "microphone", "microfono")):
            return "mic"
        if "модель ollama не настроена" in low:
            return "local_unset"
        if "для распознавания речи нужен ключ" in low:
            return "no_stt"
        if "нет доступных ключей" in low:
            return "no_keys"
        if "все ключи не сработали" in low:
            return "all_failed"
        return "other"

    # ---------- вопросы пользователю ----------
    def confirm(self, text):
        """Вызывается из рабочего потока и ждёт ответа. Нет ответа за три минуты — считаем, что нельзя."""
        cid, ev, box = os.urandom(6).hex(), threading.Event(), {}
        info = dict(id=cid, text=text, until=time.time() + CONFIRM_SECONDS, **question_parts(text))
        self.window.front()
        with self.lock:                     # вместе: страница получает вопрос либо событием, либо в снимке, но не дважды
            if self.stopping.is_set():
                return False
            self.confirms[cid], self.asks[cid] = (ev, box), info
            open_pages = len(self.clients)
            self.send("confirm", **info)
        title = self.tr("confirm_title")
        try:
            if not open_pages:              # страница не открыта: спрашиваем системным окном, «Стоп» и время действуют и тут
                threading.Thread(target=self._ask_window, args=(cid, title, text), daemon=True).start()
            ev.wait(CONFIRM_SECONDS)
        finally:
            with self.lock:
                self.confirms.pop(cid, None)
                self.asks.pop(cid, None)
                ok = box.get("ok") is True
                self.send("confirm_close", id=cid)
            if not open_pages and not box.get("window"):
                self._unask(title)
            if self.auto:
                self.window.minimize()      # «Сделаю сам» продолжает работу, окно не должно мешать
        return ok

    def _ask_window(self, cid, title, text):
        ok = False
        try:
            ok = self.window.ask(title, text) is True
        except Exception as e:
            print("ask:", e, file=sys.stderr)
        with self.lock:
            if cid in self.confirms:
                self.confirms[cid][1]["window"] = True      # окно закрыл сам человек
        self.do_confirm(cid, ok)

    def _unask(self, title):
        try:
            getattr(self.window, "unask", lambda t: None)(title)
        except Exception as e:
            print("unask:", e, file=sys.stderr)

    def do_confirm(self, id="", ok=False):
        with self.lock:
            ev, box = self.confirms.get(id, (None, None))
            if ev and not ev.is_set():      # первый ответ окончательный: «да» после «Стоп» не считается
                box["ok"] = ok is True
                ev.set()

    def refuse_all(self):
        """На все открытые вопросы — «нет»."""
        with self.lock:
            for cid in list(self.confirms):
                self.do_confirm(cid, False)

    # ---------- снимок состояния ----------
    def snapshot(self):
        d = self.d
        return dict(
            version=TH.DESIGN, name=self.name, windows=os.name == "nt", now=time.time(), theme=self.theme,
            birthday=TH.birthday_active(), light=TH.windows_uses_light(), title=self.title(),
            settings={k: self.value(k) for k in self.settings}, address=address_for(d),
            personas=list(PERSONAS), voices={c: list(v["voices"]) for c, v in langs.LANGUAGES.items()},
            languages=[[c, v["name"]] for c, v in langs.LANGUAGES.items()], features=self.feature_data(),
            providers=[dict(id=k, label=p["label"], url=p.get("url", "")) for k, p in P.PROVIDERS.items()],
            keys=self.keys(), chat=list(self.chat), mode=self.mode, speaking=self.speaking(), auto=self.auto,
            timers=self.timers, build=self.build, local=self.local, rates=self.rates, stats=self.stats,
            report=self.report, autostart=self.autostart_on(), local_stt_ready=localstt.available(),
            custom=self.custom_look(), privacy=self.privacy(), confirms=list(self.asks.values()),
        )

    def feature_data(self):
        out = {}
        for k, f in self.features.items():
            try:
                out[k] = f.snapshot()
            except Exception as e:
                print(f"feature {k}:", e, file=sys.stderr)
                out[k] = {}
        return out

    def value(self, path):
        if path not in SETTINGS:
            fid, name = path.split(".", 1)
            return self.features[fid].get(name)
        if path.startswith("tts.voice_"):
            return self.d["tts"].get(path[4:]) or langs.LANGUAGES[path[10:]]["voices"][0]
        cur = self.d
        for p in path.split("."):
            cur = cur.get(p) if isinstance(cur, dict) else None
        if path == "ui_orb":
            return shape_of(cur)
        if path in ("ui_left", "ui_left_hidden", "ui_tabs", "ui_tabs_hidden") and not isinstance(cur, list):
            cur = []
        if path in ("ui_left", "ui_tabs"):
            full = BLOCKS if path == "ui_left" else TABS
            have = [x for x in (cur or []) if x in full]
            have += [x for x in full if x not in have]
            if path == "ui_left":           # фигура и состояние всегда рядом, меняется порядок нижней строки
                have.sort(key=lambda x: {"orb": 0, "controls": 1}.get(x, 2))
            return have
        if path in ("ui_left_hidden", "ui_tabs_hidden"):
            return [x for x in (cur or []) if x not in LOCKED]
        return cur

    def title(self):
        return f"{TH.window_title(self.name, self.theme)} — made by PearStudio"

    def speaking(self):
        return bool(self.assistant.speaker.is_busy())

    @staticmethod
    def custom_look():
        """Замены из папки assets/theme: цвета, шрифт и картинки, если пользователь их менял."""
        m = {"BG": "field", "PANEL": "raised", "PANEL2": "raised2", "LINE": "line", "CY": "accent", "CY2": "accent2", "DIM": "muted",
             "TXT": "ink", "AMB": "warn", "RED": "danger", "GRN": "ok", "BTN": "on-accent"}
        stock = PKG / "web" / "stock.json"
        images = {}
        try:
            known = set(json.loads(stock.read_text(encoding="utf-8")).get("images", []))
        except (OSError, ValueError):
            known = set()
        for k in ("logo", "button", "button_accent"):
            p = TA.image_path(k)
            if p is not None:
                h = hashlib.sha256(p.read_bytes()).hexdigest()
                if h not in known and h not in TA.TEMPLATES:
                    images[k] = f"/theme/{k}?{h[:8]}"
        return dict(colors={m[k]: v for k, v in TA.color_overrides().items() if k in m}, font=TA.font_family(), images=images)

    def privacy(self):
        """Что уходит в облако при текущих настройках: показывается на странице «Система»."""
        d = self.d
        out = []
        if not d.get("local_mode"):
            out.append("chat")
        if not d.get("local_stt") or not d.get("local_mode") and not localstt.available():
            out.append("voice")
        if d.get("allow_screen", True) and not d.get("local_mode"):
            out.append("screen")
        if d["tts"].get("enabled", True) and d["tts"].get("engine", "edge") == "edge":
            out.append("tts")
        for f in self.features.values():
            out += f.online()
        return out

    def check_privacy(self):
        """Дополнение изменило данные: если список «Что уходит в интернет» стал другим, страница его обновит."""
        now = self.privacy()
        if now != getattr(self, "_privacy", None):
            self._privacy = now
            self.send("privacy", privacy=now)

    # ---------- запуск и фоновая работа ----------
    def start(self):
        threading.Thread(target=self._ticker, daemon=True).start()
        self.bg(self.run_selfcheck)
        self.bg(self._heal)
        for f in self.features.values():
            self.bg(f.start)
        if getattr(self.cfg, "blocked", None) is not None:
            self.bg(self._unblock)
        if self.d.get("always_listen"):
            self.mic_since = time.time()
            self.assistant.set_always_listen(True)
        if self.d.get("local_mode"):
            self.bg(self._warm_local)

    def stop(self):
        self.stopping.set()
        self.hush()
        ev = threading.Event()              # последние строки разговора должны дойти до дополнений
        if self.teller is not None:
            self.told.put((None, ev))
            ev.wait(1)
        for f in self.features.values():
            try:
                f.stop()
            except Exception as e:
                print(f"feature {f.id}:", e, file=sys.stderr)
        with self.lock:
            alarms, self.alarms = self.alarms, {}
        for th in alarms.values():
            th.cancel()
        self.assistant.shutdown()

    def _unblock(self):
        """Файл настроек был занят при запуске: дочитываем его и показываем странице настоящие настройки."""
        while not self.cfg.recover():
            if self.stopping.wait(3):
                return
        self.theme = TH.effective_theme(self.d.get("ui_theme", "green"))
        P.NAME_HINT = self.name
        with self.lock:
            self.send("state", state=self.snapshot())

    def _ticker(self):
        """Уровень микрофона и речи — часто, нагрузка и паузы ключей — раз в две секунды."""
        speaking, sig, last = False, None, -9.0
        while not self.stopping.is_set():
            try:
                now = time.time()
                if self.mic_next is not None and now >= self.mic_next:
                    self._mic_again()
                for x in list(self.timers):     # во сне компьютера threading.Timer стоит
                    if x["end"] <= now:
                        self._timer_done(x["id"])
                if self.clients:
                    busy, out = self.speaking(), voice.LEVEL.get("out")
                    if busy != speaking:
                        speaking = busy
                        self.send("speaking", on=busy)
                        if not busy and out is not None:
                            self.send("level", mic=round(voice.LEVEL["mic"], 3), out=0.0)
                    if self.mode == "listening" or self.assistant.listener is not None or (busy and out is not None):
                        self.send("level", mic=round(voice.LEVEL["mic"], 3), **({"out": round(out, 3)} if out is not None else {}))
                    if time.monotonic() - last >= 2:     # не time.time(): часы могут перевести назад
                        last = time.monotonic()
                        self.stats = dict(cpu=round(sysinfo.cpu(), 3), ram=round(sysinfo.ram(), 3))
                        self.send("stats", stats=self.stats)
                        new = [(k["id"], k["state"]) for k in self.keys()]
                        if new != sig:
                            sig = new
                            self.send("keys", keys=self.keys())
            except Exception as e:          # один сбой не должен навсегда остановить показания
                print("ticker:", type(e).__name__, e, file=sys.stderr)
                self.stopping.wait(1)
            self.stopping.wait(.066 if self.clients else .3)

    def _mic_again(self):
        """Микрофон отключился сам: включаем снова, если человек не передумал."""
        with self.lock:
            self.mic_next = None
            if self.d.get("always_listen") and self.assistant.listener is None and not self.stopping.is_set():
                self.mic_since = time.time()
                self.assistant.set_always_listen(True)

    def run_selfcheck(self):
        """Пять проверок при запуске: по одной на каждую косточку внутри груши."""
        r = selfcheck.run(self.d, CONFIG_PATH)
        ids = ("config", "keys", "voice", "screen", "files")
        self.report = dict(agents=[dict(id=i, ok=bool(ok), text=msg, code=code) for i, (_n, ok, msg), code in zip(ids, r["agents"], r["codes"])],
                           count=r["ok_count"], head=selfcheck.head_text(r["ok_count"], self.lang), integrity=r["integrity"]["state"],
                           syntax=[f"{f}: {e}" for f, e in r["syntax"]], can_fix=selfcheck.can_fix_automatically(r))
        self.send("report", report=self.report)

    def do_hello(self):
        """Вслух при запуске: «5 агентов работают». Страница зовёт, когда косточки зажглись; один раз за запуск."""
        tts = self.d["tts"]
        if self.greeted or not self.report or not tts.get("enabled", True) or not tts.get("hello", True):
            return
        self.greeted = True
        if self.mode in ("ready", "waiting_wake") and not self.assistant.speaker.is_busy():      # человек уже начал говорить: не перебиваем
            self.assistant.speaker.say(self.report["head"] + ".")
            if "briefing" in self.features:
                self.bg(self._hello_day)

    def _hello_day(self):
        """Сводка дня к первому приветствию, если это включено на странице «Мой день»."""
        text = self.features["briefing"].hello()
        if text and not self.stopping.is_set():
            self.assistant.speaker.say(text)

    def do_selfcheck(self):
        self.bg(self.run_selfcheck)

    def do_fix_config(self):
        done = selfcheck.fix_automatically(CONFIG_PATH)
        self.run_selfcheck()
        return dict(actions=done)

    def _heal(self):
        """Сверяем модели с тем, что реально есть у сервиса: устаревшие заменяются сами."""
        changed, local = False, self.d.get("local_mode")
        for e in list(self.d["keys"]):
            if not e.get("enabled", True) or (local and e.get("provider") != "ollama"):
                continue                    # в локальном режиме облачные сервисы не трогаем совсем
            try:
                changed = P.ensure_models(e)[0] or changed
            except Exception:
                pass
        if changed:
            self.cfg.save()
            self.push_keys()

    # ---------- разговор ----------
    def whole(self, text, limit):
        """Слишком длинный текст не режем молча: вопрос часто стоит в самом конце."""
        text = _text(limit + 1)(text)
        if len(text) > limit:
            raise Refused(self.tr("ask_long", n=limit))
        return text

    def do_ask(self, text=""):
        text = self.whole(text, ASK_LIMIT)
        if text:
            self.assistant.ask(text)

    def do_listen(self):
        if self.mode == "listening" and self.assistant.listener is None:
            self.assistant.rec_stop.set()   # повторное нажатие: передумал говорить
        else:
            self.assistant.listen_once()

    def do_stop(self):
        self.assistant.rec_stop.set()
        self.hush()
        self.assistant.speaker.stop()

    def hush(self):
        """Останавливает всю работу. Вопросы закрываются последними: иначе после «нет» начался бы следующий шаг."""
        work = [getattr(self.features.get(k), "do_stop", None) for k in ("routines", "textwork")]     # не focus: «стоп» не должен обрывать сеанс
        for step in (getattr(self.assistant.brain, "cancel", None), self.assistant.stop_auto, self.do_build_stop, *work, self.refuse_all):
            try:
                if step:
                    step()
            except Exception as e:          # сбой в одном месте не мешает остановить остальное
                print("stop:", type(e).__name__, e, file=sys.stderr)

    def do_say(self, text=""):
        self.assistant.speaker.stop()
        self.assistant.speaker.say(_text(4000)(text))

    def do_clear_chat(self):
        self.assistant.brain.reset()
        with self.lock:
            self.chat = []
            self.send("chat_reset", chat=[])

    def do_easter(self):
        self.assistant._say(easter.SPOKEN + " " + easter.cipher())

    # ---------- «Сделаю сам» ----------
    def do_auto_start(self, task="", seconds=60, way="mouse"):
        task = self.whole(task, 4000)
        if not task:
            raise Refused(self.tr("auto_empty"))
        if not self.d.get("allow_auto", True):
            raise Refused(self.tr("auto_off"))
        seconds = _num(10, MAX_AUTO)(seconds)
        self.d["auto_default_seconds"] = seconds
        self.cfg.save()
        if way == "code":
            return self.do_build_start(task, seconds)
        self.assistant.start_auto(task, seconds)

    def do_auto_stop(self):
        self.assistant.stop_auto()

    # ---------- создание приложений ----------
    def do_build_start(self, text="", seconds=3600):
        text = self.whole(text, 4000)
        if not self.d.get("builder_enabled", False):
            raise Refused(self.tr("build_disabled"))
        if not text:
            raise Refused(self.tr("build_empty"))
        seconds = _num(10, 3600)(seconds)
        with self.lock:
            if self.build["busy"]:
                raise Refused(self.tr("build_busy_msg"))
            self.build_stop = threading.Event()
            self.build = dict(busy=True, log=[], result=None, text=text, started=time.time())
        self.send("build", build=self.build)
        threading.Thread(target=self._build, args=(text, seconds, self.build_stop), daemon=True).start()

    def do_build_stop(self):
        with self.lock:
            if self.build["busy"] and not self.build_stop.is_set():
                self.build_stop.set()
                self.build["stopping"] = True
                self.send("build", build=self.build)

    def _build(self, text, seconds, stop):
        from . import builder

        def log(line):
            self.build["log"] = (self.build["log"] + [self.safe(line)])[-40:]
            self.send("build", build=self.build)
        try:
            kw = dict(stop=stop) if "stop" in inspect.signature(builder.build).parameters else {}
            res = builder.build(text, self.assistant.router, log=log, max_seconds=seconds, **kw)
        except Exception as e:
            res = dict(ok=False, path="", summary="", steps=0, error=str(e))
        self.build.update(busy=False, stopping=False, result=dict(ok=bool(res.get("ok")), path=str(res.get("path") or ""),
                                                 summary=str(res.get("summary") or ""), error=self.safe(res.get("error") or "", 1200)))
        self.send("build", build=self.build)
        self.window.attention()

    def do_build_open(self):
        path = (self.build.get("result") or {}).get("path")
        if path and Path(path).is_dir():
            self.open_path(path)

    # ---------- таймеры и курсы ----------
    def do_timer_add(self, text="", minutes=0):
        try:
            minutes = float(str(minutes).replace(",", "."))
        except ValueError:
            minutes = 0.0
        if not math.isfinite(minutes) or not 0 < minutes <= 1440:
            raise Refused(self.tr("timer_bad"))
        t = dict(id=os.urandom(4).hex(), text=_text(120)(text) or self.tr("timer_default"), end=time.time() + minutes * 60, total=minutes * 60)
        with self.lock:
            self.timers = sorted(self.timers + [t], key=lambda x: x["end"])
            th = self.alarms[t["id"]] = threading.Timer(minutes * 60, self._timer_done, args=(t["id"],))
            th.daemon = True
            th.start()
        self.send("timers", timers=self.timers)

    def do_timer_del(self, id=""):
        with self.lock:
            self.timers = [t for t in self.timers if t["id"] != id]
            th = self.alarms.pop(id, None)
        if th:
            th.cancel()
        self.send("timers", timers=self.timers)

    def _timer_done(self, tid):
        with self.lock:
            t = next((x for x in self.timers if x["id"] == tid), None)
            self.timers = [x for x in self.timers if x["id"] != tid]
            th = self.alarms.pop(tid, None)
        if th:
            th.cancel()
        if t is None:                       # таймер удалили раньше
            return
        self.send("timers", timers=self.timers)
        self.send("timer_done", text=t["text"])
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass
        self.window.attention()
        self.assistant.speaker.say(self.tr("timer_done", text=t["text"]))

    def do_rates(self):
        from . import rates as RT
        try:
            vals, stamp = RT.fetch()
        except Exception as e:
            raise Refused(self.tr("rates_err", err=self.safe(e, 120))) from e
        self.rates = dict(values=vals, stamp=stamp)
        self.send("rates", rates=self.rates)

    # ---------- ключи ----------
    @staticmethod
    def key_id(e):
        return hashlib.sha256(f"{e.get('provider')}\0{e.get('key')}".encode()).hexdigest()[:16]

    def keys(self):
        now, router, out = time.time(), self.assistant.router, []
        for e in list(self.d["keys"]):
            key, res = e.get("key", ""), self.key_res.get(e.get("key", ""))
            until = router.cool.get(key, 0)
            state = ("off" if not e.get("enabled", True) else "dead" if key in router.dead else "cool" if until > now
                     else "err" if res and not res[0] else "idle" if self.d.get("local_mode") and e.get("provider") != "ollama" else "ok")
            out.append(dict(id=self.key_id(e), provider=e.get("provider", ""), masked="" if e.get("provider") == "ollama" else mask(key),
                            label=P.PROVIDERS.get(e.get("provider"), {}).get("label", e.get("provider", "?")), model=e.get("model", ""),
                            vision=e.get("vision_model", ""), enabled=e.get("enabled", True), state=state,
                            until=until if state == "cool" else 0, testing=bool(res and res[0] is None),
                            note=self.safe(res[1]) if res and res[1] else ""))
        return out

    def push_keys(self):
        self.send("keys", keys=self.keys())
        self.send("privacy", privacy=self.privacy())

    def entry(self, kid):
        for i, e in enumerate(self.d["keys"]):
            if self.key_id(e) == kid:
                return i, e
        raise Refused(self.tr("no_keys"))

    def do_key_save(self, id="", provider="", key="", model="", vision=""):
        if provider not in P.PROVIDERS:
            raise ValueError("неизвестный сервис")
        key = _text(400)(key)
        old = self.entry(id)[1] if id else None
        if old and not key:                 # поле оставили пустым: ключ не меняется
            key = old["key"]
        if provider == "ollama":
            key = key or "ollama"
        if not key:
            raise Refused(self.tr("key_empty"))
        base = P.PROVIDERS[provider]
        new = dict(old or {}, provider=provider, key=key, model=_text(160)(model) or base["model"],
                   vision_model=_text(160)(vision), enabled=(old or {}).get("enabled", True))
        with self.lock:
            was = list(self.d["keys"])
            others = [e for e in self.d["keys"] if e is not old]
            if any(e["key"] == key and e["provider"] == provider for e in others):
                raise Refused(self.tr("key_dup"))
            if old:
                self.d["keys"][self.entry(id)[0]] = new
            else:
                self.d["keys"].append(new)
        try:
            self.cfg.save()
        except OSError:                     # не записался — не держим и в памяти, иначе повтор ответит «такой ключ уже есть»
            self.d["keys"][:] = was
            raise
        self.push_keys()
        self.bg(self._test, [new])

    def do_key_del(self, id=""):
        with self.lock:                     # между поиском и удалением список мог измениться: стёрся бы чужой ключ
            i, _e = self.entry(id)
            del self.d["keys"][i]
        self.cfg.save()
        self.push_keys()

    def do_key_toggle(self, id=""):
        with self.lock:
            _i, e = self.entry(id)
            e["enabled"] = not e.get("enabled", True)
        self.cfg.save()
        self.push_keys()

    def do_key_show(self, id=""):
        """Полный ключ отдаётся только по явному нажатию «Показать»."""
        return dict(key=self.entry(id)[1]["key"])

    def do_key_models(self, id="", provider="", key=""):
        """Список моделей сервиса для окна ключа."""
        if provider not in P.PROVIDERS:
            raise ValueError("неизвестный сервис")
        key = _text(400)(key) or (self.entry(id)[1]["key"] if id else "")
        if not key and provider != "ollama":
            raise Refused(self.tr("key_empty"))
        try:
            models = P.list_models(dict(provider=provider, key=key or "ollama"))
        except Exception as e:
            raise Refused(self.safe(str(e).replace(key or "\0", "***"), 200)) from e
        return dict(chat=P.rank_models(provider, models)[:40], vision=P.rank_models(provider, models, vision=True)[:40])

    def do_key_import(self, text=""):
        found = P.parse_keys_text(_text(20000)(text))
        with self.lock:
            have, added = {e["key"] for e in self.d["keys"]}, []
            for prov, key in found:
                if key not in have:
                    have.add(key)
                    added.append(P.new_entry(prov or "openai", key))
            if not added:
                raise Refused(self.tr("no_keys"))
            self.d["keys"].extend(added)
        self.cfg.save()
        self.push_keys()
        self.bg(self._test, added)
        return dict(count=len(added))

    def do_key_test(self, id=""):
        self.bg(self._test, [self.entry(id)[1]] if id else list(self.d["keys"]))

    def _test(self, entries):
        for e in entries:
            self.key_res[e["key"]] = (None, "")
        self.push_keys()
        changed = False
        for e in entries:
            try:
                ch, models = P.ensure_models(e)
                changed = changed or ch
                msg = self.tr("test_ok", n=len(models)) + (". " + self.tr("fixed", m=e.get("model", "")) if ch else "")
                self.key_res[e["key"]] = (True, msg)
                self.assistant.router.reset(e["key"])
            except Exception as ex:
                self.key_res[e["key"]] = (False, self.safe(str(ex).replace(e["key"], "***"), 240))
            self.push_keys()
        if changed:
            self.cfg.save()

    # ---------- локальная модель ----------
    def local_say(self, text, pct=None, warn=False, busy=True):
        self.local = dict(busy=busy, text=text, pct=pct, warn=warn)
        self.send("local", local=self.local)

    def _local(self, fn, *args):
        """Одновременно идёт одна настройка: повторные нажатия не запускают параллельные загрузки."""
        if not self.local_lock.acquire(blocking=False):
            raise Refused(self.tr("local_busy"))

        def run():
            try:
                fn(*args)
            except Exception as e:
                self.local_say(self.tr("local_err", err=self.safe(e)), warn=True, busy=False)
            finally:
                self.local_lock.release()
        threading.Thread(target=run, daemon=True).start()

    def do_local_detect(self):
        self._local(self._detect)

    def _start_ollama(self):
        if L.is_up():
            return True
        if not L.find_ollama():
            self.local_say(self.tr("local_noollama"), warn=True, busy=False)
            self.send("ollama_missing")
            return False
        self.local_say(self.tr("local_starting"))
        L.start_server()
        if not L.wait_up():
            raise RuntimeError(self.tr("ollama_silent"))
        return True

    def _detect(self):
        """Шаг 1: видеокарта и Ollama, затем страница покажет выбор моделей."""
        gpus = L.gpu_info()
        gpu = max(gpus, key=lambda g: g[1]) if gpus else None
        head = self.tr("local_gpu", gpu=gpu[0], gb=round(gpu[1] / 1024)) if gpu else self.tr("local_nogpu")
        self.local_say(head)
        if not self._start_ollama():
            return
        have, lists = L.installed(), {}
        for role in ("chat", "vision"):
            lists[role] = [dict(name=o["name"], gb=o["gb"], fits=o["fits"], rec=o["rec"], have=o["have"], req=o.get("req", ""),
                                note=L.note(o["name"], self.lang)) for o in L.options(gpu[1] if gpu else 0, role, have, limit=40, lang=self.lang)]
        self.local_say(head, busy=False)
        self.send("local_pick", head=head, lists=lists, chat=self.d.get("local_chat_model") or "", vision=self.d.get("local_vision_model") or "")

    def do_local_apply(self, chat="", vision=""):
        chat, vision = _text(120)(chat), _text(120)(vision)
        if not chat:
            raise Refused(self.tr("pick_need_chat"))
        self._local(self._apply, chat, vision)

    def _apply(self, chat, vision):
        """Шаг 2: скачать модели, загрузить в видеопамять, включить локальный режим."""
        if not self._start_ollama():
            return
        self.d.update(local_chat_model=chat, local_vision_model=vision)
        self.cfg.save()
        have = L.installed()
        for m in dict.fromkeys(x for x in (chat, vision) if x):
            if L.has_model(m, have):
                continue
            last = [None]

            def progress(pct, _status, m=m, last=last):
                if pct != last[0]:
                    last[0] = pct
                    self.local_say(self.tr("local_pull", model=m, pct="…" if pct is None else pct), pct=pct)
            L.pull(m, progress)
        self.local_say(self.tr("local_warm"))
        L.warm(chat)
        self.d["local_mode"] = True
        L.ensure_entry(self.d, chat, vision)
        self.cfg.save()
        self.send("settings", values=dict(local_mode=True, local_chat_model=chat, local_vision_model=vision))
        self.push_keys()
        self.local_say(self.tr("local_ready", chat=chat, vision=vision or "–"), busy=False)
        self.window.attention()

    def do_local_install(self, what="ollama"):
        if what not in ("ollama", "stt"):
            raise ValueError("неизвестный пакет")
        self._local(self._install, what)

    def _install(self, what):
        name = "Ollama" if what == "ollama" else "faster-whisper"
        self.local_say(self.tr("local_installing", what=name))
        ok, msg = L.install_ollama() if what == "ollama" else L.pip_install("faster-whisper")
        if ok:
            self.local_say(self.tr("local_installed", what=name), busy=False)
        else:
            if what == "ollama":
                webbrowser.open(LINKS["ollama"])
            self.local_say(self.tr("local_err", err=self.safe(msg or "winget")), warn=True, busy=False)
        self.send("stt_ready", ready=localstt.available())
        self.send("privacy", privacy=self.privacy())

    def _warm_local(self):
        if not L.is_up() and not (L.find_ollama() and L.start_server() and L.wait_up()):
            return
        if self.d.get("local_chat_model"):
            L.warm(self.d["local_chat_model"])

    # ---------- настройки ----------
    def do_set(self, path="", value=None):
        if path not in self.settings:
            raise ValueError("неизвестная настройка")
        value = self.settings[path](value)
        if path not in SETTINGS:            # настройки дополнений лежат отдельно
            with self.lock:
                self.d.setdefault("features", {})[path] = value
            self.cfg.save()
            self.send("settings", values={path: value})
            return dict(value=value)
        if path == "app_name":
            value = " ".join(value.split()) or DEFAULT_NAME
        if path in ("ui_left_hidden", "ui_tabs_hidden"):
            value = [x for x in value if x not in LOCKED]
        if path == "ui_theme" and value == "birthday" and not TH.birthday_active():
            raise ValueError("праздничный стиль доступен 22 декабря")
        if path == "always_listen" and value and not self._mic_ok():
            raise Refused(self.tr("mic_missing"))
        with self.lock:
            node, keys = self.d, path.split(".")
            for k in keys[:-1]:
                node = node.setdefault(k, {})
            if path == "ui_theme":
                self.theme = value
                if value != "birthday":     # праздничный стиль не запоминаем: завтра вернётся обычный
                    node[keys[-1]] = value
            else:
                node[keys[-1]] = value
        self._after(path, value)
        self.cfg.save()
        self.send("settings", values={path: self.value(path)})
        return dict(value=self.value(path))

    def _after(self, path, value):
        if path == "always_listen":
            with self.lock:
                self.mic_fails, self.mic_next, self.mic_since = 0, None, time.time()
                self.assistant.set_always_listen(value)
        elif path in ("app_name", "ui_theme"):
            P.NAME_HINT = self.name
            self.send("look", theme=self.theme, name=self.name, title=self.title())
        elif path == "ui_lang":
            self.send("lang", address=address_for(self.d))
            self.bg(self.run_selfcheck)
        elif path == "address":
            self.send("lang", address=address_for(self.d))
        elif path == "local_mode":
            self.local_say(self.tr("local_on" if value else "local_off"), busy=False)
            self.push_keys()
            if value and any(e.get("provider") == "ollama" for e in self.d["keys"]):
                self.bg(self._warm_local)
            elif value and not self.local_lock.locked():
                self.do_local_detect()      # модель ещё не выбрана: сразу предлагаем выбрать, иначе чат ответит ошибкой
        elif path in ("local_chat_model", "local_vision_model"):
            if self.d.get("local_chat_model") and any(e.get("provider") == "ollama" for e in self.d["keys"]):
                L.ensure_entry(self.d, self.d["local_chat_model"], self.d.get("local_vision_model") or "")
                self.push_keys()
        if path == "local_stt" and value and not localstt.available():
            self.local_say(self.tr("local_stt_missing"), warn=True, busy=False)
        if path in ("local_mode", "local_stt", "allow_screen", "tts.enabled", "tts.engine"):
            self.send("privacy", privacy=self.privacy())

    @staticmethod
    def _mic_ok():
        try:
            for again in (False, True):     # микрофон могли подключить после запуска: перечитываем список и смотрим ещё раз
                voice._stale = voice._stale or again
                if any(x.get("max_input_channels", 0) > 0 for x in voice._sounddevice().query_devices()):
                    return True
            return False
        except Exception:
            return False

    def do_layout_reset(self):
        for k in ("ui_left", "ui_left_hidden", "ui_tabs", "ui_tabs_hidden"):
            self.d.pop(k, None)
        self.cfg.save()
        self.send("settings", values={k: self.value(k) for k in ("ui_left", "ui_left_hidden", "ui_tabs", "ui_tabs_hidden")})

    def do_voice_test(self, lang=""):
        """Проба голоса: на языке интерфейса или на выбранном."""
        lang = lang if lang in LANGS else self.lang
        self.assistant.speaker.stop()
        say, text = self.assistant.speaker.say, self.tr("test_text", lang)
        say(text, lang=lang) if "lang" in inspect.signature(say).parameters else say(text)

    # ---------- система ----------
    @staticmethod
    def autostart_on():
        return AUTOSTART.exists() or AUTOSTART_OLD.exists()

    def do_autostart(self, on=False):
        if os.name != "nt":
            raise Refused("Windows")
        if on is True:
            AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
            if AUTOSTART_OLD.exists():
                AUTOSTART_OLD.unlink()
            icon = ROOT_DIR / "assets" / "pearmind.ico"
            ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:JL);$s.TargetPath=$env:JT;"
                  "$s.Arguments=$env:JA;$s.WorkingDirectory=$env:JW;$s.IconLocation=$env:JI;$s.Save()")
            target, args, folder = runtime.shortcut(ROOT_DIR)
            env = dict(os.environ, JL=str(AUTOSTART), JT=target, JA=args, JW=folder,
                       JI=str(icon if icon.exists() else ROOT_DIR / "assets" / "jarvis.ico"))
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, creationflags=NO_WINDOW, timeout=60)
        else:
            for lnk in (AUTOSTART, AUTOSTART_OLD):
                if lnk.exists():
                    lnk.unlink()
        on = self.autostart_on()
        self.send("autostart", on=on)
        return dict(on=on)

    def do_check_files(self):
        r = integrity.check(PKG)
        return dict(state=r["state"], text=self.tr("integrity_" + r["state"]), files=(r["changed"] + r["missing"] + r["extra"])[:30])

    @staticmethod
    def open_path(path):
        if os.name == "nt":
            os.startfile(str(path))
        else:
            print("open:", path)

    def do_open_log(self):
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.touch(exist_ok=True)
        self.open_path(LOG_PATH)

    def do_open_theme(self):
        self.open_path(TA.THEME_DIR)

    def do_link(self, id=""):
        url = LINKS.get(id) or next((p.get("url") for k, p in P.PROVIDERS.items() if k == id), None)
        if not url:
            raise ValueError("неизвестная ссылка")
        webbrowser.open(url)

    def do_open_url(self, url=""):
        """Ссылка из текста ответа: открывается только по нажатию и только http(s)."""
        if not re.match(r"^https?://[^\s]+$", str(url)):
            raise ValueError("разрешены только ссылки http и https")
        webbrowser.open(url)

    def do_window(self, title="", bg="", fg="", dark=True):
        """Страница сообщает цвета стиля, чтобы заголовок окна Windows был того же цвета."""
        hexa = re.compile(r"#[0-9a-fA-F]{6}")
        if hexa.fullmatch(str(bg)) and hexa.fullmatch(str(fg)):
            self.window.look(self.title(), bg, fg, dark is True)

    def do_clipboard(self):
        """Пункт «Вставить» в контекстном меню: в окне WebView2 своего меню у полей нет."""
        from . import winshell
        return dict(text=(winshell.clipboard() or "")[:200000])

    def do_front(self):
        """Просьба второй копии показать окно. Окно уже закрыли — отказываем и выходим, вторая копия запустится сама."""
        if self.seen and not self.stopping.is_set():
            for _ in range(4):              # закрытая страница видна только по неудачной отправке, обычно со второго раза
                if self.clients:
                    self.send("ping")
                    time.sleep(.1)
            for _ in range(10):             # страница могла перезагружаться: она вернётся за доли секунды
                if self.clients:
                    break
                time.sleep(.1)
            else:
                self.stopping.set()
        if self.stopping.is_set():
            raise Refused("closing")
        self.window.front()

    # ---------- вызов по имени ----------
    def call(self, name, args):
        owner, cmd = self, name
        if isinstance(name, str) and "." in name:
            fid, cmd = name.split(".", 1)
            owner = self.features.get(fid)
        fn = getattr(owner, "do_" + cmd, None) if isinstance(cmd, str) and cmd.isidentifier() else None
        if fn is None:
            raise ValueError("неизвестная команда")
        if not isinstance(args, dict) or any(not isinstance(k, str) for k in args):
            raise ValueError("неверные параметры")
        return fn(**clean(args))

