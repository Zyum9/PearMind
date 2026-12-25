"""Управление Windows через ctypes (без дополнительных пакетов): клавиши, ввод текста, окна, громкость, дочерние процессы."""
import ctypes
import os
import subprocess
import tempfile
import threading
import time
import unicodedata

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

VK = {
    "ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B, "windows": 0x5B, "super": 0x5B,
    "enter": 0x0D, "return": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B, "space": 0x20,
    "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23,
    "pageup": 0x21, "pgup": 0x21, "pagedown": 0x22, "pgdn": 0x22,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
}
for _n in range(1, 13):
    VK["f%d" % _n] = 0x6F + _n
EXTENDED = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x5B, 0x5C}
MEDIA = {"play-pause": 0xB3, "play": 0xB3, "pause": 0xB3, "next": 0xB0, "previous": 0xB1, "stop": 0xB2}
SKIP_WINDOWS = {"Program Manager", "Windows Input Experience", "Microsoft Text Input Application"}


_U32 = []


def _u():
    """Свой экземпляр user32: типы параметров не пересекаются с другими модулями. HWND на x64 не помещается в int."""
    if not _U32:
        u, vp, i = ctypes.WinDLL("user32"), ctypes.c_void_p, ctypes.c_int
        for name, args, res in (("GetForegroundWindow", [], vp), ("SetForegroundWindow", [vp], i), ("GetAncestor", [vp, ctypes.c_uint], vp),
                                ("IsWindow", [vp], i), ("IsIconic", [vp], i), ("ShowWindow", [vp, i], i), ("IsWindowVisible", [vp], i),
                                ("GetWindowTextLengthW", [vp], i), ("GetWindowTextW", [vp, ctypes.c_wchar_p, i], i),
                                ("GetClassNameW", [vp, ctypes.c_wchar_p, i], i),
                                ("GetWindowThreadProcessId", [vp, vp], ctypes.c_ulong), ("GetAsyncKeyState", [i], ctypes.c_short)):
            f = getattr(u, name)
            f.argtypes, f.restype = args, res
        _U32.append(u)
    return _U32[0]


def parse_keys(combo):
    """'ctrl+shift+t' -> [0x11, 0x10, 0x54]. Понимает и имена в стиле xdotool (Control_L, Return)."""
    vks = []
    for part in "".join(str(combo).lower().split()).split("+"):
        part = part.removesuffix("_l").removesuffix("_r")
        if part in VK:
            vks.append(VK[part])
        elif len(part) == 1 and part.isalnum() and part.isascii():
            vks.append(ord(part.upper()))
        else:
            raise ValueError("неизвестная клавиша: " + part)
    if not vks:
        raise ValueError("пустая комбинация клавиш")
    return vks


_S = {}


def _structs():
    if _S:
        return _S
    from ctypes import wintypes
    ptr = ctypes.c_size_t

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ptr)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ptr)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _anonymous_ = ("u",)
        _fields_ = [("type", wintypes.DWORD), ("u", _U)]

    _S.update(INPUT=INPUT, KEYBDINPUT=KEYBDINPUT)
    return _S


def _send_unicode(unit, up):
    S = _structs()
    inp = S["INPUT"](type=1)
    inp.ki = S["KEYBDINPUT"](0, unit, KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0), 0, 0)
    _u().SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def _key(vk, down):
    flags = (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0) | (0 if down else KEYEVENTF_KEYUP)
    _u().keybd_event(vk, 0, flags, 0)
    time.sleep(0.01)


ESC = 0x1B
_esc_lock = threading.Lock()
_esc_seen = False          # пользователь нажал Esc в тот момент, когда программа сама собиралась нажать Esc


def _esc_state():
    """Зажат сейчас или был коротко нажат после прошлого опроса (младший бит)."""
    return bool(_u().GetAsyncKeyState(ESC) & 0x8001)


