"""Маскот Pear9: поведение, рисунок и то, что он не мешает работе. Окно не открывается."""
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis import i18n as I, pet as P
from jarvis.config import DEFAULTS

AREA = (0, 0, 1920, 1040)
FAR = (100, 100)

def make(**kw):
    p = P.Pet(AREA, rng=random.Random(1), **kw)
    p.climb_in = 1e9
    return p

def run(p, seconds, cursor=FAR, pressed=False):
    seen = set()
    for _ in range(int(seconds / 0.033)):
        p.step(0.033, cursor, pressed); seen.add(p.state)
    return seen

def inside(p):
    x, y = p.top_left()
    return AREA[0] <= x and x + p.w <= AREA[2] and AREA[1] <= y and y + p.h <= AREA[3]

# 1. гуляет по низу экрана и не выходит за него
p = make(); xs = set()
for _ in range(20000):
    p.step(0.033, FAR); xs.add(round(p.x))
    assert inside(p) and p.y == AREA[3], (p.x, p.y, p.state)
assert max(xs) - min(xs) > 400
# 2. щелчки: три реакции по очереди, двойной щелчок — танец, потом покой
p = make(); got = []
for _ in range(3):
    p.click(); got.append(p.state); run(p, 3)
    assert p.state in ("idle", "walk")
assert got == list(P.REACTIONS)
p.click(); p.double_click(); assert p.state == "dance"
# 3. сон: не гуляет и не лезет на курсор, щелчок будит
p = make(); p.climb_in = 0; p.right_click(); x = p.x
assert run(p, 120, (900, 500)) == {"sleep"} and p.x == x
p.click(); assert p.state == "jump"
# 4. перетаскивание: поднимается, не уходит за экран, падает на пол и встаёт
p = make(); p.grab(p.x, p.y - 30); p.drag(-500, -500)
assert p.state == "drag" and inside(p)
p.drag(900, 300); p.release(); assert p.state == "fall"
seen = run(p, 4); assert p.y == AREA[3] and seen & {"land", "dizzy"}
# 5. залезает на курсор: сидит над остриём, окно его не закрывает, клики проходят насквозь
p = make(); p.climb_in = 0; cur = (900, 500)
run(p, 0.5, cur); assert p.state == "climb" and p.click_through
run(p, 1.5, cur); assert p.state == "ride" and p.click_through
x, y = p.top_left(); assert y + p.h < cur[1] and inside(p)
run(p, 0.1, (1200, 700)); assert p.x == 1208 and p.y == 697            # едет вместе с курсором
p.click(); p.double_click(); p.right_click(); assert p.state == "ride"
run(p, 10, (1200, 700)); assert p.state not in ("climb", "ride") and not p.click_through
# 6. слезает сразу: нажата кнопка мыши, курсор у края или его трясут
def riding():
    p = make(); p.climb_in = 0; run(p, 2, (900, 500)); assert p.state == "ride"; return p
p = riding(); p.step(0.033, (900, 500), True); assert p.state == "fall" and not p.click_through
p = riding(); p.step(0.033, (900, 20)); assert p.state == "fall"
p = riding()
for i in range(20):
    p.step(0.033, (900 + (150 if i % 2 else -150), 500))
    if p.state != "ride": break
assert p.state == "fall"
p = riding()
for i in range(30):                                                     # ровное движение не стряхивает
    p.step(0.033, (900 + 30 * i, 500))
assert p.state == "ride"
# 7. не начинает лезть, пока кнопка нажата или курсору некуда сесть
p = make(); p.climb_in = 0; assert "climb" not in run(p, 2, (900, 500), True)
p = make(); p.climb_in = 0; assert "climb" not in run(p, 2, (900, 10))
# 8. под курсором груша стоит, чтобы по ней можно было попасть
p = make(); p.wait = 0; run(p, 0.2); assert p.state == "walk"
x = p.x; run(p, 1, (int(p.x), int(p.y - 30))); assert p.x == x
# 9. стиль окна: не берёт фокус, клики насквозь только по требованию, чужие биты целы
LAYERED = 0x00080000
a, b = P.ex_style(LAYERED, False), P.ex_style(LAYERED, True)
for s in (a, b):
    assert s & LAYERED and s & P.WS_EX_NOACTIVATE and s & P.WS_EX_TOOLWINDOW
assert not a & P.WS_EX_TRANSPARENT and b & P.WS_EX_TRANSPARENT and not P.ex_style(b, False) & P.WS_EX_TRANSPARENT
# 10. рисунок: чёткий край (без розовой каймы), фон прозрачный, в обычных масштабах ничего не обрезано
poses = set()
for state in ("idle", "walk", "jump", "squish", "wiggle", "dance", "dizzy", "land", "drag", "fall", "climb", "ride", "sleep"):
    p = make(); p.state = state
    for t in (0.0, 0.2, 0.35, 0.7, 3.9):
        p.t = t; poses.add(p.pose())
for scale in (1.0, 1.5):
    for pose in poses:
        im = P.draw(pose, scale)
        assert im.size == (round(P.W * scale), round(P.H * scale))
        assert set(im.getchannel("A").tobytes()) == {0, 255}
        l, t, r, btm = im.getbbox()
        assert l > 0 and t > 0 and r < im.width and btm <= im.height, (pose, im.getbbox())
    assert P.on_key(P.draw(pose, scale)).getpixel((0, 0)) == (255, 0, 254)
# 11. маскот только читает курсор, выключатель есть и переведён
root = pathlib.Path(__file__).resolve().parents[1] / "jarvis"
src = (root / "pet.py").read_text(encoding="utf-8") + (root / "petwin.py").read_text(encoding="utf-8")
for bad in ("SetCursorPos", "mouse_event", "SendInput", "winctl", "event_generate", "focus_force", "focus_set", "grab_set"):
    assert bad not in src, bad
assert DEFAULTS["pet_enabled"] is True
for lang in ("ru", "en", "it"):
    assert I.T[lang]["pet_on"] and I.T[lang]["pet_hint"]
print("PET TESTS OK")
