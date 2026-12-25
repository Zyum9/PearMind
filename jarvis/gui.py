"""Графическая оболочка PearMind: Tkinter, картинки кнопок, шапки и «кружка» рисует Pillow (skin.py, orbs.py)."""
import math
import os
import queue
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from PIL import Image, ImageTk

from . import local as L
from . import theme_assets as TA
from . import localstt
from . import providers as P
from .assistant import Assistant
from .config import DEFAULT_NAME, LOG_PATH, Config, app_name
from .i18n import T
from .personas import PERSONAS
from .themes import THEME_ORDER, palette
from . import themes as TH
from . import orbs, skin, sysinfo
from .petwin import PetWindow
from .voice import LEVEL
from .voice import VOICES_EN, VOICES_IT, VOICES_RU

ROOT_DIR = Path(__file__).resolve().parent.parent
AUTOSTART = (Path(os.environ.get("APPDATA") or Path.home()) / "Microsoft" / "Windows" / "Start Menu" /
             "Programs" / "Startup" / "PearMind.lnk")
AUTOSTART_OLD = AUTOSTART.with_name("Jarvis.lnk")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

BG = PANEL = PANEL2 = LINE = CY = CY2 = DIM = TXT = AMB = RED = GRN = OFF = BTN = LOGBG = USERC = "#000000"
HUD = True                  # True: «приборная панель» (рамки, капс, моно-шрифт); False: плоский стиль Windows 11
FAM = "Consolas"
DISP = "Consolas"            # шрифт названия в шапке
PAL = {}                     # палитра текущего стиля целиком (для skin.py)
S = 1.0                      # масштаб экрана Windows: 1.0 = 100 %, 1.5 = 150 %
THEME_FONTS = ("Consolas",)
STATE_FX = {}


_IMG = {}                    # готовые картинки элементов текущего стиля


def px(n):
    """Размер в пикселях с учётом масштаба экрана (шрифты Tk масштабирует сам)."""
    return max(1, int(round(n * S)))


def apply_theme(name):
    """Подставляет палитру выбранного стиля в глобальные цвета (виджеты читают их при создании)."""
    global BG, PANEL, PANEL2, LINE, CY, CY2, DIM, TXT, AMB, RED, GRN, OFF, BTN, LOGBG, USERC, HUD, THEME_FONTS, STATE_FX, PAL
    p = dict(palette(name))
    p.update(TA.color_overrides())          # цвета из assets/theme/theme.json
    PAL = p
    _IMG.clear()
    BG, PANEL, PANEL2, LINE = p["BG"], p["PANEL"], p["PANEL2"], p["LINE"]
    CY, CY2, DIM, TXT = p["CY"], p["CY2"], p["DIM"], p["TXT"]
    AMB, RED, GRN, OFF = p["AMB"], p["RED"], p["GRN"], p["OFF"]
    BTN, LOGBG, USERC, HUD, THEME_FONTS = p["BTN"], p["LOGBG"], p["USER"], p["hud"], p["fonts"]
    STATE_FX = {            # цвет, скорость вращения, амплитуда пульса ядра
        "ready": (CY, 0.6, 2.0), "waiting_wake": (CY2, 0.9, 3.0), "listening": (RED, 1.6, 5.0),
        "transcribing": (AMB, 2.5, 3.0), "thinking": (AMB, 4.0, 3.5), "speaking": (GRN, 2.0, 6.0),
    }


apply_theme("jarvis")


def install_edit_helpers(app):
    """Ctrl+C/V/X/A при любой раскладке (в Tk с русской раскладкой они по умолчанию не работают),
    контекстное меню по правой кнопке мыши."""
    codes = {"v": 86, "c": 67, "x": 88, "a": 65} if sys.platform == "win32" else {"v": 55, "c": 54, "x": 53, "a": 38}
    acts = {codes["v"]: "<<Paste>>", codes["c"]: "<<Copy>>", codes["x"]: "<<Cut>>"}

    def on_ctrl(e):
        if not (e.state & 0x4) or e.keysym.lower() in ("v", "c", "x", "a"):
            return None                       # латинская раскладка: Tk справляется сам
        w = e.widget
        try:
            if e.keycode in acts:
                w.event_generate(acts[e.keycode])
                return "break"
            if e.keycode == codes["a"]:
                if isinstance(w, tk.Text):
                    w.tag_add("sel", "1.0", "end-1c")
                elif isinstance(w, (tk.Entry, ttk.Entry, ttk.Combobox)):
                    w.select_range(0, "end")
                return "break"
        except tk.TclError:
            pass
        return None

    def on_right(e):
        w = e.widget
        if not isinstance(w, (tk.Entry, tk.Text, ttk.Combobox, ttk.Entry)):
            return
        w.focus_set()
        m = tk.Menu(app, tearoff=0, bg=PANEL2, fg=TXT, activebackground=CY, activeforeground=BG, bd=0)
        for key, act in (("paste", "<<Paste>>"), ("copy", "<<Copy>>"), ("cut", "<<Cut>>")):
            m.add_command(label=app.tr(key), command=lambda a=act, w=w: w.event_generate(a))
        m.tk_popup(e.x_root, e.y_root)

    app.bind_all("<Control-KeyPress>", on_ctrl)
    app.bind_all("<Button-3>", on_right)


TG_URL = "https://t.me/PearStudioNews"
PATREON_URL = "https://www.patreon.com/cw/PearStudio"


def photo(key, make):
    """tk-картинка из кэша текущего стиля; make() рисует её через Pillow при первом обращении."""
    if key not in _IMG:
        if len(_IMG) > 700:                 # при долгой смене размеров окна не копим старые размеры
            _IMG.clear()
        _IMG[key] = ImageTk.PhotoImage(make())
    return _IMG[key]