def esc_pressed():
    """True, если пользователь нажал Esc: аварийная остановка режима «Сделаю сам». Свои нажатия Esc не считаются."""
    global _esc_seen
    with _esc_lock:
        seen, _esc_seen = _esc_seen or _esc_state(), False
        return seen


def esc_reset():
    """Забыть нажатия, которые были до начала задачи."""
    esc_pressed()


def _combo(vks):
    down = []
    try:
        for vk in vks:
            down.append(vk)
            _key(vk, True)
    finally:                        # зажатый Ctrl или Win испортил бы пользователю всю дальнейшую работу
        for vk in reversed(down):
            _key(vk, False)


def press_keys(combo):
    global _esc_seen
    vks = parse_keys(combo)
    if ESC not in vks:
        return _combo(vks)
    with _esc_lock:                 # пока Esc нажимаем мы сами, наблюдатель ждёт
        _esc_seen = _esc_seen or _esc_state()
        try:
            _combo(vks)
        finally:
            _esc_state()            # сбросить след собственного нажатия


def clean_text(text):
    """Один перевод строки — одно нажатие Enter; управляющие символы (Ctrl+C, Esc) в текст не пропускаем."""
    text = str(text).replace("\r\n", "\n").replace("\r", "\n")
    return "".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs"))


def type_text(text, delay=0.008, stop=None):
    """Печатает Unicode-текст (русский тоже) в активное окно. False, если остановлено на середине."""
    for ch in clean_text(text):
        if stop and stop():
            return False
        if ch == "\n":
            press_keys("enter")
            continue
        if ch == "\t":
            press_keys("tab")
            continue
        data = ch.encode("utf-16-le")
        for i in range(0, len(data), 2):
            unit = int.from_bytes(data[i:i + 2], "little")
            _send_unicode(unit, False)
            _send_unicode(unit, True)
        time.sleep(delay)
    return True


def media(action):
    vk = MEDIA[action]
    _key(vk, True)
    _key(vk, False)


def set_volume(percent):
    """Системная громкость клавишами: сначала в ноль (50 шагов по 2%), затем вверх до нужного уровня."""
    percent = max(0, min(100, int(percent)))
    for _ in range(50):
        _key(0xAE, True)
        _key(0xAE, False)
    for _ in range(round(percent / 2)):
        _key(0xAF, True)
        _key(0xAF, False)


def list_windows():
    """[(hwnd, заголовок)] видимых окон."""
    user32 = _u()
    found = []
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if buf.value not in SKIP_WINDOWS:
                    found.append((hwnd, buf.value))
        return True
    user32.EnumWindows(enum_proc(cb), 0)
    return found


def foreground():
    """hwnd активного окна или 0."""
    return _u().GetForegroundWindow() or 0


def same_window(a, b):
    """Одно и то же окно или его диалог."""
    u = _u()
    return bool(a and b) and (a == b or u.GetAncestor(a, 3) == u.GetAncestor(b, 3))       # GA_ROOTOWNER


def _came_front(hwnd, wait):
    end = time.monotonic() + wait
    while not same_window(foreground(), hwnd):
        if time.monotonic() >= end:
            return False
        time.sleep(0.03)
    return True


def activate(hwnd):
    """Выводит окно вперёд. True, только если Windows это действительно сделала."""
    u = _u()
    if not u.IsWindow(hwnd):
        return False
    if u.IsIconic(hwnd):                        # развёрнутое на весь экран окно SW_RESTORE уменьшил бы
        u.ShowWindow(hwnd, 9)
    u.SetForegroundWindow(hwnd)
    if _came_front(hwnd, 0.2):
        return True
    _key(0x12, True)                            # «нажать Alt» помогает обойти запрет на смену фокуса
    _key(0x12, False)
    u.SetForegroundWindow(hwnd)
    return _came_front(hwnd, 0.6)


