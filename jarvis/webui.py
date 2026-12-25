"""Окно программы: страница с этого же компьютера в окне WebView2, Edge или Chrome.

Сервер слушает только 127.0.0.1 на случайном порту. Команды принимаются с секретом, который создаётся при каждом
запуске и передаётся странице в адресе после #, поэтому чужие сайты и программы в сети управлять помощником не могут.
"""
import hashlib
import hmac
import json
import os
import queue
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import sysinfo, winshell
from . import theme_assets as TA
from .config import DATA_DIR
from .core import PKG, ROOT_DIR, Core, NoWindow, Refused, frozen

WEB = PKG / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".json": "application/json", ".woff2": "font/woff2", ".webp": "image/webp", ".png": "image/png", ".svg": "image/svg+xml",
         ".ico": "image/x-icon", ".jpg": "image/jpeg", ".gif": "image/gif", ".txt": "text/plain; charset=utf-8"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
LIMIT = 1_000_000
RUN_FILE = DATA_DIR / "window.json"
SIZE, MIN_SIZE = (1240, 820), (900, 620)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Http(ThreadingHTTPServer):
    """Порт только наш: в Windows повторное использование адреса позволило бы другой программе перехватить страницу и секрет."""
    allow_reuse_address = allow_reuse_port = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def wire(msg):
    """Сообщение -> байты. Половинки символов и NaN не должны обрывать ответ или поток событий."""
    return json.dumps(frozen(msg), ensure_ascii=False).encode("utf-8")


class Server:
    """HTTP-сервер страницы: файлы из папки web, команды и поток событий."""

    def __init__(self, core, port=0):
        self.core, self.token = core, secrets.token_urlsafe(32)
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version, server_version, sys_version = "HTTP/1.1", "PearMind", ""
            timeout = 60

            def log_message(self, *a):
                pass

            def handle_one_request(self):
                try:
                    super().handle_one_request()
                except (ConnectionError, TimeoutError):
                    self.close_connection = True

            def reply(self, code, body=b"", kind="application/json", **headers):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                for k, v in dict({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                                  "Content-Security-Policy": CSP, "Cross-Origin-Resource-Policy": "same-origin"}, **headers).items():
                    self.send_header(k.replace("_", "-"), v)
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            def allowed(self, secret):
                """Запрос пришёл от нашей страницы: верный адрес, свой источник и (для команд) секрет."""
                if self.headers.get("Host") != outer.host:
                    return False
                origin = self.headers.get("Origin")
                if origin is not None and origin != "http://" + outer.host:
                    return False
                if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
                    return False
                return not secret or hmac.compare_digest(self.headers.get("X-Pear", "").encode(), outer.token.encode())

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/api/events":
                    return self.events() if self.allowed(True) else self.reply(403)
                if not self.allowed(False):
                    return self.reply(403)
                body, kind = outer.static(path)
                return self.reply(404 if body is None else 200, body or b"", kind)

            do_HEAD = do_GET

            def do_POST(self):
                try:
                    size = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    size = -1
                if not 0 <= size <= LIMIT:
                    self.close_connection = True
                    return self.reply(413)
                raw = self.rfile.read(size)
                if self.path != "/api/do" or not self.allowed(True):
                    return self.reply(403)
                try:
                    msg = json.loads(raw.decode("utf-8"))
                    res = dict(ok=True, result=outer.core.call(msg.get("cmd"), msg.get("args") or {}))
                except Refused as e:
                    res = dict(ok=False, error=str(e))
                except Exception as e:
                    print("command:", type(e).__name__, outer.core.safe(e), file=sys.stderr)
                    res = dict(ok=False, error=outer.core.safe(e))
                try:
                    body = wire(res)
                except Exception as e:      # команда вернула то, что нельзя передать
                    print("reply:", type(e).__name__, e, file=sys.stderr)
                    body = wire(dict(ok=False, error=type(e).__name__))
                return self.reply(200, body)

            def events(self):
                """Поток событий: первым идёт полное состояние, раз в 15 секунд — пустая строка для проверки связи."""
                self.close_connection = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                q = outer.core.subscribe()
                try:
                    while True:
                        try:
                            msg = q.get(timeout=15)
                        except queue.Empty:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                            continue
                        if msg is None:
                            break
                        try:
                            body = wire(msg)
                        except Exception as e:      # одно плохое сообщение пропускаем, поток живёт дальше
                            print("event:", type(e).__name__, e, file=sys.stderr)
                            continue
                        self.wfile.write(b"data: " + body + b"\n\n")
                        self.wfile.flush()
                except OSError:
                    pass
                finally:
                    outer.core.unsubscribe(q)

        self.http = Http(("127.0.0.1", port), Handler)
        self.port = self.http.server_address[1]
        self.host = f"127.0.0.1:{self.port}"
        self.url = f"http://{self.host}/#{self.token}"
        threading.Thread(target=self.http.serve_forever, kwargs=dict(poll_interval=.2), daemon=True).start()

    def static(self, path):
        if path.startswith("/theme/"):          # картинки, которые пользователь заменил в assets/theme
            p = TA.image_path(path[7:]) if path[7:] in ("logo", "button", "button_accent") else None
            return (p.read_bytes(), TYPES.get(p.suffix.lower(), "application/octet-stream")) if p else (None, "text/plain")
        rel = "index.html" if path == "/" else path.lstrip("/")
        f = (WEB / rel).resolve()
        if WEB.resolve() not in f.parents or f.suffix not in TYPES or not f.is_file():
            return None, "text/plain"
        return f.read_bytes(), TYPES[f.suffix]

    def stop(self):
        self.http.shutdown()
        self.http.server_close()


