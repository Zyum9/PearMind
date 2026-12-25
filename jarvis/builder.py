"""«Сверхразум»: модель пишет приложение в папке проекта, сама создаёт тесты, запускает их и правит ошибки.

Что здесь защищает, а что нет:
- этот модуль пишет файлы только внутри папки проекта в Projects; пути «..» и абсолютные отклоняются;
- перед каждым запуском код разбирается (scan_code): разрешены только перечисленные модули и вызовы;
- запуск идёт с урезанным окружением (без путей к профилю и ключей), с лимитом времени, вместе с потомками;
- это НЕ песочница операционной системы: программа работает с правами пользователя. Проверка кода отсекает известные
  опасные приёмы, но путь, собранный из кусочков во время работы, она не увидит. Готовую программу запускает сам человек.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import runtime, winctl
from .automation import in_thread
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

SYSTEM = """You build small, working Python applications inside a project folder. You work step by step.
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
- The code is checked before it runs. Not allowed: os.system, eval/exec, getattr with a computed name, ctypes, sockets, sending data,
  absolute paths, "..", the home folder, environment variables other than PEARMIND_SMOKE, "import os as x".
  Store data files next to app.py (Path(__file__).parent) or in a place the user picks in a file dialog.
  To read a web page use only urllib.request.urlopen("https://...") with the full address written as a plain string.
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

# ---------- проверка кода: разрешено только перечисленное ----------
# Разрешённые команды для чтения характеристик железа (без shell, только список готовых строк).
ALLOWED_COMMANDS = {"nvidia-smi", "wmic"}
_COMMAND_ARG = {"nvidia-smi": re.compile(r"--query-[\w-]+=[\w.,]+|--format=[\w,]+|-L|--list-gpus|-q"),
                "wmic": re.compile(r"(?!(?:call|create|delete|set|process|context|os)$)[\w,]+|/value|/format:(list|csv|value)", re.I)}
SAFE_MODULES = set("""__future__ abc argparse array ast atexit base64 binascii bisect bz2 calendar cmath cmd collections colorsys concurrent
    configparser contextlib copy csv curses dataclasses datetime decimal difflib enum errno fnmatch fractions functools glob graphlib
    gzip hashlib heapq hmac html io ipaddress itertools json keyword locale logging lzma math mimetypes msvcrt numbers operator pathlib
    platform pprint queue random re sched secrets shlex sqlite3 stat statistics string struct tarfile tempfile textwrap threading time
    tkinter traceback turtle types typing unicodedata unittest uuid warnings weakref winsound xml zipfile zlib zoneinfo
    psutil GPUtil pynvml cpuinfo""".split())
# из этих модулей доступны только названные имена, и только через точку: os.path, а не «x = os» или «import os as x»
LIMITED = {
    "os": set("""path environ getenv sep altsep linesep pathsep curdir extsep devnull name getcwd chdir listdir scandir walk stat
        makedirs mkdir remove unlink rmdir rename replace urandom cpu_count getpid get_terminal_size fspath fsync access utime
        R_OK W_OK F_OK X_OK PathLike DirEntry error""".split()),
    "sys": set("""argv exit path platform version version_info stdout stderr stdin maxsize getsizeof exc_info setrecursionlimit
        getrecursionlimit byteorder float_info getdefaultencoding implementation frozen _MEIPASS executable maxunicode""".split()),
    "shutil": set("copy copy2 copyfile copyfileobj copytree move which disk_usage get_terminal_size Error SameFileError".split()),
    "subprocess": set("""run Popen check_output call check_call PIPE DEVNULL STDOUT CREATE_NO_WINDOW TimeoutExpired CalledProcessError
        SubprocessError""".split()),
    "winreg": set("""OpenKey OpenKeyEx QueryValue QueryValueEx QueryInfoKey EnumKey EnumValue CloseKey KEY_READ KEY_QUERY_VALUE
        KEY_WOW64_64KEY KEY_WOW64_32KEY HKEY_LOCAL_MACHINE HKEY_CURRENT_USER HKEY_CLASSES_ROOT""".split()),
    "webbrowser": {"open", "open_new", "open_new_tab"},
    "urllib": {"request", "parse", "error"},
}
FROM_OK = {"os": {"path", "environ", "getenv", "getcwd", "listdir", "makedirs", "mkdir", "sep", "linesep", "walk", "scandir", "PathLike"},
           "sys": LIMITED["sys"], "shutil": {"copy", "copy2", "copyfile", "move", "which", "disk_usage", "get_terminal_size"},
           "subprocess": {"PIPE", "DEVNULL", "STDOUT", "CREATE_NO_WINDOW", "TimeoutExpired", "CalledProcessError", "SubprocessError"},
           "urllib": {"parse", "error"}}
