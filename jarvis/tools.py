"""Действия Jarvis на ПК под Windows: сайты, программы, PowerShell, экран, окна, громкость."""
import base64
import fnmatch
import io
import os
import re
import shlex
import shutil
import subprocess
import time
import webbrowser

from . import winctl
from .config import app_name
from .config import log_action
from .langs import pick

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

SAFE_CMDS = {"dir", "whoami", "hostname", "ver", "tasklist", "ipconfig", "date", "time", "systeminfo",
             "get-date", "get-process", "get-childitem", "ls", "pwd", "get-location"}
IPCONFIG_BAD = ("/release", "/renew", "/flushdns", "/registerdns", "/setclassid")
META = re.compile(r"[;&|<>`^%$\n\r(){}@]")     # скобки в PowerShell выполняют вложенную команду: dir (rm файл)
# запускают произвольные команды или сразу меняют систему: спрашиваем, даже если параметров нет
SHELLS = {"cmd", "powershell", "pwsh", "powershell_ise", "conhost", "openconsole", "windowsterminal", "wt", "wscript", "cscript",
          "mshta", "rundll32", "regsvr32", "reg", "regedit", "schtasks", "wmic", "msiexec", "certutil", "bitsadmin", "forfiles",
          "bash", "sh", "wsl", "ubuntu", "git-bash", "mintty", "python", "python3", "pythonw", "py", "pyw", "node", "npm", "npx",
          "deno", "bun", "perl", "ruby", "php", "sc", "net", "net1", "ssh", "ftp", "telnet", "mmc", "diskpart", "format",
          "shutdown", "logoff", "tsdiscon", "systemreset", "vssadmin", "robocopy"}
SCRIPTS = (".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh", ".hta", ".reg", ".msi", ".msp", ".msix",
           ".appx", ".appxbundle", ".msixbundle", ".appinstaller", ".scr", ".pif", ".lnk", ".url", ".py", ".pyw", ".pyz", ".jar",
           ".cpl", ".msc", ".inf", ".chm", ".application", ".appref-ms", ".sh", ".settingcontent-ms", ".library-ms", ".iso", ".vhd", ".vhdx")
BROWSERS = {"chrome", "msedge", "firefox", "opera", "brave", "vivaldi", "browser", "iexplore"}      # browser — Яндекс Браузер
# как оболочки называются в поиске меню «Пуск»
SHELL_TITLES = ("cmd", "command prompt", "powershell", "windows powershell", "terminal", "windows terminal", "git bash", "ubuntu",
                "командная строка", "терминал", "prompt dei comandi", "terminale")

_END = r"[\\/]*(\*(\.\*)?)?['\"]?(?=[\s;,|&)}]|$)"         # путь закончился: дальше пробел, знак или конец строки
_DROOT = r"[a-z]:" + _END
_DEL = r"\b(remove-item|rm|ri|del|erase|rd|rmdir)\b"
HARD_BLOCK = [re.compile(p, re.I) for p in (
    r"(?<!-)\bformat(-volume)?\s+([/-]\S+\s+)*[a-z]:", r"\bdiskpart\b", r"\bbcdedit\b", r"\bvssadmin\s+(delete|resize)\b",
    r"\bcipher\s+/w", r"\breg\s+delete\s+hk(lm|cr|u)\b",
    r"\b(clear-disk|remove-partition|format-volume|initialize-disk)\b",
    _DEL + r"[^\n]*[\s'\",:]" + _DROOT,
    _DEL + r"[^\n]*(\$\{?env:(userprofile|systemroot|windir|programfiles|systemdrive)\}?|\$\{?home\}?|~|"
    r"%(userprofile|systemroot|windir|programfiles|systemdrive)%)" + _END,
    # закодированная команда: ни человек, ни проверка не видят, что она сделает (-Encoding сюда не попадает)
    r"\b(powershell|pwsh)\b[\s\S]*[\s,;(][-/\u2013\u2014\u2015]e(c|n|nc|nco|ncod|ncode|ncoded\w*)?([\s,:]|$)", r"frombase64string",
)]
# общие для всего компьютера ветки реестра: читать можно, менять нельзя, как бы ни была записана команда
_HIVE = re.compile(r"\b(hklm|hkcr|hku|hkey_(local_machine|classes_root|users|current_config))\b|"
                   r"registry(hive)?\]?::(localmachine|classesroot|users)")
