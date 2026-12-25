"""Окно программы глазами Windows: найти, свернуть, поднять, покрасить заголовок, спросить системным окном.
На других системах функции ничего не делают (так работают тесты)."""
import ctypes
import os

from . import sysinfo

WIN = os.name == "nt"
APP_ID = "PearStudio.PearMind"


def _user32():
    u = ctypes.windll.user32
    vp = ctypes.c_void_p
    for name, args, res in (("ShowWindow", [vp, ctypes.c_int], ctypes.c_bool), ("SetForegroundWindow", [vp], ctypes.c_bool),
                            ("SetWindowPos", [vp, vp, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint], ctypes.c_bool),
                            ("IsIconic", [vp], ctypes.c_bool), ("FlashWindow", [vp, ctypes.c_bool], ctypes.c_bool),
                            ("SendMessageW", [vp, ctypes.c_uint, vp, vp], vp),
                            ("LoadImageW", [vp, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint], vp),
                            ("MessageBoxW", [vp, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint], ctypes.c_int),
                            ("GetClipboardData", [ctypes.c_uint], vp), ("OpenClipboard", [vp], ctypes.c_bool)):
        f = getattr(u, name)
        f.argtypes, f.restype = args, res
    return u


def safely(fn):
    def run(*a, **k):
        if not WIN:
            return None
        try:
            return fn(*a, **k)
        except Exception as e:
            print("winshell:", fn.__name__, e)
            return None
    run.__name__ = fn.__name__
    return run


@safely
def set_app_id():
    """Без этого панель задач показывает значок Python и складывает окно к другим программам на Python."""
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))


@safely
def find(title):
    """Окно с точным заголовком; браузер в режиме приложения может дописать к нему своё название."""
    from . import winctl
    wins = winctl.list_windows()
    return next((h for h, t in wins if t == title), None) or next((h for h, t in wins if t.startswith(title)), None)


@safely
def minimize(hwnd):
    _user32().ShowWindow(hwnd, 6)


@safely
def restore(hwnd):
    u = _user32()
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)


@safely
def front(hwnd):
    """Поверх остальных окон: ненадолго делаем окно верхним, иначе Windows может только мигать значком."""
    u = _user32()
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)
    flags = 0x0001 | 0x0002 | 0x0040                  # не менять размер и место, показать
    u.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, flags)
    u.SetWindowPos(hwnd, ctypes.c_void_p(-2), 0, 0, 0, 0, flags)
    u.SetForegroundWindow(hwnd)


@safely
def flash(hwnd):
    _user32().FlashWindow(hwnd, True)


@safely
def tint(hwnd, bg, fg, dark):
    sysinfo.tint_hwnd(hwnd, bg, fg, dark)


@safely
def set_icon(hwnd, path):
    u = _user32()
    for size, which in ((16, 0), (32, 1)):
        k = max(1.0, screen_scale())
        icon = u.LoadImageW(None, str(path), 1, int(size * k), int(size * k), 0x0010)      # IMAGE_ICON, LR_LOADFROMFILE
        if icon:
            u.SendMessageW(hwnd, 0x0080, ctypes.c_void_p(which), ctypes.c_void_p(icon))    # WM_SETICON


@safely
def ask(title, text):
    """Да/нет системным окном поверх всех: запасной вариант, когда страница не открыта."""
    return _user32().MessageBoxW(None, text, title, 0x4 | 0x30 | 0x40000 | 0x10000 | 0x100) == 6


@safely
def unask(title):
    """Закрывает вопрос ask(), на который уже нельзя ответить. Только окна этой программы."""
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")                       # свои описания функций: общие использует ask() в другом потоке
    u.FindWindowExW.argtypes, u.FindWindowExW.restype = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR], wintypes.HWND
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    h, pid = None, wintypes.DWORD()
    for _ in range(50):
        h = u.FindWindowExW(None, h, "#32770", title)
        if not h:
            return
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == os.getpid():
            u.PostMessageW(h, 0x0111, 7, 0)           # WM_COMMAND, кнопка «Нет»


def screen_scale():
    if not WIN:
        return 1.0
    try:
        return ctypes.windll.user32.GetDpiForSystem() / 96.0
    except Exception:
        return 1.0


def fit(width, height):
    """Размер окна в логических точках, который помещается на экране."""
    if not WIN:
        return width, height
    try:
        k, m = screen_scale(), ctypes.windll.user32.GetSystemMetrics
        return min(width, int(m(0) / k) - 32), min(height, int(m(1) / k) - 80)
    except Exception:
        return width, height


@safely
def clipboard():
    """Текст из буфера обмена для пункта «Вставить» в контекстном меню."""
    u, k = _user32(), ctypes.windll.kernel32
    k.GlobalLock.argtypes, k.GlobalLock.restype = [ctypes.c_void_p], ctypes.c_void_p
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not u.OpenClipboard(None):
        return ""
    try:
        h = u.GetClipboardData(13)                    # CF_UNICODETEXT
        p = k.GlobalLock(h) if h else None
        if not p:
            return ""
        try:
            return ctypes.wstring_at(p)
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def webview2_present():
    """Есть ли на компьютере WebView2 — движок Edge для окон программ (в Windows 11 стоит всегда)."""
    if not WIN:
        return False
    import winreg
    guid = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, path in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node" + "\\" + guid), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\" + guid),
                       (winreg.HKEY_CURRENT_USER, "Software\\" + guid)):
        try:
            with winreg.OpenKey(root, path) as k:
                if str(winreg.QueryValueEx(k, "pv")[0]).split(".")[0] not in ("", "0"):
                    return True
        except OSError:
            pass
    return False
