"""Локальный режим: модель на видеокарте этого ПК через Ollama (без облака)."""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import requests

from . import providers as P
from .langs import pick

BASE = "http://127.0.0.1:11434"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def gpu_info():
    """[(название, видеопамять МБ)] по данным nvidia-smi; пусто, если видеокарты NVIDIA или драйвера нет."""
    exe = shutil.which("nvidia-smi") or r"C:\Windows\System32\nvidia-smi.exe"
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW).stdout
    except Exception:
        return []
    res = []
    for line in out.strip().splitlines():
        name, _, mem = line.rpartition(",")
        try:
            res.append((name.strip(), int(float(mem))))
        except ValueError:
            pass
    return res


def find_ollama():
    exe = shutil.which("ollama")
    if exe:
        return exe
    for env in ("LOCALAPPDATA", "ProgramFiles"):
        base = os.environ.get(env)
        if base:
            for sub in ("Programs/Ollama/ollama.exe", "Ollama/ollama.exe"):
                p = Path(base) / sub
                if p.exists():
                    return str(p)
    return None


def is_up(timeout=2.0):
    try:
        return requests.get(BASE + "/api/version", timeout=timeout).ok
    except Exception:
        return False


def start_server():
    exe = find_ollama()
    if not exe:
        return False
    env = dict(os.environ, OLLAMA_KEEP_ALIVE="30m",        # не выгружать модель из видеопамяти 30 минут
               OLLAMA_CONTEXT_LENGTH="8192")              # контекст для истории шагов и сборщика
    subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=NO_WINDOW | getattr(subprocess, "DETACHED_PROCESS", 0))
    return True


