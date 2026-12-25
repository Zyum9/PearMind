"""Дополнения. Каждое — файл в этой папке с классом Feature(Base) и, если нужно, файл web/features/<id>.js.

Что умеет дополнение:
  id                     имя: команды страницы вызываются как "<id>.<команда>"
  do_<команда>(**args)   команда страницы; отказ с текстом для человека — raise Refused(...)
  TOOLS                  {имя действия: описание для модели}, выполняет tool_<имя>(action) -> self.ok(текст) | self.fail(текст)
  AUTO_TOOLS             какие из TOOLS разрешены в режиме «Сделаю сам» (по умолчанию никакие)
  SETTINGS               {"<id>.<имя>": (значение по умолчанию, проверка)}; читать self.get("имя"), менять self.put("имя", v)
  STR                    {ключ: {"ru":…, "en":…, "it":…}}, брать через self.tr(ключ, x=…); переводы — ключ "<id>.<ключ>"
  match(text)            фраза пользователя до обращения к модели; True — обработали сами (ответ через self.say)
  snapshot()             данные для страницы; после изменения вызвать self.push()
  start(), stop()        запуск и выход;  on_chat(item) — новая строка разговора: вызывается по порядку
                         в отдельном потоке и без замка ядра; не ждать сети и ответа человека, долгое — через core.bg(...)
  PRIVATE                поля действий, которых не должно быть в журнале commands.log
Данные: self.load(по умолчанию) и self.save(данные), файл <id>.json в папке программы, запись целиком.
"""
import importlib
import json
import os
import pkgutil
import sys
import threading
import time


class Base:
    id = ""
    TOOLS, SETTINGS, STR = {}, {}, {}
    AUTO_TOOLS, PRIVATE = (), ()
    blocked = False         # файл данных не удалось прочитать: не сохраняем поверх него

    def __init__(self, core):
        self.core = core
        self.lock = threading.RLock()

    # ---------- общие средства ----------
    @property
    def lang(self):
        return self.core.lang

    def tr(self, key, **kw):
        from ..langs import pick
        s = pick(f"{self.id}.{key}", self.STR[key], self.lang).replace("{name}", self.core.name)
        for k, v in kw.items():
            s = s.replace("{" + k + "}", str(v))
        return s

    def say(self, text):
        """Ответ в разговор и вслух."""
        self.core.assistant._say(text)

    @staticmethod
    def ok(text):
        return str(text)

    @staticmethod
    def fail(text):
        return "ошибка: " + str(text)       # по этому началу страница видит, что шаг не удался

    def get(self, name):
        path = f"{self.id}.{name}"
        return self.core.d.get("features", {}).get(path, self.SETTINGS[path][0])

    def put(self, name, value):
        return self.core.do_set(f"{self.id}.{name}", value)

    @property
    def path(self):
        from .. import config
        return config.DATA_DIR / f"{self.id}.json"

    def load(self, default):
        """Нет файла — default. Файл занят (антивирус, синхронизация) — ждём, а не вышло — не сохраняем поверх него."""
        for wait in (.05, .2, .5, 1, 0):
            try:
                data = json.loads(self.path.read_text(encoding="utf-8-sig"))
                self.blocked = False
                return data
            except FileNotFoundError:
                self.blocked = False
                return default
            except ValueError as e:         # испорченный файл не затираем: откладываем под новым именем
                print(f"{self.id}: {e}", file=sys.stderr)
                try:
                    os.replace(self.path, self.path.with_suffix(f".broken-{time.strftime('%Y%m%d-%H%M%S')}.json"))
                    self.blocked = False
                    return default
                except OSError:
                    pass
            except OSError as e:
                print(f"{self.id}: {e}", file=sys.stderr)
            time.sleep(wait)
        self.blocked = True
        return default

    def save(self, data):
        with self.lock:
            if self.blocked:                # при запуске файл не прочитался: в нём может быть больше, чем у нас
                print(f"{self.id}: файл не прочитан, сохранение пропущено", file=sys.stderr)
                return False
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            for wait in (.05, .2, .5, None):
                try:
                    os.replace(tmp, self.path)
                    return True
                except PermissionError:
                    if wait is None:
                        raise
                    time.sleep(wait)

    def push(self):
        self.core.send("feature", id=self.id, data=self.snapshot())
        check = getattr(self.core, "check_privacy", None)
        if check:
            check()

    # ---------- что переопределяют дополнения ----------
    def snapshot(self):
        return {}

    def match(self, text):
        return False

    def online(self):
        """Что дополнение само отправляет в интернет: строки "pr_<имя>" страницы «Система»."""
        return []

    def start(self): pass
    def stop(self): pass
    def on_chat(self, item): pass


def names():
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def load_all(core):
    """Сломанное дополнение не мешает остальным."""
    out = {}
    for n in names():
        try:
            f = importlib.import_module(f"{__name__}.{n}").Feature(core)
            out[f.id] = f
        except Exception as e:
            print(f"feature {n}: {type(e).__name__}: {e}", file=sys.stderr)
    return out