def focus_window(title):
    """Заголовок окна, None (такого окна нет) или RuntimeError: окно есть, но вперёд не вышло."""
    title = title.strip().lower()
    found = [(h, n) for h, n in list_windows() if title and title in n.lower()]
    for hwnd, name in found:
        if activate(hwnd):
            return name
    if found:
        raise RuntimeError("не удалось вывести окно вперёд: " + found[0][1])
    return None


CONSOLE_CLASSES = {"consolewindowclass", "cascadia_hosting_window_class", "pseudoconsolewindow", "mintty", "virtualconsoleclass",
                   "putty", "org.wezfurlong.wezterm"}
CONSOLE_EXES = {"windowsterminal", "conhost", "openconsole", "cmd", "powershell", "pwsh", "powershell_ise", "mintty", "alacritty",
                "wezterm-gui", "conemu", "conemu64", "hyper", "tabby", "putty", "kitty", "wsl"}
SEARCH_EXES = {"searchhost", "searchapp", "searchui", "startmenuexperiencehost", "powertoys.powerlauncher"}


def _exe(hwnd):
    """Имя программы, которой принадлежит окно, без .exe."""
    pid, k = ctypes.c_ulong(), ctypes.WinDLL("kernel32")
    _u().GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    k.OpenProcess.restype = ctypes.c_void_p
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    h = k.OpenProcess(0x1000, False, pid.value)         # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf, n = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
        ok = k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, buf, ctypes.byref(n))
        return os.path.splitext(os.path.basename(buf.value))[0].lower() if ok else ""
    finally:
        k.CloseHandle(h)


def window_kind(hwnd):
    """Где окажется ввод: console, run (окно «Выполнить»), search (поиск меню «Пуск»), explorer (Проводник) или ""."""
    if not hwnd:
        return ""
    buf = ctypes.create_unicode_buffer(256)
    _u().GetClassNameW(hwnd, buf, 256)
    cls, exe = buf.value.lower(), _exe(hwnd)
    if cls in CONSOLE_CLASSES or exe in CONSOLE_EXES:
        return "console"
    if cls == "#32770" and exe in ("explorer", "taskmgr"):
        return "run"
    if exe in SEARCH_EXES:
        return "search"
    return "explorer" if exe == "explorer" else ""


def window_at(x, y):
    """Главное окно под точкой экрана."""
    from ctypes import wintypes
    u = _u()
    u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], ctypes.c_void_p
    return u.GetAncestor(u.WindowFromPoint(wintypes.POINT(int(x), int(y))), 2) or 0


# ---------- мышь ----------
BUTTONS = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010), "middle": (0x0020, 0x0040)}


def move(x, y):
    _u().SetCursorPos(int(x), int(y))


def click(x, y, button="left", double=False):
    down, up = BUTTONS.get(button, BUTTONS["left"])
    move(x, y)
    time.sleep(0.06)
    for _ in range(2 if double else 1):
        _u().mouse_event(down, 0, 0, 0, 0)
        _u().mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.08)


def scroll(amount):
    """amount > 0 — вверх, < 0 — вниз (в «щелчках» колеса)."""
    _u().mouse_event(0x0800, 0, 0, int(amount) * 120, 0)


def cursor_pos():
    from ctypes import wintypes
    pt = wintypes.POINT()
    _u().GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def glide(x, y, duration=0.45):
    """Плавно ведёт курсор к точке (как рука: разгон, торможение, лёгкая дуга). duration=0 — мгновенно."""
    if duration <= 0:
        move(x, y)
        return
    x0, y0 = cursor_pos()
    dx, dy = x - x0, y - y0
    dist = (dx * dx + dy * dy) ** 0.5
    steps = max(8, int(duration * 90))
    nx, ny = (-dy / dist, dx / dist) if dist else (0.0, 0.0)      # нормаль для небольшой дуги
    arc = min(40.0, dist * 0.04)
    for i in range(1, steps + 1):
        t = i / steps
        e = t * t * (3 - 2 * t)                                    # smoothstep
        bend = arc * 4 * e * (1 - e)
        move(x0 + dx * e + nx * bend, y0 + dy * e + ny * bend)
        time.sleep(duration / steps)
    move(x, y)