def wait_up(seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        if is_up():
            return True
        time.sleep(0.5)
    return False


def installed():
    try:
        r = requests.get(BASE + "/api/tags", timeout=5)
        return [m.get("name", "") for m in r.json().get("models", [])]
    except Exception:
        return []


def has_model(model, have):
    if not model:
        return True
    return any(h == model or h == model + ":latest" or (":" not in model and h.startswith(model + ":")) for h in have)


def pull(model, progress=None):
    """Скачивает модель; progress(процент или None, статус). Бросает RuntimeError при ошибке."""
    r = requests.post(BASE + "/api/pull", json={"model": model, "stream": True}, stream=True, timeout=(10, 180))
    if r.status_code != 200:
        raise RuntimeError(f"Ollama: HTTP {r.status_code} {r.text[:120]}")
    for line in r.iter_lines():
        if not line:
            continue
        d = json.loads(line)
        if d.get("error"):
            raise RuntimeError(d["error"])
        if progress:
            total, done = d.get("total") or 0, d.get("completed") or 0
            progress(int(done * 100 / total) if total else None, d.get("status", ""))


def warm(model, keep="30m"):
    """Загружает модель в видеопамять заранее, чтобы первый ответ не ждал."""
    try:
        # тот же num_ctx, что и в чате: иначе первый вопрос заставит Ollama загрузить модель заново
        requests.post(BASE + "/api/generate", json={"model": model, "prompt": "", "keep_alive": keep,
                                                      "options": {"num_ctx": 8192}}, timeout=300)
        return True
    except Exception:
        return False


def recommend(vram_mb):
    """Модели под объём видеопамяти (по состоянию на осень 2026; названия можно поменять в настройках)."""
    gb = vram_mb / 1024
    if gb >= 22:
        return {"chat": "gemma3:27b", "vision": "qwen3-vl:8b"}
    if gb >= 14:
        return {"chat": "gemma3:12b", "vision": "qwen3-vl:8b"}
    if gb >= 11:
        return {"chat": "gemma3:12b", "vision": "qwen3-vl:4b"}
    if gb >= 7:
        return {"chat": "llama3.1:8b", "vision": "qwen3-vl:4b"}
    if gb >= 4:
        return {"chat": "gemma3:4b", "vision": "gemma3:4b"}
    return {"chat": "gemma3:1b", "vision": ""}


CATALOG = [   # имя, роль (chat | vision | both), размер скачивания ГБ (≈), описание по языкам
    ("gemma3:1b", "chat", 0.8, {"ru": "Самая лёгкая: простые ответы, только текст", "en": "Tiniest: simple answers, text only", "it": "Minima: risposte semplici, solo testo"}),
    ("llama3.2:1b", "chat", 1.3, {"ru": "Очень лёгкая, для слабых ПК и ноутбуков", "en": "Very light, for weak PCs", "it": "Molto leggera, per PC deboli"}),
    ("llama3.2:3b", "chat", 2.0, {"ru": "Лёгкая, быстрая, только текст", "en": "Light and fast, text only", "it": "Leggera e veloce, solo testo"}),
    ("qwen2.5:3b", "chat", 1.9, {"ru": "Лёгкая, неплохо понимает русский", "en": "Light, decent multilingual", "it": "Leggera, buona in più lingue"}),
    ("gemma3:4b", "both", 3.3, {"ru": "Лёгкая, видит изображения: подходит для экрана на слабой карте", "en": "Light, understands images", "it": "Leggera, capisce le immagini"}),
    ("qwen3-vl:4b", "vision", 3.3, {"ru": "Для экрана: легче и быстрее, чуть менее точная", "en": "For the screen: lighter, a bit less accurate", "it": "Per lo schermo: più leggera, un po' meno precisa"}),
    ("llama3.1:8b", "chat", 4.9, {"ru": "Быстрая универсальная, только текст", "en": "Fast all-rounder, text only", "it": "Veloce e versatile, solo testo"}),
    ("qwen2.5-coder:7b", "chat", 4.7, {"ru": "Для кода: скрипты и небольшие программы", "en": "For code: scripts and small programs", "it": "Per il codice: script e piccoli programmi"}),
    ("qwen3:8b", "chat", 5.2, {"ru": "Сильнее 8B-классов в рассуждениях, русский хороший", "en": "Stronger 8B-class reasoning", "it": "Ragionamento più forte nella classe 8B"}),
    ("qwen3-vl:8b", "vision", 6.1, {"ru": "Лучшая для экрана и режима «Сделаю сам»: хорошо понимает интерфейсы", "en": "Best for the screen and do-it-yourself mode", "it": "La migliore per lo schermo e «Fai da solo»"}),
    ("llama3.2-vision:11b", "vision", 7.9, {"ru": "Видит изображения, сильнее в английском", "en": "Understands images, strongest in English", "it": "Capisce le immagini, più forte in inglese"}),
    ("gemma3:12b", "both", 8.1, {"ru": "Лучший баланс: хорошо говорит по-русски и по-итальянски, видит изображения", "en": "Best balance: strong in many languages, understands images", "it": "Miglior equilibrio: ottima in più lingue, capisce le immagini"}),
    ("qwen2.5-coder:14b", "chat", 9.0, {"ru": "Сильная для кода: сборщик приложений и скрипты", "en": "Strong for code: app builder and scripts", "it": "Forte nel codice: builder di app e script"}),
    ("phi4:14b", "chat", 9.1, {"ru": "Сильная в рассуждениях и математике, отвечает по делу", "en": "Strong reasoning and math", "it": "Forte nel ragionamento e nella matematica"}),
    ("qwen3:14b", "chat", 9.3, {"ru": "Хорошо рассуждает, но медленнее (сначала «думает»)", "en": "Good reasoning, slower (it thinks first)", "it": "Ragiona bene, ma più lenta (prima pensa)"}),
    ("gpt-oss:20b", "chat", 14, {"ru": "Очень сильная, но занимает почти всю 16-гигабайтную память", "en": "Very strong, but fills almost all of a 16 GB card", "it": "Molto potente, ma occupa quasi tutta una scheda da 16 GB"}),
    ("gemma3:27b", "both", 17, {"ru": "Самая умная из семейства gemma, нужна видеокарта от 24 ГБ", "en": "Smartest of the gemma family, needs a 24 GB+ card", "it": "La più intelligente della famiglia, serve una scheda da 24 GB+"}),
    ("qwen2.5-coder:32b", "chat", 20, {"ru": "Очень сильная для кода, нужна карта от 24 ГБ", "en": "Very strong for code, needs a 24 GB+ card", "it": "Molto forte nel codice, serve una scheda da 24 GB+"}),
    ("qwen3:32b", "chat", 20, {"ru": "Одна из самых сильных open-моделей в своём классе, от 24 ГБ", "en": "One of the strongest open models in its class, 24 GB+", "it": "Tra le più forti della sua classe, da 24 GB"}),
    ("llama3.3:70b", "chat", 43, {"ru": "Очень сильная, мало видеопамяти: часть слоёв уйдёт в оперативку (медленно), нужно 64 ГБ ОЗУ", "en": "Very strong, mostly runs from system RAM (slow), needs 64 GB RAM", "it": "Molto forte, lenta: parte dei livelli va in RAM, servono 64 GB"}),
    ("llama4:scout", "chat", 67, {"ru": "Серверный уровень: нужна очень большая память, на обычном ПК не запустится", "en": "Server class: needs very large memory, not for a normal PC", "it": "Classe server: richiede memoria enorme, non per un PC normale"}),
]

# требования: (уровень, видеопамять минимум ГБ, оперативка рекомендуемая ГБ)
REQUIREMENTS = {
    "gemma3:1b": ("weak", 2, 8), "llama3.2:1b": ("weak", 2, 8), "llama3.2:3b": ("light", 3, 8),
    "qwen2.5:3b": ("light", 3, 8), "gemma3:4b": ("light", 4, 8), "qwen3-vl:4b": ("light", 4, 8),
    "llama3.1:8b": ("medium", 6, 16), "qwen2.5-coder:7b": ("medium", 6, 16), "qwen3:8b": ("medium", 7, 16),
    "qwen3-vl:8b": ("medium", 8, 16), "llama3.2-vision:11b": ("medium", 9, 16), "gemma3:12b": ("strong", 10, 16),
    "qwen2.5-coder:14b": ("strong", 11, 16), "phi4:14b": ("strong", 11, 16), "qwen3:14b": ("strong", 11, 16),
    "gpt-oss:20b": ("xl", 16, 32), "gemma3:27b": ("xl", 20, 32), "qwen2.5-coder:32b": ("xl", 24, 32),
    "qwen3:32b": ("xl", 24, 32), "llama3.3:70b": ("huge", 16, 64), "llama4:scout": ("huge", 24, 96),
}
STR = {
    "weak": {"ru": "слабая", "en": "weak", "it": "debole"},
    "light": {"ru": "лёгкая", "en": "light", "it": "leggera"},
    "medium": {"ru": "средняя", "en": "medium", "it": "media"},
    "strong": {"ru": "сильная", "en": "strong", "it": "forte"},
    "xl": {"ru": "очень сильная", "en": "very strong", "it": "molto forte"},
    "huge": {"ru": "серверная", "en": "server", "it": "server"},
    "needs": {"ru": "{t} · видеопамять от {v} ГБ · ОЗУ от {r} ГБ", "en": "{t} · GPU {v}+ GB · RAM {r}+ GB", "it": "{t} · GPU {v}+ GB · RAM {r}+ GB"},
    "no_winget": {"ru": "winget не найден: скачайте установщик на https://ollama.com/download",
                  "en": "winget was not found: download the installer from https://ollama.com/download",
                  "it": "winget non trovato: scarica il programma di installazione da https://ollama.com/download"},
    "frozen": {"ru": "в версии .exe дополнительные пакеты не ставятся, нужна обычная версия с install.bat",
               "en": "the .exe version cannot install extra packages, use the regular version with install.bat",
               "it": "la versione .exe non può installare pacchetti aggiuntivi, usa la versione normale con install.bat"},
}


def _tr(key, lang=None):
    return pick("local." + key, STR[key], lang or P.LANG())


def requirements_text(name, lang="ru"):
    """Строка с требованиями для окна выбора: уровень, видеопамять, оперативка."""
    req = REQUIREMENTS.get(name)
    if not req:
        return ""
    return _tr("needs", lang).replace("{t}", _tr(req[0], lang)).replace("{v}", str(req[1])).replace("{r}", str(req[2]))


def note(name, lang):
    row = next((c[3] for c in CATALOG if c[0] == name), None)
    return pick("local.note." + name, row, lang) if row else ""


def size_of(name):
    return next((g for n, _r, g, _x in CATALOG if n == name), None)


def options(vram_mb, role, have=(), limit=10, lang="ru"):
    """Модели для роли chat | vision: рекомендуемая первой, дальше от слабых к сильным.
    fits — влезает ли в видеопамять (по минимуму из REQUIREMENTS). Для каждой — строка требований."""
    gb = vram_mb / 1024 if vram_mb else 0
    rec = recommend(vram_mb).get(role, "")
    out = []
    for name, r, size, _n in CATALOG:
        if r in (role, "both"):
            vram_need = REQUIREMENTS.get(name, ("", size, 0))[1]
            fits = (vram_need <= gb) if gb else size <= 4
            out.append(dict(name=name, gb=size, fits=fits, rec=name == rec, have=has_model(name, have),
                            tier=REQUIREMENTS.get(name, ("",))[0], req=requirements_text(name, lang)))
    out.sort(key=lambda o: (not o["rec"], o["gb"]))          # от лёгкой к сильной, рекомендуемая первой
    out = out[:limit]
    for h in have:                                    # уже установленные у пользователя, которых нет в каталоге
        base = h[:-7] if h.endswith(":latest") else h
        if not any(base == c[0] for c in CATALOG) and (role == "chat" or P.is_vision("ollama", base)):
            out.append(dict(name=base, gb=None, fits=True, rec=False, have=True, tier="", req=""))
    return out


def ensure_entry(data, chat, vision):
    """Прописывает локальную модель в список ключей (ключ для Ollama не нужен)."""
    for e in data.setdefault("keys", []):
        if e.get("provider") == "ollama":
            e.update(model=chat, vision_model=vision, enabled=True, key=e.get("key") or "ollama")
            return e
    e = {"provider": "ollama", "key": "ollama", "model": chat, "vision_model": vision, "enabled": True}
    data["keys"].append(e)
    return e


def install_ollama(log=None):
    """Устанавливает Ollama через winget. -> (успех, сообщение)."""
    if not shutil.which("winget"):
        return False, _tr("no_winget")
    p = subprocess.run(["winget", "install", "-e", "--id", "Ollama.Ollama", "--accept-package-agreements",
                        "--accept-source-agreements", "--silent"], capture_output=True, encoding="utf-8", errors="replace",
                       timeout=1800, creationflags=NO_WINDOW)
    return p.returncode == 0, (p.stdout or p.stderr or "").strip()[-300:]


def pip_install(package):
    import sys
    if getattr(sys, "frozen", False):
        return False, _tr("frozen")
    p = subprocess.run([sys.executable, "-m", "pip", "install", package], capture_output=True, encoding="utf-8", errors="replace",
                       timeout=1800, creationflags=NO_WINDOW)
    return p.returncode == 0, (p.stdout or p.stderr or "").strip()[-300:]
