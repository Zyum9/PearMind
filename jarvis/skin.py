"""Отрисовка элементов интерфейса через Pillow: кнопки, углы панелей, переключатели, шапка, превью стилей.

Tkinter сам не умеет сглаживание, скругления и градиенты, поэтому картинки готовятся здесь.
Модуль не импортирует tkinter: всё, что он рисует, можно проверить тестами.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SS = 3          # во сколько раз крупнее рисуем перед сглаживанием


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    """t=1 -> a, t=0 -> b (цвета в формате #rrggbb)."""
    x, y = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(round(x[i] * t + y[i] * (1 - t)) for i in range(3))


def _shape(d, box, shape, r, **kw):
    x0, y0, x1, y1 = box
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    if shape == "cut" and r > 0:            # срезаны левый верхний и правый нижний углы
        w = kw.pop("width", 0)
        pts = [(x0 + r, y0), (x1, y0), (x1, y1 - r), (x1 - r, y1), (x0, y1), (x0, y0 + r)]
        if kw.get("fill") is not None:
            d.polygon(pts, fill=kw["fill"])
        if kw.get("outline") is not None and w:
            d.line(pts + pts[:2], fill=kw["outline"], width=int(w), joint="curve")
    elif shape == "square" or r <= 0:
        d.rectangle(box, **kw)
    else:
        d.rounded_rectangle(box, radius=r, **kw)


def vgrad(w, h, top, bottom):
    g = Image.linear_gradient("L").resize((max(1, w), max(1, h)))
    return Image.composite(Image.new("RGB", (w, h), bottom), Image.new("RGB", (w, h), top), g)


def nine_slice(img, w, h):
    """Растягивает картинку кнопки до нужного размера, не искажая углы."""
    iw, ih = img.size
    k = h / ih                                   # по высоте подгоняем целиком, по ширине тянем только середину
    side = min(iw // 2 - 1, int(ih * 0.5))
    ds = max(1, min(int(side * k), w // 2))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(img.crop((0, 0, side, ih)).resize((ds, h), Image.LANCZOS), (0, 0))
    out.paste(img.crop((iw - side, 0, iw, ih)).resize((ds, h), Image.LANCZOS), (w - ds, 0))
    if w > 2 * ds:
        out.paste(img.crop((side, 0, iw - side, ih)).resize((w - 2 * ds, h), Image.LANCZOS), (ds, 0))
    return out


def button_colors(p, kind, state):
    """(верх, низ, рамка, текст) для вида kind: accent | normal | tab | tab_on и состояния: '' | hover | down | off."""
    if state == "off":
        return p["PANEL2"], p["PANEL2"], p["OFF"], p["DIM"]
    if kind == "accent":
        c = p["CY"]
        top, bot = mix("#ffffff", c, 0.16), mix("#000000", c, 0.06)
        if state == "hover":
            top, bot = mix("#ffffff", c, 0.34), mix("#ffffff", c, 0.12)
        elif state == "down":
            top, bot = mix("#000000", c, 0.14), c
        return top, bot, mix("#ffffff", c, 0.30), p["BTN"]
    if kind == "tab":
        if state in ("hover", "down"):
            return p["PANEL"], p["PANEL"], p["LINE"], p["TXT"]
        return p["BG"], p["BG"], p["BG"], p["DIM"]
    if kind == "tab_on":
        return p["PANEL2"], p["PANEL2"], p["CY"], p["CY"]
    base, line, txt = p["PANEL2"], p["LINE"], (p["CY"] if p["hud"] else p["TXT"])
    if state == "hover":
        return mix(p["CY"], base, 0.20), mix(p["CY"], base, 0.10), p["CY"], txt
    if state == "down":
        return mix("#000000", base, 0.12), base, p["CY"], txt
    return mix("#ffffff", base, 0.05), base, mix(p["CY"], line, 0.25), txt


def button(w, h, p, kind="normal", state="", bg=None, scale=1.0, overlay=None):
    """Картинка кнопки w×h на фоне bg. overlay — PNG пользователя из assets/theme (или None)."""
    w, h = max(4, int(w)), max(4, int(h))
    bg = bg or p["PANEL"]
    W, H = w * SS, h * SS
    top, bot, line, _txt = button_colors(p, kind, state)
    out = Image.new("RGB", (w, h), bg)
    solid = overlay is not None and overlay.getpixel((overlay.width // 2, overlay.height // 2))[3] > 200
    if not solid:                                # непрозрачная картинка пользователя полностью заменяет кнопку
        r = min(p["r"] * scale, h / 2) * SS
        m = Image.new("L", (W, H), 0)
        _shape(ImageDraw.Draw(m), (0, 0, W - 1, H - 1), p["shape"], r, fill=255)
        face = vgrad(W, H, top, bot)
        lw = max(1, round(scale)) * SS
        inner = Image.new("L", (W, H), 0)
        _shape(ImageDraw.Draw(inner), (lw, lw, W - 1 - lw, H - 1 - lw), p["shape"], max(0, r - lw * 0.6), fill=255)
        face = Image.composite(face, Image.new("RGB", (W, H), line), inner)
        if kind == "tab_on" and p["hud"]:         # активная вкладка в HUD-стилях: полоса снизу
            ImageDraw.Draw(face).rectangle((0, H - lw * 3, W, H), fill=p["CY"])
        out.paste(face.resize((w, h), Image.LANCZOS), (0, 0), m.resize((w, h), Image.LANCZOS))
    if overlay is not None and kind in ("accent", "normal"):
        o = nine_slice(overlay, w, h)
        if state == "hover":
            o = Image.blend(o, Image.merge("RGBA", (*Image.new("RGB", o.size, "#ffffff").split(), o.getchannel("A"))), 0.15)
        out.paste(o, (0, 0), o)
    return out


def panel_corners(p, bg, fill, scale=1.0):
    """4 картинки углов панели (лв, пв, лн, пн) или None, если углы прямые."""
    r = int(round(min(p["r"], 14) * scale))
    if p["shape"] == "square" or r < 2:
        return None
    n = r + 2
    full = r * 2 + 8
    W = full * SS
    lw = max(1, round(scale)) * SS
    im = Image.new("RGB", (W, W), bg)
    d = ImageDraw.Draw(im)
    _shape(d, (0, 0, W - 1, W - 1), p["shape"], r * SS, fill=p["LINE"])
    _shape(d, (lw, lw, W - 1 - lw, W - 1 - lw), p["shape"], max(0, r * SS - lw * 0.6), fill=fill)
    im = im.resize((full, full), Image.LANCZOS)
    f = full
    return [im.crop(b) for b in ((0, 0, n, n), (f - n, 0, f, n), (0, f - n, n, f), (f - n, f - n, f, f))]


def toggle(on, p, bg, scale=1.0, enabled=True):
    """Переключатель: в терминале квадратный флажок, в остальных стилях «пилюля» с кружком."""
    if p["shape"] == "square":
        n = int(16 * scale)
        W = n * SS
        im = Image.new("RGB", (W, W), bg)
        d = ImageDraw.Draw(im)
        d.rectangle((SS, SS, W - SS, W - SS), outline=p["CY"] if enabled else p["OFF"], width=SS + 1)
        if on:
            d.rectangle((W * .28, W * .28, W * .72, W * .72), fill=p["CY"] if enabled else p["OFF"])
        return im.resize((n, n), Image.LANCZOS)
    w, h = int(34 * scale), int(18 * scale)
    W, H = w * SS, h * SS
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    track = (p["CY"] if on else p["PANEL2"]) if enabled else p["OFF"]
    d.rounded_rectangle((0, 0, W - 1, H - 1), H / 2, fill=track,
                        outline=track if on else p["DIM"], width=SS + 1)
    k = H * (0.30 if on else 0.24)
    cx = W - H / 2 if on else H / 2
    d.ellipse((cx - k, H / 2 - k, cx + k, H / 2 + k), fill=p["BTN"] if on else p["DIM"])
    return im.resize((w, h), Image.LANCZOS)


def radio(on, p, bg, scale=1.0):
    n = int(17 * scale)
    W = n * SS
    im = Image.new("RGB", (W, W), bg)
    d = ImageDraw.Draw(im)
    d.ellipse((SS, SS, W - SS, W - SS), fill=p["PANEL2"], outline=p["CY"] if on else p["DIM"], width=SS * 2 if on else SS + 1)
    if on:
        d.ellipse((W * .30, W * .30, W * .70, W * .70), fill=p["CY"])
    return im.resize((n, n), Image.LANCZOS)


def slider(w, h, frac, p, bg, scale=1.0):
    """Ползунок: дорожка, заполненная часть и ручка."""
    W, H = int(w) * SS, int(h) * SS
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    k, t = 8 * scale * SS, 2.5 * scale * SS
    x = k + (W - 2 * k) * max(0.0, min(1.0, frac))
    d.rounded_rectangle((k, H / 2 - t, W - k, H / 2 + t), t, fill=mix(p["LINE"], p["PANEL2"], 0.6))
    d.rounded_rectangle((k, H / 2 - t, max(k + 2 * t, x), H / 2 + t), t, fill=p["CY"])
    if p["shape"] == "square":
        d.rectangle((x - k * .5, H / 2 - k, x + k * .5, H / 2 + k), fill=p["CY"])
    else:
        d.ellipse((x - k, H / 2 - k, x + k, H / 2 + k), fill=p["PANEL"], outline=p["CY"], width=int(2 * scale * SS))
        d.ellipse((x - k * .45, H / 2 - k * .45, x + k * .45, H / 2 + k * .45), fill=p["CY"])
    return im.resize((int(w), int(h)), Image.LANCZOS)


def meter(w, h, frac, p, bg, color):
    W, H = max(6, int(w)) * SS, int(h) * SS
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    if p["shape"] == "square" or p["shape"] == "cut":      # сегменты, как на приборе
        n = max(8, int(w // (7 * h / 8)))
        step = W / n
        for i in range(n):
            d.rectangle((i * step, 0, (i + 1) * step - 2 * SS, H), fill=color if (i + .5) / n <= frac else p["PANEL2"])
    else:
        d.rounded_rectangle((0, 0, W - 1, H - 1), H / 2, fill=p["PANEL2"])
        if frac > 0.005:
            d.rounded_rectangle((0, 0, max(H, W * frac), H - 1), H / 2, fill=color)
    return im.resize((W // SS, H // SS), Image.LANCZOS)


# ---------------------------------------------------------------- шапка

def _glow(im, layer, radius, gain=1.0):
    b = layer.resize((max(1, layer.width // 4), max(1, layer.height // 4)), Image.BILINEAR)
    b = b.filter(ImageFilter.GaussianBlur(radius / 4)).resize(layer.size, Image.BILINEAR)
    if gain != 1.0:
        b = b.point(lambda v: min(255, int(v * gain)))
    return ImageChops.screen(im, b)


def _black(im):
    return Image.new("RGB", im.size, "#000000")


@lru_cache(maxsize=6)
def _header(w, h, name, light, items):
    p = dict(items)
    rnd = random.Random(7)
    S2 = 2
    W, H = w * S2, h * S2
    im = Image.new("RGB", (W, H), p["BG"])
    d = ImageDraw.Draw(im)
    if name == "hex":                                    # соты и бегущая линия прибора
        im = vgrad(W, H, mix(p["CY"], p["BG"], 0.10), p["BG"])
        d = ImageDraw.Draw(im)
        s = 15 * S2
        dx, dy = s * math.sqrt(3), s * 1.5
        for r in range(-1, int(H / dy) + 2):
            for q in range(-1, int(W / dx) + 2):
                cx, cy = q * dx + (r % 2) * dx / 2, r * dy
                f = max(0.0, 1 - abs(cx / W - 0.62) * 2.6)
                if f <= 0.02:
                    continue
                pts = [(cx + s * .94 * math.sin(math.radians(60 * k)), cy + s * .94 * math.cos(math.radians(60 * k))) for k in range(7)]
                if rnd.random() < 0.10 * f:
                    d.polygon(pts, fill=mix(p["CY"], p["BG"], 0.16 * f + 0.05))
                d.line(pts, fill=mix(p["CY"], p["BG"], 0.06 + 0.20 * f), width=S2)
    elif name == "orchard":                              # листья и груши по правому краю
        im = vgrad(W, H, mix(p["CY"], p["BG"], 0.17), p["BG"])
        d = ImageDraw.Draw(im)
        for _ in range(26):
            x = W * (0.42 + 0.36 * rnd.random())
            y = H * rnd.uniform(-0.1, 1.0)
            a, s = rnd.uniform(0, 6.28), rnd.uniform(9, 20) * S2
            col = mix(rnd.choice([p["CY"], p["GRN"], p["CY2"]]), p["BG"], rnd.uniform(0.12, 0.34))
            pts = []
            for t in range(21):
                u = t / 20 * 2 * math.pi
                lx, ly = math.cos(u) * s, math.sin(u) * s * .42 * abs(math.sin(u / 2))
                pts.append((x + lx * math.cos(a) - ly * math.sin(a), y + lx * math.sin(a) + ly * math.cos(a)))
            d.polygon(pts, fill=col)
    elif name == "mica":                                 # мягкие цветовые пятна, как у материала Mica
        blob = Image.new("RGB", (W // 8, H // 8), p["BG"])
        b = ImageDraw.Draw(blob)
        for fx, col, a in ((0.30, "#6a5cff", .20), (0.52, p["CY"], .20), (0.74, "#ff7ac8", .11)):
            cx, rr = blob.width * fx, blob.height * 1.5
            b.ellipse((cx - rr * 2, -rr, cx + rr * 2, rr * .9), fill=mix(col, p["BG"], a))
        im = blob.filter(ImageFilter.GaussianBlur(blob.height * .55)).resize((W, H), Image.BICUBIC)
    elif name == "aurora":                               # занавес сияния и звёзды
        for _ in range(int(w / 9)):
            x, y, a = rnd.random() * W, rnd.random() * H, rnd.uniform(.25, .8)
            d.ellipse((x, y, x + S2, y + S2), fill=mix("#ffffff", p["BG"], a))
        lay = Image.new("RGB", (W // 4, H // 4), "#000000")
        L = ImageDraw.Draw(lay)
        for k, (col, off) in enumerate(((p["CY"], 0.0), (p["CY2"], 2.1), ("#3aa0ff", 4.0))):
            for x in range(lay.width):
                u = x / lay.width
                env = max(0.0, math.sin(math.pi * min(1, max(0, (u - .22) / .62))))
                y = lay.height * (.52 + .26 * math.sin(u * 9 + off) + .10 * math.sin(u * 23 + off * 2))
                ln = lay.height * (.35 + .28 * math.sin(u * 31 + off))
                for j in range(6):
                    yy = y - ln * j / 6
                    L.line((x, yy, x, yy - ln / 6 - 1), fill=mix(col, "#000000", env * .62 * (1 - j / 6)))
        im = ImageChops.screen(im, lay.filter(ImageFilter.GaussianBlur(1.6)).resize((W, H), Image.BICUBIC))
    elif name == "scan":                                 # строки развёртки и символы
        im = vgrad(W, H, mix(p["CY"], p["BG"], 0.10), p["BG"])
        d = ImageDraw.Draw(im)
        cell = 9 * S2
        for i in range(int(W * .40 / cell), int(W * .72 / cell)):
            for j in range(int(H / cell)):
                if rnd.random() < .33:
                    c = mix(p["CY"], p["BG"], rnd.choice([.10, .16, .26]))
                    x, y = i * cell, j * cell + 3 * S2
                    for bx in range(3):
                        for by in range(4):
                            if rnd.random() < .5:
                                d.rectangle((x + bx * 2 * S2, y + by * 2 * S2, x + bx * 2 * S2 + S2, y + by * 2 * S2 + S2), fill=c)
        for y in range(0, H, 3 * S2):
            d.line((0, y, W, y), fill=mix("#000000", p["BG"], .5), width=1)
    elif name == "tiles":                                # кобальтовая плитка
        im = Image.new("RGB", (W, H), p["PANEL"])
        d = ImageDraw.Draw(im)
        t = H // 2
        for i in range(int(W / t) + 1):
            for j in range(2):
                f = max(0.0, 1 - abs((i * t) / W - .60) * 4.2)
                if f <= .03:
                    continue
                c = mix(p["CY"], p["PANEL"], .10 + .42 * f)
                x, y = i * t, j * t
                cx, cy = x + t / 2, y + t / 2
                for a in range(4):
                    ax, ay = x + (a % 2) * t, y + (a // 2) * t
                    d.ellipse((ax - t * .42, ay - t * .42, ax + t * .42, ay + t * .42), outline=c, width=2 * S2)
                for a in range(8):
                    u = math.radians(a * 45)
                    d.polygon([(cx, cy), (cx + t * .17 * math.cos(u - .5), cy + t * .17 * math.sin(u - .5)),
                               (cx + t * .34 * math.cos(u), cy + t * .34 * math.sin(u)),
                               (cx + t * .17 * math.cos(u + .5), cy + t * .17 * math.sin(u + .5))], fill=c)
                d.ellipse((cx - t * .07, cy - t * .07, cx + t * .07, cy + t * .07), fill=p["PANEL"])
    elif name == "corona":                               # край затмения за горизонтом шапки
        lay = _black(im)
        L = ImageDraw.Draw(lay)
        cx, cy, R = W * .60, H * 3.35, H * 3.0
        for k in range(130):
            a = math.radians(-90 + (k - 65) * .62 + rnd.uniform(-.3, .3))
            ln = R * (1 + rnd.uniform(.03, .16))
            fade = max(0, 1 - abs(k - 65) / 65)
            L.line((cx + R * math.cos(a), cy + R * math.sin(a), cx + ln * math.cos(a), cy + ln * math.sin(a)),
                   fill=mix(rnd.choice([p["CY"], p["CY2"]]), "#000000", .55 * fade), width=2 * S2)
        im = _glow(im, lay, 10 * S2, 1.6)
        im = ImageChops.screen(im, lay.filter(ImageFilter.GaussianBlur(S2)))
        d = ImageDraw.Draw(im)
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=mix("#000000", p["BG"], .6), outline=p["CY2"], width=S2)
    elif name == "sunset":                               # солнце с полосами и сетка в перспективе
        im = vgrad(W, H, mix("#ff5fa2", p["BG"], .06), mix("#ff5fa2", p["BG"], .34))
        cx, hz, R = W * .60, H * .74, H * .60
        sun = vgrad(int(R * 2), int(R * 2), "#ffe08a", "#ff3f96")
        m = Image.new("L", sun.size, 0)
        dm = ImageDraw.Draw(m)
        dm.ellipse((0, 0, sun.width - 1, sun.height - 1), fill=255)
        for i in range(5):
            y = sun.height * (.42 + i * .12)
            dm.rectangle((0, y, sun.width, y + S2 * (1 + i * .7)), fill=0)
        lay = _black(im)
        lay.paste(sun, (int(cx - R), int(hz - R * 1.25)), m)
        im = _glow(im, lay, 14 * S2, 1.1)
        im.paste(sun, (int(cx - R), int(hz - R * 1.25)), m)
        d = ImageDraw.Draw(im)
        d.rectangle((0, hz, W, H), fill=mix("#000000", p["BG"], .25))
        c = mix(p["CY2"], p["BG"], .62)
        for i in range(-60, 61):
            d.line((cx + i * 14 * S2, hz, cx + i * 60 * S2, H), fill=c, width=1)
        for i in range(5):
            y = hz + (H - hz) * (i / 5) ** 1.7
            d.line((0, y, W, y), fill=c, width=S2 if i == 0 else 1)
    elif name == "garland":                              # гирлянда по верхнему краю и снег
        im = vgrad(W, H, mix(p["CY2"], p["BG"], .16), p["BG"])
        d = ImageDraw.Draw(im)
        for _ in range(int(w / 7)):
            x, y, s = rnd.random() * W, rnd.random() * H, rnd.choice([1, 1, 2]) * S2
            d.ellipse((x, y, x + s, y + s), fill=mix("#ffffff", p["BG"], rnd.uniform(.2, .6)))
        span, cols = 150 * S2, ["#ff5a5a", "#ffd166", "#5cd65c", "#6fc3ff"]
        lay, pts = _black(im), []
        for x in range(0, W + span, 4 * S2):
            u = (x % span) / span
            pts.append((x, H * .02 + H * .22 * 4 * u * (1 - u)))
        d.line(pts, fill=mix(p["CY2"], p["BG"], .55), width=S2 + 1)
        L = ImageDraw.Draw(lay)
        for i, (x, y) in enumerate(pts[3::6]):
            c = cols[i % 4]
            for q in (L, d):
                q.ellipse((x - 3.4 * S2, y + S2, x + 3.4 * S2, y + 11 * S2), fill=c)
            d.rectangle((x - 1.6 * S2, y - S2, x + 1.6 * S2, y + 2 * S2), fill="#d9c37a")
        im = _glow(im, lay, 7 * S2, 1.3)
    elif name == "confetti":
        im = vgrad(W, H, mix(p["CY2"], p["BG"], .20), p["BG"])
        d = ImageDraw.Draw(im)
        cols = [p["CY"], p["CY2"], p["GRN"], "#8fb8ff", "#ff9d5c"]
        for _ in range(int(w / 6)):
            x, y, a, s = rnd.random() * W, rnd.random() * H, rnd.random() * 6.3, rnd.uniform(2, 5) * S2
            c, n = mix(rnd.choice(cols), p["BG"], rnd.uniform(.35, .95)), rnd.uniform(.3, .6)
            pts = [(x + s * (u * math.cos(a) - v * n * math.sin(a)), y + s * (u * math.sin(a) + v * n * math.cos(a)))
                   for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            d.polygon(pts, fill=c)
    # затемнение слева под названием и справа под часами, чтобы текст читался
    m = Image.new("L", (W, 1), 0)
    px = m.load()
    lo, hi = min(.5, 440 / w), 1 - min(.4, 330 / w)
    for x in range(W):
        u = x / W
        px[x, 0] = int(235 * max(0, min(1, (lo + .10 - u) / .10), min(1, (u - hi + .10) / .10)))
    if name != "mica":
        im = Image.composite(Image.new("RGB", (W, H), mix(p["PANEL"], p["BG"], .5) if light else p["BG"]), im, m.resize((W, H)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, H - S2, W, H), fill=p["LINE"])
    return im.resize((w, h), Image.LANCZOS)


def header(w, h, p):
    """Фон шапки шириной w. Результат кэшируется для последних размеров."""
    light = sum(rgb(p["BG"])) > 384
    items = tuple((k, v) for k, v in p.items() if isinstance(v, str))
    return _header(max(200, int(w)), int(h), p["head"], light, items)


def preview(p, w=210, h=132, selected=False, scale=1.0):
    """Карточка стиля для окна выбора: шапка, «кружок», кнопки и строки чата в миниатюре."""
    from . import orbs
    w, h = int(w * scale), int(h * scale)
    k = h / 132
    im = Image.new("RGB", (w, h), p["BG"])
    hd = header(int(900), 60, p).crop((330, 0, 330 + int(w / k * 1.25), 60)).resize((w, int(h * .27)), Image.LANCZOS)
    im.paste(hd, (0, 0))
    d = ImageDraw.Draw(im)
    top = int(h * .27) + int(7 * k)
    pw = int(w * .40)
    for box in ((int(7 * k), top, pw, h - int(7 * k)), (pw + int(6 * k), top, w - int(7 * k), h - int(7 * k))):
        _shape(d, box, p["shape"], p["r"] * .5 * k, fill=p["PANEL"], outline=p["LINE"], width=1)
    s = int(min(pw - 12 * k, h * .40))
    orb = orbs.Orb(p["orb"], s, p)
    for _ in range(24):
        orb.step("ready", (p["CY"], .6, 2.0))
    im.paste(orb.image(), (int(7 * k) + (pw - int(7 * k) - s) // 2, top + int(5 * k)))
    b = button(pw - int(20 * k), int(11 * k), dict(p, r=p["r"] * .4), "accent", bg=p["PANEL"], scale=k)
    im.paste(b, (int(13 * k), h - int(23 * k)))
    x = pw + int(13 * k)
    for i, (ln, col) in enumerate(((.55, p["CY2"]), (.90, p["TXT"]), (.72, p["TXT"]), (.40, p["CY2"]), (.80, p["TXT"]))):
        y = top + int((9 + i * 10.5) * k)
        d.rounded_rectangle((x, y, x + (w - x - 14 * k) * ln, y + 4 * k), 2 * k, fill=mix(col, p["PANEL"], .8))
    if selected:
        d.rectangle((0, 0, w - 1, h - 1), outline=p["CY"], width=max(2, int(3 * k)))
    return im
