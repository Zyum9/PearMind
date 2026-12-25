"""Настройки PearMind (бывш. Jarvis). Хранятся в ~/.config/jarvis/config.json (права 600)."""
import copy
import json
import os
import threading
import time
from pathlib import Path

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
    "ui_lang": "ru",            # язык интерфейса: ru | en | it
    "reply_lang": "auto",       # язык ответов: auto | ru | en | it
    "address": "сэр",           # как Jarvis обращается к вам
    "persona": "classic",       # classic | friendly | concise | sarcastic | custom
    "custom_persona": "",
    "style": {"humor": 40, "verbosity": "short"},   # short | normal | detailed
    "tts": {
        "enabled": True,
        "engine": "edge",       # edge (онлайн, красивый) | espeak (офлайн)
        "voice_ru": "ru-RU-DmitryNeural",
        "voice_en": "en-GB-RyanNeural",
        "voice_it": "it-IT-DiegoNeural",
        "rate": 0,              # -50..50 %
        "pitch": 0,             # -50..50 Hz
        "volume": 100,          # 10..100 %
    },
    "stt_language": "auto",     # auto | ru | en | it
    "always_listen": False,
    "wake_words": ["pearmind", "пирмайнд", "пэрмайнд", "пеармайнд", "джарвис", "jarvis"],
    "local_mode": False,          # только локальная модель (Ollama на этом ПК)
    "local_stt": False,           # распознавание речи на этом ПК (faster-whisper)
    "local_chat_model": "",
    "local_vision_model": "",
    "app_name": "PearMind",       # название, которое видно в окне и работает как слово активации
    "ui_orb": "auto",             # анимация «кружка»: auto (по стилю) или любой из orbs.CHOICES
    "ui_theme": "jarvis",         # стиль: любой из themes.THEME_ORDER
    "pet_enabled": True,          # маскот Pear9 на рабочем столе
    "allow_screen": True,
    "confirm_screen": False,    # спрашивать перед каждым снимком экрана
    "confirm_commands": "risky",  # risky | always
    "strategy": "fast",         # fast (самый быстрый) | balance (равномерно) | priority (по порядку списка)
    "max_steps": 5,
    "keys": [],                 # [{provider, key, model, vision_model, enabled}]
}


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


_save_lock = threading.Lock()


class Config:
    def __init__(self):
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                raw = json.load(f)
            _merge(self.data, raw)
            if raw.get("cfg_version", 1) < 2:
                self.data["confirm_screen"] = False   # больше не спрашиваем про снимок экрана
            if raw.get("cfg_version", 1) < 3:
                self.data["strategy"] = "fast"        # сначала самые быстрые ключи
                self.data["cfg_version"] = 3
        except FileNotFoundError:
            pass
        except Exception as e:  # битый файл не должен ронять программу
            print("config load error:", e)
            try:                # сохраняем копию: иначе первое же «Сохранить» стёрло бы ключи навсегда
                CONFIG_PATH.with_suffix(".backup.json").write_bytes(CONFIG_PATH.read_bytes())
            except OSError:
                pass

    def save(self):
        with _save_lock:        # сохраняют и окно, и рабочие потоки
            self._write()

    def _write(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CONFIG_PATH)
        try:
            os.chmod(CONFIG_PATH, 0o600)
        except OSError:
            pass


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
    if a.lower() in ("сэр", "sir", "signore"):
        return {"ru": "сэр", "en": "sir", "it": "signore"}.get(data.get("ui_lang", "ru"), a)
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