ENV_OK = {"PEARMIND_SMOKE", "LANG", "TERM", "NO_COLOR", "COLUMNS", "LINES", "DISPLAY"}
WHY_MODULE = {
    "сокеты и сетевые серверы запрещены": "socket ssl socketserver http select selectors asyncio xmlrpc wsgiref",
    "передача данных по FTP/SMTP/SSH/Telnet": "ftplib smtplib paramiko telnetlib poplib imaplib nntplib",
    "отправка данных на сервер": "requests httpx urllib3 aiohttp",
    "управление или перехват клавиатуры и мыши": "pynput pyautogui keyboard mouse pywinauto",
    "низкоуровневые вызовы WinAPI через ctypes": "ctypes _ctypes cffi win32api win32con win32gui",
}
WHY_LIMITED = {"winreg": "запись в реестр Windows", "os": "запуск команд или опасная функция os", "shutil": "удаление папок целиком"}
BAD_NAMES = {"eval", "exec", "compile", "__import__", "globals", "locals", "vars", "breakpoint", "help",
             "__builtins__", "__loader__", "__spec__"}
# опасны у любого объекта: до них добираются в обход имени модуля
BAD_ATTRS = set("""popen startfile rmtree evalfile createcommand load_extension enable_load_extension attrgetter methodcaller
    get_type_hints FunctionType CodeType Tcl expanduser expandvars anchor create_subprocess_shell create_subprocess_exec
    SocketHandler DatagramHandler SMTPHandler HTTPHandler SysLogHandler NTEventLogHandler""".split())
HIDDEN_MODULES = {"os", "sys", "subprocess", "shutil", "builtins", "importlib", "ctypes", "socket", "nt", "posix", "winreg", "_winapi",
                  "webbrowser", "urllib"}
DUNDER_OK = {"__init__", "__name__", "__class__", "__doc__", "__str__", "__repr__", "__eq__", "__hash__", "__enter__", "__exit__",
             "__iter__", "__next__", "__len__", "__getitem__", "__setitem__", "__new__", "__post_init__", "__qualname__",
             "__version__", "__lt__", "__add__", "__call__", "__all__", "__file__", "__annotations__", "__setattr__"}
_ABSOLUTE = re.compile(r"[A-Za-z]:[\\/]|\\\\|//[\w?.]|~([\\/]|$)|/(etc|home|usr|var|root|tmp|mnt|bin|opt|Users)\b")
_CLIMB = re.compile(r"(^|[\\/])\.\.([\\/]|$)")
_AUTOSTART = re.compile(r"CurrentVersion[\\/]+Run|Start Menu[\\/]+Programs|[\\/]Startup\b", re.I)
_SECRET = re.compile(r"appdata|[\\/]?\.(ssh|aws|gnupg)\b|id_rsa|ntuser\.dat|login data", re.I)
_TCL_BAD = {"exec", "open", "load", "source", "eval", "socket", "interp", "uplevel", "after", "file", "cd", "glob", "send", "package"}
BAD_FILES = {".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".jse", ".wsf", ".wsh", ".hta", ".reg", ".msi", ".scr", ".pif", ".lnk",
             ".url", ".exe", ".com", ".dll", ".pyd", ".pyc", ".pyo", ".pyw", ".pyz", ".pth", ".cpl", ".msc", ".jar"}


