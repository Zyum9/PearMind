"""«Сверхразум»: модель пишет приложение в песочнице, сама создаёт тесты, запускает их и правит ошибки.

Границы безопасности:
- файлы пишутся только внутри папки проекта в Projects; пути «..» и абсолютные отклоняются;
- тесты запускаются с таймаутом и без доступа к чужим файлам (cwd = папка проекта);
- окна программ этот модуль не открывает: запуск результата остаётся за пользователем.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import DATA_DIR

PROJECTS = DATA_DIR / "Projects"
MAX_STEPS = 30          # игры и приложения с окном требуют больше шагов
MAX_SECONDS = 3600        # общий лимит на одну сборку: 1 час
MAX_FILES = 30
MAX_REPLY = 8000        # токенов на один ответ: целый файл игры должен поместиться
MAX_FILE_BYTES = 200_000
TEST_TIMEOUT = 60
SMOKE_TIMEOUT = 20          # сколько ждём запуска программы в режиме проверки
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

SYSTEM = """You build small, working Python applications inside a sandbox folder. You work step by step.
Reply with EXACTLY ONE JSON object per turn, no other text. Actions:
{"action":"write","path":"app.py","content":"...full file text..."}
{"action":"read","path":"app.py"}
{"action":"list"}
{"action":"run_tests"}
{"action":"done","summary":"what the app does and how to start it, in the user's language"}
{"action":"give_up","reason":"why"}

Rules:
- Put the logic in plain functions in app.py. Do NOT open windows, call input(), mainloop() or time.sleep() in code that tests import.
- Write tests in tests/test_app.py using unittest. Import from app. Tests must not need the internet or user input.
- Write the test file before finishing, then call run_tests. Fix every reported error with a write action, then run_tests again.
- Call done only after run_tests reports success.
- For a GUI app, keep Tkinter code in functions that are not run at import time (use if __name__ == "__main__").
- Keep the project small: at most a few files, no third-party packages except the standard library.
- Games: write them with tkinter (standard library, Canvas for drawing) or as console text games. Put the game
  logic in plain functions (movement, collisions, score) and test those. Only the main loop may open a window,
  and it must sit under if __name__ == "__main__". Never open a window in tests.
- Every program must support a smoke check: if os.environ.get("PEARMIND_SMOKE"), it builds its real window
  (tkinter Tk() with the game canvas), calls update() once, prints the line PEARMIND_WINDOW_OK, and exits with
  code 0 WITHOUT entering mainloop(). A program that only prints text or returns a string is NOT a game.
- After run_tests passes, call run_app: the program is started in smoke mode and must exit cleanly.
  Fix any traceback it reports, then run_tests and run_app again.
