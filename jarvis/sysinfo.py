"""Загрузка процессора и памяти. Windows — через WinAPI, остальные системы — через /proc (для тестов)."""
import ctypes
import os

_prev = None


def _cpu_times():
    """(простой, всего) в условных тиках."""
    if os.name == "nt":
        idle, kern, user = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
            raise OSError("GetSystemTimes")
        return idle.value, kern.value + user.value          # kernel уже включает простой
    with open("/proc/stat") as f:
        v = list(map(int, f.readline().split()[1:]))
    return v[3] + v[4], sum(v)


def cpu():
    """Доля 0..1 с прошлого вызова (первый вызов возвращает 0)."""
    global _prev
    try:
        idle, total = _cpu_times()
    except Exception:
        return 0.0
    prev, _prev = _prev, (idle, total)
    if not prev or total <= prev[1]:
        return 0.0
    return max(0.0, min(1.0, 1 - (idle - prev[0]) / (total - prev[1])))


class _MemStatus(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32)] + [
        (n, ctypes.c_ulonglong) for n in ("total", "avail", "tpage", "apage", "tvirt", "avirt", "aext")]


def ram():
    try:
        if os.name == "nt":
            m = _MemStatus()
            m.dwLength = ctypes.sizeof(m)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return 0.0
            return m.dwMemoryLoad / 100.0
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":")
                info[k] = int(v.split()[0])
        return 1 - info["MemAvailable"] / info["MemTotal"]
    except Exception:
        return 0.0


def make_dpi_aware():
    """Чёткий текст при масштабе Windows 125–200 %. Нужно вызвать до создания окна.
    Без этого mss переключал режим при первом снимке экрана, и окно внезапно меняло размер."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def tint_hwnd(hwnd, bg, fg, dark):
    """Красит заголовок окна по его номеру (Windows 11; в Windows 10 — только тёмный/светлый)."""
    dwm = ctypes.windll.dwmapi
    dwm.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]

    def put(attr, value):
        v = ctypes.c_int(value)
        dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))

    def ref(h):                                       # #rrggbb -> COLORREF (0x00bbggrr)
        return int(h[5:7] + h[3:5] + h[1:3], 16)
    put(20, 1 if dark else 0)                         # DWMWA_USE_IMMERSIVE_DARK_MODE
    put(35, ref(bg))                                  # DWMWA_CAPTION_COLOR
    put(36, ref(fg))                                  # DWMWA_TEXT_COLOR


def tint_titlebar(widget, bg, fg, dark):
    """Красит заголовок окна Tk в цвет стиля."""
    if os.name != "nt":
        return
    try:
        widget.update_idletasks()
        user32 = ctypes.windll.user32
        user32.GetParent.argtypes, user32.GetParent.restype = [ctypes.c_void_p], ctypes.c_void_p
        tint_hwnd(user32.GetParent(widget.winfo_id()) or widget.winfo_id(), bg, fg, dark)
    except Exception:
        pass