def refuse_reason(description):
    low = description.lower()

    def said(w):                            # только с начала слова: «docs2pdf» — не cs2, «коронавирус» — не вирус
        return re.search(r"(?<![a-zа-яё0-9])" + re.escape(w), low)
    for w in REFUSE_TITLES:
        if said(w):
            return (f"клон чужой коммерческой игры ({w}) не делаю: это копия без разрешения правообладателя. "
                    "Опишите свою игру: механику, мир, управление, и я сделаю оригинальную")
    for w in REFUSE_WORDS:
        if said(w):
            return f"запрос связан с вредоносным ПО или слежкой ({w}): сборка не начинается"
    return ""


def _text_of(node):
    """Строка, известная без запуска: константа, склейка констант, f-строка (вместо вычисляемой части пустое место)."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _text_of(node.left), _text_of(node.right)
        return None if a is None and b is None else (a or "") + (b or "")
    if isinstance(node, ast.JoinedStr):
        return "".join(_text_of(v) or "" for v in node.values)
    return None


class _Scan(ast.NodeVisitor):
    def __init__(self, rel, local):
        self.rel, self.local, self.names, self.found, self.seen, self.free = rel, local, {}, [], set(), set()

    def bad(self, node, why):
        if why not in self.seen:
            self.seen.add(why)
            self.found.append(f"{self.rel}: строка {getattr(node, 'lineno', 0)}: {why}")

    def check(self, tree):
        for n in ast.walk(tree):                # сначала все импорты: функция выше по тексту может пользоваться ими раньше
            if isinstance(n, ast.Import):
                for a in n.names:
                    self.names[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
            elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
                for a in n.names:
                    self.names[a.asname or a.name] = f"{n.module}.{a.name}"
        self.visit(tree)
        return self.found

    def dotted(self, node):
        """Имя вместе с модулем: os.path.join. None, если это не обращение к импортированному модулю."""
        if isinstance(node, ast.Name):
            return self.names.get(node.id)
        if isinstance(node, ast.Attribute):
            base = self.dotted(node.value)
            return base and f"{base}.{node.attr}"
        return None

    # ----- импорт -----
    def module(self, node, name):
        top = name.split(".")[0]
        if top in self.local:
            return
        for why, mods in WHY_MODULE.items():
            if top in mods.split():
                self.bad(node, f"{why} ({top})")
                return
        if name == "logging.config" or (top not in SAFE_MODULES and top not in LIMITED):
            self.bad(node, f"модуль {name} не входит в разрешённые")

    def visit_Import(self, node):
        for a in node.names:
            top = a.name.split(".")[0]
            self.module(node, a.name)
            if a.asname and top in LIMITED and top not in self.local and a.name not in ("os.path", "urllib.parse", "urllib.error"):
                self.bad(node, f"import {a.name} as …: импортируйте без другого имени")

    def visit_ImportFrom(self, node):
        if node.level:
            return
        self.module(node, node.module)
        top = node.module.split(".")[0]
        if top in self.local:
            return
        for a in node.names:
            if a.name == "*":
                if top not in ("tkinter", "math", "turtle"):
                    self.bad(node, f"from {node.module} import *: перечислите имена")
            elif node.module == "urllib.request":
                self.bad(node, "from urllib.request import …: вызывайте urllib.request.urlopen('https://…') полностью")
            elif top in LIMITED and node.module not in ("os.path", "urllib.parse", "urllib.error") and a.name not in FROM_OK.get(top, ()):
                self.bad(node, f"from {node.module} import {a.name}: {WHY_LIMITED.get(top, 'запрещено')}")
            elif node.module == "os.path" and a.name in LIMITED or a.name in BAD_ATTRS or (
                    a.name.startswith("_") and node.module != "__future__" and a.name not in LIMITED.get(top, ())):
                self.bad(node, f"from {node.module} import {a.name} запрещено")
            elif a.name in sys.stdlib_module_names and a.name not in SAFE_MODULES and node.module != "urllib":
                self.bad(node, f"from {node.module} import {a.name} запрещено")

    # ----- имена и обращения через точку -----
    def visit_Name(self, node):
        if node.id in BAD_NAMES:
            self.bad(node, "eval/exec" if node.id in ("eval", "exec") else f"{node.id} запрещено")
        full = self.names.get(node.id)
        if id(node) not in self.free and full:
            if full in LIMITED and full not in self.local:
                self.bad(node, f"{node.id} как значение: обращайтесь к функциям через точку")
            elif full == "os.environ":
                self.bad(node, "переменные окружения, кроме PEARMIND_SMOKE")

    def visit_Attribute(self, node):
        self.free.add(id(node.value))
        base, full, attr = self.dotted(node.value), self.dotted(node), node.attr
        top = (base or "").split(".")[0]
        known = bool(base) and top not in self.local
        if known and base in LIMITED:
            if attr not in LIMITED[base]:
                self.bad(node, f"{base}.{attr}: {WHY_LIMITED.get(base, 'запрещено')}")
        elif known and base == "urllib.request":
            if attr != "urlopen":
                self.bad(node, "urllib.request: разрешён только urlopen, отправка данных запрещена")
        elif attr in BAD_ATTRS or attr in HIDDEN_MODULES:
            self.bad(node, f".{attr} запрещено")
        elif known and (attr.startswith("_") and attr not in DUNDER_OK
                        or attr in sys.stdlib_module_names and attr not in SAFE_MODULES):
            self.bad(node, f"{base}.{attr} запрещено")
        elif attr.startswith("__") and attr.endswith("__") and attr not in DUNDER_OK:
            self.bad(node, f"{attr} запрещено")
        elif attr == "parents" and id(node) not in self.free:
            self.bad(node, "parents: пользуйтесь Path(__file__).parent или parents[1]")
        elif attr == "home" and (full in ("pathlib.Path.home", "pathlib.home") or isinstance(node.value, ast.Call)
                                 and (self.dotted(node.value.func) or "").endswith("Path")):
            self.bad(node, "домашняя папка пользователя")
        if attr in ("kill", "terminate", "suspend", "send_signal", "nice") and "psutil" in self.names.values() and not known:
            self.bad(node, "завершение чужих процессов")
        if attr.startswith("nvmlDeviceSet"):
            self.bad(node, "изменение настроек видеокарты")
        if full == "os.environ" and id(node) not in self.free:
            self.bad(node, "переменные окружения, кроме PEARMIND_SMOKE")
        depth, n = 0, node                          # Path(__file__).parent.parent.parent — уже чужая папка
        while isinstance(n, ast.Attribute) and n.attr == "parent":
            depth, n = depth + 1, n.value
        if depth > 2:
            self.bad(node, "путь выше папки проекта")
        self.generic_visit(node)

    def visit_Subscript(self, node):
        v = node.value
        if self.dotted(v) == "os.environ":
            self.env(node, node.slice)
            self.free.add(id(v))
        if isinstance(v, ast.Attribute) and v.attr == "parents" and isinstance(node.slice, ast.Constant) and node.slice.value in (0, 1):
            self.free.add(id(v))
        self.generic_visit(node)

    def visit_Compare(self, node):                  # "PEARMIND_SMOKE" in os.environ
        for c in node.comparators:
            if self.dotted(c) == "os.environ":
                self.env(node, node.left)
                self.free.add(id(c))
        self.generic_visit(node)

    def env(self, node, key):
        if _text_of(key) not in ENV_OK:
            self.bad(node, "переменные окружения, кроме PEARMIND_SMOKE")

    # ----- строки: пути и автозапуск -----
    def visit_Constant(self, node):
        self.text(node)

    def visit_BinOp(self, node):
        self.text(node)
        self.generic_visit(node)

    def visit_JoinedStr(self, node):
        self.text(node)
        self.generic_visit(node)

    def text(self, node):
        t = _text_of(node)
        if not t or id(node) in self.free:
            return
        if _AUTOSTART.search(t):
            self.bad(node, "автозапуск")
        if _SECRET.search(t):
            self.bad(node, "данные других программ и ключи")
        if len(t) < 400 and _ABSOLUTE.match(t):
            self.bad(node, "обращение по абсолютному пути")
        if len(t) < 400 and _CLIMB.search(t):
            self.bad(node, "путь выше папки проекта (..)")

    # ----- вызовы -----
    def visit_Call(self, node):
        f, args = node.func, node.args
        full = self.dotted(f) or ""
        first = _text_of(args[0]) if args else None
        fname = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
        if full.split(".")[0] == "subprocess" and full.split(".")[-1] in ("run", "Popen", "check_output", "call", "check_call"):
            self.command(node)
        elif full in ("os.getenv", "os.environ.get", "os.environ.pop", "os.environ.setdefault"):
            self.env(node, args[0] if args else None)
        elif full.startswith("os.environ."):
            self.bad(node, "переменные окружения, кроме PEARMIND_SMOKE")
        elif full == "urllib.request.urlopen" or full.startswith("webbrowser."):
            whole = args and isinstance(args[0], ast.Constant) and re.match(r"https?://", str(args[0].value))
            if not whole or len(args) > 1 or any(k.arg not in ("timeout", "new", "autoraise") for k in node.keywords):
                self.bad(node, "адрес в интернете должен быть готовой строкой https://…, отправка данных запрещена")
        elif fname in ("getattr", "setattr", "delattr", "hasattr") and isinstance(f, ast.Name) and len(args) > 1:
            if not isinstance(args[1], ast.Constant):
                self.bad(node, f"{fname} с вычисляемым именем")
            else:                                   # getattr(os, "system") — то же самое, что os.system
                self.visit(ast.copy_location(ast.Attribute(args[0], str(args[1].value), ast.Load()), node))
        elif fname == "dict" and isinstance(f, ast.Attribute):
            if args and self.dotted(args[0]) == "os.environ":       # patch.dict(os.environ, {"PEARMIND_SMOKE": "1"})
                self.free.add(id(args[0]))
        elif fname in ("assertIn", "assertNotIn") and len(args) > 1 and self.dotted(args[1]) == "os.environ":
            self.env(node, args[0])
            self.free.add(id(args[1]))
        elif fname == "disk_usage" and args:
            self.free.add(id(args[0]))              # свободное место на диске можно спрашивать у любого диска
        if isinstance(f, ast.Attribute) and fname == "call" and (
                first in _TCL_BAD or first is None and getattr(f.value, "attr", getattr(f.value, "id", "")) == "tk"):
            self.bad(node, "команды Tcl, которые запускают программы")
        if isinstance(f, ast.Attribute) and fname == "eval" and not (
                first.startswith("tk::PlaceWindow") if first is not None else getattr(f.value, "id", "") in ("self", "cls")):
            self.bad(node, "eval/exec")
        if fname in ("open", "Path", "listdir", "walk", "scandir", "chdir", "join") and first and re.match(r"[A-Za-z]:$|[\\/]", first):
            if not (fname == "join" and isinstance(getattr(f, "value", None), ast.Constant)):       # "/".join(...) — не путь
                self.bad(node, "обращение по абсолютному пути")
        if fname == "dirname" and args and isinstance(args[0], ast.Call):
            depth, n = 1, args[0]
            while isinstance(n, ast.Call) and n.args:
                depth += (getattr(n.func, "attr", "") or getattr(n.func, "id", "")) == "dirname"
                n = n.args[0]
            if depth > 2:
                self.bad(node, "путь выше папки проекта")
        for k in node.keywords:                     # command="exec calc": строка в Tkinter — это сценарий Tcl
            if k.arg == "command" and _text_of(k.value):
                self.bad(node, "command в Tkinter должна быть функцией, а не строкой")
        self.generic_visit(node)

    def command(self, node):
        ok = f"subprocess только с разрешёнными командами ({', '.join(sorted(ALLOWED_COMMANDS))}) и готовым списком строк"
        for k in node.keywords:
            if k.arg == "shell" and not (isinstance(k.value, ast.Constant) and k.value.value is False):
                self.bad(node, "subprocess с shell=True")
            elif k.arg not in ("shell", "capture_output", "text", "encoding", "errors", "timeout", "check", "stdout", "stderr", "stdin",
                               "creationflags", "universal_newlines"):
                self.bad(node, ok)
        words = [_text_of(x) if isinstance(x, ast.Constant) else None for x in getattr(node.args[0], "elts", [])] if len(node.args) == 1 else []
        rx = _COMMAND_ARG.get(words[0]) if words else None
        if not rx or not all(w and rx.fullmatch(w) for w in words[1:]):
            self.bad(node, ok)


def scan_code(sb):
    """Проверяет все .py файлы проекта. -> список нарушений (пусто — всё чисто)."""
    found = []
    files = sorted(f for f in sb.dir.rglob("*") if f.suffix.lower() == ".py" and f.is_file())
    local = {p for f in files for p in f.relative_to(sb.dir).with_suffix("").parts}
    for f in files:
        rel = f.relative_to(sb.dir).as_posix()
        if f.stem in sys.stdlib_module_names and f.stem not in ("test", "this"):
            found.append(f"{rel}: файл назван как модуль Python {f.stem}, переименуйте его")
        try:
            tree = ast.parse(f.read_bytes(), rel)       # байты: кодировку из первой строки Python учтёт так же при запуске
        except (SyntaxError, ValueError) as e:
            found.append(f"{rel}: синтаксическая ошибка, строка {getattr(e, 'lineno', None) or '?'}: {getattr(e, 'msg', e)}")
            continue
        except (OSError, RecursionError, MemoryError) as e:
            found.append(f"{rel}: файл не удалось проверить: {type(e).__name__}")
            continue
        try:
            found += _Scan(rel, local - sys.stdlib_module_names).check(tree)
        except RecursionError:
            found.append(f"{rel}: слишком сложный код, упростите")
    return found


def _drop_if_empty(sb):
    """Удаляет папку проекта, если в ней ничего не создано (модель не ответила на первом шаге)."""
    try:
        if not any(p.is_file() for p in sb.dir.rglob("*")):
            shutil.rmtree(sb.dir, ignore_errors=True)
    except OSError:
        pass


def _clean(text):
    """Половинка эмодзи (одиночный суррогат) в ответе модели не должна ронять запись файла или журнала."""
    return str(text).encode("utf-8", "replace").decode("utf-8")


def write_log(sb, description, result):
    """Журнал сборки в папке проекта: что просили и чем кончилось."""
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {description.strip()[:300]} | {result}\n"
    try:
        with (sb.dir / "build_log.txt").open("a", encoding="utf-8", errors="replace") as fh:
            fh.write(line)
    except OSError:
        pass


def _env(tmp, **extra):
    """Окружение для сгенерированного кода: без ключей, путей профиля и настроек Python этого компьютера."""
    keep = ("SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "PATHEXT",
            "DISPLAY", "LANG")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    root = os.environ.get("SYSTEMROOT")
    env["PATH"] = os.pathsep.join([rf"{root}\System32", root, rf"{root}\System32\Wbem"]) if root else "/usr/bin:/bin"
    env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", **extra)
    return env


def _launch(sb, args, timeout, stop=None, **extra):
    """-> (код, вывод, причина остановки). Все потомки программы завершаются вместе с ней."""
    with tempfile.TemporaryDirectory(prefix="pearmind-", ignore_cleanup_errors=True) as tmp:
        code, out, why = winctl.run_tree([runtime.python()] + args, max(1, timeout), stop=stop and stop.is_set, cwd=str(sb.dir),
                                         env=_env(tmp, **extra), creationflags=NO_WINDOW)
    return code, out.decode("utf-8", "replace").replace("\r\n", "\n"), why


class Sandbox:
    def __init__(self, name):
        slug = re.sub(r"[^\w\-]+", "_", name.strip(), flags=re.UNICODE).strip("_")[:40] or "app"
        stamp = time.strftime("%Y%m%d-%H%M%S")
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
        try:
            size = len(text.encode("utf-8"))
        except UnicodeEncodeError:
            raise BuildError("в content половинка символа (одиночный суррогат \\ud83d): запишите символ целиком") from None
        if size > MAX_FILE_BYTES:
            raise BuildError("файл слишком большой")
        p = self.path(rel)
        if any(re.search(re.escape(x) + r"[. ]*$", p.name.lower()) for x in BAD_FILES):
            raise BuildError(f"файлы {p.suffix or p.name} создавать нельзя: программа состоит из .py и данных")
        files = [x for x in self.dir.rglob("*") if x.is_file() and x.suffix != ".pyc"]
        if not p.exists() and len(files) >= MAX_FILES:
            raise BuildError("слишком много файлов в проекте")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return f"записано {rel} ({len(text)} симв.)"

    def read(self, rel):
        p = self.path(rel)
        if not p.is_file():
            raise BuildError(f"файла нет: {rel}")
        return p.read_text(encoding="utf-8", errors="replace")[:20000]

    def listing(self):
        files = sorted(str(x.relative_to(self.dir)).replace(os.sep, "/") for x in self.dir.rglob("*") if x.is_file())
        return "\n".join(files) or "(пусто)"

    def py(self, args, timeout, stop=None):
        code, out, why = _launch(self, args, timeout, stop, PYTHONPATH=str(self.dir))
        if why == "timeout":
            return -1, f"тесты не завершились за {timeout:.0f} с (возможно, зависание или ожидание ввода)"
        if why:
            return -1, "остановлено" if why == "stop" else "программа выводит слишком много текста"
        return code, out


def smoke_run(sb, stop=None, limit=None):
    """Запускает app.py в режиме проверки (PEARMIND_SMOKE=1). -> (успех, текст для модели)."""
    entry = sb.dir / "app.py"
    if not entry.is_file():
        return False, "нет app.py: программа должна лежать в файле app.py"
    limit = min(SMOKE_TIMEOUT, limit or SMOKE_TIMEOUT)
    code, full, why = _launch(sb, [str(entry)], limit, stop, PEARMIND_SMOKE="1")
    if why == "timeout":
        return False, (f"программа не завершилась за {limit:.0f} с в режиме проверки. "
                       "Добавьте проверку PEARMIND_SMOKE: создать окно, вызвать update() и выйти без mainloop()")
    if why:
        return False, "остановлено" if why == "stop" else "программа выводит слишком много текста"
    out = full[-1500:]
    if code != 0 or "Traceback" in out:
        return False, f"программа упала при запуске (код {code}):\n{out}"
    if "PEARMIND_WINDOW_OK" not in full:
        return False, ("программа не создала окно: в режиме проверки нет строки PEARMIND_WINDOW_OK. "
                       "Игра должна создать окно (tkinter Tk и Canvas) и только потом напечатать эту строку")
    return True, "программа создала окно и корректно завершилась"


def write_launcher(sb):
    """run.bat рядом с программой: двойной клик запускает app.py и не закрывает окно при ошибке."""
    py = str(Path(runtime.python() or "python.exe").with_name("python.exe"))      # Python самой программы: в PATH его может не быть
    text = ('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
            f'if exist "{py}" ("{py}" app.py) else (python app.py)\r\necho.\r\npause\r\n')
    (sb.dir / "run.bat").write_bytes(text.encode("utf-8"))
    return "run.bat"


def run_tests(sb, stop=None, limit=None):
    """-> (успех, текст для модели). Сначала проверка синтаксиса всех .py, потом unittest."""
    pys = sorted(str(x.relative_to(sb.dir)).replace(os.sep, "/") for x in sb.dir.rglob("*.py"))
    if not pys:
        return False, "в проекте нет .py файлов"
    for f in pys:
        code, out = sb.py(["-m", "py_compile", f], 20, stop)
        if code != 0:
            return False, f"синтаксическая ошибка в {f}:\n{out[-1500:]}"
    if not (sb.dir / "tests" / "test_app.py").is_file():
        return False, "нет файла tests/test_app.py: напишите тесты и повторите run_tests"
    code, out = sb.py(["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"], min(TEST_TIMEOUT, limit or TEST_TIMEOUT), stop)
    if code == 0 and "OK" in out:
        return True, out[-800:]
    return False, out[-2000:]


def parse_action(raw):
    """Достаёт первый JSON-объект из ответа модели (даже если он обёрнут в текст или ```)."""
    if not isinstance(raw, str):
        return None
    if "{" not in raw:
        return None
    try:
        obj = json.JSONDecoder(strict=False).raw_decode(raw, raw.index("{"))[0]      # локальные модели часто пишут «живые» переносы строк
    except ValueError:
        return None
    return obj if isinstance(obj, dict) and "action" in obj else None


def _ask(router, messages):
    try:
        return router.chat(messages, json_mode=True, max_tokens=MAX_REPLY)
    except TypeError:                       # простой маршрутизатор без max_tokens (тесты)
        return router.chat(messages, json_mode=True)


def build(description, router, log=lambda t: None, max_steps=MAX_STEPS, max_seconds=MAX_SECONDS, clock=None, stop=None):
    """Главный цикл. stop — threading.Event: прерывает и ожидание модели, и запуск программы.
    -> dict(ok, path, summary, steps, error)."""
    if not description or not description.strip():
        raise BuildError("опишите, какое приложение нужно")
    description = _clean(description)
    reason = refuse_reason(description)
    if reason:
        return dict(ok=False, path="", summary="", steps=0, error=reason)
    if runtime.python() is None:
        return dict(ok=False, path="", summary="", steps=0, error=runtime.NO_PYTHON)
    sb = Sandbox(description)
    log(f"Папка проекта: {sb.dir}")
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Build this application: {description.strip()}\nStart with a write action."}]
    tests_ok = False
    smoke_ok = False
    now = clock or time.monotonic
    deadline = now() + max(10, min(MAX_SECONDS, int(max_seconds)))

    def halted():
        return "stop" if stop is not None and stop.is_set() else "time" if now() >= deadline else ""

    def end(why, steps):
        write_log(sb, description, "остановлено" if why == "stop" else "остановлено: лимит времени")
        return dict(ok=False, path=str(sb.dir), summary="", steps=steps, error=("остановлено" if why == "stop" else "лимит времени исчерпан")
                    + ", последняя версия в папке проекта")
    for step in range(1, max_steps + 1):
        why = halted()
        if why:
            return end(why, step - 1)
        try:
            got, why = in_thread(lambda: _ask(router, messages), halted)
            why = why or halted()
            if why:
                return end(why, step - 1)
            raw = _clean(got[1])
        except Exception as e:
            _drop_if_empty(sb)
            return dict(ok=False, path="", summary="", steps=step,
                        error=f"модель не ответила: {e}. Проверьте, что модель запущена и помещается в память")
        act = parse_action(raw)
        messages.append({"role": "assistant", "content": raw[:24000]})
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
                    smoke_ok, result = smoke_run(sb, stop, deadline - now())
                log(f"[{step}] запуск программы: {'ок' if smoke_ok else 'ошибка'}")
            elif kind == "run_tests":
                risks = scan_code(sb)
                if risks:
                    tests_ok = False
                    result = ("тесты не запущены: в коде опасные вызовы, перепишите без них:\n"
                              + "\n".join(risks[:10]))
                    log(f"[{step}] код отклонён: {len(risks)} нарушений")
                else:
                    tests_ok, result = run_tests(sb, stop, deadline - now())
                    log(f"[{step}] тесты: {'пройдены' if tests_ok else 'ошибки'}")
            elif kind == "done":
                if tests_ok and smoke_ok and not scan_code(sb):
                    write_launcher(sb)
                    log(f"[{step}] готово")
                    write_log(sb, description, "готово")
                    return dict(ok=True, path=str(sb.dir), summary=_clean(act.get("summary", "")), steps=step, error="")
                result = ("Ещё не готово: нужны пройденные тесты (run_tests) и успешный запуск программы (run_app). "
                          "Выполните их и исправьте ошибки.")
            elif kind == "give_up":
                return dict(ok=False, path=str(sb.dir), summary="", steps=step,
                            error=_clean(act.get("reason", "модель не справилась")))
            else:
                result = f"неизвестное действие: {kind}"
        except (BuildError, OSError, ValueError) as e:      # плохое имя файла (nul, пробелы, \\0) исправит сама модель
            result = f"ошибка: {e}"
        result = _clean(result)
        messages.append({"role": "user", "content": f"Result:\n{result}"[:21000]})
        if len(messages) > 26:                       # держим историю короткой: системная инструкция + последние шаги
            messages = messages[:2] + messages[-22:]
    return dict(ok=False, path=str(sb.dir), summary="", steps=max_steps,
                error=f"не уложились в {max_steps} шагов, последняя версия в папке проекта")
