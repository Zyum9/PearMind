"""Управление Windows через ctypes (без дополнительных пакетов): клавиши, ввод текста, окна, громкость."""
import ctypes
import time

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


def parse_keys(combo):
    """'ctrl+shift+t' -> [0x11, 0x10, 0x54]. Понимает и имена в стиле xdotool (Control_L, Return)."""
    vks = []
    for part in str(combo).lower().replace(" ", "").split("+"):
        part = part.replace("_l", "").replace("_r", "")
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
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def _key(vk, down):
    flags = (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0) | (0 if down else KEYEVENTF_KEYUP)
    ctypes.windll.user32.keybd_event(vk, 0, flags, 0)
    time.sleep(0.01)


def press_keys(combo):
    vks = parse_keys(combo)
    for vk in vks:
        _key(vk, True)
    for vk in reversed(vks):
        _key(vk, False)


def type_text(text, delay=0.008):
    """Печатает Unicode-текст (русский тоже) в активное окно."""
    for ch in text:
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
    user32 = ctypes.windll.user32
    user32.IsWindowVisible.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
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


def focus_window(title):
    user32 = ctypes.windll.user32
    user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    for hwnd, name in list_windows():
        if title.lower() in name.lower():
            user32.ShowWindow(hwnd, 9)          # SW_RESTORE
            _key(0x12, True)                    # «нажать Alt» помогает обойти запрет на смену фокуса
            _key(0x12, False)
            user32.SetForegroundWindow(hwnd)
            return name
    return None


# ---------- мышь ----------
BUTTONS = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010), "middle": (0x0020, 0x0040)}


def move(x, y):
    ctypes.windll.user32.SetCursorPos(int(x), int(y))


def click(x, y, button="left", double=False):
    down, up = BUTTONS.get(button, BUTTONS["left"])
    move(x, y)
    time.sleep(0.06)
    for _ in range(2 if double else 1):
        ctypes.windll.user32.mouse_event(down, 0, 0, 0, 0)
        ctypes.windll.user32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.08)


def scroll(amount):
    """amount > 0 — вверх, < 0 — вниз (в «щелчках» колеса)."""
    ctypes.windll.user32.mouse_event(0x0800, 0, 0, int(amount) * 120, 0)


def cursor_pos():
    from ctypes import wintypes
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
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
    ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)
    glide(x2, y2, duration)
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)


def esc_pressed():
    """True, если Esc зажат прямо сейчас — аварийная остановка режима «Сделаю сам»."""
    return bool(ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000)
