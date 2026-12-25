"""Внешний вид из папки assets/theme: картинки кнопок и логотипа, цвета и шрифт в theme.json.

Замените файл в папке — вид поменяется после перезапуска. Нет файла — используется встроенный вид.
Все функции безопасны: при ошибке файла возвращают None и не роняют программу.
"""
import hashlib
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # папка программы (рядом с папкой jarvis)
THEME_DIR = ROOT / "assets" / "theme"
DEFAULT_IMAGES = {"logo": "logo.png", "button": "button.png", "button_accent": "button_accent.png"}
COLOR_KEYS = {"BG", "PANEL", "PANEL2", "LINE", "CY", "CY2", "DIM", "TXT", "AMB", "RED", "GRN", "OFF",
              "BTN", "LOGBG", "USER"}
# отпечатки шаблонов button.png и button_accent.png из комплекта: пока их не заменили, кнопки рисует сам стиль
TEMPLATES = {"aca4dfa1a4fce411be48a07ce7e9dc25b3baf07789122c10b081cde88b1d483a",
             "e196d60633ffb7910782635bcc9e3970934875a1221f33b459db8912dd99ed2c"}
_cache = {}


def manifest(theme_dir=THEME_DIR):
    """Читает theme.json. Ошибка в файле — пустой набор, программа работает со встроенным видом."""
    try:
        data = json.loads((Path(theme_dir) / "theme.json").read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def color_overrides(theme_dir=THEME_DIR):
    """Цвета из theme.json, которые переопределяют палитру стиля (только известные ключи, формат #rrggbb)."""
    out = {}
    colors = manifest(theme_dir).get("colors")
    for k, v in (colors if isinstance(colors, dict) else {}).items():
        if k in COLOR_KEYS and isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            out[k] = v
    return out


def font_family(theme_dir=THEME_DIR):
    f = manifest(theme_dir).get("font")
    return (f.strip() or None) if isinstance(f, str) else None


def image_path(key, theme_dir=THEME_DIR):
    """Путь к картинке по ключу (logo, button, button_accent) или None, если файла нет."""
    names = dict(DEFAULT_IMAGES)
    images = manifest(theme_dir).get("images")
    names.update({k: v for k, v in (images if isinstance(images, dict) else {}).items() if isinstance(v, str)})
    name = names.get(key)
    if not name:
        return None
    p = (Path(theme_dir) / name).resolve()
    if Path(theme_dir).resolve() not in p.parents or not p.is_file():   # не выходим за папку темы
        return None
    return p


def load_image(key, theme_dir=THEME_DIR):
    """Картинка темы (Pillow, RGBA) или None. Её подгоняет под размер элемента модуль skin."""
    p = image_path(key, theme_dir)
    if p is None:
        return None
    if p not in _cache:
        try:
            from PIL import Image
            data = p.read_bytes()
            if hashlib.sha256(data).hexdigest() in TEMPLATES:
                _cache[p] = None
            else:
                with Image.open(io.BytesIO(data)) as im:
                    _cache[p] = im.convert("RGBA")
        except Exception:                   # повреждённый файл: рисуем встроенный вид
            _cache[p] = None
    return _cache[p]


def reset_cache():
    _cache.clear()
