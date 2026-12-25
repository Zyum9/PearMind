"""Настройки PearMind (бывш. Jarvis). Хранятся в ~/.config/jarvis/config.json (права 600)."""
import copy
import json
import math
import os
import sys
import threading
import time
from pathlib import Path

from .langs import LANGUAGES

if os.name == "nt":
    APP_DIR = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Jarvis"
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Jarvis"
else:   # запуск на других ОС (для тестов)
    APP_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "jarvis"
    DATA_DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "jarvis"
CONFIG_PATH = APP_DIR / "config.json"
LOG_PATH = DATA_DIR / "commands.log"

DEFAULTS = {
    "cfg_version": 3,
    "allow_auto": True,         # режим «Сделаю сам» (управление мышью и клавиатурой)
    "pear_video_url": "https://youtu.be/Ky0Ssfqtz3I",   # видео, которое открывается по ключевым словам
    "video_triggers": ["груш", "ребус", "загадк", "головоломк"],   # слова-признаки запроса
    "auto_default_seconds": 60,
    "builder_enabled": True,       # сверхразум: только безопасные действия (см. builder.py: CODE_RISKS)
    "privacy_seen": False,         # показано ли окно о том, что уходит в облако
    "auto_cursor": "normal",    # движение курсора в «Сделаю сам»: off | fast | normal | slow
    "mic_sensitivity": 6,       # 1..10, выше = чувствительнее
    "mic_end_silence": 0.7,     # секунд тишины = конец фразы
    "wake_beep": True,          # короткий сигнал «услышал»
    "followup_seconds": 10,     # столько секунд после ответа слово активации не нужно
    "ui_lang": "ru",            # язык интерфейса: любой код из langs.LANGUAGES (новая установка: язык Windows)
    "reply_lang": "auto",       # язык ответов: auto или код из langs.LANGUAGES
    "address": "сэр",           # как Jarvis обращается к вам
    "persona": "classic",       # classic | friendly | concise | sarcastic | custom
    "custom_persona": "",
    "style": {"humor": 40, "verbosity": "short"},   # short | normal | detailed
    "tts": {
        "enabled": True,
        "engine": "edge",       # edge (онлайн, красивый) | espeak (офлайн)
        **{f"voice_{_c}": _v["voices"][0] for _c, _v in LANGUAGES.items()},
        "rate": 0,              # -50..50 %
        "pitch": 0,             # -50..50 Hz
        "volume": 100,          # 10..100 %
        "hello": True,          # при запуске сказать вслух, сколько агентов работает
    },
    "stt_language": "auto",     # auto или код из langs.LANGUAGES
    "always_listen": False,
    "wake_words": ["pearmind", "пирмайнд", "пэрмайнд", "пеармайнд", "джарвис", "jarvis"],
    "local_mode": False,          # только локальная модель (Ollama на этом ПК)
    "local_stt": False,           # распознавание речи на этом ПК (faster-whisper)
    "local_chat_model": "",
    "local_vision_model": "",
    "app_name": "PearMind",       # название, которое видно в окне и работает как слово активации
    "ui_orb": "auto",             # фигура: auto (груша) | pear | sphere | core; старое окно знает ещё значения из orbs.CHOICES
    "ui_theme": "green",          # стиль: любой из themes.THEME_ORDER
    "ui_motion": "auto",          # живая скульптура: auto | off (неподвижная картинка)
    "ui_seen": "",                # версия, в которой уже показали коллекцию стилей
    "allow_screen": True,
    "confirm_screen": False,    # спрашивать перед каждым снимком экрана
    "confirm_commands": "risky",  # risky | always
    "strategy": "fast",         # fast (самый быстрый) | balance (равномерно) | priority (по порядку списка)
    "max_steps": 5,
    "keys": [],                 # [{provider, key, model, vision_model, enabled}]
}


# чего нет в DEFAULTS, но что программа тоже хранит: нужен только вид значения
EXTRA = {"features": {}, "ui_left": [], "ui_left_hidden": [], "ui_tabs": [], "ui_tabs_hidden": []}
KEEP = 3                        # столько старых копий каждого вида храним: в них ключи


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


# ---------- проверка прочитанного ----------
def clean_text(s):
    """Убирает половинки символов (одиночные суррогаты): их нельзя ни сохранить, ни отправить странице."""
    try:
        s.encode("utf-8")
        return s
    except UnicodeEncodeError:
        return s.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "ignore")


def clean(v):
    """То же для вложенных данных; NaN и бесконечность становятся null. Возвращает копию."""
    if isinstance(v, str):
        return clean_text(str(v))
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    if isinstance(v, dict):
        return {clean_text(k) if isinstance(k, str) else k: clean(x) for k, x in list(v.items())}
    return [clean(x) for x in list(v)] if isinstance(v, (list, tuple)) else v