_REG_WRITE = re.compile(
    r"\breg\s+(add|delete|import|restore|load|unload|copy)\b|"
    r"\b(set|new|remove|rename|clear|copy|move)-(item\w*|acl)\b|\bout-file\b(?=[\s\S]*\.reg\b)|\b(set|add)-content\b|"
    r"(^|[;|&({\n])\s*(sp|si|ni|ri|rp|rm|rd|del|erase|rmdir|md|mkdir|cp|cpi|copy|mv|mi|move|ren|rni|rnp|clp|cli|cpp|mp|sc|ac)\s|"
    r"\b(setvalue|createsubkey|deletesubkey\w*|deletevalue|setaccesscontrol)\b|opensubkey\s*\([^)]*(true|readwrite)")
_READ = re.compile(r"\b(get-content|gc|cat|type|more|select-string|sls|findstr|copy(-item)?|cp|cpi|xcopy|robocopy|compress-archive|"
                   r"import-\w+|readall\w+|tar)\b")
SECRET_MARKERS = ("jarvis/config", "/.ssh", "/.gnupg", "/.aws", "id_rsa", "id_ed25519", "/.env",
                  "login data", "/cookies", "ntuser.dat")


def map_point(shot, x, y):
    """Координаты на снимке -> координаты экрана. shot = (left, top, width, height, img_w, img_h) или None."""
    if not shot:
        return int(float(x)), int(float(y))
    left, top, w, h, iw, ih = shot
    x = min(max(float(x), 0.0), iw - 1.0)
    y = min(max(float(y), 0.0), ih - 1.0)
    return int(left + x * w / iw), int(top + y * h / ih)


CURSOR_SPEED = {"off": 0.0, "fast": 0.2, "normal": 0.45, "slow": 0.9}     # секунд на ~800 пикселей


def glide_time(speed, dist):
    """Длительность движения курсора: зависит от выбранной скорости и расстояния."""
    base = CURSOR_SPEED.get(speed, CURSOR_SPEED["normal"])
    if base <= 0:
        return 0.0
    return round(base * min(1.5, max(0.3, dist / 800.0)), 3)


def small_frame(img):
    """Уменьшенный серый кадр для сравнения «экран изменился?»: галочка или одна буква на нём ещё заметны."""
    return img.convert("L").resize((320, 180)).tobytes()


def draw_pointer(img, shot, cx, cy):
    """Красный круг на снимке в месте, где сейчас курсор (сам курсор в снимок не попадает)."""
    from PIL import ImageDraw
    if not shot:
        return img
    left, top, w, h, iw, ih = shot
    x, y = (cx - left) * iw / w, (cy - top) * ih / h
    if not (0 <= x < iw and 0 <= y < ih):
        return img
    d = ImageDraw.Draw(img, "RGBA")
    r, col = 11, (255, 40, 40, 255)
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=3)
    d.line([(x - r - 6, y), (x + r + 6, y)], fill=col, width=2)
    d.line([(x, y - r - 6), (x, y + r + 6)], fill=col, width=2)
    return img


