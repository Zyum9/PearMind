"""Самопроверка при запуске: 5 агентов (конфиг, ключи ИИ, голос, экран, целостность файлов)
и проверка синтаксиса файлов пакета. Ничего не меняет без подтверждения пользователя.
"""
import importlib.util
import json
import sys
from pathlib import Path

from . import integrity

PKG = Path(__file__).resolve().parent


def _plural_agents(n):
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} агент работает"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} агента работают"
    return f"{n} агентов работают"


HEAD = {"ru": lambda n: _plural_agents(n) + " из 5",
        "en": lambda n: f"{n} of 5 agents are working",
        "it": lambda n: f"{n} agenti su 5 attivi"}
NAMES = {"en": ("Config", "AI keys", "Voice", "Screen", "Integrity"),
         "it": ("Configurazione", "Chiavi IA", "Voce", "Schermo", "Integrità")}


def head_text(n, lang="ru"):
    return HEAD.get(lang, HEAD["en"])(n)


def check_config(config_path):
    p = Path(config_path)
    if not p.exists():
        return True, "файла нет, будут настройки по умолчанию"
    try:
        json.loads(p.read_text(encoding="utf-8"))
        return True, "читается"
    except ValueError as e:
        return False, f"повреждён JSON: {e}"


def check_syntax(pkg=PKG):
    """Компилирует каждый .py пакета. -> список (файл, ошибка)."""
    errors = []
    for f in sorted(Path(pkg).rglob("*.py")):
        if "__pycache__" in f.parts or integrity.DIR in f.parts:
            continue
        try:
            compile(f.read_text(encoding="utf-8"), str(f), "exec")
        except SyntaxError as e:
            errors.append((f.relative_to(pkg).as_posix(), f"строка {e.lineno}: {e.msg}"))
        except (UnicodeDecodeError, OSError) as e:
            errors.append((f.relative_to(pkg).as_posix(), str(e)))
    return errors


def run(cfg, config_path, pkg=PKG):
    """Полная проверка. -> dict(agents=[(имя, ok, пояснение)], syntax=[...], integrity=dict, config_ok)."""
    cfg_ok, cfg_msg = check_config(config_path)
    keys = [k for k in cfg.get("keys", []) if k.get("enabled", True) and k.get("key")]
    voice_ok = importlib.util.find_spec("edge_tts") is not None or sys.platform == "win32"
    screen_ok = importlib.util.find_spec("PIL") is not None
    integ = integrity.check(pkg)
    integ_ok = integ["state"] in ("ok", "nosig")      # неподписанная сборка — не поломка, пояснение видно в отчёте
    agents = [
        ("Конфиг", cfg_ok, cfg_msg),
        ("Ключи ИИ", bool(keys), f"включено ключей: {len(keys)}" if keys else "ни одного ключа"),
        ("Голос", voice_ok, "Edge или Windows" if voice_ok else "нет голосового движка"),
        ("Экран", screen_ok, "снимки доступны" if screen_ok else "нет Pillow"),
        ("Целостность", integ_ok, integ["message"]),
    ]
    syntax = check_syntax(pkg)
    return dict(agents=agents, ok_count=sum(1 for a in agents if a[1]), syntax=syntax,
                integrity=integ, config_ok=cfg_ok)


def summary_text(report, lang="ru"):
    head = head_text(report["ok_count"], lang)
    lines = [head, ""]
    for i, (name, ok, msg) in enumerate(report["agents"]):
        shown = NAMES.get(lang, {i: name})[i]
        lines.append(f"{'✓' if ok else '✗'} {shown}" + (f": {msg}" if lang == "ru" else ""))
    if report["syntax"]:
        lines.append("")
        lines.append({"ru": "Ошибки в файлах", "it": "Errori nei file"}.get(lang, "File errors") + f": {len(report['syntax'])}")
        for f, err in report["syntax"][:8]:
            lines.append(f"  {f}: {err}")
    return "\n".join(lines)


def can_fix_automatically(report):
    """Автоматически можно исправить только повреждённый конфиг. Ошибки кода — нет."""
    return not report["config_ok"]


def fix_automatically(config_path):
    """Переименовывает повреждённый config.json в .broken и создаёт пустой (остальное возьмётся по умолчанию)."""
    p = Path(config_path)
    actions = []
    if p.exists():
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            broken = p.with_suffix(".broken.json")
            p.replace(broken)
            p.write_text("{}", encoding="utf-8")
            actions.append(f"повреждённый файл сохранён как {broken.name}, создан новый config.json")
    return actions