def _same_kind(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool)
    if isinstance(a, (int, float)):
        return isinstance(b, (int, float))
    return isinstance(b, type(a))


def _fit_keys(items, bad):
    out = []
    for e in items:
        if not isinstance(e, dict) or not isinstance(e.get("provider"), str) or not isinstance(e.get("key"), str):
            bad.append("keys")
        elif e["provider"] and e["key"].strip():
            e = dict(e, enabled=e["enabled"] if isinstance(e.get("enabled"), bool) else True)
            for m in ("model", "vision_model"):
                e[m] = e[m] if isinstance(e.get(m), str) else ""
            out.append(e)
    return out


def _fit(base, over, bad, path=""):
    out = {}
    for k, v in over.items():
        want = base.get(k)
        if k not in base:               # настройка другой версии: не трогаем
            out[k] = v
        elif not _same_kind(want, v):
            bad.append(path + k)
        elif isinstance(want, dict):
            out[k] = _fit(want, v, bad, f"{path}{k}.")
        elif path + k == "keys":
            out[k] = _fit_keys(v, bad)
        elif isinstance(want, list):
            out[k] = [x for x in v if isinstance(x, str)]
            if len(out[k]) < len(v):
                bad.append(path + k)
        else:
            out[k] = v
    return out


def fitted(raw):
    """Прочитанные настройки -> (только пригодные значения, список испорченных имён)."""
    if not isinstance(raw, dict):
        raise ValueError("в файле не настройки")
    bad = []
    return _fit({**DEFAULTS, **EXTRA}, clean(raw), bad), list(dict.fromkeys(bad))


# ---------- файлы ----------
_save_lock = threading.RLock()


def _retry(fn):
    """Файл может на миг занять антивирус или облачная синхронизация: пробуем около секунды."""
    for left in range(9, -1, -1):
        try:
            return fn()
        except FileNotFoundError:
            raise
        except OSError:
            if not left:
                raise
            time.sleep(0.1)


def read_json(path):
    """utf-8-sig: старый «Блокнот» добавляет в начало метку BOM."""
    return json.loads(_retry(Path(path).read_bytes).decode("utf-8-sig"))


def write_file(path, body):
    """Запись целиком: сначала рядом, затем замена. В файле ключи, поэтому недописанный кусок не оставляем."""
    path = Path(path)
    with _save_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())    # иначе при отключении питания вместо настроек мог остаться пустой файл
            _retry(lambda: os.replace(tmp, path))
        except BaseException:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            raise


def good_path(path):
    """Последняя заведомо исправная копия настроек."""
    return Path(path).with_suffix(".good.json")


def read_good(path):
    try:
        data, bad = fitted(read_json(good_path(path)))
        return None if bad else data
    except (OSError, ValueError):
        return None


def set_aside(path, kind):
    """Копия испорченного файла со временем в имени: прежние копии не затираются, хранятся последние KEEP."""
    path = Path(path)
    body = _retry(path.read_bytes)
    old = sorted(path.parent.glob(f"{path.stem}.*.{kind}.json"))
    if old and old[-1].read_bytes() == body:        # тот же файл при каждом запуске не копируем
        return old[-1]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    n = 1 + max((int(f.name.split(".")[-3][-3:]) for f in old if f".{stamp}-" in f.name), default=0)      # несколько за секунду
    new = path.with_name(f"{path.stem}.{stamp}-{n:03d}.{kind}.json")
    write_file(new, body)
    for f in old[:max(0, len(old) + 1 - KEEP)]:
        try:
            f.unlink()
        except OSError:
            pass
    return new


# основной код языка Windows (LANGID & 0x3FF) -> код языка программы
_WIN_LANG = {0x19: "ru", 0x09: "en", 0x10: "it", 0x22: "uk", 0x15: "pl", 0x07: "de", 0x0C: "fr", 0x0A: "es", 0x16: "pt",
             0x13: "nl", 0x1F: "tr", 0x05: "cs", 0x1D: "sv", 0x18: "ro", 0x11: "ja", 0x12: "ko", 0x04: "zh", 0x39: "hi"}


def system_language():
    """Язык интерфейса Windows, если он поддерживается, иначе английский (для новой установки)."""
    try:
        import ctypes
        code = _WIN_LANG.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
        return code if code in LANGUAGES else "en"
    except Exception:
        return "en"


def _changes(was, now):
    """Что изменилось в настройках с момента was."""
    out = {}
    for k, v in now.items():
        if isinstance(v, dict) and isinstance(was.get(k), dict):
            part = _changes(was[k], v)
            if part:
                out[k] = part
        elif k not in was or was[k] != v:
            out[k] = v
    return out


