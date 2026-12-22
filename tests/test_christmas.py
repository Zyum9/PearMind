import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.themes as TH
import jarvis.i18n as I
# 1. тема есть в списке и в палитре, все ключи на месте
assert "christmas" in TH.THEME_ORDER
need = {"BG", "PANEL", "PANEL2", "LINE", "CY", "CY2", "DIM", "TXT", "AMB", "RED", "GRN", "OFF", "BTN", "LOGBG", "USER", "hud", "fonts"}
p = TH.palette("christmas"); assert need <= set(p), need - set(p)
# 2. красный и зелёный действительно присутствуют
def hue(h):
    r, g, b = (int(h[i:i+2], 16) for i in (1, 3, 5))
    return r, g, b
r, g, b = hue(p["CY"]); assert r > 180 and g < 120, "акцент должен быть красным"
r2, g2, b2 = hue(p["CY2"]); assert g2 > 180 and r2 < 140, "вторичный цвет должен быть зелёным"
# 3. читаемость: текст заметно светлее панели
def lum(h):
    r, g, b = hue(h); return 0.2126 * r + 0.7152 * g + 0.0722 * b
assert abs(lum(p["TXT"]) - lum(p["PANEL"])) > 120 and abs(lum(p["BTN"]) - lum(p["CY"])) > 80
# 4. заголовок окна: с версией и изданием только в новогоднем стиле
assert TH.window_title("PearMind", "christmas") == "PearMind 1.0.1 Christmas edition"
assert TH.window_title("PearMind", "jarvis") == "PearMind" and TH.VERSION == "1.0.1"
# 5. название стиля есть на трёх языках
for lang in ("ru", "en", "it"):
    assert I.T[lang]["theme_christmas"].strip(), lang
print("CHRISTMAS TESTS OK")
