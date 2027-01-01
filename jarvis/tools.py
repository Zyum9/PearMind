"""Действия Jarvis на ПК под Windows: сайты, программы, PowerShell, экран, окна, громкость."""
import base64
import io
import os
import re
import shlex
import shutil
import subprocess
import webbrowser

from . import winctl
from .config import app_name
from .config import log_action

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

SAFE_CMDS = {"dir", "whoami", "hostname", "ver", "tasklist", "ipconfig", "date", "time", "systeminfo",
             "get-date", "get-process", "get-childitem", "ls", "pwd", "get-location"}
IPCONFIG_BAD = ("/release", "/renew", "/flushdns", "/registerdns", "/setclassid")
META = re.compile(r"[;&|<>`^%$\n\r(){}@]")     # скобки в PowerShell выполняют вложенную команду: dir (rm файл)
# запускают произвольные команды: через launch_app они обходили бы вопрос «Разрешить?»
SHELLS = {"cmd", "powershell", "pwsh", "wscript", "cscript", "mshta", "rundll32", "regsvr32", "reg", "schtasks", "wmic",
          "msiexec", "certutil", "bitsadmin", "bash", "wsl", "python", "pythonw", "py", "node", "sc", "net", "wt"}
SCRIPTS = (".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".hta", ".reg", ".msi", ".scr", ".lnk")

_DROOT = r"[a-z]:[\\/]\*?['\"]?(\s|$)"
HARD_BLOCK = [re.compile(p, re.I) for p in (
    r"\bformat(-volume)?\s+[a-z]:", r"\bdiskpart\b", r"\bbcdedit\b", r"\bvssadmin\s+delete\b",
    r"\bcipher\s+/w", r"\breg(\.exe)?\s+delete\s+hk(lm|cr|u)",
    r"\b(clear-disk|remove-partition|format-volume|initialize-disk)\b",
    r"\b(remove-item|rm|del|erase|rd|rmdir)\b[^\n]*[\s'\"]" + _DROOT,
    r"\b(remove-item|rm|del|erase|rd|rmdir)\b[^\n]*(\$env:(userprofile|systemroot|windir|programfiles)|"
    r"%(userprofile|systemroot|windir|programfiles)%)[\\/]?\*?['\"]?(\s|$)",
)]
SECRET_MARKERS = ("jarvis/config", "/.ssh", "/.gnupg", "/.aws", "id_rsa", "id_ed25519", "/.env",
                  "login data", "/cookies", "ntuser.dat")


# в режиме «Сделаю сам» Jarvis спрашивает разрешение только перед удалением
DELETE_RX = re.compile(r"\b(del|erase|rd|rmdir|rm|ri|remove-item|format|clear-recyclebin|uninstall|"
                       r"remove-appxpackage)\b", re.I)
DELETE_KEY_RX = re.compile(r"(^|\+)(delete|del)(\+|$)", re.I)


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
    if META.search(cmd):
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


def blocked_reason(cmd):
    for rx in HARD_BLOCK:
        if rx.search(cmd):
            return "опасная команда заблокирована"
    low = cmd.lower().replace("\\", "/")
    if any(m in low for m in SECRET_MARKERS) or ("appdata" in low and "jarvis" in low):
        return "доступ к секретным файлам заблокирован"
    return None


def _ps(cmd, timeout=30):
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8; " + cmd)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-Command", script], capture_output=True, timeout=timeout, creationflags=NO_WINDOW)
    return ((r.stdout or b"") + (r.stderr or b"")).decode("utf-8", "replace").strip()


