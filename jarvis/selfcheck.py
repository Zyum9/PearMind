"""Самопроверка при запуске: 5 агентов (конфиг, ключи ИИ, голос, экран, целостность файлов)
и проверка синтаксиса файлов пакета. Ничего не меняет без подтверждения пользователя.
"""
import importlib.util
import json
import sys
from pathlib import Path

from . import config, integrity
from .langs import pick

PKG = Path(__file__).resolve().parent


def _plural_agents(n):
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} агент работает"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} агента работают"
    return f"{n} агентов работают"


HEAD = {"ru": lambda n: _plural_agents(5) if n == 5 else "Агенты не отвечают" if not n else
        f"{'Работает' if n == 1 else 'Работают'} {_plural_agents(n).rsplit(' ', 1)[0]} из 5",
        "en": lambda n: "All 5 agents are working" if n == 5 else f"{n} of 5 agents are working",
        "it": lambda n: "Tutti e 5 gli agenti attivi" if n == 5 else f"{n} agenti su 5 attivi"}
NAMES = {"en": ("Config", "AI keys", "Voice", "Screen", "Integrity"),
         "it": ("Configurazione", "Chiavi IA", "Voce", "Schermo", "Integrità")}


# для остальных языков: переводы лежат в каталоге под ключами core.agents_all и core.agents_some
STR = {"agents_all": {"ru": "5 агентов работают", "en": "All 5 agents are working", "it": "Tutti e 5 gli agenti attivi"},
       "agents_some": {"ru": "Работает агентов: {n} из 5", "en": "{n} of 5 agents are working", "it": "{n} agenti su 5 attivi"}}


def head_text(n, lang="ru"):
    if lang in HEAD:
        return HEAD[lang](n)
    key = "agents_all" if n == 5 else "agents_some"
    return pick("core." + key, STR[key], lang).replace("{n}", str(n))


def _config_state(config_path):
    """-> (код причины или "", пояснение)."""
    try:
        bad = config.fitted(config.read_json(config_path))[1]
        return ("config_broken", "неверные значения: " + ", ".join(bad)) if bad else ("", "читается")
    except FileNotFoundError:
        return "", "файла нет, будут настройки по умолчанию"
    except OSError as e:
        return "config_locked", f"файл занят другой программой: {e}"
    except ValueError as e:
        return "config_broken", f"повреждён JSON: {e}"


def check_config(config_path):
    code, msg = _config_state(config_path)
    return not code, msg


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
    """Полная проверка. -> dict(agents=[(имя, ok, пояснение)], syntax=[...], integrity=dict, config_ok, codes).
    codes — причина сбоя каждого агента для перевода на странице, у исправных пустая строка."""
    cfg_code, cfg_msg = _config_state(config_path)
    cfg_ok = not cfg_code
    keys = [k for k in cfg.get("keys") or [] if k.get("enabled", True) and k.get("key")]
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
    codes = [cfg_code, "" if keys else "keys_none", "" if voice_ok else "voice_none", "" if screen_ok else "screen_none",
             "" if integ_ok else "files_" + integ["state"]]
    syntax = check_syntax(pkg)
    return dict(codes=codes, agents=agents, ok_count=sum(1 for a in agents if a[1]), syntax=syntax,
                integrity=integ, config_ok=cfg_code != "config_broken")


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
    """Откладывает копию испорченного файла и записывает то, что удалось спасти: пригодные значения,
    последнюю исправную копию или пустой файл (остальное возьмётся по умолчанию)."""
    p = Path(config_path)
    if _config_state(p)[0] != "config_broken":      # занятый файл не испорчен
        return []
    try:
        data = config.fitted(config.read_json(p))[0]
    except ValueError:
        data = config.read_good(p) or {}
    broken = config.set_aside(p, "broken")
    config.write_file(p, json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
    return [f"повреждённый файл сохранён как {broken.name}, создан новый config.json"]