# ---------- окна ----------
class Shell(NoWindow):
    """Общее для всех окон: управление через номер окна Windows."""

    def __init__(self, core, server):
        self.core, self.server, self.hwnd, self.paint = core, server, None, None

    def handle(self):
        self.hwnd = self.hwnd or winshell.find(self.core.title())
        return self.hwnd

    def do(self, fn, *args):
        h = self.handle()
        if h:
            fn(h, *args)

    def minimize(self):
        self.do(winshell.minimize)

    def restore(self):
        self.do(winshell.restore)

    def front(self):
        self.do(winshell.front)

    def attention(self):
        self.do(winshell.flash)

    def look(self, title, bg, fg, dark):
        self.paint = (bg, fg, dark)
        self.do(winshell.tint, bg, fg, dark)

    def ask(self, title, text):
        return bool(winshell.ask(title, text))

    def unask(self, title):
        winshell.unask(title)

    def run(self):
        """Показывает окно и ждёт, пока его закроют. False — это окно открыть не удалось, пробуем следующее."""
        raise NotImplementedError


def icon_file():
    for name in ("pearmind.ico", "jarvis.ico"):
        p = ROOT_DIR / "assets" / name
        if p.is_file():
            return p
    return None


class WebviewShell(Shell):
    """Собственное окно с движком Edge (пакет pywebview)."""

    def run(self):
        if os.name == "nt" and not winshell.webview2_present():
            return False
        import inspect

        import webview
        w, h = winshell.fit(*SIZE)
        self.win = webview.create_window(self.core.title(), self.server.url, width=w, height=h, text_select=True,
                                         min_size=(min(w, MIN_SIZE[0]), min(h, MIN_SIZE[1])), background_color="#1a3026")
        for name in ("minimized", "restored", "maximized"):          # свёрнутое окно ничего не рисует
            event = getattr(self.win.events, name, None)
            if event is not None:
                event += self.awake(name != "minimized")
        state = dict(failed=False)

        def ready():
            """Значок и цвет заголовка; если страница не ожила, окно закрываем и пробуем другой способ."""
            for _ in range(200):
                if self.core.clients or self.core.stopping.is_set():
                    break
                time.sleep(.1)
            else:
                state["failed"] = True
                print("webview: страница не открылась за 20 с", file=sys.stderr)
                self.core.d["ui_window"] = "app"        # на этом компьютере своё окно не работает: в следующий раз не ждём
                self.core.cfg.save()
                self.win.destroy()
                return
            self.dress()
            threading.Thread(target=self.leave, args=(state,), daemon=True).start()
        kw = dict(private_mode=False, storage_path=str(DATA_DIR / "webview"))
        if os.name == "nt":
            kw["gui"] = "edgechromium"
        if icon_file() and "icon" in inspect.signature(webview.start).parameters:
            kw["icon"] = str(icon_file())
        webview.start(ready, **kw)
        state["closed"] = True
        return not state["failed"]

    def leave(self, state):
        """Ядро решило выйти (страницы больше нет): окно без страницы закрываем, иначе старая копия осталась бы навсегда."""
        self.core.stopping.wait()
        if not state.get("closed"):
            try:
                self.win.destroy()
            except Exception as e:
                print("webview close:", e, file=sys.stderr)

    def awake(self, on):
        return lambda: self.core.send("awake", on=on)

    def dress(self):
        if icon_file():
            self.do(winshell.set_icon, icon_file())
        if self.paint:
            self.do(winshell.tint, *self.paint)

    def look(self, title, bg, fg, dark):
        try:
            self.win.set_title(title)
        except Exception as e:
            print("webview title:", e, file=sys.stderr)
        super().look(title, bg, fg, dark)


def browsers():
    """Edge и Chrome: умеют открыть страницу отдельным окном без вкладок и адресной строки."""
    found = []
    if os.name == "nt":
        roots = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        for sub in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            found += [Path(r) / sub for r in roots if r]
    names = ("msedge", "microsoft-edge", "google-chrome", "chrome", "chromium", "chromium-browser")
    found += [Path(p) for p in (shutil.which(n) for n in names) if p]
    if os.environ.get("PEARMIND_BROWSER"):
        found.insert(0, Path(os.environ["PEARMIND_BROWSER"]))
    return [p for p in dict.fromkeys(found) if p.is_file()]