class Toolbox:
    def __init__(self, cfg, confirm):
        self.cfg = cfg
        self.confirm = confirm   # confirm(text) -> bool (блокирующий диалог)
        self.auto_mode = False   # включает Automator: снимки с сеткой, вопросы только про удаление
        self.shot = None         # геометрия последнего снимка для пересчёта координат
        self.timers = None       # timers.Timers, подключает Assistant

    def _ru(self):
        return self.cfg.data.get("ui_lang", "ru") == "ru"

    @property
    def app(self):
        return app_name(self.cfg.data)

    def _t(self, ru, en, it):
        return {"ru": ru, "it": it}.get(self.cfg.data.get("ui_lang", "ru"), en)

    def _always(self):
        return self.cfg.data.get("confirm_commands") == "always"

    def run(self, action):
        t = str(action.get("type", ""))
        fn = getattr(self, "t_" + t, None) if t.isidentifier() else None
        if not fn:
            return f"неизвестное действие: {t}", None
        log_action(f"ACTION {action}")
        try:
            out = fn(action)
        except Exception as e:
            out = f"ошибка: {e}"
        if isinstance(out, tuple):
            return out
        out = str(out)
        log_action("RESULT " + out[:300])
        return out[:3000], None

    # ----- действия -----

    def t_open_url(self, a):
        url = str(a.get("url", "")).strip()
        if not re.match(r"^https?://", url):
            return "разрешены только ссылки http/https"
        webbrowser.open(url)
        return "открыто: " + url

    def t_launch_app(self, a):
        name = str(a.get("name", "")).strip()
        args = [str(x) for x in (a.get("args") or [])]
        if not name:
            return "не указано имя программы"
        base = re.split(r"[\\/]", name.lower())[-1]
        stem = base[:-4] if base.endswith((".exe", ".com")) else base
        if (stem in SHELLS and args) or base.endswith(SCRIPTS):
            full = subprocess.list2cmdline([name] + args)
            why = blocked_reason(full)
            if why:
                return "отказ: " + why
            if not self._ask_command(full):
                return "пользователь отклонил запуск"
        exe = shutil.which(name)
        try:
            if exe:
                subprocess.Popen([exe] + args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=DETACHED)
            elif args:
                try:
                    os.startfile(name, arguments=subprocess.list2cmdline(args))
                except TypeError:   # Python < 3.10
                    subprocess.Popen(["cmd", "/c", "start", "", name] + args, creationflags=NO_WINDOW)
            else:
                os.startfile(name)
        except OSError:
            return "программа не найдена: " + name
        return "запущено: " + name

    def _ask_command(self, cmd):
        ok = self.confirm(self._t(f"{self.app} хочет выполнить команду:\n\n{cmd}\n\nРазрешить?",
                                  f"{self.app} wants to run this command:\n\n{cmd}\n\nAllow?",
                                  f"{self.app} vuole eseguire il comando:\n\n{cmd}\n\nConsentire?"))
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
        need_ask = bool(DELETE_RX.search(cmd)) if self.auto_mode else (self._always() or not is_safe_command(cmd))
        if need_ask:
            if not self._ask_command(cmd):
                return "пользователь отклонил команду"
        timeout = min(int(a.get("timeout") or 30), 120)
        try:
            out = _ps(cmd, timeout)
        except subprocess.TimeoutExpired:
            return f"команда не завершилась за {timeout} с"
        return out or "(команда выполнена, вывода нет)"

    def t_screenshot(self, a):
        if not self.cfg.data.get("allow_screen", True):
            return "доступ к экрану отключён в настройках", None
        if self.cfg.data.get("confirm_screen", False) and not self.auto_mode:
            q = self._t(f"Разрешить {self.app} сделать снимок экрана?", f"Allow {self.app} to take a screenshot?",
                        f"Consentire a {self.app} di fare una schermata?")
            if not self.confirm(q):
                return "пользователь отклонил снимок экрана", None
        import mss
        from PIL import Image
        with mss.mss() as s:
            mon = s.monitors[1] if (self.auto_mode and len(s.monitors) > 1) else s.monitors[0]
            shot = s.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        img.thumbnail((1280, 720) if self.auto_mode else (1024, 640))   # меньше данных на каждом шаге
        self.shot = (mon["left"], mon["top"], mon["width"], mon["height"], img.size[0], img.size[1])
        if self.auto_mode:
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

    def t_type_text(self, a):
        text = str(a.get("text", ""))
        winctl.type_text(text)
        return "текст напечатан"

    def t_press_key(self, a):
        keys = str(a.get("keys", ""))
        if DELETE_KEY_RX.search(keys):
            q = self._t(f"{self.app} хочет нажать {keys} (удаление). Разрешить?",
                        f"{self.app} wants to press {keys} (deletes things). Allow?",
                        f"{self.app} vuole premere {keys} (elimina). Consentire?")
            if not self.confirm(q):
                return "пользователь отклонил удаление"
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

    def _pt(self, a):
        if a.get("x") is None or a.get("y") is None:
            raise ValueError("нужны координаты x и y")
        return map_point(self.shot, a["x"], a["y"])

    def t_click(self, a):
        x, y = self._pt(a)
        self._glide(x, y)
        winctl.click(x, y, str(a.get("button", "left")), bool(a.get("double")))
        return f"клик ({a['x']},{a['y']})"

    def t_double_click(self, a):
        x, y = self._pt(a)
        self._glide(x, y)
        winctl.click(x, y, "left", True)
        return f"двойной клик ({a['x']},{a['y']})"

    def t_right_click(self, a):
        x, y = self._pt(a)
        self._glide(x, y)
        winctl.click(x, y, "right")
        return f"правый клик ({a['x']},{a['y']})"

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
        import time
        time.sleep(max(0.2, min(float(a.get("seconds", 1)), 10)))
        return "подождал"

    def t_confirm_delete(self, a):
        what = str(a.get("what", "…"))
        q = self._t(f"{self.app} собирается удалить/убрать:\n\n{what}\n\nРазрешить?",
                    f"{self.app} is about to delete/remove:\n\n{what}\n\nAllow?",
                    f"{self.app} sta per eliminare/rimuovere:\n\n{what}\n\nConsentire?")
        if self.confirm(q):
            return "разрешено"
        return "ЗАПРЕЩЕНО: ничего не удаляй, пропусти этот шаг или остановись"

    # ----- таймеры -----

    def _timer_list(self):
        rows = self.timers.active() if self.timers else []
        return "; ".join(f"id {i}: «{text}», осталось {int(left // 60)} мин {int(left % 60)} с"
                         for i, text, left in rows) or "активных таймеров нет"

    def t_set_timer(self, a):
        if not self.timers:
            return "таймеры недоступны"
        try:
            seconds = float(a.get("minutes") or 0) * 60 + float(a.get("seconds") or 0)
        except (TypeError, ValueError):
            return "укажи время числом: minutes и/или seconds"
        text = str(a.get("text") or "").strip() or self._t("Время вышло", "Time is up", "Tempo scaduto")
        try:
            tid = self.timers.add(seconds, text)
        except ValueError as e:
            if str(e) == "limit":
                return "слишком много таймеров, сначала отмени лишние: " + self._timer_list()
            return "время должно быть от 6 секунд до 24 часов"
        return f"таймер поставлен (id {tid}). Все таймеры: {self._timer_list()}"

    def t_list_timers(self, a):
        return self._timer_list()

    def t_cancel_timer(self, a):
        rows = self.timers.active() if self.timers else []
        if not rows:
            return "активных таймеров нет"
        if a.get("all") is True:
            return f"отменено таймеров: {self.timers.cancel_all()}"
        text = str(a.get("text") or "").strip().lower()
        if a.get("id") is not None:
            found = [r for r in rows if str(r[0]) == str(a["id"]).strip()]
        elif text:
            found = [r for r in rows if text in r[1].lower()]
        else:
            found = rows
        if len(found) != 1:             # не угадываем, какой из таймеров отменить
            return "не ясно, какой таймер отменить. Сейчас: " + self._timer_list()
        self.timers.cancel(found[0][0])
        return f"таймер «{found[0][1]}» отменён"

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
