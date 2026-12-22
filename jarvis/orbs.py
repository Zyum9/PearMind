"""Анимированные «кружки» помощника. Кадры рисует Pillow со сглаживанием и свечением, tkinter не нужен.

Координаты внутри рисунков условные: поле 250×250 с центром (125, 125), масштаб подставляется сам.
"""
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from . import sphere as SPH
from .skin import mix, vgrad

KINDS = ("arc", "pear", "ring", "sphere", "globe", "aurora", "scope", "rosette", "eclipse", "sun", "cake")
CHOICES = ("auto",) + KINDS[:-1]          # торт появляется только в день рождения
C = 125.0


def _spline(pts, n=6):
    """Гладкий замкнутый контур по опорным точкам (Катмулл — Ром)."""
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = (pts[(i + k - 1) % m] for k in range(4))
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                   + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    return out


PEAR = _spline([(0.0, -0.80), (0.20, -0.72), (0.27, -0.48), (0.36, -0.18), (0.60, 0.10), (0.67, 0.46), (0.46, 0.84),
                (0.0, 0.95), (-0.46, 0.84), (-0.67, 0.46), (-0.60, 0.10), (-0.36, -0.18), (-0.27, -0.48), (-0.20, -0.72)])
LEAF = _spline([(0.04, -0.92), (0.26, -1.16), (0.60, -1.14), (0.36, -0.90)])


