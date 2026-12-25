"""Окно маскота Pear9: без рамки, прозрачное, поверх окон, не забирает фокус. Поведение — в pet.py.

Курсор только читается (winfo_pointerxy), здесь нет ни одного вызова, который двигает его или нажимает.
"""
import ctypes
import sys
import time
import tkinter as tk

from PIL import ImageTk

from . import pet as PT

GWL_EXSTYLE = -20
SPI_GETWORKAREA = 0x0030
BUSY_STATES = (2, 3, 4)            # полноэкранная программа, игра Direct3D, режим презентации


def _user32():
    return ctypes.windll.user32 if sys.platform == "win32" else None


def work_area(win):
    """Основной экран без панели задач."""
    u = _user32()
    if u:
        from ctypes import wintypes
        r = wintypes.RECT()
        if u.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(r), 0):
            return r.left, r.top, r.right, r.bottom
    return 0, 0, win.winfo_screenwidth(), win.winfo_screenheight()


def mouse_pressed():
    u = _user32()
    return bool(u and (u.GetAsyncKeyState(0x01) & 0x8000 or u.GetAsyncKeyState(0x02) & 0x8000))


def fullscreen_busy():
    """True, когда на весь экран идёт игра, видео или презентация: тогда груша прячется."""
    if sys.platform != "win32":
        return False
    state = ctypes.c_int(0)
    try:
        ok = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0
    except (AttributeError, OSError):
        return False
    return ok and state.value in BUSY_STATES


class PetWindow(tk.Toplevel):
    def __init__(self, app, scale=1.0):
        super().__init__(app)
        self.withdraw()
        self.app = app
        self.overrideredirect(True)
        self.configure(bg=PT.KEY, highlightthickness=0, bd=0)
        self.pet = PT.Pet(work_area(self), scale)
        self.canvas = tk.Canvas(self, width=self.pet.w, height=self.pet.h, bg=PT.KEY, highlightthickness=0,
                                bd=0, cursor="hand2", takefocus=0)
        self.canvas.pack()
        self.pic = self.canvas.create_image(0, 0, anchor="nw")
        self.frames = {}
        self.suspended = False          # режим «Сделаю сам»
        self.busy = False               # полноэкранная программа
        self._shown = False
        self._pos = self._pose = self._through = None
        self._press = None
        self._last = self._checked = time.monotonic()
        self.update_idletasks()
        try:
            self.attributes("-transparentcolor", PT.KEY)
        except tk.TclError:
            pass                        # не Windows: прозрачности по цвету нет
        self.attributes("-topmost", True)
        self.canvas.bind("<ButtonPress-1>", self._down)
        self.canvas.bind("<B1-Motion>", self._move)
        self.canvas.bind("<ButtonRelease-1>", self._up)
        self.canvas.bind("<Double-Button-1>", self._double)
        self.canvas.bind("<Button-3>", lambda _e: (self.pet.right_click(), "break")[1])
        self._job = self.after(10, self.tick)

    # ---------- мышь ----------
    def _down(self, e):
        self._press = [e.x_root, e.y_root, False, False]     # x, y, тащат, двойной щелчок

    def _double(self, e):
        self._down(e)
        self._press[3] = True
        self.pet.double_click()

    def _move(self, e):
        p = self._press
        if not p:
            return
        if not p[2] and abs(e.x_root - p[0]) + abs(e.y_root - p[1]) > 5:
            p[2] = True
            self.pet.grab(p[0], p[1])
        if p[2]:
            self.pet.drag(e.x_root, e.y_root)

    def _up(self, _e):
        p, self._press = self._press, None
        if not p:
            return
        if p[2]:
            self.pet.release()
        elif not p[3]:
            self.pet.click()

    # ---------- окно ----------
    def _hwnd(self):
        u = _user32()
        return u.GetAncestor(self.winfo_id(), 2) if u else None      # GA_ROOT

    def _apply_style(self):
        u = _user32()
        if not u:
            return
        hwnd = self._hwnd()
        u.SetWindowLongW(hwnd, GWL_EXSTYLE, PT.ex_style(u.GetWindowLongW(hwnd, GWL_EXSTYLE), self.pet.click_through))
        self._through = self.pet.click_through

    def _show(self, on):
        if on == self._shown:
            return
        self._shown = on
        if not on:
            self._press = None
            self.pet.release()
            self.withdraw()
            return
        u = _user32()
        before = u.GetForegroundWindow() if u else None
        self._apply_style()             # стиль до показа, чтобы окно не успело забрать фокус
        self.deiconify()
        self.attributes("-topmost", True)
        self.update_idletasks()
        self._apply_style()
        if before and u.GetForegroundWindow() == self._hwnd():
            u.SetForegroundWindow(before)

    def suspend(self, on):
        """Спрятать на время «Сделаю сам»: груша не должна попасть на снимок и под щелчок модели."""
        self.suspended = on
        if on:
            self._show(False)

    def tick(self):
        now = time.monotonic()
        dt, self._last = now - self._last, now
        if now - self._checked > 1.0 or self._pos is None:
            self._checked = now
            self.busy = fullscreen_busy()
            self.pet.area = work_area(self)          # могли сменить разрешение или панель задач
        self._show(not (self.suspended or self.busy))
        if self._shown:
            self.pet.step(dt, self.winfo_pointerxy(), mouse_pressed())
            if self.pet.click_through != self._through:
                self._apply_style()
            pose = self.pet.pose()
            if pose != self._pose:
                if pose not in self.frames:
                    if len(self.frames) > 300:
                        self.frames.clear()
                    self.frames[pose] = ImageTk.PhotoImage(PT.on_key(PT.draw(pose, self.pet.scale)), master=self)
                self.canvas.itemconfigure(self.pic, image=self.frames[pose])
                self._pose = pose
            pos = self.pet.top_left()
            if pos != self._pos:
                self.geometry("%dx%d+%d+%d" % (self.pet.w, self.pet.h, pos[0], pos[1]))
                self._pos = pos
        self._job = self.after(33 if self._shown else 500, self.tick)

    def destroy(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        super().destroy()