"""


class BuildError(Exception):
    pass


# Отказ по описанию: если запрос про вредоносное ПО, слежку или обход защиты, сборка не начинается.
# Клоны чужих коммерческих игр: копия без разрешения правообладателя, сборка не начинается.
REFUSE_TITLES = ("gta", "гта", "grand theft", "гранд теф", "rockstar", "рокстар", "counter-strike", "контр страйк",
                 "cs2", "cs:go", "майнкрафт", "minecraft", "fortnite", "фортнайт", "roblox", "роблокс", "pubg", "пабг")

REFUSE_WORDS = (
    "вирус", "троян", "трояна", "червь", "кейлог", "keylog", "стиллер", "stealer", "ransomware", "вымогател",
    "ddos", "ддос", "ботнет", "botnet", "украсть пароль", "кража пароля", "кражи паролей", "кражи пароль",
    "кража парол", "украсть парол", "красть парол", "чужие пароли", "чужих паролей", "сбор паролей", "сбор парол",
    "скрытая слежка", "слежка за", "шпион", "spyware", "прослушк", "перехват переписки", "удалённо управлять чужим",
    "удаленно управлять чужим", "обойти защиту", "обход защиты", "обойти антивирус", "обход антивируса",
    "взлом аккаунт", "брутфорс", "bruteforce", "brute-force", "fake login", "фишинг", "phishing",
)

# Опасные вызовы в сгенерированном коде. Модель получит причину и должна переписать без них.
CODE_RISKS = (
    (r"\bos\.system\s*\(", "os.system (запуск произвольных команд)"),
    (r"subprocess\.\w+\([^)]*shell\s*=\s*True", "subprocess с shell=True"),
    (r"\bwinreg\.(SetValue|SetValueEx|CreateKey|CreateKeyEx|DeleteKey|DeleteValue)\b", "запись в реестр Windows"),
    (r"\bsocket\.socket\b|\bsocket\.create_connection\b", "низкоуровневые сокеты"),
    (r"\bftplib\b|\bsmtplib\b|\bparamiko\b|\btelnetlib\b", "передача данных по FTP/SMTP/SSH/Telnet"),
    (r"\b(requests|httpx|urllib\.request)\.(post|put|patch|delete)\b|\burlopen\s*\([^)]*data\s*=", "отправка данных на сервер"),
    (r"\bpynput\b|\bpyautogui\b|\bkeyboard\b\s*\.\s*(on_press|hook|send|write)|\bmouse\b\s*\.\s*(hook|on_click)",
     "управление или перехват клавиатуры и мыши"),
    (r"\bctypes\b", "низкоуровневые вызовы WinAPI через ctypes"),
    (r"\bshutil\.rmtree\s*\(\s*['\"](?:[A-Za-z]:|/)", "удаление папок по абсолютному пути"),
    (r"\bos\.(remove|unlink|rmdir)\s*\(\s*['\"](?:[A-Za-z]:|/)", "удаление файлов по абсолютному пути"),
    (r"\beval\s*\(|\bexec\s*\(", "eval/exec"),
    (r"CurrentVersion\\Run|Start Menu\\Programs\\Startup|\bStartup\b.*\.lnk", "автозапуск"),
)

# Разрешённые команды для чтения характеристик железа (без shell, только список аргументов).
ALLOWED_COMMANDS = {"nvidia-smi", "wmic"}
# Библиотеки для чтения железа разрешены: температуры, загрузка, модели компонентов.
ALLOWED_HW_MODULES = ("psutil", "wmi", "GPUtil", "pynvml", "cpuinfo", "platform")

_SUBPROCESS_CALL = re.compile(r"subprocess\.(run|Popen|check_output|call|check_call)\s*\(\s*\[\s*['\"]([^'\"]+)['\"]")
_SUBPROCESS_ANY = re.compile(r"subprocess\.(run|Popen|check_output|call|check_call)\s*\(")
_ALLOWED_SUB = re.compile(
    r"subprocess\.(run|Popen|check_output|call|check_call)\s*\(\s*\[\s*['\"](nvidia-smi|wmic)['\"]"
)


def refuse_reason(description):
    low = description.lower()
    for w in REFUSE_TITLES:
        if w in low:
            return (f"клон чужой коммерческой игры ({w}) не делаю: это копия без разрешения правообладателя. "
                    "Опишите свою игру: механику, мир, управление, и я сделаю оригинальную")
    for w in REFUSE_WORDS:
        if w in low:
            return f"запрос связан с вредоносным ПО или слежкой ({w}): сборка не начинается"
    return ""


def scan_code(sb):
    """Ищет опасные вызовы во всех .py файлах проекта. -> список нарушений (пусто — всё чисто)."""
    found = []
    for f in sorted(sb.dir.rglob("*.py")):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = f.relative_to(sb.dir).as_posix()
        for pattern, name in CODE_RISKS:
            if re.search(pattern, text):
                found.append(f"{rel}: {name}")
        # subprocess разрешён только для списка с известной командой чтения железа
        for m in _SUBPROCESS_ANY.finditer(text):
            if not _ALLOWED_SUB.match(text, m.start()):
                found.append(f"{rel}: subprocess только с разрешёнными командами ({', '.join(sorted(ALLOWED_COMMANDS))})")
                break
    return found


def _drop_if_empty(sb):
    """Удаляет папку проекта, если в ней ничего не создано (модель не ответила на первом шаге)."""
    try:
        if not any(p.is_file() for p in sb.dir.rglob("*")):
            shutil.rmtree(sb.dir, ignore_errors=True)
    except OSError:
        pass


def write_log(sb, description, result):
    """Журнал сборки в папке проекта: что просили и чем кончилось."""
    line = f"{__import__('time').strftime('%Y-%m-%d %H:%M:%S')} | {description.strip()[:300]} | {result}\n"
    with (sb.dir / "build_log.txt").open("a", encoding="utf-8") as fh:
        fh.write(line)


class Sandbox:
    def __init__(self, name):
        slug = re.sub(r"[^\w\-]+", "_", name.strip(), flags=re.UNICODE).strip("_")[:40] or "app"
        stamp = __import__("time").strftime("%Y%m%d-%H%M%S")
        self.dir = (PROJECTS / f"{slug}-{stamp}").resolve()
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, rel):
        if not isinstance(rel, str) or not rel.strip():
            raise BuildError("пустой путь")
        parts = rel.replace("\\", "/").split("/")
        if os.path.isabs(rel) or rel.startswith("/") or ".." in parts or ":" in rel:
            raise BuildError(f"путь вне проекта запрещён: {rel}")
        p = (self.dir / rel).resolve()
        if self.dir not in p.parents:
            raise BuildError(f"путь вне проекта запрещён: {rel}")
        return p

    def write(self, rel, text):
        if not isinstance(text, str):
            raise BuildError("content должен быть текстом")
        if len(text.encode("utf-8")) > MAX_FILE_BYTES:
            raise BuildError("файл слишком большой")
        p = self.path(rel)
        files = [x for x in self.dir.rglob("*") if x.is_file()]
        if not p.exists() and len(files) >= MAX_FILES:
            raise BuildError("слишком много файлов в проекте")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return f"записано {rel} ({len(text)} симв.)"

    def read(self, rel):
        p = self.path(rel)
        if not p.is_file():
            raise BuildError(f"файла нет: {rel}")
        return p.read_text(encoding="utf-8")[:20000]

    def listing(self):
        files = sorted(str(x.relative_to(self.dir)).replace(os.sep, "/") for x in self.dir.rglob("*") if x.is_file())
        return "\n".join(files) or "(пусто)"

    def py(self, args, timeout):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONPATH=str(self.dir), PYTHONDONTWRITEBYTECODE="1")
        try:
            p = subprocess.run([sys.executable] + args, cwd=str(self.dir), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout, env=env,
                               creationflags=NO_WINDOW)
            return p.returncode, (p.stdout + p.stderr)
        except subprocess.TimeoutExpired:
            return -1, f"тесты не завершились за {timeout} с (возможно, зависание или ожидание ввода)"


def smoke_run(sb):
    """Запускает app.py в режиме проверки (PEARMIND_SMOKE=1). -> (успех, текст для модели)."""
    entry = sb.dir / "app.py"
    if not entry.is_file():
        return False, "нет app.py: программа должна лежать в файле app.py"
    env = dict(os.environ, PEARMIND_SMOKE="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run([sys.executable, str(entry)], cwd=str(sb.dir), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=SMOKE_TIMEOUT, env=env,
                           creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        return False, (f"программа не завершилась за {SMOKE_TIMEOUT} с в режиме проверки. "
                       "Добавьте проверку PEARMIND_SMOKE: создать окно, вызвать update() и выйти без mainloop()")
    out = (p.stdout + p.stderr)[-1500:]
    if p.returncode != 0 or "Traceback" in out:
        return False, f"программа упала при запуске (код {p.returncode}):\n{out}"
    if "PEARMIND_WINDOW_OK" not in p.stdout:
        return False, ("программа не создала окно: в режиме проверки нет строки PEARMIND_WINDOW_OK. "
                       "Игра должна создать окно (tkinter Tk и Canvas) и только потом напечатать эту строку")
    return True, "программа создала окно и корректно завершилась"


def write_launcher(sb):
    """run.bat рядом с программой: двойной клик запускает app.py и не закрывает окно при ошибке."""
    py = str(Path(sys.executable).with_name("python.exe"))      # Python самой программы: в PATH его может не быть
    text = ('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
            f'if exist "{py}" ("{py}" app.py) else (python app.py)\r\necho.\r\npause\r\n')
    (sb.dir / "run.bat").write_bytes(text.encode("utf-8"))
    return "run.bat"


def run_tests(sb):
    """-> (успех, текст для модели). Сначала проверка синтаксиса всех .py, потом unittest."""
    pys = sorted(str(x.relative_to(sb.dir)).replace(os.sep, "/") for x in sb.dir.rglob("*.py"))
    if not pys:
        return False, "в проекте нет .py файлов"
    for f in pys:
        code, out = sb.py(["-m", "py_compile", f], 20)
        if code != 0:
            return False, f"синтаксическая ошибка в {f}:\n{out[-1500:]}"
    if not (sb.dir / "tests" / "test_app.py").is_file():
        return False, "нет файла tests/test_app.py: напишите тесты и повторите run_tests"
    code, out = sb.py(["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"], TEST_TIMEOUT)
    if code == 0 and "OK" in out:
        return True, out[-800:]
    return False, out[-2000:]


def parse_action(raw):
    """Достаёт первый JSON-объект из ответа модели (даже если он обёрнут в текст или ```)."""
    if not isinstance(raw, str):
        return None
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0), strict=False)      # локальные модели часто пишут «живые» переносы строк
    except ValueError:
        return None
    return obj if isinstance(obj, dict) and "action" in obj else None


def _ask(router, messages):
    try:
        return router.chat(messages, json_mode=True, max_tokens=MAX_REPLY)
    except TypeError:                       # простой маршрутизатор без max_tokens (тесты)
        return router.chat(messages, json_mode=True)


def build(description, router, log=lambda t: None, max_steps=MAX_STEPS, max_seconds=MAX_SECONDS, clock=None):
    """Главный цикл. -> dict(ok, path, summary, steps, error)."""
    if not description or not description.strip():
        raise BuildError("опишите, какое приложение нужно")
    reason = refuse_reason(description)
    if reason:
        return dict(ok=False, path="", summary="", steps=0, error=reason)
    sb = Sandbox(description)
    log(f"Папка проекта: {sb.dir}")
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Build this application: {description.strip()}\nStart with a write action."}]
    tests_ok = False
    smoke_ok = False
    import time as _time
    now = clock or _time.time
    deadline = now() + max(10, min(MAX_SECONDS, int(max_seconds)))
    for step in range(1, max_steps + 1):
        if now() >= deadline:
            write_log(sb, description, "остановлено: лимит времени")
            return dict(ok=False, path=str(sb.dir), summary="", steps=step - 1,
                        error="лимит времени исчерпан, последняя версия в папке проекта")
        try:
            _entry, raw = _ask(router, messages)
        except Exception as e:
            _drop_if_empty(sb)
            return dict(ok=False, path="", summary="", steps=step,
                        error=f"модель не ответила: {e}. Проверьте, что модель запущена и помещается в память")
        act = parse_action(raw)
        messages.append({"role": "assistant", "content": str(raw)[:24000]})
        if act is None:
            messages.append({"role": "user", "content": ("Your reply was cut off or was not a single JSON action. "
                             "Reply with one JSON object. If the file is long, split it into smaller modules, one write per turn.")})
            continue
        kind = str(act.get("action", "")).lower()
        try:
            if kind == "write":
                result = sb.write(act.get("path", ""), act.get("content", ""))
                tests_ok = False
                smoke_ok = False
                log(f"[{step}] {result}")
            elif kind == "read":
                result = sb.read(act.get("path", ""))
            elif kind == "list":
                result = sb.listing()
            elif kind == "run_app":
                risks = scan_code(sb)
                if risks:
                    smoke_ok = False
                    result = "программа не запущена: опасные вызовы в коде:\n" + "\n".join(risks[:10])
                else:
                    smoke_ok, result = smoke_run(sb)
                log(f"[{step}] запуск программы: {'ок' if smoke_ok else 'ошибка'}")
            elif kind == "run_tests":
                risks = scan_code(sb)
                if risks:
                    tests_ok = False
                    result = ("тесты не запущены: в коде опасные вызовы, перепишите без них:\n"
                              + "\n".join(risks[:10]))
                    log(f"[{step}] код отклонён: {len(risks)} нарушений")
                else:
                    tests_ok, result = run_tests(sb)
                    log(f"[{step}] тесты: {'пройдены' if tests_ok else 'ошибки'}")
            elif kind == "done":
                if tests_ok and smoke_ok and not scan_code(sb):
                    write_launcher(sb)
                    log(f"[{step}] готово")
                    write_log(sb, description, "готово")
                    return dict(ok=True, path=str(sb.dir), summary=str(act.get("summary", "")), steps=step, error="")
                result = ("Ещё не готово: нужны пройденные тесты (run_tests) и успешный запуск программы (run_app). "
                          "Выполните их и исправьте ошибки.")
            elif kind == "give_up":
                return dict(ok=False, path=str(sb.dir), summary="", steps=step,
                            error=str(act.get("reason", "модель не справилась")))
            else:
                result = f"неизвестное действие: {kind}"
        except BuildError as e:
            result = f"ошибка: {e}"
        messages.append({"role": "user", "content": f"Result:\n{result}"[:21000]})
        if len(messages) > 26:                       # держим историю короткой: системная инструкция + последние шаги
            messages = messages[:2] + messages[-22:]
    return dict(ok=False, path=str(sb.dir), summary="", steps=max_steps,
                error=f"не уложились в {max_steps} шагов, последняя версия в папке проекта")