class Orb:
    def __init__(self, kind, size, p):
        self.kind = kind if kind in KINDS else "arc"
        self.p, self.size, self.N = p, int(size), int(size) * 2
        self.u = self.N / 250.0
        self.angle = self.phase = self.level = self.t = 0.0
        self.state, self.color, self.amp, self.speed = "ready", p["CY"], 2.0, 0.6
        self.light = sum(int(p["PANEL"][i:i + 2], 16) for i in (1, 3, 5)) > 384
        self.rnd = random.Random(5)
        self.bg = Image.new("RGB", (self.N, self.N), p["PANEL"])
        self.d = ImageDraw.Draw(self.bg)
        getattr(self, "_init_" + self.kind, lambda: None)()
        self._disc_mask = None

    # ------------------------------------------------ примитивы в условных координатах
    def _b(self, cx, cy, rx, ry=None):
        u, ry = self.u, rx if ry is None else ry
        return ((cx - rx) * u, (cy - ry) * u, (cx + rx) * u, (cy + ry) * u)

    def _w(self, w):
        return max(1, round(w * self.u))

    def ring(self, d, r, col, w=1.0, cx=C, cy=C):
        d.ellipse(self._b(cx, cy, r), outline=col, width=self._w(w))

    def disc(self, d, r, col, cx=C, cy=C):
        d.ellipse(self._b(cx, cy, r), fill=col)

    def arc(self, d, r, start, extent, col, w, caps=False):
        d.arc(self._b(C, C, r), start, start + extent, fill=col, width=self._w(w))
        if caps:
            for a in (start, start + extent):
                a = math.radians(a)
                self.disc(d, w / 2, col, C + (r - w / 2) * math.cos(a), C + (r - w / 2) * math.sin(a))

    def pol(self, r, deg, cx=C, cy=C):
        a = math.radians(deg)
        return cx + r * math.cos(a), cy + r * math.sin(a)

    def line(self, d, pts, col, w=1.0):
        d.line([(x * self.u, y * self.u) for x, y in pts], fill=col, width=self._w(w), joint="curve")

    def poly(self, d, pts, col):
        d.polygon([(x * self.u, y * self.u) for x, y in pts], fill=col)

    def fade(self, col, t):
        return mix(col, self.p["PANEL"], max(0.0, min(1.0, t)))

    # ------------------------------------------------ время и состояние
    def step(self, state, fx, mic=0.0):
        """Один шаг анимации (≈33 мс). fx = (цвет, скорость, амплитуда), mic — уровень микрофона 0..1."""
        self.state, (self.color, self.speed, self.amp) = state, fx
        self.angle = (self.angle + self.speed) % 3600
        self.phase += 0.1 * max(self.speed, 1.0)
        self.t += 0.033
        target = 0.0
        if state == "listening":
            target = mic
        elif state == "speaking":       # громкость динамиков недоступна, поэтому плавная имитация речи
            target = 0.45 + 0.35 * abs(math.sin(self.phase * 1.7)) * abs(math.sin(self.phase * 0.53))
        elif state in ("thinking", "transcribing"):
            target = 0.25 + 0.2 * (0.5 + 0.5 * math.sin(self.phase * 0.9))
        self.level += (target - self.level) * 0.35

    def image(self):
        im = self.bg.copy()
        im = getattr(self, "_draw_" + self.kind)(im, ImageDraw.Draw(im)) or im
        out = im.reduce(2)
        if not self.light:                       # свечение: размытая яркая часть кадра
            sm = out.resize((self.size // 4, self.size // 4), Image.BOX)
            sm = ImageChops.subtract(sm, Image.new("RGB", sm.size, mix("#ffffff", self.p["PANEL"], .10)))
            sm = sm.filter(ImageFilter.GaussianBlur(self.size / 90)).resize(out.size, Image.BICUBIC)
            out = ImageChops.screen(out, sm)
        return out

    def _circle(self, im, layer, r):
        """Вставляет слой в круг радиуса r (маска кэшируется)."""
        if self._disc_mask is None:
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).ellipse(self._b(C, C, r), fill=255)
            self._disc_mask = m
        im.paste(layer, (0, 0), self._disc_mask)

    def _status_ring(self, d, r):
        """Общий ободок сцен: показывает состояние цветом, скоростью и толщиной."""
        self.ring(d, r, self.fade(self.color, .35), 1.5)
        for k in range(2):
            self.arc(d, r + 1.5, self.angle * 1.4 + k * 180, 50 + 70 * self.level, self.color, 3.5, caps=True)

    # ------------------------------------------------ реактор (Jarvis)
    def _init_arc(self):
        p, d = self.p, self.d
        for i in range(120):
            big = i % 10 == 0
            a, b = self.pol(119, i * 3), self.pol(108 if big else 114, i * 3)
            self.line(d, (a, b), p["CY2"] if big else p["LINE"], 1.6 if big else 1.0)
        self.ring(d, 101, p["LINE"], 1.2)
        self.ring(d, 57, p["LINE"], 1.0)

    def _draw_arc(self, im, d):
        c, a, L = self.color, self.angle, self.level
        for k in range(3):                                   # внешние сегменты
            self.arc(d, 97, k * 120 + a, 74, self.fade(c, .9), 5)
            self.arc(d, 97, k * 120 + a + 82, 22, self.fade(c, .35), 5)
        for k in range(48):                                  # пунктир навстречу
            self.arc(d, 86, k * 7.5 - a * .7, 3.2, self.fade(c, .45), 2)
        for k in range(4):
            self.arc(d, 77, k * 90 - a * 1.6, 42, c, 2.6)
        for k in range(10):                                  # катушки реактора
            m = k * 36 + a * .35
            on = .30 + .55 * (.5 + .5 * math.sin(self.phase * 1.3 - k * .63)) + L * .3
            pts = [self.pol(66, m - 11), self.pol(66, m + 11), self.pol(47, m + 9), self.pol(47, m - 9)]
            self.poly(d, pts, self.fade(c, on * .8))
        r = 25 + self.amp * .8 * math.sin(self.phase) + 9 * L
        for i, f in enumerate((.16, .30, .55)):
            self.disc(d, r + 14 - i * 4.5, self.fade(c, f))
        self.disc(d, r, c)
        self.disc(d, r * .66, mix("#ffffff", c, .75))

    # ------------------------------------------------ груши (Pear)
    def _pear(self, d, x, y, size, rot, xs, col, leaf, stem):
        s, co = math.sin(rot), math.cos(rot)

        def tr(pts, k=1.0, ox=0.0, oy=0.0):
            return [(x + ((px * k + ox) * xs) * size * co - (py * k + oy) * size * s,
                     y + ((px * k + ox) * xs) * size * s + (py * k + oy) * size * co) for px, py in pts]
        self.line(d, tr([(0, -.70), (.03, -.95), (.12, -1.14)]), stem, max(1.2, size * .09))
        self.poly(d, tr(LEAF), leaf)
        self.poly(d, tr(PEAR), mix("#000000", col, .30))
        self.poly(d, tr(PEAR, .90, -.03, -.01), col)
        if size > 9:                                         # объём: мягкий блик слева
            self.poly(d, tr(PEAR, .58, -.13, .02), mix("#ffffff", col, .22))
            self.poly(d, tr(PEAR, .24, -.24, .20), mix("#ffffff", col, .62))

    def _init_pear(self):
        p, d = self.p, self.d
        self.ring(d, 114, p["LINE"], 1.2)
        self.ring(d, 60, self.fade(p["LINE"], .7), 1.0)
        for i in range(60):
            self.disc(d, 1.1, p["LINE"], *self.pol(107, i * 6))

    def _draw_pear(self, im, d):
        c, p, L = self.color, self.p, self.level
        stem = mix("#6b4a1e", c, .7)
        items = []
        for k in range(6):
            items.append((86 + 5 * L, 15.5, k * 60 + self.angle * 1.1, k * .9))
        for k in range(4):
            items.append((50, 9.5, k * 90 + 45 - self.angle * 1.9, k * 1.3 + 2))
        for R, s, ang, spin in items:
            x, y = self.pol(R, ang)
            xs = math.cos(self.phase * .5 + spin)
            xs = math.copysign(max(.55, abs(xs)), xs)
            self._pear(d, x, y, s, math.radians(ang) + math.pi / 2, xs, c, p["GRN"] if c != p["GRN"] else p["CY"], stem)
        glow = 34 + self.amp * .8 * math.sin(self.phase) + 8 * L
        for i, f in enumerate((.10, .20)):
            self.disc(d, glow - i * 7, self.fade(c, f))
        self._pear(d, C, C + 2, 29 + self.amp * .5 * math.sin(self.phase) + 7 * L, .22 * math.sin(self.phase * .7), 1.0,
                   c, p["GRN"] if c != p["GRN"] else p["CY"], stem)

    # ------------------------------------------------ кольцо (Windows 11)
    def _init_ring(self):
        self.ring(self.d, 98, self.p["PANEL2"], 11)
        self.disc(self.d, 58, self.p["PANEL2"])

    def _draw_ring(self, im, d):
        c, L = self.color, self.level
        sweep = 50 + 170 * (.5 + .5 * math.sin(self.phase * .35))
        n = 26
        for i in range(n):                                   # дуга с плавным переходом цвета
            f = i / (n - 1)
            self.arc(d, 98, self.angle * 2.2 + sweep * i / n, sweep / n + 1, mix(c, self.p["CY2"], f), 11)
        for a, col in ((self.angle * 2.2, self.p["CY2"]), (self.angle * 2.2 + sweep, c)):
            self.disc(d, 5.5, col, *self.pol(92.5, a))
        self.arc(d, 74, -self.angle * 1.5, 70, self.fade(c, .7), 3.5, caps=True)
        for i in range(5):                                   # эквалайзер в центре
            wob = .5 + .5 * math.sin(self.phase * (1.1 + i * .17) + i * 1.4)
            h = 5 + 5 * wob + (30 * L * (1 - abs(i - 2) * .22)) * (.45 + .55 * wob)
            x = C + (i - 2) * 13
            d.rounded_rectangle(((x - 3.6) * self.u, (C - h) * self.u, (x + 3.6) * self.u, (C + h) * self.u),
                                3.6 * self.u, fill=c)

    # ------------------------------------------------ сфера из шариков
    def _init_sphere(self):
        self.pts = SPH.fibonacci_sphere(96)
        self.ax = self.ay = 0.0

    def _draw_sphere(self, im, d):
        self.ay += .02 * self.speed
        self.ax += .007 * self.speed
        R = 84 * (.92 - .20 * self.level)
        pts = [SPH.rotate(SPH.layered(q, self.level), self.ax, self.ay) for q in self.pts]
        for i in SPH.draw_order(pts):
            x, y, k, z = SPH.project(pts[i], R, C, C)
            t, r = SPH.depth_t(z), (4.6 + 2.6 * self.level) * k
            col = self.fade(self.color, .22 + .78 * t)
            self.disc(d, r, mix("#000000", col, .25) if not self.light else col, x, y)
            self.disc(d, r * .82, col, x - r * .08, y - r * .08)
            if t > .45:
                self.disc(d, r * .30, mix("#ffffff", col, .7), x - r * .32, y - r * .34)

    # ------------------------------------------------ снежный шар (Christmas)
    def _init_globe(self):
        N, u = self.N, self.u
        sc = vgrad(N, N, "#1d3f63", "#3f7fa3")
        d = ImageDraw.Draw(sc)
        d.ellipse(self._b(70, 232, 95, 62), fill="#cfe4ee")
        d.ellipse(self._b(178, 236, 100, 60), fill="#e6f2f7")
        for (y0, y1, w, col) in ((176, 126, 43, "#156b3a"), (150, 100, 34, "#1a7d45"), (124, 74, 25, "#229552")):
            pts = [(C, y1)]                                  # ярусы ёлки со снегом
            for i in range(1, 8):
                f = i / 7
                pts.append((C + w * f, y1 + (y0 - y1) * f + (3 if i % 2 else -3)))
            pts += [(2 * C - x, y) for x, y in reversed(pts[1:])]
            self.poly(d, pts, col)
            self.line(d, [(C - w * .9, y0 - 3), (C - w * .3, y0 + 4), (C + w * .3, y0 + 4), (C + w * .9, y0 - 3)], "#eef8fb", 3.5)
        d.rectangle((120 * u, 176 * u, 130 * u, 192 * u), fill="#6b4423")
        self.scene = sc
        self.flakes = [[self.rnd.uniform(25, 225), self.rnd.uniform(25, 225), self.rnd.uniform(.35, 1.1), self.rnd.uniform(1.1, 2.6)]
                       for _ in range(46)]
        self.poly(self.d, [(66, 214), (184, 214), (196, 243), (54, 243)], "#7a2d24")       # подставка
        self.poly(self.d, [(66, 214), (184, 214), (187, 221), (63, 221)], "#d9a441")

    def _draw_globe(self, im, d):
        sc = self.scene.copy()
        s = ImageDraw.Draw(sc)
        lights = [(125, 88), (112, 108), (139, 112), (104, 133), (127, 136), (149, 139), (96, 162), (118, 165), (141, 166), (156, 160)]
        cols = ("#ff5a5a", "#ffd166", "#6fc3ff", "#ff9de0")
        for i, (x, y) in enumerate(lights):
            on = .5 + .5 * math.sin(self.phase * 1.6 + i * 1.9)
            self._pear(s, x, y, 5.2, 0, 1.0, mix(mix("#ffffff", cols[i % 4], .25), cols[i % 4], on), "#2fae63", "#5a3a1a")
        r = 9 + 2 * math.sin(self.phase) + 3 * self.level
        star = [self.pol(r if k % 2 == 0 else r * .45, k * 36 - 90, C, 71) for k in range(10)]
        self.poly(s, star, "#ffe08a")
        gust = 1 + 5 * self.level + (self.speed - .6) * .5
        for f in self.flakes:
            f[1] += f[2] * gust
            f[0] += math.sin(self.t * 1.3 + f[3] * 9) * .5 * gust
            if f[1] > 228:
                f[0], f[1] = self.rnd.uniform(25, 225), 20
            self.disc(s, f[3], "#ffffff", f[0], f[1])
        self._circle(im, sc, 100)
        self._status_ring(d, 103)
        self.arc(d, 92, 200, 48, mix("#ffffff", "#5f95b5", .7), 4, caps=True)              # блик на стекле

    # ------------------------------------------------ полярное сияние
    def _init_aurora(self):
        sky = vgrad(self.N, self.N, "#081030", "#1b2f66")
        self.stars = [(self.rnd.uniform(25, 225), self.rnd.uniform(25, 170), self.rnd.uniform(.6, 1.6), self.rnd.random() * 6) for _ in range(38)]
        self.scene, self.hills = sky, []
        for base, h, col in ((186, 26, "#111d47"), (204, 20, "#0a1230")):
            pts, x = [(10, 240)], 10
            while x < 240:
                pts.append((x, base - self.rnd.uniform(0, h)))
                x += self.rnd.uniform(12, 24)
            self.hills.append((pts + [(240, 240)], col))

    def _draw_aurora(self, im, d):
        sc = self.scene.copy()
        s = ImageDraw.Draw(sc)
        for x, y, r, o in self.stars:
            self.disc(s, r * (.7 + .3 * math.sin(self.t * 2 + o)), "#dfe8ff", x, y)
        n = 100                                              # занавес рисуем мелко и растягиваем: получается мягкий свет
        lay = Image.new("RGB", (n, n), "#000000")
        L = ImageDraw.Draw(lay)
        c = self.color
        for k, (col, off, amp) in enumerate(((c, 0.0, 1.0), (self.p["CY2"], 2.2, .85), (mix(c, "#3aa0ff", .4), 4.1, .7))):
            for x in range(4, n - 4):
                q = x / n
                y = n * (.60 - k * .055 + .10 * math.sin(q * 6 + self.phase * .35 + off) + .05 * math.sin(q * 15 - self.phase * .5 + off))
                ln = n * (.26 + .13 * math.sin(q * 21 + self.phase * .8 + off) + .22 * self.level)
                for j in range(8):
                    y1 = y - ln * j / 8
                    L.line((x, y1, x, y1 - ln / 8 - 1), fill=mix(col, "#000000", amp * .78 * (1 - j / 8) ** 1.4))
            if k < 2:
                lay = lay.filter(ImageFilter.GaussianBlur(.7))
                L = ImageDraw.Draw(lay)
        sc = ImageChops.screen(sc, lay.filter(ImageFilter.GaussianBlur(1.5)).resize(sc.size, Image.BICUBIC))
        s = ImageDraw.Draw(sc)
        for pts, col in self.hills:
            self.poly(s, pts, col)
        self._circle(im, sc, 101)
        self._status_ring(d, 107)

    # ------------------------------------------------ осциллограф (терминал)
    def _init_scope(self):
        p, d = self.p, self.d
        self.disc(d, 108, mix("#000000", p["PANEL"], .35))
        for i in range(-5, 6):
            h = math.sqrt(max(0, 104 ** 2 - (i * 20) ** 2))
            col = mix(p["CY"], p["PANEL"], .22 if i == 0 else .11)
            self.line(d, ((C + i * 20, C - h), (C + i * 20, C + h)), col)
            self.line(d, ((C - h, C + i * 20), (C + h, C + i * 20)), col)
        self.ring(d, 112, p["LINE"], 3)
        for i in range(72):
            self.line(d, (self.pol(119, i * 5), self.pol(115, i * 5)), p["LINE"], 1.2)

    def _draw_scope(self, im, d):
        c, L, ph = self.color, self.level, self.phase
        talk = min(1.0, L * 2.2)                             # 0: фигура Лиссажу, 1: живая волна голоса

        def pt(i, n, back):
            f = i / n
            a, q = f * 2 * math.pi, ph * .55 - back
            lx, ly = 74 * math.sin(3 * a + q), 74 * math.sin(2 * a)
            x = -96 + 192 * f
            env = math.sin(math.pi * f)
            wy = env * 82 * max(.10, L) * (.6 * math.sin(f * 24 + q * 6) + .4 * math.sin(f * 41 - q * 9))
            return C + lx * (1 - talk) + x * talk, C + ly * (1 - talk) + wy * talk
        for back, f, w in ((.34, .20, 2), (.17, .42, 2.4), (0, 1.0, 3)):      # послесвечение люминофора
            self.line(d, [pt(i, 170, back) for i in range(171)], self.fade(c, f), w)
        self.arc(d, 113.5, self.angle * 1.4, 40 + 80 * L, c, 3)
        self.disc(d, 4.2, mix("#ffffff", c, .6), *pt(int(self.t * 60) % 170, 170, 0))

    # ------------------------------------------------ фарфоровая розетка
    def _init_rosette(self):
        self.ring(self.d, 117, self.p["LINE"], 1.2)
        self.ring(self.d, 111, self.p["CY"], 3)

    def _draw_rosette(self, im, d):
        c, L = self.color, self.level
        a0 = self.angle * .45
        for k in range(36):                                  # кайма
            x, y = self.pol(101, k * 10 - a0)
            self.disc(d, 3.0 if k % 2 else 1.6, self.fade(c, .75), x, y)
        for n, r0, r1, wd, spin, f in ((12, 40, 92, .16, 1, .30), (12, 34, 78, .15, -1.3, .62), (8, 16, 52 + 12 * L, .25, 1.8, 1.0)):
            for k in range(n):
                m = k * 360 / n + a0 * spin
                rr = r1 + 2.2 * math.sin(self.phase + k) + 6 * L
                left, right = [], []
                for i in range(9):
                    q = i / 8
                    r, w = r0 + (rr - r0) * q, math.degrees(wd * math.sin(math.pi * q ** .8))
                    left.append(self.pol(r, m - w))
                    right.append(self.pol(r, m + w))
                pts = left + right[::-1]
                self.poly(d, pts, self.fade(c, f))
                if f > .5:
                    self.line(d, (self.pol(r0 + 5, m), self.pol(r0 + (rr - r0) * .72, m)), self.p["PANEL"], 1.4)
        r = 15 + self.amp * .5 * math.sin(self.phase) + 6 * L
        self.disc(d, r + 4, self.p["PANEL"])
        self.disc(d, r, c)
        self.disc(d, r * .42, self.p["PANEL"])

    # ------------------------------------------------ затмение
    def _init_eclipse(self):
        self.rays = [(k * 3.0 + self.rnd.uniform(-1, 1), self.rnd.uniform(.35, 1.0), self.rnd.random() * 6.3) for k in range(120)]

    def _draw_eclipse(self, im, d):
        c, L, ph = self.color, self.level, self.phase
        n = 100
        k0 = n / 250
        lay = Image.new("RGB", (n, n), "#000000")            # мягкая корона: лучи на маленьком слое с размытием
        s = ImageDraw.Draw(lay)
        for a, ln, o in self.rays:
            q = ln * (.75 + .25 * math.sin(ph * .7 + o)) * (1 + 1.1 * L)
            x0, y0 = self.pol(60, a + self.angle * .12)
            x1, y1 = self.pol(min(118, 68 + 34 * q), a + self.angle * .12 + 3)
            s.line((x0 * k0, y0 * k0, x1 * k0, y1 * k0), fill=mix(c, "#000000", .62), width=1)
        s.ellipse(((C - 69) * k0, (C - 69) * k0, (C + 69) * k0, (C + 69) * k0), fill=mix("#fff0d8", c, .45))
        im = ImageChops.screen(im, lay.filter(ImageFilter.GaussianBlur(2.6)).resize(im.size, Image.BICUBIC))
        d = ImageDraw.Draw(im)
        self.disc(d, 64.5, mix("#ffffff", c, .55))
        self.disc(d, 62.5, "#070504")
        for k in range(5):                                   # протуберанцы
            a = k * 72 + self.angle * .3
            self.arc(d, 65.5 + 2 * math.sin(ph + k), a, 9 + 10 * L, mix("#ff4d5e", c, .5), 3)
        a = self.angle * 1.2 - 50                            # «бриллиантовое кольцо»
        x, y = self.pol(63, a)
        for r, f in ((13, .35), (8.5, .7), (5, 1.0)):
            self.disc(d, r + self.amp * .3 * math.sin(ph) + 3 * L, mix("#fff4e0", c, f) if f > .5 else self.fade(c, .75), x, y)
        return im

    # ------------------------------------------------ неоновое солнце
    def _init_sun(self):
        N = self.N
        self.sky = vgrad(N, N, "#170a3a", "#5a1a72")
        d = ImageDraw.Draw(self.sky)
        for _ in range(34):
            x, y = self.rnd.uniform(25, 225), self.rnd.uniform(24, 130)
            self.disc(d, self.rnd.uniform(.6, 1.5), "#e6d9ff", x, y)
        r = int(58 * self.u)
        self.sun = vgrad(2 * r, 2 * r, "#ffe58a", "#ff3f96")
        self.ground = vgrad(N, N, "#0d0524", "#2b0f5c")

    def _draw_sun(self, im, d):
        u, L, ph, hz = self.u, self.level, self.phase, 156
        sc = self.sky.copy()
        s = ImageDraw.Draw(sc)
        r = self.sun.width // 2
        m = Image.new("L", self.sun.size, 0)
        dm = ImageDraw.Draw(m)
        dm.ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
        for i in range(7):                                   # полосы на солнце плывут вниз
            f = ((i + (self.t * .55) % 1) / 7)
            y = 2 * r * (.34 + .66 * f)
            dm.rectangle((0, y, 2 * r, y + 2 * r * (.012 + .055 * f) * (1 + L)), fill=0)
        cy = 104 - 5 * L
        self.disc(s, 66 + 8 * L + 1.5 * math.sin(ph), "#4d1a78", C, cy)
        sc.paste(self.sun, (int(C * u) - r, int(cy * u) - r), m)
        sc.paste(self.ground.crop((0, int(hz * u), self.N, self.N)), (0, int(hz * u)))
        s = ImageDraw.Draw(sc)
        self.poly(s, [(20, hz), (44, hz - 20), (62, hz - 8), (80, hz - 26), (102, hz)], "#1a0a40")
        self.poly(s, [(150, hz), (170, hz - 24), (188, hz - 10), (206, hz - 22), (230, hz)], "#1a0a40")
        c = self.color
        for i in range(-9, 10):
            self.line(s, ((C + i * 9, hz), (C + i * 42, 232)), mix(c, "#1b0a45", .75), 1.3)
        for i in range(7):
            f = ((i + (self.t * (.5 + self.speed * .5)) % 1) / 7) ** 2.0
            y = hz + 76 * f
            self.line(s, ((15, y), (235, y)), mix(c, "#1b0a45", .35 + .6 * f), 1.0 + 1.2 * f)
        self.line(s, ((15, hz), (235, hz)), mix("#ffffff", c, .3), 1.8)
        self._circle(im, sc, 101)
        self._status_ring(d, 107)

    # ------------------------------------------------ торт (день рождения)
    def _init_cake(self):
        d, p = self.d, self.p
        self.disc(d, 108, self.fade(p["CY2"], .10))
        self.ring(d, 108, self.fade(p["CY"], .5), 1.2)
        self.conf = [[self.rnd.uniform(25, 225), self.rnd.uniform(10, 235), self.rnd.uniform(.5, 1.3), self.rnd.random() * 6.3,
                      self.rnd.choice([p["CY"], p["CY2"], p["GRN"], "#8fb8ff"])] for _ in range(34)]

    def _draw_cake(self, im, d):
        u, L, ph = self.u, self.level, self.phase
        for f in self.conf:
            f[1] += f[2] * (1 + 3 * L + .4 * self.speed)
            if f[1] > 238:
                f[0], f[1] = self.rnd.uniform(25, 225), 12
            if (f[0] - C) ** 2 + (f[1] - C) ** 2 < 104 ** 2:
                a, w = f[3] + self.t * 2 * f[2], 4.2
                self.line(d, ((f[0] - w * math.cos(a), f[1] - w * math.sin(a)), (f[0] + w * math.cos(a), f[1] + w * math.sin(a))), f[4], 2.6)

        def tier(x0, x1, y0, y1, body, cream):
            d.rounded_rectangle((x0 * u, y0 * u, x1 * u, y1 * u), 6 * u, fill=body)
            d.rounded_rectangle((x0 * u, y0 * u, x1 * u, (y0 + 10) * u), 5 * u, fill=cream)
            n = int((x1 - x0) / 13)
            st = (x1 - x0) / n
            for i in range(n):                               # потёки крема
                self.disc(d, st / 2, cream, x0 + st * (i + .5), y0 + 10 + 3 * math.sin(i * 2.1))
        d.ellipse(self._b(C, 189, 80, 9), fill=mix(self.p["CY"], self.p["PANEL"], .5))
        tier(60, 190, 146, 188, "#c65b8f", "#fff1f6")
        tier(82, 168, 112, 147, "#e58ab4", "#fff1f6")
        for i in range(5):                                   # свечи мигают вразнобой
            x = 93 + i * 16
            d.rectangle(((x - 2.4) * u, 88 * u, (x + 2.4) * u, 114 * u), fill=("#8fd3ff", "#ffd54a", "#a7f3c6")[i % 3])
            fl = 1 + .18 * math.sin(ph * 2.3 + i * 2) + .5 * L
            sway = 1.6 * math.sin(ph * 1.4 + i)
            for k, col in ((1.0, "#ff9d3c"), (.58, "#fff0a8")):
                h = 15 * fl * k
                self.poly(d, [(x - 4 * k, 85), (x + sway, 87 - h), (x + 4 * k, 85), (x + 2 * k, 88), (x - 2 * k, 88)], col)
        self._status_ring(d, 112)
