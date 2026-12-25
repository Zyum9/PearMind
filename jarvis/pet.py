"""Маскот Pear9: поведение и рисунок маленькой груши. Без tkinter и Windows, поэтому проверяется тестами.

Координаты (x, y) — это «ноги» груши (середина нижнего края её окна) в пикселях экрана.
Курсор здесь только читается: модуль ничего им не двигает и не нажимает.
"""
import math
import random

from PIL import Image, ImageDraw

from . import themes as TH
from .orbs import LEAF, PEAR
from .skin import mix

W, H = 72, 92                  # размер окна при масштабе экрана 100 %
KEY = "#ff00fe"                # цвет, который Windows делает прозрачным и пропускающим клики

CLIMB_EVERY = (60.0, 150.0)    # как часто груша лезет на курсор, с
RIDE_FOR = (5.0, 9.0)          # сколько на нём сидит, с
IDLE_FOR = (4.0, 14.0)         # паузы между прогулками, с
REACTIONS = ("jump", "squish", "wiggle")
DURATION = {"jump": 0.7, "squish": 0.6, "wiggle": 0.9, "dance": 2.2, "dizzy": 1.6, "land": 0.25}

# биты расширенного стиля окна Windows
WS_EX_TRANSPARENT = 0x00000020     # клики проходят насквозь
WS_EX_TOOLWINDOW = 0x00000080      # нет в панели задач и Alt+Tab
WS_EX_NOACTIVATE = 0x08000000      # щелчок по груше не забирает фокус у вашей программы


def ex_style(old, click_through):
    """Расширенный стиль окна груши; чужие биты (WS_EX_LAYERED, TOPMOST) сохраняются."""
    new = old | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
    return new | WS_EX_TRANSPARENT if click_through else new & ~WS_EX_TRANSPARENT