def drag(x1, y1, x2, y2, duration=0.5):
    move(x1, y1)
    time.sleep(0.08)
    try:
        _u().mouse_event(0x0002, 0, 0, 0, 0)
        glide(x2, y2, duration)
        time.sleep(0.05)
    finally:                        # кнопка не должна остаться зажатой, что бы ни случилось по дороге
        _u().mouse_event(0x0004, 0, 0, 0, 0)


# ---------- дочерние процессы ----------
MAX_OUTPUT = 20_000_000


class _Job:
    """Job Object: завершает процесс вместе со всеми потомками."""

    def __init__(self, keep):
        from ctypes import wintypes
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        vp = ctypes.c_void_p
        k.CreateJobObjectW.argtypes, k.CreateJobObjectW.restype = [vp, ctypes.c_wchar_p], vp
        k.SetInformationJobObject.argtypes = [vp, ctypes.c_int, vp, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [vp, vp]
        k.TerminateJobObject.argtypes = [vp, wintypes.UINT]
        k.CloseHandle.argtypes = [vp]
        self.h = k.CreateJobObjectW(None, None)
        if not self.h:
            raise ctypes.WinError(ctypes.get_last_error())
        if not keep:
            class LIMITS(ctypes.Structure):         # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
                _fields_ = [("times", ctypes.c_int64 * 2), ("flags", wintypes.DWORD), ("sizes", ctypes.c_size_t * 2),
                            ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t), ("classes", wintypes.DWORD * 2),
                            ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]
            lim = LIMITS(flags=0x2000)              # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not k.SetInformationJobObject(self.h, 9, ctypes.byref(lim), ctypes.sizeof(lim)):
                err = ctypes.WinError(ctypes.get_last_error())
                self.close()
                raise err

    def add(self, p):
        if not self.k.AssignProcessToJobObject(self.h, int(p._handle)):
            raise ctypes.WinError(ctypes.get_last_error())

    def kill(self):
        self.k.TerminateJobObject(self.h, 1)

    def close(self):
        if self.h:
            self.k.CloseHandle(self.h)
            self.h = None


def run_tree(args, timeout, stop=None, keep=False, **kw):
    """Запускает программу и ждёт не дольше timeout. -> (код, вывод в байтах, причина: "" | "timeout" | "stop" | "output").
    Вывод идёт в файл, а не в канал: канал держал бы открытым любой выживший потомок, и ожидание не кончалось.
    keep=True: при обычном завершении потомки остаются жить (команда могла открыть программу для пользователя)."""
    nt = os.name == "nt"
    flags = kw.pop("creationflags", 0) | (0x4 if nt else 0)         # CREATE_SUSPENDED: сначала в Job, потом работать
    with tempfile.TemporaryFile() as out:
        job = _Job(keep) if nt else None
        p, why = None, ""
        try:
            p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, creationflags=flags,
                                 start_new_session=not nt, **kw)
            if job:
                job.add(p)
                ctypes.WinDLL("ntdll").NtResumeProcess(ctypes.c_void_p(int(p._handle)))
            end = time.monotonic() + timeout
            while p.poll() is None:
                why = ("stop" if stop and stop() else "timeout" if time.monotonic() >= end
                       else "output" if os.fstat(out.fileno()).st_size > MAX_OUTPUT else "")
                if why:
                    break
                time.sleep(0.03)
        finally:
            if p and (why or not keep or p.poll() is None):
                if job:
                    job.kill()
                else:
                    try:
                        os.killpg(p.pid, 9)
                    except OSError:
                        pass
                if p.poll() is None:
                    p.kill()                    # если в Job попасть не удалось
                    try:
                        p.wait(5)               # ждём ограниченно: завершение может застрять в драйвере
                    except subprocess.TimeoutExpired:
                        pass
            if job:
                job.close()
        out.seek(0)
        return (-1 if why else p.returncode), out.read(200_000), why
