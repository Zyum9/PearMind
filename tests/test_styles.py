"""Все стили: полные палитры, читаемость, отрисовка шапки, кнопок и «кружков»."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis import i18n as I, orbs, skin, themes as TH

def lum(h):
    f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    r, g, b = (f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return .2126 * r + .7152 * g + .0722 * b
def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)

keys = set(TH.PALETTES["jarvis"]); bad = []
for name, p in TH.PALETTES.items():
    assert set(p) == keys, (name, set(p) ^ keys)
    for fg, bg, need in (("TXT", "PANEL", 7), ("TXT", "PANEL2", 7), ("TXT", "LOGBG", 7), ("DIM", "PANEL", 4.5), ("DIM", "PANEL2", 4.5),
                         ("BTN", "CY", 4.5), ("CY", "PANEL", 4.5), ("CY", "PANEL2", 4.5), ("CY2", "PANEL", 4.5), ("RED", "LOGBG", 4.5),
                         ("GRN", "LOGBG", 4.5), ("USER", "LOGBG", 4.5), ("DIM", "BG", 4.5), ("AMB", "PANEL", 4.5)):
        c = contrast(p[fg], p[bg])
        if c < need: bad.append((name, fg, bg, round(c, 2)))
    for w in (300, 1160, 2560): assert skin.header(w, 64, p).size == (w, 64)
    for kind in ("accent", "normal", "tab", "tab_on"):
        for st in ("", "hover", "down", "off"): assert skin.button(91, 30, p, kind, st).size == (91, 30)
    assert skin.button(5, 4, p).size == (5, 4) and skin.toggle(True, p, p["BG"]) and skin.meter(200, 8, .5, p, p["BG"], p["GRN"]).size == (200, 8)
    skin.panel_corners(p, p["BG"], p["PANEL"], 1.5); skin.preview(p)
assert not bad, bad
for kind in orbs.KINDS:
    o = orbs.Orb(kind, 120, TH.PALETTES["jarvis"]); frames = []
    for st in ("ready", "listening", "thinking", "speaking"):
        for _ in range(6): o.step(st, ("#00e5ff", 2.0, 5.0), 1.0)
        frames.append(o.image().tobytes())
    assert len(set(frames)) == 4, kind + ": анимация стоит на месте"
for lang in ("ru", "en", "it"):
    for t in TH.THEME_ORDER: assert I.T[lang].get("theme_" + t), (lang, t)
    for o in orbs.CHOICES: assert I.T[lang].get("orb_" + o), (lang, o)
    assert len(I.T[lang]["weekdays"].split()) == 7
assert set(I.T["ru"]) == set(I.T["en"]) == set(I.T["it"])
print("STYLES TESTS OK")