def draw_grid(img, step=100):
    """Координатная сетка на снимке: модель точнее попадает по кнопкам."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    for x in range(step, w, step):
        d.line([(x, 0), (x, h)], fill=(255, 215, 0, 70), width=1)
        d.text((x + 2, 2), str(x), fill=(255, 255, 0, 235))
    for y in range(step, h, step):
        d.line([(0, y), (w, y)], fill=(255, 215, 0, 70), width=1)
        d.text((2, y + 2), str(y), fill=(255, 255, 0, 235))
    return img


def is_safe_command(cmd):
    # сетевой путь отдал бы чужому серверу хеш пароля Windows, а в переменных среды бывают ключи
    if META.search(cmd) or re.search(r"[\\/]{2}|\benv(ironment)?:", cmd, re.I):
        return False
    try:
        parts = shlex.split(cmd, posix=False)
    except ValueError:
        return False
    if not parts or parts[0].lower() not in SAFE_CMDS:
        return False
    if parts[0].lower() == "ipconfig" and any(a.lower() in IPCONFIG_BAD for a in parts[1:]):
        return False
    return True


def _plain(cmd):
    """Команда без кавычек, экранирования и .exe: f^ormat, "reg.exe" и двойные пробелы не должны обходить проверку."""
    s = re.sub(r"[`^'\"]", "", cmd.lower())
    s = re.sub(r"\.(exe|com)\b", "", s)
    return re.sub(r"[ \t\r\f\v\u00a0]+", " ", s)


def _wild_secret(low):
    """Папка Jarvis, названная маской: %APPDATA%/J*/c*, C:/Users/*/App*/Roaming/[j]arvis."""
    for token in re.split(r"[\s;|,(){}=]+", low):
        segs = [x for x in token.split("/") if x not in ("", ".")]
        for i, seg in enumerate(segs):
            if not re.search(r"[*?\[]", seg) or not fnmatch.fnmatchcase("jarvis", seg):
                continue
            if len(re.findall(r"[a-z]", seg)) >= 2 or re.search(r"appdata|roaming|(^|/)local$", "/".join(segs[:i])):
                return True
            if "appdata" in low and seg.strip("*?"):
                return True
    return "appdata" in low and bool(re.search(r"\s-r(e\w*)?\b|\s/s\b", low) and _READ.search(low))


def blocked_reason(cmd):
    plain = _plain(cmd)
    if any(rx.search(cmd) or rx.search(plain) for rx in HARD_BLOCK) or (_HIVE.search(plain) and _REG_WRITE.search(plain)):
        return "опасная команда заблокирована"
    low = re.sub(r"/(\.?/)+", "/", plain.replace("\\", "/"))
    low = low.replace("applicationdata", "appdata")            # [Environment]::GetFolderPath('ApplicationData')
    if any(m in low for m in SECRET_MARKERS) or ("appdata" in low and "jarvis" in low) or _wild_secret(low):
        return "доступ к секретным файлам заблокирован"
    return None


def _stem(name):
    base = re.split(r"[\\/]", name.lower().strip("'\" "))[-1].rstrip(". ")
    return base[:-4] if base.endswith((".exe", ".com")) else base


def opens_shell(text):
    """Строка для поиска «Пуск» или адреса Проводника откроет оболочку или сценарий."""
    for line in text.lower().splitlines():
        line = line.strip()
        if len(line) < 2:
            continue
        if any(t.startswith(line) for t in SHELL_TITLES) or any(t in line for t in SHELL_TITLES[1:]):    # Enter выберет первое совпадение
            return True
        if any(x in SHELLS or x.endswith(SCRIPTS) for x in (_stem(line.split()[0]), _stem(line))):
            return True
    return False


def _trusted(path):
    """Программа лежит там, куда обычный файл из интернета или папки «Загрузки» не попадает."""
    p = os.path.normcase(os.path.abspath(path))
    e = os.environ.get
    local = e("LOCALAPPDATA")
    roots = [e("WINDIR"), e("ProgramFiles"), e("ProgramFiles(x86)"), e("ProgramW6432"),
             local and os.path.join(local, "Microsoft", "WindowsApps"), local and os.path.join(local, "Programs")]
    return any(r and p.startswith(os.path.normcase(os.path.abspath(r)) + os.sep) for r in roots)


def harmless_args(stem, args):
    """Параметры, с которыми известная программа только показывает страницу, файл или папку."""
    if stem in BROWSERS:
        return all(re.fullmatch(r"https?://[^\s\"'<>|^]+", a, re.I) for a in args)
    if len(args) != 1 or re.match(r"[\\/-]", args[0]) or "," in args[0]:       # сетевые пути, ключи, explorer /select,...
        return False
    if stem in ("notepad", "mspaint"):
        return not re.search(r"[\"<>|*?]", args[0])
    return stem == "explorer" and os.path.isdir(args[0])


def _ps(cmd, timeout=30, stop=None):
    """-> (вывод, причина остановки: "" | "timeout" | "stop" | "output")"""
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8; " + cmd)
    _, out, why = winctl.run_tree(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
                                  timeout, stop=stop, keep=True, creationflags=NO_WINDOW)
    return out.decode("utf-8", "replace").strip(), why


class Stopped(Exception):
    """Пользователь остановил работу или вышло время."""


# в консоли эти клавиши ничего не выполняют: Shift, Ctrl, Backspace, Tab, Esc, PgUp, PgDn, End, Home, стрелки
PASSIVE_VKS = {0x10, 0x11, 0x08, 0x09, 0x1B, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28}


class Toolbox:
    def __init__(self, cfg, confirm, stopped=None):
        self.cfg = cfg
        self.confirm = confirm   # confirm(text) -> bool (блокирующий диалог)
        self.stopped = stopped or (lambda: False)     # пора прекратить: проверяется перед действием и после каждого вопроса
        self.halt = None         # то же от Automator на время задачи: кнопка «стоп», Esc, лимит времени
        self.auto_mode = False   # включает Automator: снимки с сеткой, плавный курсор
        self.shot = None         # геометрия последнего снимка для пересчёта координат
        self.frame = None        # уменьшенный снимок без сетки и курсора: по нему видно, изменился ли экран
        self.line = (0, None)    # (окно, что в нём напечатано и ещё не отправлено Enter); None — неизвестно
        self.features = {}       # дополнения со своими действиями (см. features/)

    def _halted(self):
        # halted() дополнения отвечает за действие в своём потоке: «стоп» сценария не прерывает действие из чата
        return bool(self.stopped() or (self.halt and self.halt())
                    or any(getattr(f, "halted", bool)() for f in list(self.features.values())))

    def _check(self):
        if self._halted():
            raise Stopped

    @property
    def app(self):
        return app_name(self.cfg.data)

    def _t(self, key, ru, en, it, **kw):
        s = pick("tools." + key, {"ru": ru, "en": en, "it": it}, self.cfg.data.get("ui_lang", "ru")).replace("{name}", self.app)
        for k, v in kw.items():
            s = s.replace("{" + k + "}", str(v))
        return s

    def _confirm(self, question):
        """Вопрос поднимает окно PearMind. После ответа возвращаем вперёд то окно, с которым шла работа."""
        try:
            was = winctl.foreground()
        except Exception:
            was = 0
        ok = self.confirm(question)
        self._check()
        if ok and was and winctl.foreground() != was:
            winctl.activate(was)
        return ok

    def _always(self):
        return self.cfg.data.get("confirm_commands") == "always"

    def run(self, action):
        t = str(action.get("type", ""))
        fn = getattr(self, "t_" + t, None) if t.isidentifier() else None
        owner = next((f for f in self.features.values() if t in f.TOOLS), None) if not fn else None
        if owner and self.auto_mode and t not in owner.AUTO_TOOLS:
            return f"отказ: {t} недоступно в режиме «Сделаю сам»", None
        fn = getattr(owner, "tool_" + t, None) if owner else fn
        if not fn:
            return f"неизвестное действие: {t}", None
        hide = owner.PRIVATE if owner else ()
        log_action(f"ACTION { {k: '***' if k in hide else v for k, v in action.items()} }")
        try:
            self._check()
            out = fn(action)
        except Stopped:
            out = "отказ: остановлено"
        except Exception as e:
            out = f"ошибка: {e}"
        if isinstance(out, tuple):
            return out
        out = str(out)
        log_action("RESULT " + ("***" if hide else out[:300]))
        return out[:3000], None

    # ----- действия -----

    def t_open_url(self, a):
        url = str(a.get("url", "")).strip()
        if not re.match(r"^https?://", url):
            return "разрешены только ссылки http/https"
        webbrowser.open(url)
        return "открыто: " + url

    def t_launch_app(self, a):
        name = str(a.get("name", "")).strip().strip('"')
        args = a.get("args") or []
        args = [str(x) for x in args] if isinstance(args, (list, tuple)) else [str(args)]   # модель часто пишет строку вместо списка
        if not name:
            return "не указано имя программы"
        full = subprocess.list2cmdline([name] + args)
        why = blocked_reason(full)
        if why:
            return "отказ: " + why
        exe = shutil.which(name)
        if self._ask_launch(name, args, exe) and not self._ask_command(full):
            return "пользователь отклонил запуск"
        try:
            if exe and not any(_stem(x) in SHELLS or x.lower().endswith(SCRIPTS) for x in (name, exe)):     # консоли без своего окна не видно
                subprocess.Popen([exe] + args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=DETACHED)
            elif args:
                os.startfile(exe or name, arguments=subprocess.list2cmdline(args))
            else:
                os.startfile(exe or name)
        except OSError as e:
            if exe and getattr(e, "winerror", 0) == 740:        # нужны права администратора: разрешения спросит сама Windows
                try:
                    os.startfile(exe, arguments=subprocess.list2cmdline(args))
                    return "запущено: " + name
                except OSError:
                    return "ошибка: Windows не разрешила запуск: " + name
            return "программа не найдена: " + name
        return "запущено: " + name

    def _ask_launch(self, name, args, exe):
        target = exe or name
        if re.match(r"[a-z][a-z0-9+.-]+:", name, re.I):         # адрес, а не файл: search-ms:, ms-msdt: и другие умеют лишнее
            return bool(args) or not re.match(r"(https?://|ms-settings:)", name, re.I)
        if re.match(r"[\\/]{2}", target) or _stem(name) in SHELLS or _stem(target) in SHELLS:
            return True
        if any(x.lower().rstrip(". ").endswith(SCRIPTS) for x in (name, target)):
            return True
        if exe and not _trusted(exe):
            return True
        return bool(args) and (self._always() or not harmless_args(_stem(target), args))

    def _ask_command(self, cmd):
        ok = self._confirm(self._t("ask_command", "{name} хочет выполнить команду:\n\n{x}\n\nРазрешить?",
                                   "{name} wants to run this command:\n\n{x}\n\nAllow?",
                                   "{name} vuole eseguire il comando:\n\n{x}\n\nConsentire?", x=cmd))
        if not ok:
            log_action("DENIED " + cmd)
        return ok

    def t_run_command(self, a):
        cmd = str(a.get("command", "")).strip()
        if not cmd:
            return "пустая команда"
        why = blocked_reason(cmd)
        if why:
            return "отказ: " + why
        if (self._always() or not is_safe_command(cmd)) and not self._ask_command(cmd):
            return "пользователь отклонил команду"
        timeout = max(1, min(int(a.get("timeout") or 30), 120))
        out, why = _ps(cmd, timeout, self._halted)
        if why == "stop":
            raise Stopped
        if why == "timeout":
            return f"команда не завершилась за {timeout} с"
        if why:
            return "ошибка: команда выводит слишком много текста, остановлена"
        return out or "(команда выполнена, вывода нет)"

    def t_screenshot(self, a):
        if not self.cfg.data.get("allow_screen", True):
            return "доступ к экрану отключён в настройках", None
        if self.cfg.data.get("confirm_screen", False) and not self.auto_mode:
            q = self._t("ask_screen", "Разрешить {name} сделать снимок экрана?", "Allow {name} to take a screenshot?",
                        "Consentire a {name} di fare una schermata?")
            if not self._confirm(q):
                return "пользователь отклонил снимок экрана", None
        import mss
        from PIL import Image
        with mss.mss() as s:
            mon = s.monitors[0]
            if self.auto_mode:              # главный монитор в Windows всегда начинается в точке (0, 0), но в списке не всегда первый
                mon = next((m for m in s.monitors[1:] if m["left"] == 0 and m["top"] == 0), mon)
            shot = s.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        img.thumbnail((1280, 720) if self.auto_mode else (1024, 640))   # меньше данных на каждом шаге
        self.shot = (mon["left"], mon["top"], mon["width"], mon["height"], img.size[0], img.size[1])
        if self.auto_mode:
            self.frame = small_frame(img)
            draw_grid(img)
            try:
                draw_pointer(img, self.shot, *winctl.cursor_pos())
            except Exception:
                pass
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=65 if self.auto_mode else 60, optimize=True)
        return "снимок экрана получен и приложен", base64.b64encode(buf.getvalue()).decode()

    def t_list_windows(self, a):
        titles = [t for _, t in winctl.list_windows()]
        return "\n".join(titles) or "окон не найдено"

    def t_focus_window(self, a):
        title = str(a.get("title", ""))
        name = winctl.focus_window(title)
        return ("переключено на окно: " + name) if name else "окно не найдено: " + title

    # ----- клавиатура: в консоли и окне «Выполнить» это та же команда, поэтому и проверки те же -----
    def _still(self, hwnd):
        """Активно то же окно. Меню «Пуск» после первой буквы передаёт ввод окну поиска: это одно место."""
        now = winctl.foreground()
        return winctl.same_window(now, hwnd) or winctl.window_kind(now) == "search" == winctl.window_kind(hwnd)

    def _target(self):
        hwnd = winctl.foreground()
        self.line = (hwnd, self.line[1] if self._still(self.line[0]) else None)
        return hwnd, winctl.window_kind(hwnd)

    def _back(self, hwnd):
        """Нажимать клавиши можно только в том окне, о котором спрашивали."""
        if not self._still(hwnd):
            raise RuntimeError("нужное окно не удалось вернуть вперёд, ничего не нажато")

    def _ask_input(self, x):
        ok = self._confirm(self._t("ask_input", "{name} хочет ввести это в окне, где выполняются команды:\n\n{x}\n\nРазрешить?",
                                   "{name} wants to enter this in a window that runs commands:\n\n{x}\n\nAllow?",
                                   "{name} vuole inserire questo in una finestra che esegue comandi:\n\n{x}\n\nConsentire?", x=x))
        if not ok:
            log_action("DENIED " + x)
        return ok

    def _allow_text(self, hwnd, kind, text, shown):
        """-> причина отказа или None. Напечатанное по частям складываем: «shut» и «down /s» вместе — это команда."""
        if not kind:
            return None
        known = self.line[1] or ""
        whole = known + text
        why = blocked_reason(whole)
        if why:
            return "отказ: " + why
        approved = text == "\n" and bool(known.strip())      # эту строку уже показали и разрешили
        if not approved and (kind in ("console", "run") or opens_shell(whole)):
            if not self._ask_input(whole.strip() or shown):
                return "пользователь отклонил ввод"
            self._back(hwnd)
        self.line = (hwnd, (whole.rsplit("\n", 1)[1] or None) if "\n" in whole else whole)
        return None

    def t_type_text(self, a):
        text = winctl.clean_text(a.get("text", ""))
        hwnd, kind = self._target()
        no = self._allow_text(hwnd, kind, text, text)
        if no:
            return no
        # перевод строки в середине мог открыть другое окно: остаток текста предназначался не ему
        if winctl.type_text(text, stop=lambda: self._halted() or not self._still(hwnd)) is False:
            self.line = (0, None)
            self._check()
            return "ошибка: активное окно сменилось, текст напечатан не полностью"
        return "текст напечатан"

    def t_press_key(self, a):
        keys = str(a.get("keys", ""))
        held = set(winctl.parse_keys(keys))
        hwnd, kind = self._target()
        one = min(held - {0x10}) if len(held - {0x10}) == 1 else 0          # одна клавиша, Shift не считаем
        char = "\n" if one == 0x0D else chr(one).lower() if one == 0x20 or 0x30 <= one <= 0x5A else ""
        if 0x2E in held or (kind == "explorer" and held == {0x11, 0x44}):       # Ctrl+D в Проводнике тоже удаляет
            q = self._t("ask_key", "{name} хочет нажать {x} (удаление). Разрешить?",
                        "{name} wants to press {x} (deletes things). Allow?",
                        "{name} vuole premere {x} (elimina). Consentire?", x=keys)
            if not self._confirm(q):
                return "пользователь отклонил удаление"
            self._back(hwnd)
        elif char:
            no = self._allow_text(hwnd, kind, char, keys)
            if no:
                return no
        elif held == {0x5B, 0x58} or (kind in ("console", "run") and not (
                held <= PASSIVE_VKS or held & {0x12, 0x5B} or held == {0x11, 0x43})):
            # Win+X: следующая буква откроет терминал. Ctrl+V, Ctrl+M и другие: что выполнится, заранее не видно
            if not self._ask_input(keys):
                return "пользователь отклонил ввод"
            self._back(hwnd)
        if not char:
            self.line = (hwnd, None)                # стрелки и вставка меняют строку, прежнее разрешение к ней не относится
        winctl.press_keys(keys)
        return "нажато: " + keys

    # ----- мышь (координаты — по снимку, который видит модель) -----
    def _glide(self, x, y):
        """Плавно ведёт курсор к точке (в режиме «Сделаю сам»; в остальных случаях — мгновенно)."""
        if not self.auto_mode:
            winctl.move(x, y)
            return
        try:
            cx, cy = winctl.cursor_pos()
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        except Exception:
            dist = 800.0
        winctl.glide(x, y, glide_time(self.cfg.data.get("auto_cursor", "normal"), dist))
        self._check()

    def _click(self, a, button, double=False):
        """-> причина отказа или None"""
        x, y = self._pt(a)
        if button != "left" and winctl.window_kind(winctl.window_at(x, y)) == "console":     # вставит и выполнит буфер обмена
            if not self._ask_input(self._t("paste", "вставка из буфера обмена", "paste from the clipboard", "incolla dagli appunti")):
                return "пользователь отклонил ввод"
        self.line = (0, None)
        self._glide(x, y)
        winctl.click(x, y, button, double)
        return None

    def _pt(self, a):
        if a.get("x") is None or a.get("y") is None:
            raise ValueError("нужны координаты x и y")
        return map_point(self.shot, a["x"], a["y"])

    def t_click(self, a):
        return self._click(a, str(a.get("button", "left")), bool(a.get("double"))) or f"клик ({a['x']},{a['y']})"

    def t_double_click(self, a):
        return self._click(a, "left", True) or f"двойной клик ({a['x']},{a['y']})"

    def t_right_click(self, a):
        return self._click(a, "right") or f"правый клик ({a['x']},{a['y']})"

    def t_move(self, a):
        x, y = self._pt(a)
        self._glide(x, y)
        return f"курсор в ({a['x']},{a['y']})"

    def t_scroll(self, a):
        if a.get("x") is not None and a.get("y") is not None:
            x, y = self._pt(a)
            self._glide(x, y)
        winctl.scroll(int(a.get("amount", -3)))
        return f"прокрутка {int(a.get('amount', -3))}"

    def t_drag(self, a):
        x1, y1 = map_point(self.shot, a["x1"], a["y1"])
        x2, y2 = map_point(self.shot, a["x2"], a["y2"])
        self._glide(x1, y1)
        winctl.drag(x1, y1, x2, y2, max(0.3, glide_time(self.cfg.data.get("auto_cursor", "normal"), 800) + 0.2)
                    if self.cfg.data.get("auto_cursor", "normal") != "off" else 0.0)
        return "перетащено"

    def t_wait(self, a):
        end = time.monotonic() + max(0.2, min(float(a.get("seconds", 1)), 10))
        while time.monotonic() < end:
            self._check()
            time.sleep(0.05)
        return "подождал"

    def t_confirm_delete(self, a):
        what = str(a.get("what", "…"))
        q = self._t("ask_delete", "{name} собирается удалить/убрать:\n\n{x}\n\nРазрешить?",
                    "{name} is about to delete/remove:\n\n{x}\n\nAllow?",
                    "{name} sta per eliminare/rimuovere:\n\n{x}\n\nConsentire?", x=what)
        if self._confirm(q):
            return "разрешено"
        return "ЗАПРЕЩЕНО: ничего не удаляй, пропусти этот шаг или остановись"

    def t_set_volume(self, a):
        p = max(0, min(100, int(a.get("percent", 50))))
        winctl.set_volume(p)
        return f"громкость примерно {p}%"

    def t_media(self, a):
        act = str(a.get("action", "play-pause"))
        if act not in winctl.MEDIA:
            return "неизвестная команда медиа"
        winctl.media(act)
        return "выполнено: " + act