class Pet:
    def __init__(self, area, scale=1.0, rng=None):
        self.rng = rng or random.Random()
        self.scale = scale
        self.w, self.h = round(W * scale), round(H * scale)
        self.area = area                                  # (left, top, right, bottom) без панели задач
        self.x = float(area[2] - 2 * self.w)
        self.y = float(area[3])
        self.state, self.t, self.facing = "idle", 0.0, -1
        self.vy = 0.0
        self.target = self.x
        self.wait = self.rng.uniform(*IDLE_FOR)
        self.climb_in = self.rng.uniform(*CLIMB_EVERY)
        self.ride_left = 0.0
        self.start = (self.x, self.y)
        self.hover = False
        self.look = (0, 0)
        self._grab = (0.0, 0.0)
        self._cursor = None
        self._turns, self._dir = [], 0
        self._clicks = 0

    # ---------- то, что спрашивает окно ----------
    @property
    def click_through(self):
        """Пока груша лезет на курсор или сидит на нём, все клики проходят сквозь неё."""
        return self.state in ("climb", "ride")

    def top_left(self):
        return round(self.x - self.w / 2), round(self.y - self.h)

    def _set(self, state):
        self.state, self.t = state, 0.0

    def _clamp(self):
        left, top, right, bottom = self.area
        self.x = max(left + self.w / 2, min(right - self.w / 2, self.x))
        self.y = max(top + self.h, min(bottom, self.y))

    def _seat(self, cursor):
        """Место «на курсоре»: целиком выше острия стрелки, чтобы не закрывать точку клика."""
        return cursor[0] + 8 * self.scale, cursor[1] - 3 * self.scale

    def _can_sit(self, cursor):
        left, top, right, bottom = self.area
        x, y = self._seat(cursor)
        return left + self.w / 2 <= x <= right - self.w / 2 and top + self.h <= y <= bottom

    # ---------- действия мышью ----------
    def click(self):
        if self.state == "sleep":
            self._set("jump")
        elif self.state not in ("drag", "fall", "climb", "ride"):
            self._set(REACTIONS[self._clicks % len(REACTIONS)])
            self._clicks += 1

    def double_click(self):
        if self.state not in ("drag", "fall", "climb", "ride"):
            self._set("dance")

    def right_click(self):
        """Уложить спать или разбудить: спящая груша не гуляет и на курсор не лезет."""
        if self.state == "sleep":
            self._set("idle")
            self.wait = self.rng.uniform(*IDLE_FOR)
        elif self.state not in ("drag", "fall", "climb", "ride"):
            self._set("sleep")

    def grab(self, px, py):
        self._grab = (self.x - px, self.y - py)
        self._set("drag")

    def drag(self, px, py):
        if self.state == "drag":
            self.x, self.y = px + self._grab[0], py + self._grab[1]
            self._clamp()

    def release(self):
        if self.state == "drag":
            self._fall()

    def _fall(self):
        self.vy = 0.0
        self._set("fall")

    # ---------- один кадр ----------
    def _shaken(self, dt, cursor):
        """Курсор резко дёргают туда-сюда: 4 разворота за секунду."""
        if self._cursor is None or dt <= 0:
            return False
        dx = cursor[0] - self._cursor[0]
        self._turns = [a + dt for a in self._turns if a + dt < 1.0]
        if abs(dx) > 25 * self.scale:
            d = 1 if dx > 0 else -1
            if self._dir and d != self._dir:
                self._turns.append(0.0)
            self._dir = d
        return len(self._turns) >= 4

    def step(self, dt, cursor, pressed=False):
        """dt — секунды с прошлого кадра, cursor — (x, y), pressed — нажата ли кнопка мыши где угодно."""
        dt = max(0.0, min(0.1, dt))
        self.t += dt
        left, top, right, floor = self.area
        shaken = self._shaken(dt, cursor)
        self._cursor = cursor
        ox, oy = self.top_left()
        self.hover = ox <= cursor[0] < ox + self.w and oy <= cursor[1] < oy + self.h
        cx, cy = cursor[0] - self.x, cursor[1] - (self.y - self.h / 2)
        near = math.hypot(cx, cy) < 260 * self.scale
        self.look = ((cx > 20) - (cx < -20), (cy > 20) - (cy < -20)) if near else (0, 0)

        s = self.state
        if s in ("idle", "walk"):
            self.climb_in -= dt
            if self.climb_in <= 0 and not pressed and self._can_sit(cursor):
                self.climb_in = self.rng.uniform(*CLIMB_EVERY)
                self.start = (self.x, self.y)
                self._set("climb")
            elif s == "idle":
                self.wait -= dt
                if self.wait <= 0 and not self.hover:
                    self.target = self.rng.uniform(left + self.w / 2, right - self.w / 2)
                    self.facing = 1 if self.target > self.x else -1
                    self._set("walk")
            elif not self.hover:                          # под курсором стоит: по ней легко попасть
                step = 55 * self.scale * dt
                if abs(self.target - self.x) <= step:
                    self.x = self.target
                    self.wait = self.rng.uniform(*IDLE_FOR)
                    self._set("idle")
                else:
                    self.x += step * self.facing
        elif s == "climb":
            if pressed or not self._can_sit(cursor):
                self._fall()
            else:
                k = min(1.0, self.t / 1.2)
                e = k * k * (3 - 2 * k)
                tx, ty = self._seat(cursor)
                self.x = self.start[0] + (tx - self.start[0]) * e
                self.y = self.start[1] + (ty - self.start[1]) * e - math.sin(math.pi * k) * 90 * self.scale
                self.facing = 1 if tx > self.start[0] else -1
                if k >= 1.0:
                    self.ride_left = self.rng.uniform(*RIDE_FOR)
                    self._turns, self._dir = [], 0
                    self._set("ride")
        elif s == "ride":
            self.ride_left -= dt
            if pressed or shaken or self.ride_left <= 0 or not self._can_sit(cursor):
                self._fall()
                if shaken:
                    self.vy = -250 * self.scale           # подлетает, когда её стряхивают
            else:
                self.x, self.y = self._seat(cursor)
        elif s == "fall":
            self.vy += 1800 * self.scale * dt
            self.y += self.vy * dt
            if self.y >= floor:
                self.y = float(floor)
                hard = self.vy > 1100 * self.scale
                self.wait = self.rng.uniform(*IDLE_FOR)
                self._set("dizzy" if hard else "land")
        elif s in DURATION and self.t >= DURATION[s]:
            self.wait = self.rng.uniform(*IDLE_FOR)
            self._set("idle")
        if self.state not in ("climb", "drag"):
            self.x = max(left + self.w / 2, min(right - self.w / 2, self.x))
            self.y = min(float(floor), self.y)

    # ---------- вид ----------
    def pose(self):
        """Всё, от чего зависит картинка, с крупным шагом: одинаковые кадры берутся из кэша."""
        s, t = self.state, self.t
        sq = lift = tilt = leg = 0
        face = "normal"
        if s == "walk" and not self.hover:
            leg = 1 + int(t * 8) % 4
            tilt = (0, 5, 0, -5)[leg - 1]
        elif s == "idle":
            sq = 1 if t % 3.0 > 2.4 else 0
            face = "happy" if self.hover else ("blink" if t % 4.0 > 3.85 else "normal")
        elif s == "jump":
            lift = round(14 * math.sin(math.pi * min(1.0, t / DURATION["jump"])))
            face = "happy"
        elif s == "squish":
            sq = round(5 * math.sin(math.pi * min(1.0, t / DURATION["squish"])))
            face = "oh"
        elif s == "wiggle":
            tilt = 5 * round(3 * math.sin(t * 16))
            face = "happy"
        elif s == "dance":
            tilt = 5 * round(3 * math.sin(t * 9))
            lift = round(7 * abs(math.sin(t * 9)))
            leg, face = 1 + int(t * 10) % 4, "happy"
        elif s == "dizzy":
            tilt, face = 5 * round(2 * math.sin(t * 10)), "dizzy"
        elif s == "land":
            sq = 4
        elif s in ("drag", "fall"):
            sq, face, leg = -3, "oh", 1 + int(t * 6) % 2 * 2
        elif s == "climb":
            sq, face = -2, "happy"
        elif s == "ride":
            tilt, face = 5 * round(math.sin(t * 3)), "happy"
        elif s == "sleep":
            sq, face = 2 + int(t) % 2, "sleep"
        look = (0, 0) if face in ("sleep", "dizzy") else self.look
        return face, sq, lift, tilt, leg, look