class BrowserShell(Shell):
    """Окно Edge или Chrome в режиме приложения; если их нет — вкладка в обычном браузере."""
    GONE = 40           # столько проверок подряд (по полсекунды) без страницы — окно закрыли

    def __init__(self, core, server, exe=None):
        super().__init__(core, server)
        self.exe, self.proc = exe, None

    def handle(self):                       # браузер может пересоздать окно, поэтому ищем его каждый раз
        return winshell.find(self.core.title())

    def run(self):
        if self.exe:
            w, h = winshell.fit(*SIZE)
            flags = ["--no-first-run", "--no-default-browser-check", "--disable-sync", "--hide-crash-restore-bubble",
                     "--disable-features=Translate,msEdgeSidebarV2",
                     f"--user-data-dir={DATA_DIR / 'window'}", f"--window-size={w},{h}", f"--app={self.server.url}"]
            flags += os.environ.get("PEARMIND_BROWSER_FLAGS", "").split()
            self.proc = subprocess.Popen([str(self.exe)] + flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        else:
            import webbrowser
            webbrowser.open(self.server.url)
        seen, empty = False, 0
        while not self.core.stopping.is_set():
            time.sleep(.5)
            if self.core.clients:
                seen, empty = True, 0
                continue
            empty += 1
            ended = self.proc is not None and self.proc.poll() is not None
            if seen and empty >= (6 if ended else self.GONE):
                break
            if not seen and empty >= 60:    # за 30 секунд страница так и не открылась
                self.close()
                return False
        self.close()
        return True

    def close(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()


# ---------- запуск ----------
def hand_over():
    """Программа уже запущена: просим её показать окно, вторую копию не открываем."""
    try:
        info = json.loads(RUN_FILE.read_text(encoding="utf-8"))
        req = urllib.request.Request(f"http://127.0.0.1:{int(info['port'])}/api/do", data=b'{"cmd":"front"}',
                                     headers={"X-Pear": str(info["token"]), "Content-Type": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))      # мимо системного прокси
        with opener.open(req, timeout=5) as r:
            if json.loads(r.read().decode("utf-8")).get("ok") is True:
                return True
        for _ in range(60):                 # прежняя копия уже выходит: ждём, чтобы не делить с ней настройки и окно браузера
            if not RUN_FILE.exists():
                break
            time.sleep(.1)
    except Exception:
        pass
    return False


def alone():
    """True — других копий с этой папкой данных нет. Замок снимает сама Windows, даже если программа упала."""
    if os.name != "nt":
        return True
    import ctypes
    k = ctypes.WinDLL("kernel32")
    k.CreateMutexW.restype = ctypes.c_void_p
    if not getattr(alone, "lock", None):
        name = hashlib.sha256(str(DATA_DIR).lower().encode("utf-8", "replace")).hexdigest()[:16]
        alone.lock = k.CreateMutexW(None, False, "Local\\PearMind-" + name)
    return not alone.lock or k.WaitForSingleObject(ctypes.c_void_p(alone.lock), 0) in (0, 0x80)      # 0x80: прежняя копия упала


def remember(server):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(RUN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(dict(pid=os.getpid(), port=server.port, token=server.token), f)


def forget():
    """Убирает запись о запущенной копии, только если она наша: новая копия могла уже записать свою."""
    try:
        if json.loads(RUN_FILE.read_text(encoding="utf-8")).get("pid") == os.getpid():
            RUN_FILE.unlink()
    except (OSError, ValueError, AttributeError):
        pass


def shells(core, server, want=""):
    """Способы показать окно по порядку: своё окно, Edge или Chrome, вкладка браузера."""
    order = [want] if want else ["app", "webview", "browser"] if core.d.get("ui_window") == "app" else ["webview", "app", "browser"]
    for kind in order:
        if kind == "webview":
            yield kind, WebviewShell(core, server)
        elif kind == "app":
            for exe in browsers():
                yield kind, BrowserShell(core, server, exe)
        elif kind == "browser":
            yield kind, BrowserShell(core, server)


def main(want=""):
    """Запускает программу. False — окно открыть не удалось, нужен классический интерфейс."""
    if hand_over():
        return True
    for _ in range(50):                     # другая копия ещё запускается или уже выходит
        if alone():
            break
        time.sleep(.2)
        if RUN_FILE.exists() and hand_over():
            return True
    winshell.set_app_id()
    sysinfo.make_dpi_aware()
    core = Core()
    server = Server(core)
    remember(server)
    shown = False
    try:
        core.start()
        for kind, shell in shells(core, server, want):
            core.window = shell
            try:
                shown = shell.run()
            except Exception as e:
                print(f"окно «{kind}» не открылось:", type(e).__name__, e, file=sys.stderr)
            if shown or core.stopping.is_set():
                break
    finally:
        core.stop()
        server.stop()
        forget()
    return shown