class Config:
    def __init__(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.blocked = None         # файл есть, но занят: здесь настройки на момент запуска, записывать нельзя
        self.load()

    def load(self):
        try:
            raw = read_json(CONFIG_PATH)
            data, bad = fitted(raw)
        except FileNotFoundError:
            self.data["ui_lang"] = system_language()
            return
        except OSError as e:        # занятый файл — не испорченный: запись закрыта, пока не прочитаем
            print("config is busy:", e, file=sys.stderr)
            self._apply(read_good(CONFIG_PATH) or {})
            self.blocked = copy.deepcopy(self.data)
            return
        except Exception as e:      # битый файл не должен ронять программу
            print("config load error:", e, file=sys.stderr)
            self._keep_copy()
            self._apply(read_good(CONFIG_PATH) or {})
            return
        if bad:
            print("config: wrong values ignored:", ", ".join(bad), file=sys.stderr)
            self._keep_copy()
        self._apply(data)
        if not bad and data:
            self._keep_good(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))

    def _apply(self, raw):
        data = _merge(copy.deepcopy(DEFAULTS), raw)
        if not raw:                                 # пустой файл после починки: как новая установка
            data["ui_lang"] = system_language()
        elif raw.get("cfg_version", 1) < 3:
            if raw.get("cfg_version", 1) < 2:
                data["confirm_screen"] = False      # больше не спрашиваем про снимок экрана
            data["strategy"] = "fast"               # сначала самые быстрые ключи
            data["cfg_version"] = 3
        # папка общая с другими версиями: языка оттуда здесь может не быть
        if data["ui_lang"] not in LANGUAGES:
            data["ui_lang"] = system_language()
        for k in ("reply_lang", "stt_language"):
            if data[k] != "auto" and data[k] not in LANGUAGES:
                data[k] = "auto"
        self.data = data

    @staticmethod
    def _keep_copy():
        try:                        # иначе первое же «Сохранить» стёрло бы ключи навсегда
            set_aside(CONFIG_PATH, "backup")
        except OSError as e:
            print("config backup:", e, file=sys.stderr)

    @staticmethod
    def _keep_good(body):
        try:
            good = good_path(CONFIG_PATH)
            if not good.exists() or good.read_bytes() != body:
                write_file(good, body)
        except OSError as e:
            print("config copy:", e, file=sys.stderr)

    def recover(self):
        """Повторное чтение занятого файла. True — запись снова разрешена, сделанные за это время изменения сохранены."""
        with _save_lock:
            if self.blocked is None:
                return True
            try:
                raw = fitted(read_json(CONFIG_PATH))[0]
            except FileNotFoundError:
                raw = None
            except OSError:
                return False
            except ValueError:
                self._keep_copy()
                raw = None
            mine = _changes(self.blocked, self.data)
            if raw is not None:
                was = {(e["provider"], e["key"]) for e in self.blocked["keys"]}
                now = {(e["provider"], e["key"]): e for e in mine.pop("keys", self.data["keys"])}
                self._apply(raw)
                _merge(self.data, mine)
                left = [e for e in self.data["keys"] if (e["provider"], e["key"]) in now or (e["provider"], e["key"]) not in was]
                have = {(e["provider"], e["key"]) for e in left}
                self.data["keys"] = left + [e for k, e in now.items() if k not in have]
            self.blocked = None
            return True

    def save(self):
        with _save_lock:            # сохраняют и окно, и рабочие потоки
            if self.blocked is not None and not self.recover():
                print("config is busy: not saved yet", file=sys.stderr)
                return
            self._write()

    def _write(self):
        body = json.dumps(clean(self.data), ensure_ascii=False, indent=2).encode("utf-8")      # ошибка здесь не тронет файл
        write_file(CONFIG_PATH, body)
        self._keep_good(body)


def log_action(text):
    """Журнал всех действий на ПК."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.replace("\n", " ⏎ ") + "\n")
    except Exception:
        pass


def address_for(data):
    """Обращение по умолчанию («сэр»/sir/signore) подстраивается под язык интерфейса; своё обращение не трогаем."""
    a = str(data.get("address", "sir")).strip()
    if a.lower() in {v["address"].lower() for v in LANGUAGES.values()}:
        return LANGUAGES.get(data.get("ui_lang", "ru"), {}).get("address", a)
    return a


DEFAULT_NAME = "PearMind"


def app_name(data):
    """Название помощника (можно поменять кнопкой в главном окне)."""
    return " ".join(str(data.get("app_name") or "").split())[:24] or DEFAULT_NAME


def wake_list(data):
    """Слова активации: из настроек + текущее название (чтобы оно всегда срабатывало)."""
    out = [w for w in data.get("wake_words", []) if w]
    n = app_name(data).lower()
    for w in (n, n.replace(" ", "")):
        if w and w not in out:
            out.append(w)
    return out