def draw(pose, scale=1.0, k=3):
    """Кадр RGBA с чёткими краями: пиксель либо непрозрачный, либо пустой.

    Полупрозрачные края на цветовом ключе Windows дали бы розовую кайму.
    """
    face, sq, lift, tilt, leg, look = pose
    pal = TH.palette("green")
    body, leaf = pal["CY"], pal["GRN"]
    ink, stem = "#17240f", "#6b4520"
    size = (round(W * scale), round(H * scale))
    im = Image.new("RGBA", (size[0] * k, size[1] * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = scale * k
    cx, feet = W / 2, H - 4                       # в условных пикселях окна
    R = 29.0
    sx, sy = 1 + sq * 0.025, 1 - sq * 0.03
    rot = math.radians(tilt)
    hy = feet - 5 - 0.95 * R * sy - lift          # центр груши

    def tr(pts, grow=1.0, ox=0.0, oy=0.0):
        out = []
        for a, b in pts:
            a, b = (a * grow + ox) * R * sx, (b * grow + oy) * R * sy
            out.append(((cx + a * math.cos(rot) - b * math.sin(rot)) * u,
                        (hy + a * math.sin(rot) + b * math.cos(rot)) * u))
        return out

    def oval(x, y, rx, ry, col):
        d.ellipse(((x - rx) * u, (y - ry) * u, (x + rx) * u, (y + ry) * u), fill=col)

    def line(pts, col, w):
        d.line([(x * u, y * u) for x, y in pts], fill=col, width=max(1, round(w * u)), joint="curve")

    for side in (-1, 1):                          # ножки
        step = {1: -1, 3: 1}.get(leg, 0) * side
        oval(cx + side * 9 + step * 3, feet - 3 - max(0, step) * 3 - lift, 6, 4, ink)
    d.line(tr([(0.0, -0.75), (0.03, -0.92), (0.10, -1.03)]), fill=stem, width=max(1, round(4 * u)))
    d.polygon(tr(LEAF), fill=leaf, outline=ink)
    d.polygon(tr(PEAR, 1.07), fill=ink)           # тёмный контур: видна на любых обоях
    d.polygon(tr(PEAR), fill=mix("#000000", body, .72))
    d.polygon(tr(PEAR, .90, -.03, -.01), fill=body)
    d.polygon(tr(PEAR, .24, -.24, .06), fill=mix("#ffffff", body, .45))

    ey = 0.30
    for side in (-1, 1):                          # глаза
        ex, yy = (v / u for v in tr([(side * 0.23, ey)])[0])
        if face in ("blink", "sleep"):
            line([(ex - 3.5, yy), (ex, yy + 1.5), (ex + 3.5, yy)], ink, 1.8)
        elif face == "happy":
            line([(ex - 3.5, yy + 1), (ex, yy - 2.5), (ex + 3.5, yy + 1)], ink, 2)
        elif face == "dizzy":
            line([(ex - 3, yy - 3), (ex + 3, yy + 3)], ink, 1.8)
            line([(ex - 3, yy + 3), (ex + 3, yy - 3)], ink, 1.8)
        else:
            oval(ex, yy, 4.2, 4.8, "#ffffff")
            oval(ex + look[0] * 1.6, yy + look[1] * 1.6, 2.6, 3.0, ink)
        bx, by = (v / u for v in tr([(side * 0.40, ey + 0.20)])[0])
        oval(bx, by, 3, 2, mix("#ff6f7d", body, .65))
    mx, my = (v / u for v in tr([(0.0, ey + 0.22)])[0])
    if face == "oh":
        oval(mx, my + 1, 3, 3.5, ink)
    elif face in ("sleep", "dizzy"):
        line([(mx - 2.5, my + 1), (mx + 2.5, my + 1)], ink, 1.6)
    else:
        line([(mx - 4, my), (mx - 1.5, my + 2.5), (mx + 1.5, my + 2.5), (mx + 4, my)], ink, 1.8)
    if face == "sleep":                           # «z z» над головой
        for x, y, r in ((cx + 17, 18, 4), (cx + 26, 8, 3)):
            line([(x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)], ink, 3.6)
            line([(x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)], "#ffffff", 1.6)

    im = im.resize(size, Image.LANCZOS)
    im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    return im


def on_key(im):
    """RGB на цветовом ключе: всё пустое станет прозрачным окном."""
    out = Image.new("RGB", im.size, KEY)
    out.paste(im, (0, 0), im.getchannel("A"))
    return out