class SkinButton(tk.Canvas):
    """Кнопка со сглаженной формой стиля, наведением, нажатием и управлением с клавиатуры."""

    def __init__(self, parent, text, command, kind="normal", size=9, padx=13, pady=7, minwidth=0):
        self.text, self.command, self.kind, self.mode = text, command, kind, ""
        self.font = tkfont.Font(root=parent, family=FAM, size=size, weight="bold" if HUD or kind != "normal" else "normal")
        w = max(px(minwidth), self.font.measure(text) + 2 * px(padx))
        h = self.font.metrics("linespace") + 2 * px(pady)
        super().__init__(parent, width=w, height=h, bg=parent.cget("bg"), highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.pic = self.create_image(0, 0, anchor="nw")
        self.lbl = self.create_text(0, 0, text=text, font=self.font)
        self.dim = (w, h)
        self.bind("<Configure>", self._resize)
        for ev, mode in (("<Enter>", "hover"), ("<Leave>", ""), ("<FocusIn>", "hover"), ("<FocusOut>", ""),
                         ("<ButtonPress-1>", "down")):
            self.bind(ev, lambda e, m=mode: self.paint(m))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Return>", lambda e: self.command())
        self.bind("<space>", lambda e: self.command())
        self.paint("")

    def _resize(self, e):
        if (e.width, e.height) != self.dim:
            self.dim = (e.width, e.height)
            self.paint(self.mode)

    def _release(self, e):
        inside = 0 <= e.x < self.dim[0] and 0 <= e.y < self.dim[1]
        self.paint("hover" if inside else "")
        if inside:
            self.command()

    def set_kind(self, kind):
        if kind != self.kind:
            self.kind = kind
            self.paint(self.mode)

    def paint(self, mode):
        self.mode = mode
        w, h = self.dim
        over = TA.load_image("button_accent" if self.kind == "accent" else "button")
        bg = self.cget("bg")
        img = photo(("btn", w, h, self.kind, mode, bg),
                    lambda: skin.button(w, h, PAL, self.kind, mode, bg, S, over))
        self.itemconfigure(self.pic, image=img)
        self.itemconfigure(self.lbl, fill=skin.button_colors(PAL, self.kind, mode)[3])
        self.coords(self.lbl, w / 2, h / 2 + (1 if mode == "down" else 0))


def cap(text):
    """Надпись на кнопке: заглавными только в «приборных» стилях."""
    return text.upper() if HUD else text


def hud_button(parent, text, command, accent=False, **kw):
    return SkinButton(parent, text, command, "accent" if accent else "normal", **kw)


def panel(parent, title=None):
    f = tk.Frame(parent, bg=PANEL, highlightthickness=px(1), highlightbackground=LINE, highlightcolor=LINE)
    parts = skin.panel_corners(PAL, parent.cget("bg"), PANEL, S)
    if parts:                               # скруглённые углы: маленькие картинки поверх рамки
        for i, im in enumerate(parts):
            c = tk.Label(f, image=photo(("corner", parent.cget("bg"), i), lambda im=im: im), bd=0, bg=PANEL,
                         highlightthickness=0, padx=0, pady=0)
            c.place(relx=i % 2, rely=i // 2, anchor=("nw", "ne", "sw", "se")[i], bordermode="outside")
    if title:
        tk.Label(f, text=("▌ " + title.upper()) if HUD else title, bg=PANEL, fg=CY if HUD else TXT,
                 font=(FAM, 9 if HUD else 11, "bold"), anchor="w").pack(fill="x", padx=px(14), pady=(px(9), px(3)))
    return f


class SlimBar(tk.Canvas):
    """Тонкая полоса прокрутки в цветах стиля (стандартная в Windows всегда серая). Прячет ползунок, если листать нечего."""

    def __init__(self, parent, command, bg):
        super().__init__(parent, width=px(10), bg=bg, highlightthickness=0, bd=0, cursor="arrow")
        self.command, self.lo, self.hi, self.grab = command, 0.0, 1.0, None
        self.thumb = self.create_line(0, 0, 0, 0, fill=OFF, width=px(5), capstyle="round")
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<Enter>", lambda e: self.itemconfigure(self.thumb, fill=CY2))
        self.bind("<Leave>", lambda e: self.itemconfigure(self.thumb, fill=OFF))

    def set(self, lo, hi):
        self.lo, self.hi = float(lo), float(hi)
        self.draw()

    def draw(self):
        h, x = self.winfo_height(), self.winfo_width() / 2
        if self.hi - self.lo >= 0.999 or h < px(20):
            self.itemconfigure(self.thumb, state="hidden")
            return
        m = px(5)
        y0, y1 = m + (h - 2 * m) * self.lo, m + (h - 2 * m) * self.hi
        self.coords(self.thumb, x, y0, x, max(y1, y0 + px(14)))
        self.itemconfigure(self.thumb, state="normal")

    def _press(self, e):
        f = e.y / max(1, self.winfo_height())
        if not self.lo <= f <= self.hi:
            self.command("moveto", max(0.0, f - (self.hi - self.lo) / 2))
        self.grab = f - self.lo

    def _drag(self, e):
        if self.grab is not None:
            self.command("moveto", max(0.0, min(1.0, e.y / max(1, self.winfo_height()) - self.grab)))


class ScrollFrame(tk.Frame):
    """Прокручиваемая область. Колесо мыши работает над любым вложенным элементом (см. App.on_wheel)."""

    def __init__(self, parent, bg=None):
        bg = bg or PANEL
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.bar = SlimBar(self, self.canvas.yview, bg)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

    def wheel(self, steps):
        if self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(steps, "units")


class Slider(tk.Canvas):
    """Ползунок с числом справа. Мышь, колесо не трогает значение, стрелки клавиатуры меняют на 1."""

    def __init__(self, parent, var, lo, hi, length=300):
        self.w, self.h, self.num = px(length), px(26), px(52)
        super().__init__(parent, width=self.w + self.num, height=self.h, bg=PANEL, highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.var, self.lo, self.hi, self.img = var, lo, hi, None
        self.pic = self.create_image(0, 0, anchor="nw")
        self.txt = self.create_text(self.w + px(8), self.h / 2, anchor="w", fill=CY, font=(FAM, 10, "bold"))
        self.trace = var.trace_add("write", lambda *a: self.draw())
        self.bind("<ButtonPress-1>", self._to)
        self.bind("<B1-Motion>", self._to)
        self.bind("<Left>", lambda e: self._set(self.value() - 1))
        self.bind("<Right>", lambda e: self._set(self.value() + 1))
        self.bind("<Destroy>", self._forget)
        self.draw()

    def _forget(self, _e=None):
        try:
            self.var.trace_remove("write", self.trace)
        except (tk.TclError, ValueError):
            pass

    def value(self):
        try:
            return int(self.var.get())
        except (tk.TclError, ValueError):
            return self.lo

    def _set(self, v):
        self.var.set(max(self.lo, min(self.hi, int(round(v)))))

    def _to(self, e):
        self.focus_set()
        k = 8 * S
        self._set(self.lo + (self.hi - self.lo) * max(0.0, min(1.0, (e.x - k) / (self.w - 2 * k))))

    def draw(self):
        v = self.value()
        self.img = ImageTk.PhotoImage(skin.slider(self.w, self.h, (v - self.lo) / (self.hi - self.lo), PAL, PANEL, S))
        self.itemconfigure(self.pic, image=self.img)
        self.itemconfigure(self.txt, text=str(v))


def integrity_state_bad(report):
    return report["integrity"]["state"] in ("badsig", "tampered")


def summary_line(report, lang="ru"):
    from . import selfcheck
    return selfcheck.head_text(report["ok_count"], lang)


LEFT_DEFAULT = ["orb", "controls", "sys", "support", "cores"]
TAB_DEFAULT = ["chat", "keys", "voice", "style", "auto", "system", "tools"]
TAB_LOCKED = ("chat",)                 # чат нельзя скрыть: без него нечем управлять


class OrbView(tk.Canvas):
    """«Кружок» помощника: кадры рисует orbs.py."""

    def __init__(self, parent, size=236, style="arc"):
        size = px(size)
        super().__init__(parent, width=size, height=size, bg=PANEL, highlightthickness=0, bd=0)
        self.orb = orbs.Orb(style, size, PAL)
        self.img = None
        self.pic = self.create_image(0, 0, anchor="nw")
        self.tick("ready")

    def tick(self, state):
        self.orb.step(state, STATE_FX.get(state, STATE_FX["ready"]), LEVEL.get("mic", 0.0))
        frame = self.orb.image()
        if self.img is None:
            self.img = ImageTk.PhotoImage(frame)
            self.itemconfigure(self.pic, image=self.img)
        else:
            self.img.paste(frame)


class KeyDialog(tk.Toplevel):
    def __init__(self, app, entry=None):
        super().__init__(app)
        self.app, self.result = app, None
        tr = app.tr
        self.title(tr("keys"))
        self.configure(bg=PANEL, padx=18, pady=14)
        self.transient(app)
        e = dict(entry or P.new_entry("gemini", ""))
        self.prov = tk.StringVar(value=e["provider"])
        self.key = tk.StringVar(value=e["key"])
        self.model = tk.StringVar(value=e.get("model", ""))
        self.vision = tk.StringVar(value=e.get("vision_model", ""))
        self.enabled = e.get("enabled", True)
        self.key_entry = app.entry(self, self.key, 41, show="•")
        self.model_cb = app.combo(self, self.model, [], 38, readonly=False)
        self.vision_cb = app.combo(self, self.vision, [], 38, readonly=False)
        widgets = (("provider", app.combo(self, self.prov, list(P.PROVIDERS), 38, command=self.on_provider)),
                   ("key", self.key_entry), ("model", self.model_cb), ("vision", self.vision_cb))
        for r, (name, w) in enumerate(widgets):
            tk.Label(self, text=tr(name), bg=PANEL, fg=CY2, font=(FAM, 9), anchor="w").grid(row=r, column=0, sticky="w", pady=5)
            w.grid(row=r, column=1, sticky="w", padx=8)
        self.show = tk.BooleanVar(value=False)
        app.check(self, tr("show"), self.show, command=lambda: self.key_entry.config(
            show="" if self.show.get() else "•")).grid(row=1, column=2)
        hud_button(self, tr("paste"), self.paste_key).grid(row=1, column=3, padx=(6, 0))
        hud_button(self, tr("refresh"), self.refresh).grid(row=4, column=1, sticky="w", pady=8, padx=8)
        self.msg = tk.Label(self, text="", bg=PANEL, fg=DIM, font=(FAM, 9), wraplength=px(420), justify="left")
        self.msg.grid(row=5, column=0, columnspan=3, sticky="w")
        bf = tk.Frame(self, bg=PANEL)
        bf.grid(row=6, column=0, columnspan=3, sticky="e", pady=(10, 0))
        hud_button(bf, tr("ok"), self.ok, accent=True).pack(side="left", padx=4)
        hud_button(bf, tr("cancel"), self.destroy).pack(side="left")
        self.after(150, self._focus)

    def _focus(self):
        try:
            self.lift()
            self.grab_set()
        except tk.TclError:
            pass

    def paste_key(self):
        try:
            self.key.set(self.clipboard_get().strip().splitlines()[0].strip())
        except (tk.TclError, IndexError):
            pass

    def on_provider(self, _=None):
        p = P.PROVIDERS[self.prov.get()]
        self.model.set(p["model"])
        self.vision.set(p["vision"])
        if p.get("local") and not self.key.get().strip():
            self.key.set("ollama")              # локальной модели ключ не нужен

    def refresh(self):
        entry = {"provider": self.prov.get(), "key": self.key.get().strip()}
        if not entry["key"]:                     # пустой ключ проверять нечем
            self.msg.config(text=self.app.tr("key_empty"), fg=AMB)
            return
        self.msg.config(text=self.app.tr("testing"), fg=AMB)

        def show(fn):                            # окно могли закрыть, пока шёл запрос
            self.app.events.put(("call", lambda: fn() if self.winfo_exists() else None))

        def work():
            try:
                models = P.list_models(entry)
                show(lambda: self._models(models))
            except Exception as ex:
                err = str(ex).replace(entry["key"], "***")[:200]
                show(lambda: self.msg.config(text=err, fg=RED))
        threading.Thread(target=work, daemon=True).start()

    def _models(self, models):
        self.model_cb["values"] = models
        self.vision_cb["values"] = [""] + models
        self.msg.config(text=self.app.tr("models_n").format(n=len(models)), fg=GRN)

    def ok(self):
        key = self.key.get().strip()
        if not key and P.PROVIDERS[self.prov.get()].get("local"):
            key = "ollama"
        if not key:
            return
        self.result = {"provider": self.prov.get(), "key": key, "model": self.model.get().strip(),
                       "vision_model": self.vision.get().strip(), "enabled": self.enabled}
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        global S
        sysinfo.make_dpi_aware()            # до создания окна, иначе текст размыт при масштабе 125 % и выше
        super().__init__()
        S = max(1.0, min(3.0, self.winfo_fpixels("1i") / 96.0))
        self.cfg = Config()
        P.NAME_HINT = self.app_name
        self.events = queue.Queue()
        self._local_lock = threading.Lock()
        self._err_seen = set()
        self.report_callback_exception = self._cb_error
        self.loops, self.log_history, self.key_res = {}, [], {}
        self.mode, self.current = "ready", "chat"
        self.use_theme(TH.effective_theme(self.cfg.data.get("ui_theme", "jarvis")))
        self.assistant = Assistant(self.cfg, self.events.put, self.confirm)
        try:
            self.iconbitmap(str(ROOT_DIR / "assets" / "jarvis.ico"))
        except Exception:
            pass
        w = min(px(1160), self.winfo_screenwidth() - px(40))
        h = min(px(870), self.winfo_screenheight() - px(90))
        self.geometry(f"{w}x{h}")
        self.minsize(min(w, px(980)), min(h, px(640)))
        install_edit_helpers(self)
        self.bind_all("<MouseWheel>", self.on_wheel)
        self.unbind_class("TCombobox", "<MouseWheel>")     # колесо над списком не должно менять настройку
        self.pet_win = None
        self.build()
        self.after(100, self.poll)
        threading.Thread(target=self._heal, daemon=True).start()
        if self.cfg.data.get("always_listen"):
            self.assistant.set_always_listen(True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(700, self.startup_check)
        self.after(900, self.apply_pet)
        if self.cfg.data.get("local_mode"):
            threading.Thread(target=self._warm_local, daemon=True).start()

    def on_wheel(self, e):
        """Колесо мыши: прокручивает ближайшую прокручиваемую область под курсором."""
        w = self.winfo_containing(e.x_root, e.y_root)
        while w is not None:
            if isinstance(w, tk.Text):
                return                      # у текста своя прокрутка
            if isinstance(w, ScrollFrame):
                w.wheel(int(-e.delta / 120) * 2 or (-1 if e.delta > 0 else 1))
                return
            w = w.master

    @property
    def app_name(self):
        return app_name(self.cfg.data)

    def tr(self, k):
        s = T.get(self.cfg.data["ui_lang"], T["en"]).get(k) or T["en"].get(k, k)
        return s.replace("{name}", self.app_name)

    # ---------- стили оформления и название ----------
    def use_theme(self, name):
        global FAM, DISP
        self.active_theme = name
        apply_theme(name)
        fams = set(tkfont.families(self))
        custom = TA.font_family()
        FAM = custom if custom in fams else next((f for f in THEME_FONTS if f in fams), THEME_FONTS[-1])
        DISP = custom if custom in fams else next((f for f in PAL["disp"] if f in fams), FAM)
        self.configure(bg=BG)
        self.style_ttk()
        self.update_title()
        sysinfo.tint_titlebar(self, BG, TXT, not TH.is_light(PAL))

    def update_title(self):
        self.title(f"{TH.window_title(self.app_name, self.active_theme)}  —  made by PearStudio")

    def orb_style(self):
        o = self.cfg.data.get("ui_orb", "auto")
        return o if o in orbs.CHOICES[1:] else PAL["orb"]

    def set_orb(self, code):
        if code not in orbs.CHOICES or code == self.cfg.data.get("ui_orb", "auto"):
            return
        self.apply_to_cfg()
        self.cfg.data["ui_orb"] = code
        self.cfg.save()
        self.build()

    def set_theme(self, code):
        # сравниваем с тем, что на экране: в день рождения показан праздничный стиль, а не сохранённый
        if code not in THEME_ORDER or code == self.active_theme:
            return
        self.apply_to_cfg()                 # не потерять несохранённые значения форм
        self.cfg.data["ui_theme"] = code
        self.cfg.save()
        self.use_theme(code)
        self.build()

    def style_menu(self):
        """Окно выбора стиля: карточки с настоящим видом каждого стиля и выбор «кружка»."""
        d = tk.Toplevel(self)
        d.title(self.tr("theme"))
        d.configure(bg=PANEL)
        d.transient(self)
        d.resizable(False, False)
        sysinfo.tint_titlebar(d, PANEL, TXT, not TH.is_light(PAL))
        grid = tk.Frame(d, bg=PANEL)
        grid.pack(padx=px(16), pady=(px(16), px(4)))
        d.pics = []

        def pick(code):
            d.destroy()
            self.set_theme(code)
        for i, code in enumerate(THEME_ORDER):
            on = code == self.active_theme
            img = ImageTk.PhotoImage(skin.preview(dict(TH.palette(code), hud=TH.palette(code)["hud"]), 210, 132, on, S))
            d.pics.append(img)              # tk не держит ссылку на картинку сам
            cell = tk.Frame(grid, bg=PANEL)
            cell.grid(row=i // 3, column=i % 3, padx=px(8), pady=px(6))
            for w in (tk.Label(cell, image=img, bd=0, bg=PANEL, cursor="hand2"),
                      tk.Label(cell, text=("✓ " if on else "") + self.tr("theme_" + code), bg=PANEL, fg=CY if on else TXT,
                               font=(FAM, 10, "bold" if on else "normal"), cursor="hand2")):
                w.pack(pady=(0, px(3)))
                w.bind("<Button-1>", lambda e, c=code: pick(c))
        tk.Label(d, text=self.tr("orb"), bg=PANEL, fg=TXT, font=(FAM, 10, "bold"), anchor="w").pack(
            fill="x", padx=px(24), pady=(px(8), 0))
        row = tk.Frame(d, bg=PANEL)
        row.pack(padx=px(16), pady=(px(4), px(16)))
        cur = self.cfg.data.get("ui_orb", "auto")

        def pick_orb(code):
            d.destroy()
            self.set_orb(code)
        for i, code in enumerate(orbs.CHOICES):
            SkinButton(row, self.tr("orb_" + code), lambda c=code: pick_orb(c), "accent" if code == cur else "normal",
                       padx=9, pady=5, minwidth=104).grid(row=i // 6, column=i % 6, padx=px(3), pady=px(3), sticky="ew")
        d.bind("<Escape>", lambda _e: d.destroy())
        d.geometry("+%d+%d" % (self.winfo_rootx() + px(120), self.winfo_rooty() + px(50)))
        d.focus_set()

    def set_name(self, name):
        name = " ".join(str(name).split())[:24] or DEFAULT_NAME
        self.apply_to_cfg()
        self.cfg.data["app_name"] = name
        P.NAME_HINT = name
        self.cfg.save()
        self.update_title()
        self.build()

    def rename_dialog(self):
        d = tk.Toplevel(self)
        d.title(self.tr("rename_title"))
        d.configure(bg=PANEL)
        d.transient(self)
        d.resizable(False, False)
        tk.Label(d, text=self.tr("rename_hint"), bg=PANEL, fg=TXT, font=(FAM, 10), wraplength=px(380),
                 justify="left").pack(padx=20, pady=(18, 8))
        v = tk.StringVar(value=self.app_name)
        e = self.entry(d, v, 32)
        e.pack(padx=20, pady=4, ipady=3)

        def ok(_=None):
            name = v.get()
            d.destroy()
            self.set_name(name)
        row = tk.Frame(d, bg=PANEL)
        row.pack(pady=14)
        hud_button(row, self.tr("ok"), ok, accent=True).pack(side="left", padx=4)
        hud_button(row, self.tr("rename_reset"), lambda: v.set(DEFAULT_NAME)).pack(side="left", padx=4)
        hud_button(row, self.tr("cancel"), d.destroy).pack(side="left", padx=4)
        e.bind("<Return>", ok)
        d.bind("<Escape>", lambda _e: d.destroy())
        d.geometry("+%d+%d" % ((self.winfo_rootx() or 0) + 160, (self.winfo_rooty() or 0) + 90))
        e.focus_set()
        e.select_range(0, "end")
        try:
            d.grab_set()
        except tk.TclError:
            pass

    def _cb_error(self, exc, val, tb):
        """Ошибки в обработчиках интерфейса: в журнал и (один раз) в окно, а не молча."""
        msg = "".join(traceback.format_exception(exc, val, tb))
        print(msg, file=sys.stderr)
        key = f"{exc.__name__}:{val}"
        if key not in self._err_seen and len(self._err_seen) < 5:
            self._err_seen.add(key)
            try:
                messagebox.showerror(self.app_name, f"{exc.__name__}: {val}", parent=self)
            except Exception:
                pass

    def style_ttk(self):
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        self.option_add("*TCombobox*Listbox.font", (FAM, 10))
        st.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2, foreground=CY, arrowcolor=CY,
                     bordercolor=LINE, lightcolor=PANEL2, darkcolor=PANEL2, selectbackground=PANEL2,
                     selectforeground=CY, padding=px(5), arrowsize=px(13))
        st.map("TCombobox", fieldbackground=[("readonly", PANEL2)], foreground=[("readonly", CY)],
               selectbackground=[("readonly", PANEL2)], selectforeground=[("readonly", CY)])
        self.option_add("*TCombobox*Listbox.background", PANEL2)
        self.option_add("*TCombobox*Listbox.foreground", CY)
        self.option_add("*TCombobox*Listbox.selectBackground", CY)
        self.option_add("*TCombobox*Listbox.selectForeground", BG)

    # ---------- мелкие помощники виджетов ----------
    def entry(self, parent, var, width=24, show=None):
        kw = {"show": show} if show else {}
        return tk.Entry(parent, textvariable=var, width=width, bg=PANEL2, fg=TXT, insertbackground=CY,
                        relief="flat", bd=px(4), highlightthickness=1, highlightbackground=LINE, highlightcolor=CY,
                        font=(FAM, 10), **kw)

    def combo(self, parent, var, values, width=24, readonly=True, command=None):
        cb = ttk.Combobox(parent, textvariable=var, values=values, width=width,
                          state="readonly" if readonly else "normal", font=(FAM, 10))
        if command:
            cb.bind("<<ComboboxSelected>>", command)
        return cb

    def _choice_images(self, kind, bg):
        fn = skin.toggle if kind == "toggle" else skin.radio
        return [photo((kind, on, bg), lambda on=on: fn(on, PAL, bg, S)) for on in (False, True)]

    def check(self, parent, text, var, command=None, bg=None, wrap=0):
        """Флажок в виде переключателя (настоящий Checkbutton с картинками, поэтому клавиатура работает)."""
        bg = bg or PANEL
        off, on = self._choice_images("toggle", bg)
        kw = dict(wraplength=px(wrap), justify="left") if wrap else {}
        return tk.Checkbutton(parent, text="  " + text.replace("(", "\n  (", 1) if wrap else "  " + text, variable=var, command=command, bg=bg, fg=TXT, image=off,
                              selectimage=on, indicatoron=False, compound="left", selectcolor=bg, relief="flat",
                              offrelief="flat", overrelief="flat", activebackground=bg, activeforeground=CY,
                              disabledforeground=DIM, highlightthickness=0, bd=0, font=(FAM, 10), anchor="w", cursor="hand2", **kw)

    def radio(self, parent, text, value, var, command=None, bold=False):
        off, on = self._choice_images("radio", PANEL)
        return tk.Radiobutton(parent, text="  " + text, value=value, variable=var, command=command, bg=PANEL, fg=TXT,
                              image=off, selectimage=on, indicatoron=False, compound="left", selectcolor=PANEL,
                              relief="flat", offrelief="flat", overrelief="flat", activebackground=PANEL,
                              activeforeground=CY, highlightthickness=0, bd=0, anchor="w", cursor="hand2",
                              font=(FAM, 10, "bold" if bold else "normal"))

    def scale(self, parent, var, lo, hi, length=300):
        return Slider(parent, var, lo, hi, length)

    def tidy(self, g):
        """Ровные отступы в таблице настроек: подпись, зазор, поле."""
        for w in g.grid_slaves():
            i = w.grid_info()
            if int(i["column"]) == 0 and int(i.get("columnspan", 1)) == 1:
                w.grid_configure(padx=(0, px(20)), pady=px(5))
            elif int(i["column"]) == 1:
                w.grid_configure(pady=px(5))

    def label(self, parent, text, fg=None):
        fg = fg or CY2
        return tk.Label(parent, text=text, bg=PANEL, fg=fg, font=(FAM, 10), anchor="w")

    def confirm(self, text):
        box, ev = {}, threading.Event()

        def ask():
            hidden = self.state() == "iconic"
            if hidden:                      # в режиме «Сделаю сам» окно свёрнуто: вопрос остался бы невидимым
                self.deiconify()
            self.lift()
            self.attributes("-topmost", True)
            try:
                box["a"] = messagebox.askyesno(self.tr("confirm_title"), text, icon="warning", parent=self)
            finally:
                self.attributes("-topmost", False)
                if hidden and self.assistant.auto_running:
                    self.iconify()
                ev.set()
        self.events.put(("call", ask))      # вызывается из рабочего потока: в Tk только через очередь
        ev.wait(180)
        return bool(box.get("a"))

    # ---------- построение интерфейса ----------
    def build(self):
        for lid in self.loops.values():
            try:
                self.after_cancel(lid)
            except Exception:
                pass
        self.loops = {}
        for w in self.winfo_children():
            if w is not self.pet_win:       # маскот живёт своей жизнью при смене стиля и языка
                w.destroy()
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.build_top()
        self.build_left()
        self.build_main()
        self.build_bottom()
        self.show(self.current)
        self.set_state(self.mode)
        for kind, text, ts in self.log_history:
            self.add_log(kind, text, ts, store=False)
        self.loops["anim"] = self.after(33, self.animate)
        self.loops["clock"] = self.after(200, self.update_clock)
        self.loops["stats"] = self.after(300, self.update_stats)

    def build_top(self):
        H = px(64)
        top = tk.Canvas(self, height=H, bg=BG, highlightthickness=0, bd=0)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.top = top
        name, mid = self.app_name, px(25)
        self.head_pic = top.create_image(0, 0, anchor="nw")
        x = px(20)
        logo = TA.load_image("logo")        # логотип из assets/theme/logo.png, вписан в высоту шапки
        if logo is not None:
            def fit():
                box = logo.getbbox() or (0, 0, *logo.size)
                im = logo.crop(box)
                im.thumbnail((px(76), px(46)), Image.LANCZOS)
                return im
            img = photo("logo", fit)
            lid = top.create_image(x, H / 2, image=img, anchor="w")
            top.tag_bind(lid, "<Button-1>", self.on_logo_click)
            x += img.width() + px(12)
        size = 20 if len(name) <= 14 else 14
        shown = (" ".join(name.upper()) if len(name) <= 10 else name.upper()) if HUD else name
        nid = top.create_text(x, mid, text=shown, anchor="w", fill=CY if HUD else TXT, font=(DISP, size, "bold"))
        sub = self.tr("app_sub") + "  ·  PearStudio"
        sid = top.create_text(x + px(1), px(48), text=sub.upper() if HUD else sub, anchor="w", fill=DIM, font=(FAM, 8 if HUD else 9))
        top.tag_bind(nid, "<Button-1>", self.on_logo_click)
        bx = max(top.bbox(nid)[2], top.bbox(sid)[2]) + px(18)
        for text, cmd in (("✎ " + self.tr("rename"), self.rename_dialog), ("◐ " + self.tr("style_btn"), self.style_menu)):
            b = SkinButton(top, text, cmd, padx=11, pady=5)
            top.create_window(bx, H / 2, window=b, anchor="w")
            bx += b.winfo_reqwidth() + px(8)
        self.clock_id = top.create_text(0, mid, anchor="e", fill=CY2, font=(DISP, 18, "bold"))
        self.date_id = top.create_text(0, px(48), anchor="e", fill=DIM, font=(FAM, 8))
        self.lang_ids = {}
        for code in ("ru", "en", "it"):
            tid = top.create_text(0, mid, text=code.upper(), anchor="e", font=(FAM, 11, "bold"), tags=("lang_" + code,))
            top.tag_bind("lang_" + code, "<Button-1>", lambda e, c=code: self.set_lang(c))
            top.tag_bind("lang_" + code, "<Enter>", lambda e: top.config(cursor="hand2"))
            top.tag_bind("lang_" + code, "<Leave>", lambda e: top.config(cursor=""))
            self.lang_ids[code] = tid
        self.paint_lang()

        def paint_head():
            self.loops.pop("head", None)
            try:
                w = max(px(200), top.winfo_width())
                self.head_img = ImageTk.PhotoImage(skin.header(w, H, PAL))
                top.itemconfigure(self.head_pic, image=self.head_img)
            except tk.TclError:
                pass

        def on_resize(e):
            for i, code in enumerate(("it", "en", "ru")):
                top.coords(self.lang_ids[code], e.width - px(166) - i * px(34), mid)
            top.coords(self.clock_id, e.width - px(22), mid)
            top.coords(self.date_id, e.width - px(22), px(48))
            if "head" in self.loops:        # при перетаскивании края окна рисуем шапку один раз, в конце
                self.after_cancel(self.loops["head"])
            self.loops["head"] = self.after(60, paint_head)
        top.bind("<Configure>", on_resize)

    def paint_lang(self):
        cur = self.cfg.data["ui_lang"]
        for code, tid in self.lang_ids.items():
            self.top.itemconfigure(tid, fill=CY if code == cur else DIM)

    def set_lang(self, code):
        """Мгновенная смена языка интерфейса (RU/EN)."""
        if code == self.cfg.data["ui_lang"]:
            return
        self.apply_to_cfg()                 # не потерять несохранённые значения форм
        self.cfg.data["ui_lang"] = code
        self.cfg.save()
        self.build()

    def build_left(self):
        left = tk.Frame(self, bg=BG, width=px(296))
        left.grid(row=1, column=0, sticky="ns", padx=(12, 6), pady=10)
        self.left_frame = left
        left.pack_propagate(False)
        pr = panel(left)
        pr.pack(fill="x")
        self.reactor = OrbView(pr, 222, self.orb_style())
        self.reactor.pack(pady=(px(10), 0))
        self.state_lbl = tk.Label(pr, text="", bg=PANEL, fg=CY, font=(FAM, 12, "bold"), wraplength=px(270))
        self.state_lbl.pack(pady=(px(2), px(9)))

        pc = panel(left)
        pc.pack(fill="x", pady=8)
        hud_button(pc, "●  " + cap(self.tr("mic")), self.assistant.listen_once, accent=True, size=10).pack(fill="x", padx=px(14), pady=(px(12), px(4)))
        hud_button(pc, "■  " + cap(self.tr("stop_talk")), lambda: (self.assistant.speaker.stop(), self.assistant.stop_auto())).pack(fill="x", padx=px(14), pady=px(4))
        self.always = tk.BooleanVar(value=bool(self.cfg.data.get("always_listen", False)))
        self.check(pc, self.tr("always"), self.always, command=self.toggle_always, wrap=222).pack(fill="x", padx=px(14), pady=(px(6), px(11)))

        ps = panel(left, self.tr("sys_title"))
        ps.pack(fill="x")
        self.bars = {}
        for key in ("cpu", "ram"):
            row = tk.Frame(ps, bg=PANEL)
            row.pack(fill="x", padx=px(14), pady=px(3))
            tk.Label(row, text=self.tr(key), bg=PANEL, fg=DIM, font=(FAM, 9), width=4, anchor="w").pack(side="left")
            num = tk.Label(row, text="–", bg=PANEL, fg=TXT, font=(FAM, 9, "bold"), width=5, anchor="e")
            num.pack(side="right")
            bar = tk.Canvas(row, height=px(8), width=px(60), bg=PANEL, highlightthickness=0, bd=0)
            bar.pack(side="left", fill="x", expand=True)
            self.bars[key] = (bar, bar.create_image(0, 0, anchor="nw"), num)
        tk.Frame(ps, bg=PANEL, height=px(8)).pack()

        sp = panel(left, "♥ " + self.tr("support"))
        sp.pack(side="bottom", fill="x", pady=(8, 0))
        sb = tk.Frame(sp, bg=PANEL)
        sb.pack(fill="x", padx=px(14), pady=(px(3), px(12)))
        hud_button(sb, cap("Patreon"), lambda: webbrowser.open(PATREON_URL), accent=True).pack(side="left", expand=True, fill="x", padx=(0, 4))
        hud_button(sb, cap("Telegram"), lambda: webbrowser.open(TG_URL)).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.cores_panel = panel(left, self.tr("cores"))
        self.cores_panel.pack(fill="both", expand=True, pady=(8, 0))
        self.cores_box = tk.Frame(self.cores_panel, bg=PANEL)
        self.cores_box.pack(fill="both", expand=True, padx=px(14), pady=(0, px(10)))
        self.cores_sig = None
        self.apply_left_layout(left, {"orb": pr, "controls": pc, "sys": ps, "support": sp, "cores": self.cores_panel})

    def order_of(self, key, default, avail):
        """Порядок из настроек с учётом новых/удалённых элементов."""
        order = [k for k in self.cfg.data.get(key, default) if k in avail]
        return order + [k for k in default if k in avail and k not in order]

    def apply_left_layout(self, left, blocks):
        self.left_blocks = blocks
        hidden = set(self.cfg.data.get("ui_left_hidden", []))
        order = self.order_of("ui_left", LEFT_DEFAULT, blocks)
        for k in order:
            blocks[k].pack_forget()
        for k in order:
            if k in hidden:
                continue
            if k == "cores":
                blocks[k].pack(fill="both", expand=True, pady=(0, px(8)))
            else:
                blocks[k].pack(fill="x", pady=(0, px(8)))

    def apply_tab_layout(self):
        cur = self.__dict__.get("current", "chat")
        hidden = set(self.cfg.data.get("ui_tabs_hidden", [])) - set(TAB_LOCKED)
        for cell in self.tab_cells.values():
            cell.pack_forget()
        for k in self.order_of("ui_tabs", TAB_DEFAULT, self.tab_cells):
            if k not in hidden:
                self.tab_cells[k].pack(side="left", padx=(0, px(4)))
        if cur in hidden:
            self.current = "chat"

    def toggle_always(self):
        on = self.always.get()
        self.cfg.data["always_listen"] = on
        self.cfg.save()
        self.assistant.set_always_listen(on)
        self.set_state("waiting_wake" if on else "ready")

    def build_main(self):
        main = tk.Frame(self, bg=BG)
        main.grid(row=1, column=1, sticky="nsew", padx=(6, 12), pady=10)
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)
        nav = tk.Frame(main, bg=BG)
        nav.grid(row=0, column=0, sticky="ew")
        self.nav = nav
        self.tabs, self.pages, self.tab_cells = {}, {}, {}
        body = tk.Frame(main, bg=BG)
        body.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)
        for name, builder in (("chat", self.build_chat), ("keys", self.build_keys), ("voice", self.build_voice),
                              ("style", self.build_style), ("auto", self.build_auto), ("system", self.build_system), ("tools", self.build_tools)):
            cell = SkinButton(nav, self.tr(name).upper() if HUD else self.tr(name).capitalize(), lambda n=name: self.show(n),
                              "tab", size=10, padx=12, pady=6)
            self.tab_cells[name] = self.tabs[name] = cell
            page = tk.Frame(body, bg=BG)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page
            if name in ("chat", "keys"):    # у них своя прокрутка внутри
                builder(page)
            else:                           # остальные вкладки длинные: раньше низ страницы просто обрезался
                sf = ScrollFrame(page, bg=BG)
                sf.pack(fill="both", expand=True)
                box = tk.Frame(sf.inner, bg=BG)
                box.pack(fill="both", expand=True, padx=(0, px(6)))
                builder(box)
        self.apply_tab_layout()

    def show(self, name):
        self.current = name
        self.pages[name].tkraise()
        for n, b in self.tabs.items():
            b.set_kind("tab_on" if n == name else "tab")

    def on_logo_click(self, _e=None):
        """Пасхалка: 10 быстрых нажатий на логотип (или название) — Jarvis произносит шифр."""
        from . import easter
        if "easter_counter" not in self.__dict__:
            self.easter_counter = easter.ClickCounter()
        if self.easter_counter.hit():
            text = easter.cipher()
            self.assistant._say(easter.SPOKEN + " " + text)

    def startup_check(self):
        """При запуске: 5 агентов, проверка файлов. Сообщаем результат и предлагаем исправление."""
        from . import selfcheck
        from .config import CONFIG_PATH
        lang = self.cfg.data["ui_lang"]
        report = selfcheck.run(self.cfg.data, CONFIG_PATH)
        text = selfcheck.summary_text(report, lang)
        if integrity_state_bad(report):
            text += "\n\n" + self.tr("selfcheck_integrity_warn")
        if selfcheck.can_fix_automatically(report):
            if messagebox.askyesno(self.app_name, text + "\n\n" + self.tr("selfcheck_ask_fix"), parent=self):
                actions = selfcheck.fix_automatically(CONFIG_PATH)
                messagebox.showinfo(self.app_name, "\n".join(actions) or self.tr("selfcheck_nothing"), parent=self)
        elif report["syntax"] or integrity_state_bad(report):
            messagebox.showwarning(self.app_name, text, parent=self)
        else:
            self.add_log("tool", "· " + summary_line(report, lang))

    def check_files_button(self):
        from . import integrity
        res = integrity.check(Path(__file__).resolve().parent)
        messagebox.showinfo(self.app_name, self.tr("integrity_" + res["state"]) + "\n" + res["message"], parent=self)

    def privacy_text(self):
        d = self.cfg.data
        cloud = []
        if not d.get("local_mode"):
            cloud.append(self.tr("priv_chat"))
        if not d.get("local_stt"):
            cloud.append(self.tr("priv_voice"))
        if d.get("allow_screen", True) and not d.get("local_mode"):
            cloud.append(self.tr("priv_screen"))
        if d["tts"].get("enabled", True) and d["tts"].get("engine", "edge") == "edge":
            cloud.append(self.tr("priv_tts"))        # голос Edge озвучивается на серверах Microsoft
        local = self.tr("priv_local_ok") if not cloud else self.tr("priv_local_none")
        head = (self.tr("priv_cloud_list") + " " + "; ".join(cloud)) if cloud else self.tr("priv_nothing_cloud")
        return head + "\n" + local + "\n" + self.tr("priv_log") + "\n" + self.tr("priv_dev")

    def build_layout_editor(self, f):
        pl = panel(f, self.tr("layout_title"))
        pl.pack(fill="x", pady=(0, 8))
        tk.Label(pl, text=self.tr("layout_hint"), bg=PANEL, fg=DIM, font=(FAM, 8), anchor="w", justify="left",
                 wraplength=px(640)).pack(fill="x", padx=px(14), pady=(4, 2))
        self._lay_group(pl, self.tr("layout_left"), "ui_left", LEFT_DEFAULT,
                        lambda k: self.tr("blk_" + k))
        self._lay_group(pl, self.tr("layout_tabs"), "ui_tabs", TAB_DEFAULT,
                        lambda k: self.tr(k), locked=TAB_LOCKED)
        row = tk.Frame(pl, bg=PANEL)
        row.pack(fill="x", padx=px(14), pady=(4, 8))
        hud_button(row, cap(self.tr("layout_reset")), self.reset_layout).pack(side="left")

    def _lay_group(self, parent, title, key, default, label, locked=()):
        d = self.cfg.data
        order = self.order_of(key, default, default)
        hidden = set(d.get(key + "_hidden", []))
        box = tk.Frame(parent, bg=PANEL)
        box.pack(fill="x", padx=px(14), pady=2)
        tk.Label(box, text=title, bg=PANEL, fg=CY if HUD else TXT, font=(FAM, 9, "bold"), anchor="w").pack(fill="x")

        def commit(new_order, new_hidden):
            self.apply_to_cfg()
            d[key] = list(new_order)
            d[key + "_hidden"] = sorted(new_hidden)
            self.cfg.save()
            self.build()

        for i, k in enumerate(order):
            row = tk.Frame(box, bg=PANEL)
            row.pack(fill="x", pady=1)
            var = tk.BooleanVar(value=k not in hidden)

            def toggle(k=k, var=var):
                h = set(hidden)
                (h.discard if var.get() else h.add)(k)
                commit(order, h)
            cb = self.check(row, label(k), var, command=toggle)
            cb.pack(side="left", fill="x", expand=True)
            if k in locked:
                cb.config(state="disabled")

            def move(i=i, delta=0):
                j = i + delta
                if 0 <= j < len(order):
                    o = list(order)
                    o[i], o[j] = o[j], o[i]
                    commit(o, hidden)
            hud_button(row, "▼", lambda i=i: move(i, 1), padx=7, pady=3).pack(side="right", padx=2)
            hud_button(row, "▲", lambda i=i: move(i, -1), padx=7, pady=3).pack(side="right", padx=2)

    def reset_layout(self):
        self.apply_to_cfg()
        for k in ("ui_left", "ui_left_hidden", "ui_tabs", "ui_tabs_hidden"):
            self.cfg.data.pop(k, None)
        self.cfg.save()
        self.build()

    # ---------- инструменты: таймеры и курсы валют ----------
    def build_tools(self, f):
        pt = panel(f, self.tr("timers_title"))
        pt.pack(fill="x", pady=(0, 8))
        row = tk.Frame(pt, bg=PANEL)
        row.pack(fill="x", padx=px(14), pady=6)
        self.v_timer_text, self.v_timer_min = tk.StringVar(), tk.StringVar(value="10")
        self.label(row, self.tr("timer_what")).pack(side="left")
        self.entry(row, self.v_timer_text, 22).pack(side="left", padx=6)
        self.label(row, self.tr("timer_min")).pack(side="left")
        self.entry(row, self.v_timer_min, 5).pack(side="left", padx=6)
        hud_button(row, cap(self.tr("timer_start")), self.start_timer, accent=True).pack(side="left", padx=6)
        self.timers_lbl = tk.Label(pt, text=self.timers_text(), bg=PANEL, fg=TXT, font=(FAM, 9), anchor="w",
                                   justify="left")
        self.timers_lbl.pack(fill="x", padx=px(14), pady=(0, 8))

        pb = panel(f, self.tr("build_title"))
        pb.pack(fill="x", pady=(0, 8))
        tk.Label(pb, text=self.tr("build_desc"), bg=PANEL, fg=DIM, font=(FAM, 8), anchor="w", justify="left",
                 wraplength=px(640)).pack(fill="x", padx=px(14), pady=(4, 2))
        brow = tk.Frame(pb, bg=PANEL)
        brow.pack(fill="x", padx=px(14), pady=4)
        self.v_build = tk.StringVar()
        self.entry(brow, self.v_build, 46).pack(side="left", fill="x", expand=True)
        hud_button(brow, cap(self.tr("build_start")), self.start_build, accent=True).pack(side="left", padx=6)
        self.build_lbl = tk.Label(pb, text=self.__dict__.get("build_status", "") or self.tr("build_idle"), bg=PANEL,
                                  fg=TXT, font=(FAM, 9), anchor="w", justify="left", wraplength=px(640))
        self.build_lbl.pack(fill="x", padx=px(14), pady=(0, 8))

        pr = panel(f, self.tr("rates_title"))
        pr.pack(fill="x")
        self.rates_lbl = tk.Label(pr, text=self.rates_text(), bg=PANEL, fg=TXT, font=(FAM, 10), anchor="w",
                                  justify="left")
        self.rates_lbl.pack(fill="x", padx=px(14), pady=(6, 4))
        hud_button(pr, cap(self.tr("rates_refresh")), lambda: self.local_bg(self.fetch_rates_bg)).pack(
            anchor="w", padx=px(14), pady=(0, 8))

    def start_build(self, seconds=3600):
        if not self.cfg.data.get("builder_enabled", False):
            messagebox.showinfo(self.app_name, self.tr("build_disabled"), parent=self)
            return
        desc = self.v_build.get().strip()
        if not desc:
            messagebox.showwarning(self.app_name, self.tr("build_empty"), parent=self)
            return
        if self.__dict__.get("build_busy"):
            messagebox.showinfo(self.app_name, self.tr("build_busy_msg"), parent=self)
            return
        self.build_busy = True
        self.apply_to_cfg()
        self.cfg.save()
        self.build_status = self.tr("build_running")
        self.build_lbl.config(text=self.build_status)

        def run():
            from . import builder
            try:
                res = builder.build(desc, self.assistant.router,
                                    log=lambda t: self.events.put(("build_log", t)), max_seconds=seconds)
            except Exception as e:
                res = dict(ok=False, path="", summary="", steps=0, error=str(e))
            self.events.put(("build_done", res))
        threading.Thread(target=run, daemon=True).start()

    def start_timer(self):
        try:
            minutes = float(self.v_timer_min.get().replace(",", "."))
        except ValueError:
            minutes = 0
        if not (0 < minutes <= 1440) or not math.isfinite(minutes):
            messagebox.showwarning(self.app_name, self.tr("timer_bad"), parent=self)
            return
        text = self.v_timer_text.get().strip() or self.tr("timer_default")
        t = threading.Timer(minutes * 60, lambda: self.events.put(("timer", text)))
        t.daemon = True
        t.start()
        if "tool_timers" not in self.__dict__:
            self.tool_timers = []
        self.tool_timers.append({"text": text, "end": time.time() + minutes * 60})
        self.v_timer_text.set("")
        self.timers_lbl.config(text=self.timers_text())

    def timers_text(self):
        self.tool_timers = [x for x in self.__dict__.get("tool_timers", []) if x["end"] > time.time()]
        if not self.tool_timers:
            return self.tr("timer_none")
        lines = []
        for x in self.tool_timers:
            left = max(0, int((x["end"] - time.time()) / 60 + 0.999))
            lines.append(f"• {x['text']}  —  {left} {self.tr('timer_min_unit')}")
        return "\n".join(lines)

    def rates_text(self):
        r = self.__dict__.get("rates", None)
        if not r:
            return self.tr("rates_none")
        vals, stamp = r
        head = "1 EUR:  " + "   ".join(f"{k} {vals[k]:.2f}" for k in ("USD", "GBP", "RUB") if k in vals)
        return head + (f"\n{self.tr('rates_as_of')} {stamp}" if stamp else "")

    def fetch_rates_bg(self):
        from . import rates as RT
        try:
            vals, stamp = RT.fetch()
            self.events.put(("rates", (vals, stamp)))
        except Exception as e:
            self.local_msg(self.tr("rates_err").format(err=str(e)[:120]))

    def build_bottom(self):
        bar = tk.Frame(self, bg=PANEL, highlightthickness=px(1), highlightbackground=LINE)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.status = tk.Label(bar, text="", bg=PANEL, fg=CY, font=(FAM, 9, "bold"))
        self.status.pack(side="left", padx=14, pady=6)
        hud_button(bar, cap(self.tr("save")), self.save, accent=True).pack(side="right", padx=px(14), pady=5)
        self.saved_lbl = tk.Label(bar, text="", bg=PANEL, fg=GRN, font=(FAM, 9))
        self.saved_lbl.pack(side="right", padx=6)
        tk.Label(bar, text="made by PearStudio", bg=PANEL, fg=DIM, font=(FAM, 9)).place(relx=0.5, rely=0.5, anchor="center")
        if TH.birthday_active():                 # 22 декабря: кнопка поздравления разработчика
            hud_button(bar, cap(self.tr("bday_btn")),
                       lambda: webbrowser.open("https://t.me/Zyum9")).pack(side="right", padx=8, pady=4)

    # ---------- чат ----------
    def build_chat(self, f):
        f.grid_rowconfigure(0, weight=1)
        f.grid_columnconfigure(0, weight=1)
        pn = panel(f, self.tr("chat"))
        pn.grid(row=0, column=0, sticky="nsew")
        wrap = tk.Frame(pn, bg=LOGBG, highlightthickness=0)
        wrap.pack(fill="both", expand=True, padx=px(14), pady=(px(2), px(14)))
        self.log = tk.Text(wrap, wrap="word", state="disabled", bg=LOGBG, fg=TXT, bd=0, highlightthickness=0,
                           padx=px(14), pady=px(10), font=(FAM, 11), insertbackground=CY, selectbackground=CY,
                           selectforeground=BTN, spacing3=px(3), cursor="arrow", width=20, height=5)
        sb = SlimBar(wrap, self.log.yview, LOGBG)
        self.log.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        tag = self.log.tag_config
        tag("time", foreground=DIM, font=(FAM, 8), spacing1=px(9))
        tag("who_user", foreground=CY2, font=(FAM, 10, "bold"), spacing1=px(9))
        tag("who_ai", foreground=GRN, font=(FAM, 10, "bold"), spacing1=px(9))
        tag("user", foreground=USERC, lmargin1=px(12), lmargin2=px(12), rmargin=px(24))
        tag("ai", foreground=TXT, lmargin1=px(12), lmargin2=px(12), rmargin=px(24))
        tag("tool", foreground=DIM, font=(FAM, 9), lmargin1=px(12), lmargin2=px(26))
        tag("error", foreground=RED, lmargin1=px(12), lmargin2=px(30), spacing1=px(4), rmargin=px(24))
        tag("hello", foreground=TXT, font=(DISP, 16, "bold"), spacing1=px(14), spacing3=px(6))
        tag("hint", foreground=DIM, spacing3=px(8))
        tag("try", foreground=CY, lmargin1=px(12), spacing3=px(6))
        self.greeting = False
        if not any(k in ("user", "assistant") for k, *_ in self.log_history):
            self.welcome()
        row = tk.Frame(f, bg=BG)
        row.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        row.grid_columnconfigure(0, weight=1)
        self.msg = tk.StringVar()
        self.input = self.entry(row, self.msg, 40)
        self.input.config(font=(FAM, 12))
        self.input.grid(row=0, column=0, sticky="ew", ipady=px(5), padx=(0, px(8)))
        self.input.bind("<Return>", lambda e: self.send())
        ph = tk.Label(self.input, text=self.tr("type_here"), bg=PANEL2, fg=DIM, font=(FAM, 11), cursor="xterm", bd=0)
        ph.bind("<Button-1>", lambda e: self.input.focus_set())

        def hint(*_):                       # подсказка внутри пустого поля
            if self.msg.get():
                ph.place_forget()
            else:
                ph.place(x=px(5), rely=0.5, anchor="w")
        self.msg.trace_add("write", hint)
        hint()
        hud_button(row, cap(self.tr("send")), self.send, accent=True).grid(row=0, column=1, padx=px(3), sticky="ns")
        hud_button(row, cap(self.tr("clear")), self.clear_chat).grid(row=0, column=2, padx=(px(3), 0), sticky="ns")

    def welcome(self):
        """Пустой чат: приветствие и примеры команд, по которым можно щёлкнуть."""
        self.log.config(state="normal")
        self.log.insert("end", self.tr("hello").format(name=self.app_name) + "\n", "hello")
        self.log.insert("end", self.tr("hello_hint") + "\n", "hint")
        for i in (1, 2, 3, 4):
            text, tag = self.tr(f"try{i}"), f"try{i}"
            self.log.insert("end", "›  " + text + "\n", ("try", tag))
            self.log.tag_bind(tag, "<Button-1>", lambda e, t=text: (self.msg.set(t), self.input.focus_set(),
                                                                     self.input.icursor("end")))
            self.log.tag_bind(tag, "<Enter>", lambda e: self.log.config(cursor="hand2"))
            self.log.tag_bind(tag, "<Leave>", lambda e: self.log.config(cursor="arrow"))
        self.log.config(state="disabled")
        self.greeting = True

    def add_log(self, kind, text, ts=None, store=True):
        ts = ts or time.strftime("%H:%M:%S")
        text = str(text)
        if self.greeting and kind in ("user", "assistant"):      # разговор начался: убираем приветствие, служебные строки оставляем
            self.greeting = False
            self.log.config(state="normal")
            self.log.delete("1.0", "end")
            for old in self.log_history if store else ():
                self.add_log(*old, store=False)
        if store:
            self.log_history.append((kind, text, ts))
            del self.log_history[:-500]
        self.log.config(state="normal")
        follow = self.log.yview()[1] > 0.98          # читает историю выше — не утаскиваем вниз
        if kind in ("user", "assistant"):
            me = kind == "user"
            self.log.insert("end", (self.tr("you") if me else self.app_name).upper(), "who_user" if me else "who_ai")
            self.log.insert("end", "   " + ts + "\n", "time")
            self.log.insert("end", text + "\n", "user" if me else "ai")
        elif kind == "tool":
            self.log.insert("end", text + "\n", "tool")
        else:
            self.log.insert("end", "⚠ " + text + "\n", "error")
        if follow or kind == "user":
            self.log.see("end")
        self.log.config(state="disabled")

    def clear_chat(self):
        self.assistant.brain.reset()
        self.log_history = []
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.welcome()

    def send(self):
        text = self.msg.get().strip()
        if text:
            self.msg.set("")
            self.assistant.ask(text)

    # ---------- ключи ----------
    def build_keys(self, f):
        f.grid_rowconfigure(2, weight=1)
        f.grid_columnconfigure(0, weight=1)
        head = tk.Frame(f, bg=BG)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        for name, fn, accent in (("add", self.add_key, True), ("import", self.import_keys, False),
                                 ("test_all", self.test_all, False)):
            hud_button(head, ("+ " if name == "add" else "") + cap(self.tr(name)), fn, accent=accent).pack(side="left", padx=(0, 8))
        self.build_local(f)
        pn = panel(f, self.tr("keys_title"))
        pn.grid(row=2, column=0, sticky="nsew")
        tk.Label(pn, text=self.tr("tip_free"), bg=PANEL, fg=DIM, font=(FAM, 9), anchor="w").pack(fill="x", padx=px(14))
        self.keys_sf = ScrollFrame(pn)
        self.keys_sf.pack(fill="both", expand=True, padx=4, pady=6)
        self.refresh_keys()

    # ---------- локальный режим: модель на видеокарте этого ПК ----------
    def build_local(self, f):
        c = self.cfg.data
        pl = panel(f, self.tr("local_title"))
        pl.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.local_lbl = tk.Label(pl, text=self.__dict__.get("local_text", "") or self.tr("local_idle"), bg=PANEL, fg=TXT,
                                  font=(FAM, 9), anchor="w", justify="left", wraplength=px(700))
        self.local_lbl.pack(fill="x", padx=px(14), pady=(0, 4))
        r1 = tk.Frame(pl, bg=PANEL)
        r1.pack(fill="x", padx=px(14), pady=2)
        self.v_local = tk.BooleanVar(value=bool(c.get("local_mode")))
        self.check(r1, self.tr("local_only"), self.v_local, command=self.toggle_local).pack(side="left")
        hud_button(r1, cap(self.tr("local_setup")), self.local_setup, accent=True).pack(side="right", padx=(8, 0))
        hud_button(r1, cap(self.tr("local_install")), lambda: self.local_bg(self.local_install_ollama)).pack(side="right")
        r2 = tk.Frame(pl, bg=PANEL)
        r2.pack(fill="x", padx=px(14), pady=2)
        self.v_lchat = tk.StringVar(value=c.get("local_chat_model") or "")
        self.v_lvis = tk.StringVar(value=c.get("local_vision_model") or "")
        self.label(r2, self.tr("local_chat")).pack(side="left")
        self.combo(r2, self.v_lchat, [n for n, r, *_ in L.CATALOG if r in ("chat", "both")], 22, readonly=False).pack(side="left", padx=(6, 14))
        self.label(r2, self.tr("local_vision")).pack(side="left")
        self.combo(r2, self.v_lvis, [n for n, r, *_ in L.CATALOG if r in ("vision", "both")], 22, readonly=False).pack(side="left", padx=6)
        r3 = tk.Frame(pl, bg=PANEL)
        r3.pack(fill="x", padx=px(14), pady=(2, 10))
        self.v_lstt = tk.BooleanVar(value=bool(c.get("local_stt")))
        self.check(r3, self.tr("local_stt"), self.v_lstt, command=self.toggle_local_stt).pack(side="left")
        hud_button(r3, cap(self.tr("local_stt_install")), lambda: self.local_bg(self.local_install_stt)).pack(side="left", padx=px(14))
        tk.Label(r3, text=self.tr("local_stt_hint"), bg=PANEL, fg=DIM, font=(FAM, 8)).pack(side="left")

    def local_msg(self, text):
        self.local_text = text
        self.events.put(("local", text))

    def local_alert(self, text, warn=False):
        """Окно с результатом (из фонового потока — через очередь событий)."""
        self.events.put(("local_alert", (text, warn)))

    def local_bg(self, fn):
        def run():
            try:
                fn()
            except Exception as e:
                msg = self.tr("local_err").format(err=str(e)[:300])
                self.local_msg(msg)
                self.local_alert(msg, warn=True)
        threading.Thread(target=run, daemon=True).start()

    def toggle_local(self):
        on = self.v_local.get()
        self.cfg.data["local_mode"] = on
        self.cfg.save()
        self.local_msg(self.tr("local_on") if on else self.tr("local_off"))
        self.events.put(("keys", ""))
        if on and not any(e.get("provider") == "ollama" for e in self.cfg.data["keys"]):
            self.local_setup()              # модель ещё не выбрана: сразу открываем настройку, иначе чат ответит ошибкой
        elif on:
            self.local_bg(self._warm_local)

    def toggle_local_stt(self):
        on = self.v_lstt.get()
        self.cfg.data["local_stt"] = on
        self.cfg.save()
        if on and not localstt.available():
            self.local_msg(self.tr("local_stt_missing"))

    def local_setup(self):
        self.apply_to_cfg()                 # взять модели, которые уже выбраны в панели
        self.local_bg(self.local_detect)

    def local_detect(self):
        """Шаг 1: найти видеокарту и запустить Ollama, затем показать окно выбора моделей."""
        tr = self.tr
        gpus = L.gpu_info()
        pick = max(gpus, key=lambda g: g[1]) if gpus else None
        self.local_msg(tr("local_gpu").format(gpu=pick[0], gb=round(pick[1] / 1024)) if pick else tr("local_nogpu"))
        if not L.is_up():
            if not L.find_ollama():
                self.local_msg(tr("local_noollama"))
                return
            self.local_msg(tr("local_starting"))
            L.start_server()
            if not L.wait_up():
                raise RuntimeError("Ollama не отвечает на 127.0.0.1:11434")
        self.events.put(("local_pick", (pick, L.installed())))

    def model_picker(self, payload):
        """Окно с несколькими моделями на выбор (для чата и для экрана) вместо ручного ввода названий."""
        pick, have = payload
        tr, lang, d0 = self.tr, self.cfg.data["ui_lang"], self.cfg.data
        vram = pick[1] if pick else 0
        d = tk.Toplevel(self)
        d.title(tr("pick_title"))
        d.configure(bg=PANEL)
        d.transient(self)
        head = tr("local_gpu").format(gpu=pick[0], gb=round(pick[1] / 1024)) if pick else tr("local_nogpu")
        tk.Label(d, text=head, bg=PANEL, fg=CY, font=(FAM, 11, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(d, text=tr("pick_hint"), bg=PANEL, fg=DIM, font=(FAM, 8)).pack(anchor="w", padx=18, pady=(0, 6))
        area = ScrollFrame(d)               # список длинный: показываем весь каталог, от лёгких до самых мощных
        area.pack(padx=px(14), pady=px(4), fill="both", expand=True)
        area.canvas.config(width=px(900), height=min(px(480), self.winfo_screenheight() - px(330)))
        cols = area.inner
        total = tk.Label(d, text="", bg=PANEL, fg=TXT, font=(FAM, 9))
        vars_ = {}

        def chosen(role):
            v, cv = vars_[role]
            return cv.get().strip() if v.get() == "__custom__" else v.get()

        def update(*_):
            need = 0.0
            for role in ("chat", "vision"):
                m = chosen(role)
                if m and not L.has_model(m, have) and L.size_of(m):
                    need += L.size_of(m)
            if chosen("chat") == chosen("vision"):
                need = need / 2 if need else 0
            total.config(text=tr("pick_dl").format(gb=round(need, 1)) if need else tr("pick_nodl"))

        for role, title in (("chat", tr("pick_chat")), ("vision", tr("pick_vision"))):
            box = tk.Frame(cols, bg=PANEL)
            box.pack(side="left", anchor="n", padx=px(14))
            tk.Label(box, text=title, bg=PANEL, fg=TXT, font=(FAM, 10, "bold")).pack(anchor="w", pady=(0, 4))
            opts = L.options(vram, role, have, limit=40, lang=lang)
            cur = d0.get("local_chat_model" if role == "chat" else "local_vision_model") or ""
            rec = next((o["name"] for o in opts if o["rec"]), opts[0]["name"] if opts else "")
            names = [o["name"] for o in opts]
            v = tk.StringVar(value=cur if cur in names else ("__custom__" if cur else ("" if role == "vision" and not rec else rec)))
            cv = tk.StringVar(value=cur if cur not in names else "")
            vars_[role] = (v, cv)
            for o in opts:
                text = ("★ " if o["rec"] else "") + o["name"] + (f"   ≈{o['gb']} GB" if o["gb"] else "") + ("   ✓" if o["have"] else "")
                self.radio(box, text, o["name"], v, update, bold=o["rec"]).pack(fill="x")
                n = (o["req"] + "\n" if o.get("req") else "") + L.note(o["name"], lang) + (f"  ({tr('pick_big')})" if not o["fits"] else "")
                tk.Label(box, text=n, bg=PANEL, fg=DIM, font=(FAM, 8), anchor="w", justify="left",
                         wraplength=px(400)).pack(fill="x", padx=(24, 0), pady=(0, 3))
            if role == "vision":
                self.radio(box, tr("pick_none"), "", v, update).pack(fill="x")
            rowc = tk.Frame(box, bg=PANEL)
            rowc.pack(fill="x", pady=(4, 0))
            self.radio(rowc, tr("pick_custom"), "__custom__", v, update).pack(side="left")
            ce = self.entry(rowc, cv, 22)
            ce.pack(side="left", padx=4)
            ce.bind("<KeyRelease>", lambda e, v=v: (v.set("__custom__"), update()))
        total.pack(anchor="w", padx=18, pady=(8, 0))
        update()

        def go():
            chat, vision = chosen("chat"), chosen("vision")
            if not chat:
                messagebox.showwarning(self.app_name, tr("pick_need_chat"), parent=d)
                return
            d.destroy()
            self.local_apply_choice(chat, vision)
        row = tk.Frame(d, bg=PANEL)
        row.pack(pady=14)
        hud_button(row, cap(tr("pick_go")), go, accent=True).pack(side="left", padx=4)
        hud_button(row, tr("cancel"), d.destroy).pack(side="left", padx=4)
        d.geometry("+%d+%d" % ((self.winfo_rootx() or 0) + 60, (self.winfo_rooty() or 0) + 40))
        try:
            d.grab_set()
        except tk.TclError:
            pass

    def local_apply_choice(self, chat, vision):
        d = self.cfg.data
        d["local_chat_model"], d["local_vision_model"] = chat, vision
        self.v_lchat.set(chat)
        self.v_lvis.set(vision)
        self.cfg.save()
        self.local_bg(self.local_setup_run)

    def local_setup_run(self):
        """Шаг 2: скачать выбранные модели, загрузить в видеопамять, включить локальный режим.
        Одновременно идёт только одна настройка: повторные нажатия не запускают параллельные загрузки."""
        if not self._local_lock.acquire(blocking=False):
            self.local_alert(self.tr("local_busy"), warn=True)
            return
        try:
            self._local_setup_body()
        finally:
            self._local_lock.release()

    def _local_setup_body(self):
        tr, d = self.tr, self.cfg.data
        chat, vision = d.get("local_chat_model"), d.get("local_vision_model") or ""
        if not chat:
            self.local_alert(tr("pick_need_chat"), warn=True)
            return
        if not L.is_up():
            if not L.find_ollama():
                self.local_msg(tr("local_noollama"))
                self.local_alert(tr("local_noollama"), warn=True)
                return
            L.start_server()
            if not L.wait_up():
                raise RuntimeError("Ollama не отвечает на 127.0.0.1:11434")
        have = L.installed()
        for m in dict.fromkeys(x for x in (chat, vision) if x):
            if not L.has_model(m, have):
                def prog(pct, _st, m=m, last=[None]):  # noqa: B006 (список намеренно свой для каждой модели)
                    if pct != last[0]:
                        last[0] = pct
                        self.local_msg(tr("local_pull").format(model=m, pct="…" if pct is None else pct))
                L.pull(m, prog)
        self.local_msg(tr("local_warm"))
        L.warm(chat)
        d["local_mode"] = True
        L.ensure_entry(d, chat, vision)
        self.cfg.save()
        self.events.put(("local_done", (chat, vision)))
        self.local_msg(tr("local_ready").format(chat=chat, vision=vision or "-"))
        self.local_alert(tr("local_ready").format(chat=chat, vision=vision or "-"))

    def local_install_ollama(self):
        self.local_msg(self.tr("local_installing").format(what="Ollama"))
        ok, msg = L.install_ollama()
        if ok:
            self.local_msg(self.tr("local_installed").format(what="Ollama") + "  " + self.tr("local_idle"))
        else:
            webbrowser.open("https://ollama.com/download")
            self.local_msg(self.tr("local_err").format(err=msg or "winget"))

    def local_install_stt(self):
        self.local_msg(self.tr("local_installing").format(what="faster-whisper"))
        ok, msg = L.pip_install("faster-whisper")
        self.local_msg(self.tr("local_installed").format(what="faster-whisper") if ok
                       else self.tr("local_err").format(err=msg))

    def _warm_local(self):
        """При включённом локальном режиме: запустить Ollama и загрузить модель в видеопамять заранее."""
        if not L.is_up():
            if not (L.find_ollama() and L.start_server() and L.wait_up()):
                return
        chat = self.cfg.data.get("local_chat_model")
        if chat:
            L.warm(chat)

    def core_color(self, e):
        if not e.get("enabled", True):
            return OFF
        if self.assistant.router.cool.get(e["key"], 0) > time.time():
            return AMB
        res = self.key_res.get(e["key"])
        if res and not res[0]:
            return RED
        return GRN

    def refresh_keys(self):
        inner = self.keys_sf.inner
        for w in inner.winfo_children():
            w.destroy()
        keys = self.cfg.data["keys"]
        if not keys:
            tk.Label(inner, text=self.tr("empty_keys"), bg=PANEL, fg=DIM, font=(FAM, 10)).pack(pady=30)
        for i, e in enumerate(keys):
            k = e["key"]
            masked = (k[:4] + "…" + k[-4:]) if len(k) > 10 else "•••"
            row = tk.Frame(inner, bg=PANEL2, highlightthickness=1, highlightbackground=LINE)
            row.pack(fill="x", padx=8, pady=4)
            tk.Label(row, text="●", fg=self.core_color(e), bg=PANEL2, font=(FAM, 16)).pack(side="left", padx=(12, 8))
            info = tk.Frame(row, bg=PANEL2)
            info.pack(side="left", fill="x", expand=True, pady=8)
            tk.Label(info, text=f"{P.PROVIDERS.get(e.get('provider'), {}).get('label', e.get('provider', '?'))}    {masked}", bg=PANEL2, fg=TXT,
                     font=(FAM, 11, "bold"), anchor="w").pack(fill="x")
            tk.Label(info, text=f"{e.get('model', '')}   ·   vision: {e.get('vision_model') or '—'}",
                     bg=PANEL2, fg=DIM, font=(FAM, 9), anchor="w").pack(fill="x")
            res = self.key_res.get(k)
            if res:
                tk.Label(info, text=res[1], bg=PANEL2, fg=GRN if res[0] else RED, font=(FAM, 9), anchor="w",
                         justify="left", wraplength=px(520)).pack(fill="x")
            bt = tk.Frame(row, bg=PANEL2)
            bt.pack(side="right", padx=8)
            for text, fn in ((self.tr("toggle"), self.toggle_key), (self.tr("test"), self.test_key),
                             (self.tr("edit"), self.edit_key), (self.tr("delete"), self.del_key)):
                hud_button(bt, text, lambda fn=fn, i=i: fn(i), padx=9, pady=5).pack(side="left", padx=px(2), pady=px(8))

    def add_key(self):
        d = KeyDialog(self)
        self.wait_window(d)
        if d.result:
            self.cfg.data["keys"].append(d.result)
            self.cfg.save()
            self.refresh_keys()

    def edit_key(self, i):
        d = KeyDialog(self, self.cfg.data["keys"][i])
        self.wait_window(d)
        if d.result:
            self.cfg.data["keys"][i] = d.result
            self.cfg.save()
            self.refresh_keys()

    def del_key(self, i):
        if not messagebox.askyesno(self.app_name, self.tr("key_del_ask"), parent=self):
            return
        del self.cfg.data["keys"][i]
        self.cfg.save()
        self.refresh_keys()

    def toggle_key(self, i):
        e = self.cfg.data["keys"][i]
        e["enabled"] = not e.get("enabled", True)
        self.cfg.save()
        self.refresh_keys()

    def import_keys(self):
        win = tk.Toplevel(self)
        win.title(self.tr("import"))
        win.configure(bg=PANEL, padx=16, pady=12)
        win.transient(self)
        tk.Label(win, text=self.tr("import_hint"), bg=PANEL, fg=CY2, font=(FAM, 9), wraplength=px(520),
                 justify="left").pack(anchor="w", pady=(0, 8))
        txt = tk.Text(win, width=64, height=12, bg=PANEL2, fg=TXT, insertbackground=CY, relief="flat",
                      highlightthickness=1, highlightbackground=LINE, font=(FAM, 10))
        txt.pack()
        try:                                   # если в буфере уже есть ключи — подставляем сразу
            clip = self.clipboard_get()
            if P.parse_keys_text(clip):
                txt.insert("1.0", clip)
        except tk.TclError:
            pass

        def paste_clip():
            try:
                txt.insert("end", self.clipboard_get())
            except tk.TclError:
                pass

        def go():
            found = P.parse_keys_text(txt.get("1.0", "end"))
            n, have = 0, {e["key"] for e in self.cfg.data["keys"]}
            for prov, key in found:
                if key in have:
                    continue
                self.cfg.data["keys"].append(P.new_entry(prov or "openai", key))
                have.add(key)
                n += 1
            txt.delete("1.0", "end")   # не оставляем ключи в окне
            self.cfg.save()
            self.refresh_keys()
            win.destroy()
            messagebox.showinfo(self.app_name, self.tr("imported").format(n=n) if n else self.tr("no_keys"), parent=self)
            if n:
                threading.Thread(target=self._heal, daemon=True).start()
        row = tk.Frame(win, bg=PANEL)
        row.pack(pady=(10, 0))
        hud_button(row, self.tr("paste_clip"), paste_clip).pack(side="left", padx=4)
        hud_button(row, self.tr("ok"), go, accent=True).pack(side="left", padx=4)

        def focus_win():
            try:
                win.lift()
                win.grab_set()
                txt.focus_set()
            except tk.TclError:
                pass
        win.after(150, focus_win)

    def _test(self, idxs):
        def work():
            changed = False
            for i in idxs:
                try:
                    e = self.cfg.data["keys"][i]
                except IndexError:
                    continue
                try:
                    ch, models = P.ensure_models(e)
                    changed = changed or ch
                    msg = self.tr("test_ok").format(n=len(models))
                    if ch:
                        msg += "  ·  " + self.tr("fixed").format(m=e.get("model", ""))
                    self.key_res[e["key"]] = (True, msg)
                    self.assistant.router.reset(e["key"])   # сбросить «паузу» после удачной проверки
                except Exception as ex:
                    self.key_res[e["key"]] = (False, str(ex).replace(e["key"], "***")[:200])
            if changed:
                self.cfg.save()
            self.events.put(("keys", ""))
        threading.Thread(target=work, daemon=True).start()

    def test_key(self, i):
        self._test([i])

    def test_all(self):
        self._test(list(range(len(self.cfg.data["keys"]))))

    def _heal(self):
        """При запуске: сверяем модели с тем, что реально есть у сервиса (устаревшие заменяем)."""
        changed = False
        local = self.cfg.data.get("local_mode")
        for e in list(self.cfg.data["keys"]):
            if not e.get("enabled", True) or (local and e.get("provider") != "ollama"):
                continue                    # в локальном режиме облачные сервисы не трогаем совсем
            try:
                if P.ensure_models(e)[0]:
                    changed = True
            except Exception:
                pass
        if changed:
            self.cfg.save()
            self.events.put(("keys", ""))

    # ---------- голос ----------
    def build_voice(self, f):
        pn = panel(f, self.tr("voice_title"))
        pn.pack(fill="both", expand=True)
        g = tk.Frame(pn, bg=PANEL)
        g.pack(anchor="nw", padx=px(14), pady=px(8))
        c = self.cfg.data["tts"]
        self.v_tts = tk.BooleanVar(value=c["enabled"])
        self.check(g, self.tr("tts_on"), self.v_tts).grid(row=0, column=0, columnspan=2, sticky="w", pady=4)
        self.label(g, self.tr("engine")).grid(row=1, column=0, sticky="nw", pady=6, padx=(0, 16))
        self.v_engine = tk.StringVar(value=c["engine"])
        ef = tk.Frame(g, bg=PANEL)
        ef.grid(row=1, column=1, sticky="w")
        for val, key in (("edge", "engine_edge"), ("espeak", "engine_espeak")):
            self.radio(ef, self.tr(key), val, self.v_engine).pack(anchor="w", pady=px(2))
        self.v_vru, self.v_ven = tk.StringVar(value=c["voice_ru"]), tk.StringVar(value=c["voice_en"])
        self.v_vit = tk.StringVar(value=c.get("voice_it", "it-IT-DiegoNeural"))
        self.label(g, self.tr("voice_ru")).grid(row=2, column=0, sticky="w", pady=6)
        self.combo(g, self.v_vru, VOICES_RU, 32, readonly=False).grid(row=2, column=1, sticky="w")
        self.label(g, self.tr("voice_en")).grid(row=3, column=0, sticky="w", pady=6)
        self.combo(g, self.v_ven, VOICES_EN, 32, readonly=False).grid(row=3, column=1, sticky="w")
        self.label(g, self.tr("voice_it")).grid(row=4, column=0, sticky="w", pady=6)
        self.combo(g, self.v_vit, VOICES_IT, 32, readonly=False).grid(row=4, column=1, sticky="w")
        self.v_rate, self.v_pitch, self.v_vol = (tk.IntVar(value=c["rate"]), tk.IntVar(value=c["pitch"]),
                                                 tk.IntVar(value=c["volume"]))
        for r, (name, var, lo, hi) in enumerate((("rate", self.v_rate, -50, 50), ("pitch", self.v_pitch, -50, 50),
                                                  ("volume", self.v_vol, 10, 100)), start=5):
            self.label(g, self.tr(name)).grid(row=r, column=0, sticky="w", pady=4)
            self.scale(g, var, lo, hi).grid(row=r, column=1, sticky="w")
        hud_button(g, cap(self.tr("test_voice")), self.test_voice, accent=True).grid(row=8, column=1, sticky="w", pady=14)
        self.tidy(g)

    def test_voice(self):
        self.apply_to_cfg()
        self.assistant.speaker.stop()
        self.assistant.speaker.say(self.tr("test_text"))

    # ---------- режим «Сделаю сам» ----------
    def build_auto(self, f):
        pn = panel(f, self.tr("auto_title"))
        pn.pack(fill="both", expand=True)
        g = tk.Frame(pn, bg=PANEL)
        g.pack(anchor="nw", padx=px(14), pady=px(8), fill="x")
        tk.Label(g, text=self.tr("auto_desc"), bg=PANEL, fg=TXT, font=(FAM, 10), justify="left",
                 wraplength=px(640), anchor="w").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.label(g, self.tr("auto_task")).grid(row=1, column=0, sticky="nw", pady=4, padx=(0, 16))
        self.auto_task = tk.Text(g, width=58, height=4, bg=PANEL2, fg=TXT, insertbackground=CY, relief="flat",
                                 highlightthickness=1, highlightbackground=LINE, highlightcolor=CY,
                                 font=(FAM, 10), wrap="word")
        self.auto_task.grid(row=1, column=1, sticky="w")
        self.label(g, self.tr("auto_time")).grid(row=2, column=0, sticky="w", pady=8)
        self.v_auto_secs = tk.IntVar(value=int(self.cfg.data.get("auto_default_seconds", 60)))
        self.scale(g, self.v_auto_secs, 10, 3600, length=360).grid(row=2, column=1, sticky="w")
        self.label(g, self.tr("auto_mode_label")).grid(row=5, column=0, sticky="w", pady=6)
        self.auto_mode_map = {self.tr("auto_mode_visual"): "visual", self.tr("auto_mode_console"): "console"}
        self.v_auto_mode = tk.StringVar(value=self.tr("auto_mode_visual"))
        self.combo(g, self.v_auto_mode, list(self.auto_mode_map), 52).grid(row=5, column=1, sticky="w")
        self.label(g, self.tr("auto_cursor")).grid(row=3, column=0, sticky="w", pady=6)
        self.cursor_map = {self.tr("cur_off"): "off", self.tr("cur_fast"): "fast",
                           self.tr("cur_normal"): "normal", self.tr("cur_slow"): "slow"}
        self.v_cursor = tk.StringVar(value={v: k for k, v in self.cursor_map.items()}[self.cfg.data.get("auto_cursor", "normal")])
        self.combo(g, self.v_cursor, list(self.cursor_map), 16).grid(row=3, column=1, sticky="w")
        row = tk.Frame(g, bg=PANEL)
        row.grid(row=6, column=1, sticky="w", pady=12)
        hud_button(row, cap(self.tr("auto_start")), self.start_auto_from_tab, accent=True).pack(side="left", padx=(0, 8))
        hud_button(row, cap(self.tr("auto_stop")), self.assistant.stop_auto).pack(side="left")
        self.tidy(g)

    def start_auto_from_tab(self):
        task = self.auto_task.get("1.0", "end").strip()
        if not self.cfg.data.get("allow_auto", True):
            messagebox.showinfo(self.app_name, self.tr("auto_off"), parent=self)
            return
        if not task:
            messagebox.showinfo(self.app_name, self.tr("auto_empty"), parent=self)
            return
        self.cfg.data["auto_default_seconds"] = self.v_auto_secs.get()
        self.cfg.data["auto_cursor"] = self.cursor_map.get(self.v_cursor.get(), "normal")
        if self.auto_mode_map.get(self.v_auto_mode.get()) == "console":
            self.v_build.set(task)
            self.show("tools")              # ход сборки виден на вкладке «Инструменты», а не в чате
            self.start_build(self.v_auto_secs.get())
            return
        self.show("chat")
        self.assistant.start_auto(task, self.v_auto_secs.get())

    # ---------- манера общения ----------
    def build_style(self, f):
        pn = panel(f, self.tr("style_title"))
        pn.pack(fill="both", expand=True)
        g = tk.Frame(pn, bg=PANEL)
        g.pack(anchor="nw", padx=px(14), pady=px(8))
        c, lang = self.cfg.data, self.cfg.data["ui_lang"]
        self.label(g, self.tr("persona")).grid(row=0, column=0, sticky="w", pady=6, padx=(0, 16))
        self.persona_ids = list(PERSONAS)
        self.v_persona = tk.StringVar(value=PERSONAS.get(c["persona"], PERSONAS["classic"]).get(lang) or PERSONAS.get(c["persona"], PERSONAS["classic"])["en"])
        self.combo(g, self.v_persona, [PERSONAS[k].get(lang) or PERSONAS[k]["en"] for k in self.persona_ids], 44).grid(row=0, column=1, sticky="w")
        self.label(g, self.tr("address")).grid(row=1, column=0, sticky="w", pady=6)
        self.v_addr = tk.StringVar(value=c["address"])
        self.entry(g, self.v_addr, 22).grid(row=1, column=1, sticky="w")
        self.label(g, self.tr("humor")).grid(row=2, column=0, sticky="w", pady=4)
        self.v_humor = tk.IntVar(value=c["style"]["humor"])
        self.scale(g, self.v_humor, 0, 100).grid(row=2, column=1, sticky="w")
        self.label(g, self.tr("verbosity")).grid(row=3, column=0, sticky="w", pady=6)
        self.verb_map = {self.tr("v_short"): "short", self.tr("v_normal"): "normal", self.tr("v_detailed"): "detailed"}
        self.v_verb = tk.StringVar(value={v: k for k, v in self.verb_map.items()}[c["style"]["verbosity"]])
        self.combo(g, self.v_verb, list(self.verb_map), 22).grid(row=3, column=1, sticky="w")
        self.label(g, self.tr("reply_lang")).grid(row=4, column=0, sticky="w", pady=6)
        self.rl_map = {self.tr("l_auto"): "auto", "Русский": "ru", "English": "en", "Italiano": "it"}
        self.v_rl = tk.StringVar(value={v: k for k, v in self.rl_map.items()}[c["reply_lang"]])
        self.combo(g, self.v_rl, list(self.rl_map), 22).grid(row=4, column=1, sticky="w")
        self.label(g, self.tr("custom")).grid(row=5, column=0, sticky="nw", pady=6)
        self.v_custom = tk.Text(g, width=54, height=6, bg=PANEL2, fg=TXT, insertbackground=CY, relief="flat",
                                highlightthickness=1, highlightbackground=LINE, highlightcolor=CY, font=(FAM, 10))
        self.v_custom.grid(row=5, column=1, sticky="w")
        self.v_custom.insert("1.0", c["custom_persona"])
        self.tidy(g)

    # ---------- система ----------
    def build_system(self, f):
        hb = panel(f, self.tr("integrity_title"))
        hb.pack(fill="x", pady=(0, 8))
        hud_button(hb, cap(self.tr("integrity_btn")), self.check_files_button, accent=True).pack(anchor="w", padx=px(14), pady=8)
        pp = panel(f, self.tr("privacy_title"))
        pp.pack(fill="x", pady=(0, 8))
        self.privacy_lbl = tk.Label(pp, text=self.privacy_text(), bg=PANEL, fg=TXT, font=(FAM, 9), anchor="w",
                                    justify="left", wraplength=px(640))
        self.privacy_lbl.pack(fill="x", padx=px(14), pady=8)
        self.build_layout_editor(f)
        pn = panel(f, self.tr("system_title"))
        pn.pack(fill="both", expand=True)
        g = tk.Frame(pn, bg=PANEL)
        g.pack(anchor="nw", padx=px(14), pady=px(8))
        c, r = self.cfg.data, 0
        self.label(g, self.tr("ui_lang")).grid(row=r, column=0, sticky="w", pady=6, padx=(0, 16))
        self.lang_map = {"Русский": "ru", "English": "en", "Italiano": "it"}
        self.v_ui = tk.StringVar(value={v: k for k, v in self.lang_map.items()}[c["ui_lang"]])
        self.combo(g, self.v_ui, list(self.lang_map), 12,
                   command=lambda e: self.after(50, lambda: self.set_lang(self.lang_map[self.v_ui.get()]))
                   ).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("theme")).grid(row=r, column=0, sticky="w", pady=6, padx=(0, 16))
        self.theme_map = {self.tr("theme_" + t): t for t in THEME_ORDER}
        self.v_theme = tk.StringVar(value=self.tr("theme_" + self.active_theme))
        self.combo(g, self.v_theme, list(self.theme_map), 22,
                   command=lambda e: self.after(50, lambda: self.set_theme(self.theme_map[self.v_theme.get()]))
                   ).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("orb")).grid(row=r, column=0, sticky="w", pady=6, padx=(0, 16))
        self.orb_map = {self.tr("orb_" + o): o for o in orbs.CHOICES}
        orb = c.get("ui_orb", "auto")
        self.v_orb = tk.StringVar(value=self.tr("orb_" + (orb if orb in orbs.CHOICES else "auto")))
        self.combo(g, self.v_orb, list(self.orb_map), 22,
                   command=lambda e: self.after(50, lambda: self.set_orb(self.orb_map[self.v_orb.get()]))
                   ).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("stt_lang")).grid(row=r, column=0, sticky="w", pady=6)
        self.v_stt = tk.StringVar(value=c["stt_language"])
        self.combo(g, self.v_stt, ["auto", "ru", "en", "it"], 8).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("wake")).grid(row=r, column=0, sticky="w", pady=6)
        self.v_wake = tk.StringVar(value=", ".join(c["wake_words"]))
        self.entry(g, self.v_wake, 36).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("mic_sens")).grid(row=r, column=0, sticky="w", pady=4)
        self.v_mic = tk.IntVar(value=c.get("mic_sensitivity", 6))
        self.scale(g, self.v_mic, 1, 10).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("mic_end")).grid(row=r, column=0, sticky="w", pady=4)
        self.v_end = tk.IntVar(value=int(round(c.get("mic_end_silence", 0.7) * 10)))
        self.scale(g, self.v_end, 3, 15).grid(row=r, column=1, sticky="w")
        r += 1
        self.v_allow_auto = tk.BooleanVar(value=c.get("allow_auto", True))
        self.check(g, self.tr("allow_auto"), self.v_allow_auto).grid(row=r, column=0, columnspan=2, sticky="w", pady=2)
        r += 1
        self.v_screen, self.v_cscreen = tk.BooleanVar(value=c["allow_screen"]), tk.BooleanVar(value=c["confirm_screen"])
        self.check(g, self.tr("allow_screen"), self.v_screen).grid(row=r, column=0, columnspan=2, sticky="w", pady=2)
        r += 1
        self.check(g, self.tr("confirm_screen"), self.v_cscreen).grid(row=r, column=0, columnspan=2, sticky="w", pady=2)
        r += 1
        self.label(g, self.tr("confirm_cmd")).grid(row=r, column=0, sticky="w", pady=6)
        self.cc_map = {self.tr("c_risky"): "risky", self.tr("c_always"): "always"}
        self.v_cc = tk.StringVar(value={v: k for k, v in self.cc_map.items()}[c["confirm_commands"]])
        self.combo(g, self.v_cc, list(self.cc_map), 28).grid(row=r, column=1, sticky="w")
        r += 1
        self.label(g, self.tr("strategy")).grid(row=r, column=0, sticky="w", pady=6)
        self.st_map = {self.tr("s_fast"): "fast", self.tr("s_balance"): "balance", self.tr("s_priority"): "priority"}
        self.v_strat = tk.StringVar(value={v: k for k, v in self.st_map.items()}[c["strategy"]])
        self.combo(g, self.v_strat, list(self.st_map), 28).grid(row=r, column=1, sticky="w")
        r += 1
        self.v_auto = tk.BooleanVar(value=AUTOSTART.exists() or AUTOSTART_OLD.exists())
        self.check(g, self.tr("autostart"), self.v_auto).grid(row=r, column=0, columnspan=2, sticky="w", pady=4)
        r += 1
        self.v_pet = tk.BooleanVar(value=c.get("pet_enabled", True))
        self.check(g, self.tr("pet_on"), self.v_pet, command=self.toggle_pet).grid(row=r, column=0, columnspan=2,
                                                                                  sticky="w", pady=(4, 0))
        r += 1
        tk.Label(g, text=self.tr("pet_hint"), bg=PANEL, fg=DIM, font=(FAM, 9), anchor="w", justify="left",
                 wraplength=px(640)).grid(row=r, column=0, columnspan=2, sticky="w", pady=(0, 4))
        r += 1
        hud_button(g, cap(self.tr("open_log")), self.open_log).grid(row=r, column=0, sticky="w", pady=12)
        self.tidy(g)

    # ---------- маскот Pear9 ----------
    def toggle_pet(self):
        """Выключатель действует сразу, кнопка «Сохранить» не нужна."""
        self.cfg.data["pet_enabled"] = self.v_pet.get()
        self.cfg.save()
        self.apply_pet()

    def apply_pet(self):
        want = self.cfg.data.get("pet_enabled", True) and sys.platform == "win32"
        if want and self.pet_win is None:
            try:
                self.pet_win = PetWindow(self, S)
                self.pet_win.suspend(self.assistant.auto_running)
            except Exception:                       # без маскота помощник всё равно должен работать
                traceback.print_exc()
                self.pet_win = None
        elif not want and self.pet_win is not None:
            self.pet_win.destroy()
            self.pet_win = None

    def open_log(self):
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOG_PATH.touch(exist_ok=True)
        os.startfile(str(LOG_PATH))

    # ---------- сохранение ----------
    def apply_to_cfg(self):
        c, lang = self.cfg.data, self.cfg.data["ui_lang"]
        c["tts"].update(enabled=self.v_tts.get(), engine=self.v_engine.get(), voice_ru=self.v_vru.get(),
                        voice_en=self.v_ven.get(), voice_it=self.v_vit.get(), rate=self.v_rate.get(), pitch=self.v_pitch.get(),
                        volume=self.v_vol.get())
        for pid in self.persona_ids:
            if (PERSONAS[pid].get(lang) or PERSONAS[pid]["en"]) == self.v_persona.get():
                c["persona"] = pid
        c["address"] = self.v_addr.get().strip() or "sir"
        c["style"]["humor"] = self.v_humor.get()
        c["style"]["verbosity"] = self.verb_map.get(self.v_verb.get(), "short")
        c["reply_lang"] = self.rl_map.get(self.v_rl.get(), "auto")
        c["custom_persona"] = self.v_custom.get("1.0", "end").strip()
        c["stt_language"] = self.v_stt.get()
        c["mic_sensitivity"] = self.v_mic.get()
        c["mic_end_silence"] = self.v_end.get() / 10
        c["wake_words"] = [w.strip().lower() for w in self.v_wake.get().split(",") if w.strip()]
        c["allow_auto"] = self.v_allow_auto.get()
        c["auto_cursor"] = self.cursor_map.get(self.v_cursor.get(), "normal")
        if ("v_local" in self.__dict__):
            c["local_mode"], c["local_stt"] = self.v_local.get(), self.v_lstt.get()
            c["local_chat_model"], c["local_vision_model"] = self.v_lchat.get().strip(), self.v_lvis.get().strip()
            if c["local_chat_model"] and any(e.get("provider") == "ollama" for e in c["keys"]):
                L.ensure_entry(c, c["local_chat_model"], c["local_vision_model"])
        c["pet_enabled"] = self.v_pet.get()
        c["allow_screen"] = self.v_screen.get()
        c["confirm_screen"] = self.v_cscreen.get()
        c["confirm_commands"] = self.cc_map.get(self.v_cc.get(), "risky")
        c["strategy"] = self.st_map.get(self.v_strat.get(), "balance")

    def set_autostart(self, on):
        if on:
            AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
            pyw = Path(sys.executable).with_name("pythonw.exe")
            if AUTOSTART_OLD.exists():
                AUTOSTART_OLD.unlink()
            ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:JL);$s.TargetPath=$env:JT;"
                  "$s.Arguments='-m jarvis';$s.WorkingDirectory=$env:JW;$s.IconLocation=$env:JI;$s.Save()")
            env = dict(os.environ, JL=str(AUTOSTART), JT=str(pyw), JW=str(ROOT_DIR),
                       JI=str(ROOT_DIR / "assets" / "jarvis.ico"))
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, creationflags=NO_WINDOW)
        else:
            for lnk in (AUTOSTART, AUTOSTART_OLD):
                if lnk.exists():
                    lnk.unlink()

    def save(self):
        old_lang = self.cfg.data["ui_lang"]
        self.apply_to_cfg()
        self.cfg.data["ui_lang"] = self.lang_map.get(self.v_ui.get(), old_lang)
        try:
            self.set_autostart(self.v_auto.get())
        except OSError as e:                # нет PowerShell или доступа: остальные настройки всё равно сохраняем
            messagebox.showwarning(self.app_name, str(e), parent=self)
        self.cfg.save()
        if old_lang != self.cfg.data["ui_lang"]:
            self.build()
        self.saved_lbl.config(text="✓ " + self.tr("saved"))
        self.after(2500, lambda lb=self.saved_lbl: lb.winfo_exists() and lb.config(text=""))

    # ---------- состояние, анимация, события ----------
    def set_state(self, key):
        self.mode = key
        color = STATE_FX.get(key, STATE_FX["ready"])[0]
        text = self.tr(key).upper() if HUD else self.tr(key)
        self.state_lbl.config(text=text, fg=color)
        self.shown_state = key
        self.status.config(text="●  " + text, fg=color)

    def animate(self):
        try:
            st = self.mode
            if st in ("ready", "waiting_wake") and self.assistant.speaker.is_busy():
                st = "speaking"
            if self.state() != "iconic":    # в свёрнутом окне не тратим процессор на анимацию
                self.reactor.tick(st)
            if st != self.__dict__.get("shown_state"):
                self.shown_state = st
                self.state_lbl.config(text=self.tr(st).upper() if HUD else self.tr(st),
                                      fg=STATE_FX.get(st, STATE_FX["ready"])[0])
            self.loops["anim"] = self.after(33, self.animate)
        except tk.TclError:
            pass

    def update_clock(self):
        try:
            self.top.itemconfigure(self.clock_id, text=time.strftime("%H:%M:%S"))
            self.top.itemconfigure(self.date_id, text=self.date_text())
            self.loops["clock"] = self.after(1000, self.update_clock)
        except tk.TclError:
            pass

    def date_text(self):
        """Дата с днём недели на языке интерфейса (системный язык тут ни при чём)."""
        t = time.localtime()
        return time.strftime("%d.%m.%Y", t) + "   " + self.tr("weekdays").split()[t.tm_wday].upper()

    def set_bar(self, key, frac):
        bar, pic, num = self.bars[key]
        color = GRN if frac < 0.6 else AMB if frac < 0.85 else RED
        w, h = max(px(30), bar.winfo_width()), px(8)
        q = round(frac * 100)
        bar.itemconfigure(pic, image=photo(("meter", w, q, color), lambda: skin.meter(w, h, q / 100, PAL, PANEL, color)))
        num.config(text=f"{q} %")

    def update_stats(self):
        try:
            self.set_bar("cpu", sysinfo.cpu())
            self.set_bar("ram", sysinfo.ram())
            self.refresh_cores()
            if self.__dict__.get("tool_timers"):
                self.timers_lbl.config(text=self.timers_text())      # обратный отсчёт таймеров
            self.loops["stats"] = self.after(2000, self.update_stats)
        except tk.TclError:
            pass

    def refresh_cores(self):
        keys = self.cfg.data["keys"]
        sig = tuple((P.PROVIDERS.get(e.get("provider"), {}).get("label", "?"), self.core_color(e)) for e in keys)
        if sig == self.cores_sig:
            return
        self.cores_sig = sig
        sf = self.cores_box
        for w in sf.winfo_children():
            w.destroy()
        names = {GRN: "core_ok", AMB: "core_cool", OFF: "core_off", RED: "core_err"}
        if not sig:
            tk.Label(sf, text=self.tr("no_cores"), bg=PANEL, fg=DIM, font=(FAM, 9)).pack(anchor="w", pady=px(4))
        for label, color in sig[:15]:
            r = tk.Frame(sf, bg=PANEL)
            r.pack(fill="x")
            tk.Label(r, text="●", fg=color, bg=PANEL, font=(FAM, 9)).pack(side="left")
            tk.Label(r, text=" " + label, fg=TXT, bg=PANEL, font=(FAM, 9), anchor="w").pack(side="left")
            tk.Label(r, text=self.tr(names[color]), fg=DIM, bg=PANEL, font=(FAM, 8)).pack(side="right")

    def poll(self):
        """Разбирает события из рабочих потоков. Ошибка в одном событии не останавливает остальные."""
        try:
            for _ in range(200):
                try:
                    kind, payload = self.events.get_nowait()
                except queue.Empty:
                    break
                try:
                    self.handle_event(kind, payload)
                except Exception:
                    self._cb_error(*sys.exc_info())
        finally:
            try:
                self.after(60, self.poll)
            except tk.TclError:
                pass                        # окно уже закрыто

    def popup(self, text, warn=False):
        """Окно с сообщением, которое не замораживает разбор событий, пока его не закрыли."""
        show = messagebox.showwarning if warn else messagebox.showinfo
        self.after(1, lambda: show(self.app_name, text, parent=self))

    def handle_event(self, kind, payload):
        if kind == "status":
            self.set_state(payload)
        elif kind == "call":
            self.after(1, payload)
        elif kind == "auto_start":
            if self.pet_win:
                self.pet_win.suspend(True)
            self.iconify()
        elif kind == "auto_end":
            if self.pet_win:
                self.pet_win.suspend(False)
            self.deiconify()
            self.lift()
        elif kind == "mic_off":
            self.always.set(False)
            self.cfg.data["always_listen"] = False
            self.cfg.save()
        elif kind == "keys":
            self.cores_sig = None
            self.refresh_keys()
        elif kind == "local":
            self.local_lbl.config(text=payload)
        elif kind == "build_log":
            self.build_status = str(payload)[:300]
            self.build_lbl.config(text=self.build_status)
        elif kind == "build_done":
            self.build_busy = False
            res = payload
            if res.get("ok"):
                msg = self.tr("build_ok").format(path=res["path"], summary=res.get("summary", ""))
            else:
                msg = self.tr("build_fail").format(err=res.get("error", ""), path=res.get("path") or "—")
            self.build_status = msg
            self.build_lbl.config(text=msg)
            self.popup(msg)
        elif kind == "timer":
            try:
                import winsound
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass
            self.popup(self.tr("timer_done").format(text=payload))
            self.timers_lbl.config(text=self.timers_text())
        elif kind == "rates":
            self.rates = payload
            self.rates_lbl.config(text=self.rates_text())
        elif kind == "local_alert":
            self.popup(*payload)
        elif kind == "local_pick":
            self.model_picker(payload)
        elif kind == "local_done":
            self.v_local.set(True)
            self.v_lchat.set(payload[0])
            self.v_lvis.set(payload[1])
            self.cores_sig = None
            self.refresh_keys()
        else:
            self.add_log(kind, payload)

    def on_close(self):
        self.assistant.shutdown()
        self.destroy()


def main():
    App().mainloop()
